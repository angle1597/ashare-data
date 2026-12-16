#!/usr/bin/env python3
"""5675 腾讯分批检查点守卫落地实证（mock 副本干跑）。

把 5670 的守卫设计落成可复跑代码并用 mock 响应验证力学：
批=100 检查点 manifest（逐只 append + 逐批落盘、断点续跑跳过已完成批/已 ok 只、
hash 链防篡改）+ 令牌桶限速（虚拟时钟）+ 403/429 熔断
（mock 注入 403/429/超时/空响应，立停、不重试、已完成不重抓、熔断后可续跑）。

不真抓腾讯接口、不联网、不全量、不回填；mock 不证明真实接口限流阈值（未核实）。
确定性：固定 mock universe、虚拟时钟、无随机、无真实 sleep。
formal_pass=0，HOLD 维持。
"""
import hashlib
import json
import os
import shutil
import tempfile
from collections import Counter
from pathlib import Path

# ---- 5670 设计参数（源：research/helper/5670_task/report.md + output.txt）----
BATCH = 100                 # 5670: 批大小 100 只，3192 只共 32 批，串行约 38.9 分钟/批
MEAN_S = 22.12              # 5670: 单只均值 22.12s（kline 均值 21.15s + start_year 0.91s）
KLINE_S = 21.15             # 5670: kline 请求均值
SLEEP_S = 1.2               # 5670: 串行间隔 1.2s/只
BATCH_PAUSE_S = 60.0        # 5670: 批间暂停 60s 估算（另加约 0.5h）
REAL_N = 3192               # 5670: 2026-12-08 主板宇宙
# 5670 令牌桶示例启动速率上限：1次/10s、1次/5s、1次/2.5s（安全阈值未核实）
TOKEN_EXAMPLES = [(10.0, 8.87), (5.0, 4.43), (2.5, 2.22)]  # (秒/次, 全量耗时下限h)

# ---- 本项 mock 参数（非 5670 选定值，不构成真实限流建议）----
MOCK_N = 350                # 350 只 = 4 批（100/100/100/50）
TOKEN_RATE = 0.2            # mock 集成桶：1次/5s（取 5670 中间示例验力学）
TOKEN_CAP = 1               # mock 容量 1（无突发额度）
COOLDOWN_S = 60.0           # mock 熔断后人工续跑间隔（5670: 冷却时长未核实）
CONSEC_STOP = 3             # 5670: 连续 >=3 只同类错误（5xx/超时/空/解析错）停批

CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
    return bool(cond)


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class VirtualClock:
    def __init__(self):
        self.now = 0.0

    def advance(self, dt):
        assert dt >= 0
        self.now += dt


class TokenBucket:
    """令牌桶：虚拟时钟推进等待，不真实 sleep。"""

    def __init__(self, clock, rate_per_s, capacity):
        self.clock = clock
        self.rate = rate_per_s
        self.cap = capacity
        self.tokens = float(capacity)
        self.last_refill = clock.now
        self.grants = []
        self.wait_total = 0.0

    def acquire(self):
        elapsed = self.clock.now - self.last_refill
        self.tokens = min(self.cap, self.tokens + elapsed * self.rate)
        self.last_refill = self.clock.now
        if self.tokens < 1.0:
            wait = (1.0 - self.tokens) / self.rate
            self.clock.advance(wait)
            self.wait_total += wait
            self.tokens = 0.0
            self.last_refill = self.clock.now
        else:
            self.tokens -= 1.0
        self.grants.append(round(self.clock.now, 6))
        return self.clock.now


class TamperError(Exception):
    pass


def result_row(symbol):
    """mock 结果行：形状镜像 5670（每只返回 7 行、缺口 6 行非空），数值非真实行情。"""
    row = {"symbol": symbol, "rows": 7, "gap_amount_nonnull": 6,
           "gap_turnover_nonnull": 6, "mock": True}
    row["content_hash"] = sha256_text(canon(row))
    return row


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def verify_chain(manifest_path):
    rows = read_jsonl(manifest_path)
    prev = "GENESIS"
    for i, r in enumerate(rows, 1):
        if r.get("seq") != i or r.get("prev_hash") != prev:
            return False, rows
        body = {k: v for k, v in r.items() if k != "row_hash"}
        if sha256_text(prev + canon(body)) != r.get("row_hash"):
            return False, rows
        prev = r["row_hash"]
    return True, rows


class GuardRunner:
    """分批检查点 + 令牌桶 + 熔断守卫（mock fetch，串行）。"""

    def __init__(self, workdir, universe, clock, bucket, batch_size=BATCH):
        self.dir = Path(workdir)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "checkpoints").mkdir(exist_ok=True)
        self.universe = list(universe)
        self.batch_size = batch_size
        self.clock = clock
        self.bucket = bucket
        self.manifest = self.dir / "manifest.jsonl"
        self.results = self.dir / "results.jsonl"
        self.latest_ckpt = self.dir / "checkpoint_latest.json"
        self.fetch_counter = Counter()   # mock 服务端日志：每只尝试次数
        self.ok_counter = Counter()      # 每只成功次数

    def batches(self):
        return [self.universe[i:i + self.batch_size]
                for i in range(0, len(self.universe), self.batch_size)]

    def state(self):
        ok_chain, rows = verify_chain(self.manifest)
        if not ok_chain:
            raise TamperError("manifest hash chain broken")
        if self.latest_ckpt.exists():
            ck = json.loads(self.latest_ckpt.read_text(encoding="utf-8"))
            cur = hashlib.sha256(self.manifest.read_bytes()).hexdigest() \
                if self.manifest.exists() else sha256_text("")
            if ck["manifest_sha256"] != cur:
                raise TamperError("checkpoint manifest_sha256 mismatch")
        latest = {}
        for r in rows:
            latest[r["symbol"]] = r["status"]
        ok_set = {s for s, st in latest.items() if st == "ok"}
        return rows, latest, ok_set

    def _append(self, path, obj):
        with open(path, "a", encoding="utf-8") as f:
            f.write(canon(obj) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def write_checkpoint(self, batch_idx, status, phase):
        rows = read_jsonl(self.manifest)
        res = read_jsonl(self.results)
        ok_syms = {r["symbol"] for r in rows if r["status"] == "ok"}
        ck = {
            "batch": batch_idx, "status": status, "phase": phase,
            "manifest_rows": len(rows), "manifest_ok_rows": sum(1 for r in rows if r["status"] == "ok"),
            "ok_unique": len(ok_syms), "result_rows": len(res),
            "manifest_sha256": hashlib.sha256(self.manifest.read_bytes()).hexdigest()
                if self.manifest.exists() else sha256_text(""),
            "chain_head": rows[-1]["row_hash"] if rows else "GENESIS",
        }
        for target in (self.dir / "checkpoints" / f"batch_{batch_idx}.json", self.latest_ckpt):
            tmp = target.with_suffix(".tmp")
            tmp.write_text(canon(ck) + "\n", encoding="utf-8")
            os.replace(tmp, target)  # 原子落盘
        print(f"CHECKPOINT phase={phase} batch={batch_idx} status={status} "
              f"manifest_rows={ck['manifest_rows']} ok_unique={ck['ok_unique']} "
              f"result_rows={ck['result_rows']} chain_head={ck['chain_head'][:12]}")
        return ck

    def run_phase(self, phase, faults, kill_switch=None):
        """faults: {symbol: 'http_403'|'http_429'|'timeout'|'empty'}，本阶段注入。"""
        rows, latest, ok_set = self.state()  # 篡改则在此拒绝、零抓取
        seq = len(rows)
        prev = rows[-1]["row_hash"] if rows else "GENESIS"
        attempted, outcomes = [], Counter()
        skipped_ok, skipped_batches = 0, []
        status = "COMPLETE"
        v_start = self.clock.now
        batches = self.batches()
        stop = False
        for bi, batch in enumerate(batches):
            if stop:
                break
            if all(s in ok_set for s in batch):
                skipped_ok += len(batch)
                skipped_batches.append(bi)
                print(f"SKIP_BATCH phase={phase} batch={bi} size={len(batch)} reason=all_ok")
                continue
            b_attempted, b_out = 0, Counter()
            consec_type, consec_n = None, 0
            for symbol in batch:
                if symbol in ok_set:
                    skipped_ok += 1
                    continue
                if kill_switch is not None and Path(kill_switch).exists():
                    status = "KILL_SWITCH"
                    stop = True
                    break
                grant_t = self.bucket.acquire()
                self.fetch_counter[symbol] += 1
                attempted.append(symbol)
                b_attempted += 1
                self.clock.advance(MEAN_S)  # mock 虚拟耗时=5670 单只均值，不真 sleep
                outcome = faults.get(symbol, "ok")
                outcomes[outcome] += 1
                b_out[outcome] += 1
                http = {"ok": 200, "empty": 200, "http_403": 403, "http_429": 429}.get(outcome)
                res = result_row(symbol) if outcome == "ok" else None
                seq += 1
                mrow = {
                    "seq": seq, "phase": phase, "batch": bi, "symbol": symbol,
                    "status": outcome, "http_status": http,
                    "virtual_start_s": round(grant_t, 6), "virtual_elapsed_s": MEAN_S,
                    "rows": res["rows"] if res else 0,
                    "gap_amount_nonnull": res["gap_amount_nonnull"] if res else 0,
                    "gap_turnover_nonnull": res["gap_turnover_nonnull"] if res else 0,
                    "content_hash": res["content_hash"] if res else "",
                    "prev_hash": prev,
                }
                mrow["row_hash"] = sha256_text(prev + canon(mrow))
                prev = mrow["row_hash"]
                self._append(self.manifest, mrow)  # 逐只 append 落盘（5670 设计）
                if outcome == "ok":
                    self._append(self.results, res)
                    self.ok_counter[symbol] += 1
                    ok_set.add(symbol)
                    consec_type, consec_n = None, 0
                if outcome in ("http_403", "http_429"):
                    # 熔断：全局立停、不重试、不换源；已完成批/只靠 manifest 续跑跳过
                    status = f"CIRCUIT_{outcome[-3:]}"
                    print(f"CIRCUIT phase={phase} batch={bi} symbol={symbol} status={outcome} "
                          f"action=stop_no_retry")
                    self.write_checkpoint(bi, "circuit_partial", phase)
                    stop = True
                    break
                if outcome in ("timeout", "empty"):
                    # 隔离不即时重试；连续 >=3 只同类停批（5670）
                    if consec_type == outcome:
                        consec_n += 1
                    else:
                        consec_type, consec_n = outcome, 1
                    print(f"ISOLATE phase={phase} batch={bi} symbol={symbol} status={outcome} "
                          f"consec_same={consec_n}")
                    if consec_n >= CONSEC_STOP:
                        status = f"STOP_CONSEC_{outcome.upper()}"
                        self.write_checkpoint(bi, "consec_stop_partial", phase)
                        stop = True
                        break
                if symbol != self.universe[-1]:
                    self.clock.advance(SLEEP_S)
            print(f"FUNNEL phase={phase} batch={bi} size={len(batch)} attempted={b_attempted} "
                  f"ok={b_out['ok']} http_403={b_out['http_403']} http_429={b_out['http_429']} "
                  f"timeout={b_out['timeout']} empty={b_out['empty']}")
            if stop:
                break
            batch_done = all(s in ok_set for s in batch)
            self.write_checkpoint(bi, "complete" if batch_done else "complete_with_isolated", phase)
            later_pending = any(s not in ok_set for b in batches[bi + 1:] for s in b)
            if later_pending:
                self.clock.advance(BATCH_PAUSE_S)
        if status == "COMPLETE" and len(ok_set) < len(self.universe):
            status = "COMPLETE_WITH_ISOLATED"
        out = {"phase": phase, "status": status, "attempted": attempted,
               "outcomes": dict(outcomes), "skipped_ok": skipped_ok,
               "skipped_batches": skipped_batches, "ok_cumulative": len(ok_set),
               "virtual_start_s": round(v_start, 2), "virtual_end_s": round(self.clock.now, 2)}
        print(f"PHASE phase={phase} status={status} attempted={len(attempted)} "
              f"first={attempted[0] if attempted else '-'} last={attempted[-1] if attempted else '-'} "
              f"outcomes={dict(sorted(outcomes.items()))} skipped_ok={skipped_ok} "
              f"skipped_batches={skipped_batches} ok_cumulative={len(ok_set)}/{len(self.universe)} "
              f"virtual_s={out['virtual_start_s']}..{out['virtual_end_s']}")
        return out


def main():
    print("5675 mock guard dry-run: no network, no real Tencent fetch, no backfill")
    print(f"PARAMS_5670 batch={BATCH} mean_s={MEAN_S} kline_s={KLINE_S} sleep_s={SLEEP_S} "
          f"batch_pause_s={BATCH_PAUSE_S} real_N={REAL_N} consec_stop={CONSEC_STOP}")
    print(f"MOCK_PARAMS N={MOCK_N} token_rate_per_s={TOKEN_RATE} token_cap={TOKEN_CAP} "
          f"cooldown_s={COOLDOWN_S} jitter=omitted_for_determinism")

    # 设计算术复核（与 5670 一致性）
    per = MEAN_S + SLEEP_S
    serial_h = REAL_N * per / 3600
    print(f"DESIGN real_batches={-(-REAL_N // BATCH)} last_batch={REAL_N - BATCH * (REAL_N // BATCH)} "
          f"serial_hours={serial_h:.2f} c4_ideal_hours={serial_h / 4:.2f} "
          f"batch_pause_total_h={(32 - 1) * BATCH_PAUSE_S / 3600:.2f}")
    # 标注不一致：用 5670 报告四舍五入均值 22.12 复算得 20.68h；5670 的 20.67h
    # 来自未四舍五入均值（221.16/10=22.116，+1.2=23.316）。差 0.01h 为舍入差，非参数差。
    serial_h_unrounded = REAL_N * (221.16 / 10 + SLEEP_S) / 3600
    print(f"DESIGN serial_hours_unrounded_mean={serial_h_unrounded:.4f} "
          f"rounded_mean={serial_h:.4f} (5670=20.67, rounding diff)")
    check("design_serial_20.67h_unrounded", round(serial_h_unrounded, 2) == 20.67
          and abs(serial_h - serial_h_unrounded) < 0.01)
    check("design_c4_5.17h", round(serial_h / 4, 2) == 5.17)
    for sec_per, floor_h in TOKEN_EXAMPLES:
        calc = REAL_N * sec_per / 3600
        print(f"DESIGN token_cap=1/{sec_per}s floor_hours={calc:.2f} (5670={floor_h})")
        check(f"design_token_floor_{sec_per}s", round(calc, 2) == floor_h)

    # ---- 令牌桶单元验证（虚拟时钟，突发需求）----
    print("== TOKEN_BUCKET unit ==")
    c1 = VirtualClock()
    b1 = TokenBucket(c1, rate_per_s=0.2, capacity=1)
    grants1 = [round(b1.acquire(), 6) for _ in range(12)]
    print(f"TOKEN_A rate=0.2/s cap=1 grants={grants1}")
    check("tokenA_spacing_ge_5s", all(grants1[i + 1] - grants1[i] >= 5.0 - 1e-9
                                     for i in range(len(grants1) - 1)),
          f"min_spacing={min(grants1[i+1]-grants1[i] for i in range(len(grants1)-1))}")
    check("tokenA_12th_at_55s", grants1[-1] == 55.0)
    c2 = VirtualClock()
    b2 = TokenBucket(c2, rate_per_s=0.4, capacity=4)
    grants2 = [round(b2.acquire(), 6) for _ in range(12)]
    print(f"TOKEN_B rate=0.4/s cap=4 grants={grants2}")
    bound_ok = all(sum(1 for g in grants2 if g <= t + 1e-9) <= 4 + 0.4 * t + 1e-9
                   for t in grants2)
    check("tokenB_bound_cap_plus_rate_t", bound_ok,
          "grants(t)<=cap+rate*t for all grant t")
    check("tokenB_burst_then_throttle", grants2[:4] == [0.0] * 4 and grants2[4] == 2.5
          and grants2[-1] == 20.0)

    tmp = Path(tempfile.mkdtemp(prefix="helper5675_"))
    try:
        # ---- 主流程：350 只 4 批，中途 403 熔断 -> 续跑 429 熔断 -> 续跑超时/空隔离 -> 补抓完成 ----
        print("== MAIN 350 mock, batch=100, circuit + resume ==")
        universe = [f"MOCK{i:04d}" for i in range(1, MOCK_N + 1)]
        clock = VirtualClock()
        bucket = TokenBucket(clock, TOKEN_RATE, TOKEN_CAP)
        runner = GuardRunner(tmp / "main", universe, clock, bucket)
        sizes = [len(b) for b in runner.batches()]
        print(f"BATCHES sizes={sizes}")
        check("batch_sizes_100_100_100_50", sizes == [100, 100, 100, 50])

        p1 = runner.run_phase(1, {"MOCK0131": "http_403"})
        check("p1_circuit_403", p1["status"] == "CIRCUIT_403" and p1["outcomes"] == {"ok": 130, "http_403": 1},
              f"attempted={len(p1['attempted'])} ok_cum={p1['ok_cumulative']}")
        check("p1_no_attempt_after_403", p1["attempted"][-1] == "MOCK0131"
              and "MOCK0132" not in p1["attempted"] and runner.fetch_counter["MOCK0132"] == 0)
        check("p1_403_attempted_once_no_retry", p1["attempted"].count("MOCK0131") == 1)

        clock.advance(COOLDOWN_S)  # mock 人工续跑间隔
        p2 = runner.run_phase(2, {"MOCK0216": "http_429"})
        check("p2_resume_skips_batch0", p2["skipped_batches"] == [0] and p2["skipped_ok"] == 130
              and p2["attempted"][0] == "MOCK0131")
        check("p2_circuit_429", p2["status"] == "CIRCUIT_429"
              and p2["outcomes"] == {"ok": 85, "http_429": 1} and p2["ok_cumulative"] == 215)
        check("p2_no_attempt_after_429", p2["attempted"][-1] == "MOCK0216"
              and runner.fetch_counter["MOCK0217"] == 0)
        check("p2_completed_not_refetched",
              all(runner.fetch_counter[f"MOCK{i:04d}"] == 1 for i in range(1, 131)))

        clock.advance(COOLDOWN_S)
        p3 = runner.run_phase(3, {"MOCK0260": "timeout", "MOCK0275": "empty"})
        check("p3_resume_skips_batch0_1", p3["skipped_batches"] == [0, 1]
              and p3["skipped_ok"] == 215 and p3["attempted"][0] == "MOCK0216")
        check("p3_timeout_empty_isolated_continue", p3["status"] == "COMPLETE_WITH_ISOLATED"
              and p3["outcomes"] == {"ok": 133, "timeout": 1, "empty": 1}
              and p3["ok_cumulative"] == 348 and p3["attempted"][-1] == "MOCK0350")
        check("p3_isolated_not_retried_same_phase",
              p3["attempted"].count("MOCK0260") == 1 and p3["attempted"].count("MOCK0275") == 1)

        p4 = runner.run_phase(4, {})
        check("p4_retry_only_isolated", p4["attempted"] == ["MOCK0260", "MOCK0275"]
              and p4["status"] == "COMPLETE" and p4["ok_cumulative"] == 350
              and p4["skipped_batches"] == [0, 1, 3] and p4["skipped_ok"] == 348)

        # 每只恰成功一次；故障只恰 2 次尝试（1 故障 + 1 成功），其余 1 次
        total_attempts = sum(runner.fetch_counter.values())
        fault_syms = ["MOCK0131", "MOCK0216", "MOCK0260", "MOCK0275"]
        print(f"FETCH total_attempts={total_attempts} ok_total={sum(runner.ok_counter.values())} "
              f"fault_symbols_attempts={ {s: runner.fetch_counter[s] for s in fault_syms} }")
        check("each_symbol_ok_exactly_once",
              len(runner.ok_counter) == 350 and all(v == 1 for v in runner.ok_counter.values()))
        check("attempt_counts_354", total_attempts == 354
              and all(runner.fetch_counter[s] == 2 for s in fault_syms)
              and all(runner.fetch_counter[s] == 1 for s in universe if s not in fault_syms))

        # manifest 与结果行数一致（ok 子集）
        chain_ok, mrows = verify_chain(runner.manifest)
        res = read_jsonl(runner.results)
        mok = [r for r in mrows if r["status"] == "ok"]
        print(f"MANIFEST rows={len(mrows)} ok_rows={len(mok)} result_rows={len(res)} "
              f"unique_ok={len({r['symbol'] for r in mok})} chain_ok={chain_ok}")
        check("manifest_chain_valid", chain_ok)
        check("manifest_ok_rows_eq_result_rows", len(mok) == len(res) == 350)
        check("manifest_result_symbol_sets_eq",
              {r["symbol"] for r in mok} == {r["symbol"] for r in res} == set(universe))
        res_hash = {r["symbol"]: r["content_hash"] for r in res}
        check("result_content_hash_match_manifest",
              all(res_hash[r["symbol"]] == r["content_hash"] for r in mok)
              and all(sha256_text(canon({k: v for k, v in r.items() if k != "content_hash"}))
                      == r["content_hash"] for r in res))
        ck = json.loads(runner.latest_ckpt.read_text(encoding="utf-8"))
        print(f"CHECKPOINT_LATEST {canon(ck)[:220]}...")
        check("checkpoint_latest_consistent",
              ck["ok_unique"] == 350 and ck["result_rows"] == 350 and ck["manifest_rows"] == 354
              and ck["manifest_sha256"] == hashlib.sha256(runner.manifest.read_bytes()).hexdigest()
              and ck["chain_head"] == mrows[-1]["row_hash"])
        ckpt_files = sorted(p.name for p in (runner.dir / "checkpoints").glob("batch_*.json"))
        print(f"CHECKPOINT_FILES {ckpt_files}")
        check("per_batch_checkpoint_files_4", ckpt_files == [f"batch_{i}.json" for i in range(4)])

        # 集成令牌桶：串行耗时 23.32s/只 > 5s 上限，桶不绑定（诚实标注）
        grants = bucket.grants
        min_spacing = min(grants[i + 1] - grants[i] for i in range(len(grants) - 1))
        print(f"TOKEN_INTEGRATED grants={len(grants)} wait_total_s={bucket.wait_total:.2f} "
              f"min_grant_spacing_s={min_spacing:.2f} virtual_elapsed_s={clock.now:.2f}")
        check("token_integrated_grants_354_spacing", len(grants) == 354
              and min_spacing >= 5.0 - 1e-9)
        # 最小间隔 22.12s 出现在阶段边界（phase3 末只无间隔 sleep、phase4 立即续跑）；
        # 批内常规间隔 23.32s。两者均远高于 5s 上限，集成桶不绑定。
        check("token_integrated_nonbinding_serial", bucket.wait_total == 0.0
              and abs(min_spacing - MEAN_S) < 1e-6,
              "min_spacing=22.12 at phase boundary, in-batch 23.32; both >> 5s cap")

        # ---- 篡改检测：manifest 改一字 -> 链断 + 续跑拒绝零抓取；result 改行 -> hash 不符 ----
        print("== TAMPER ==")
        tdir = tmp / "tamper"
        shutil.copytree(runner.dir, tdir)
        text = (tdir / "manifest.jsonl").read_text(encoding="utf-8")
        (tdir / "manifest.jsonl").write_text(text.replace("MOCK0001", "MOCK9999", 1), encoding="utf-8")
        t_chain_ok, _ = verify_chain(tdir / "manifest.jsonl")
        print(f"TAMPER manifest_chain_ok={t_chain_ok}")
        check("tamper_manifest_detected", not t_chain_ok)
        t_clock = VirtualClock()
        t_runner = GuardRunner(tdir, universe, t_clock, TokenBucket(t_clock, TOKEN_RATE, TOKEN_CAP))
        refused = False
        try:
            t_runner.run_phase(9, {})
        except TamperError:
            refused = True
        check("tamper_resume_refused_zero_fetch", refused and sum(t_runner.fetch_counter.values()) == 0)
        rdir = tmp / "tamper_result"
        shutil.copytree(runner.dir, rdir)
        rtext = (rdir / "results.jsonl").read_text(encoding="utf-8")
        (rdir / "results.jsonl").write_text(rtext.replace('"rows":7', '"rows":8', 1), encoding="utf-8")
        rres = read_jsonl(rdir / "results.jsonl")
        bad = [r for r in rres
               if sha256_text(canon({k: v for k, v in r.items() if k != "content_hash"}))
               != r["content_hash"]]
        print(f"TAMPER result_hash_mismatch_rows={len(bad)}")
        check("tamper_result_detected", len(bad) == 1)

        # ---- 连续 3 只同类超时停批 + 续跑 ----
        print("== CONSECUTIVE timeout x3 ==")
        u2 = [f"CONS{i:04d}" for i in range(1, 11)]
        c3 = VirtualClock()
        r2 = GuardRunner(tmp / "consec", u2, c3, TokenBucket(c3, TOKEN_RATE, TOKEN_CAP))
        q1 = r2.run_phase(1, {"CONS0003": "timeout", "CONS0004": "timeout", "CONS0005": "timeout"})
        check("consec3_stop_batch", q1["status"] == "STOP_CONSEC_TIMEOUT"
              and q1["attempted"] == u2[:5] and r2.fetch_counter["CONS0006"] == 0)
        q2 = r2.run_phase(2, {})
        check("consec_resume_completes", q2["status"] == "COMPLETE" and q2["ok_cumulative"] == 10
              and all(r2.ok_counter[s] == 1 for s in u2)
              and sum(r2.fetch_counter.values()) == 13)

        # ---- kill-switch（5670 设计项）----
        print("== KILL_SWITCH ==")
        u3 = [f"KILL{i:04d}" for i in range(1, 6)]
        c4 = VirtualClock()
        r3 = GuardRunner(tmp / "kill", u3, c4, TokenBucket(c4, TOKEN_RATE, TOKEN_CAP))
        kill_file = tmp / "KILL_SWITCH"
        kill_file.write_text("stop\n", encoding="utf-8")
        k1 = r3.run_phase(1, {}, kill_switch=kill_file)
        check("kill_switch_zero_attempt", k1["status"] == "KILL_SWITCH" and k1["attempted"] == [])
        kill_file.unlink()
        k2 = r3.run_phase(2, {})
        check("kill_switch_removed_resume", k2["status"] == "COMPLETE" and k2["ok_cumulative"] == 5)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for _, ok in CHECKS if ok)
    print(f"FUNNEL checks={len(CHECKS)} passed={passed}/{len(CHECKS)} "
          f"mock_N={MOCK_N} batches=4 attempts=354 ok=350 formal_pass=0")
    print("NOTE mock only: real Tencent rate-limit threshold / concurrency scaling / "
          "cooldown unverified; no real fetch, no full run, no backfill, HOLD 0/30")
    print("done: formal_pass=0")
    if passed != len(CHECKS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
