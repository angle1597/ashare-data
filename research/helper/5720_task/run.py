#!/usr/bin/env python3
"""5720 腾讯合入版首批50真抓前终检2 (只终检不真抓不全量不回填, socket封禁).

5715组装版 (../5715_task/run.py, 实代码 import) 对5700三缺口逐项复核:
 缺口1 跨进程冷却不重建 / 缺口2 无run_start选样绑定 / 缺口3 success无payload绑定+无fsync/锁
+ 首批50选样(复算sha)/检查点路径/熔断留痕就绪判定 -> 开抓 GO/NO-GO 门.
真抓对象用5700首批50真实symbol + mock source (403注入idx10), 不联网.
"""
import csv, hashlib, importlib.util, json, shutil, socket, tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
G5715 = HERE.parent / "5715_task"
HOME = Path.home()
DATA = HOME / "workspace/data-3y"
CKPT = HOME / "workspace/tencent_gap_crawl/batch50_first"
EXPECT_SHA = "5bab620c0e4c95f1e58fc03d6eef00ec4a10eb7d164e968802c8e9f5889c2a03"  # 5700首批50
WALL0 = 1_800_000_000.0
FAULT_IDX, FAULT_STATUS = 10, 403

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def load5715():
    spec = importlib.util.spec_from_file_location("g5715", G5715 / "run.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

class First50Mock:
    """mock fetch: (status,payload) 元组; idx10首试403, 其余200+6行mock payload."""
    def __init__(self, g, clock, symbols):
        self.g, self.clock, self.symbols = g, clock, symbols
        self.attempts, self._faulted = Counter(), False
    def fetch(self, run_id, symbol):
        self.attempts[symbol] += 1
        if self.symbols.index(symbol) == FAULT_IDX and not self._faulted:
            self._faulted = True; self.clock.advance(self.g.FAIL_LATENCY)
            return FAULT_STATUS, None
        self.clock.advance(self.g.MOCK_LATENCY)
        return 200, self.g.payload_for(symbol)

def gate(gaps_closed, selection_ready, checkpoint_clean, real_adapter, non403_handling):
    """开抓门: 五项全真才GO (负对照验非写死)."""
    return all([gaps_closed == 3, selection_ready, checkpoint_clean,
                real_adapter, non403_handling])

def main():
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden: 5720 final-check only"))
    print("== 5720 腾讯合入版首批50真抓前终检2 (只终检不真抓) ==")
    g = load5715()
    src5715 = (G5715 / "run.py").read_text()
    out5715 = (G5715 / "output.txt").read_text()

    print("-- A 首批50选样/检查点就绪 (本地只读复算) --")
    with open(DATA / "gap_20261216.csv", newline="") as f:
        universe = sorted(r["symbol"] for r in csv.DictReader(f))
    first50 = universe[:50]
    sha = hashlib.sha256("\n".join(first50).encode()).hexdigest()
    print(f"  funnel universe={len(universe)} unique={len(set(universe))} -> first50={first50[0]}..{first50[-1]}")
    print(f"  selection_sha256={sha}")
    check("A1 universe 3189 unique", len(universe) == len(set(universe)) == 3189)
    check("A2 first50 50 unique sorted sh600000..sh600067",
          len(first50) == len(set(first50)) == 50 and first50 == sorted(first50)
          and (first50[0], first50[-1]) == ("sh600000", "sh600067"))
    check("A3 selection sha == 5700定版 (5715未复核项本项闭合)", sha == EXPECT_SHA == g.sel_sha(first50))
    ckpt_state = {p: (CKPT / p).exists() for p in ("manifest.jsonl", "crawl.lock", "payloads")}
    print(f"  proposed ckpt={CKPT} exists={CKPT.exists()} children={ckpt_state}")
    check("A4 checkpoint clean: no stale manifest/lock/payloads (真抓启动后本项复跑应FAIL=fail-closed)",
          not CKPT.exists() and not any(ckpt_state.values()))
    check("A5 workspace writable + disk free >1GB",
          (HOME / "workspace").is_dir() and shutil.disk_usage(HOME / "workspace").free > 1 << 30)
    check("A6 5715 params batch50/cooldown120/cap1/refill1.2/format2 + output 39/39 on disk",
          (g.BATCH, g.COOLDOWN, g.BUCKET_CAP, g.BUCKET_REFILL_S, g.FORMAT) == (50, 120.0, 1, 1.2, 2)
          and "checks 39/39 PASS" in out5715)

    print("-- B 三缺口逐项复核 (5715实代码 x 首批50真实symbol, mock403@idx10) --")
    clock = g.VirtualClock(); source = First50Mock(g, clock, first50)
    wall_fn = lambda: WALL0 + clock.t
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        try:
            g.run_merged(1, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
            check("B0 run1 circuit trips", False); raise SystemExit(1)
        except g.CircuitOpen as e:
            print(f"  run1 CIRCUIT OPEN status={e.status} at {e.symbol} attempts={sum(source.attempts.values())}")
            check("B0 run1 403 global stop: 11 attempts, faulted=first50[10]",
                  e.status == 403 and e.symbol == first50[FAULT_IDX]
                  and sum(source.attempts.values()) == FAULT_IDX + 1)
        done, events, run_start, circuit = g.Manifest(td / "manifest.jsonl").load()
        # 缺口2
        check("GAP2 run_start首行绑真实首批50 sha+n+参数+format",
              events[0]["event"] == "run_start" and run_start["selection_sha256"] == EXPECT_SHA
              and (run_start["n"], run_start["batch"], run_start["cooldown"],
                   run_start["bucket_cap"], run_start["bucket_refill_s"], run_start["format"])
              == (50, 50, 120.0, 1, 1.2, 2))
        # 缺口1
        check("GAP1 circuit落盘重建: opened_at墙钟+t双记, 故障只未入done",
              circuit is not None and "opened_at" in circuit and "t" in circuit
              and first50[FAULT_IDX] not in done and len(done) == FAULT_IDX,
              f"done={len(done)} opened_at={circuit['opened_at']}")
        before = sum(source.attempts.values())
        try:
            g.run_merged(99, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
            check("GAP1 early cross-process resume rejected", False)
        except RuntimeError as re:
            check("GAP1 冷却未满跨进程早续跑拒绝 0请求",
                  "cooldown" in str(re) and sum(source.attempts.values()) == before, str(re))
        try:  # 墙钟回拨: wall < opened_at
            g.run_merged(98, first50, td, source, g.TokenBucket(clock), clock, lambda: WALL0)
            check("GAP1 wall skew rejected", False)
        except RuntimeError as re:
            check("GAP1 墙钟回拨拒绝 0请求",
                  "clock skew" in str(re) and sum(source.attempts.values()) == before, str(re))
        try:  # 换选样 (冷却推进前, ensure_run_start先行)
            g.run_merged(97, first50[:-1] + ["sh600999"], td, source, g.TokenBucket(clock), clock, wall_fn)
            check("GAP2 changed selection rejected", False)
        except ValueError as ve:
            check("GAP2 换选样续跑拒绝 0请求",
                  "run_start mismatch selection_sha256" in str(ve)
                  and sum(source.attempts.values()) == before, str(ve))
        # 冷却满续跑完成首批50
        clock.advance(g.COOLDOWN)
        st = g.run_merged(2, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
        done, events, run_start, circuit = g.Manifest(td / "manifest.jsonl").load()
        succ = [e for e in events if e["event"] == "success"]
        print(f"  run2 completed {st} funnel attempts={sum(source.attempts.values())} success={len(succ)} "
              f"circuit_open={sum(1 for e in events if e['event']=='circuit_open')} "
              f"circuit_cleared={sum(1 for e in events if e['event']=='circuit_cleared')} "
              f"batch_done={sum(1 for e in events if e['event']=='batch_done')} "
              f"batch_cooldown={sum(1 for e in events if e['event']=='batch_cooldown')} "
              f"payload_files={len(list((td/'payloads').glob('*.json')))}")
        check("GAP1 冷却满续跑完成: 50只恰成功1次 attempts=51 circuit已清",
              len(done) == len(succ) == 50 and circuit is None
              and set(Counter(e["symbol"] for e in succ).values()) == {1}
              and sum(source.attempts.values()) == 51
              and source.attempts[first50[FAULT_IDX]] == 2)
        check("首批单批: batch_done=1 batch_cooldown=0 (批内无批间冷却)",
              sum(1 for e in events if e["event"] == "batch_done") == 1
              and sum(1 for e in events if e["event"] == "batch_cooldown") == 0)
        # 缺口3
        check("GAP3 success绑payload四字段+batch/t/hash12, mock计数6/6/6",
              all(g.Manifest.PAYLOAD_FIELDS | {"batch", "t", "hash"} <= set(e)
                  and len(e["payload_hash"]) == 64 and len(e["hash"]) == 12
                  and (e["rows"], e["amount_nonempty"], e["turnover_nonempty"]) == (6, 6, 6)
                  for e in succ))
        check("GAP3 payload本体50文件落盘且逐只verify对manifest",
              len(list((td / "payloads").glob("*.json"))) == 50 and all(
                  g.Manifest.verify_payload(done[s], json.loads((td / "payloads" / f"{s}.json").read_text()))
                  for s in first50))
        check("GAP3 fsync接线: append逐次fsync + payload落盘fsync+目录fsync (源码机检)",
              "os.fsync(f.fileno())" in src5715 and "_fsync_dir(payload_dir)" in src5715
              and "_fsync_dir(self.path.parent)" in src5715)
        before = sum(source.attempts.values())
        st = g.run_merged(3, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
        check("GAP3 幂等重跑 0请求 verified_skip=50",
              st["requested"] == 0 and st["verified_skip"] == 50
              and sum(source.attempts.values()) == before, f"{st}")
        pf = td / "payloads" / f"{first50[0]}.json"; orig = pf.read_text()
        tam = json.loads(orig); tam[0]["amount"] = 999999
        pf.write_text(json.dumps(tam, sort_keys=True))
        try:
            g.run_merged(4, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
            check("GAP3 tampered payload rejected", False)
        except ValueError as ve:
            check("GAP3 payload篡改续跑拒绝 0请求",
                  "payload verify mismatch" in str(ve) and sum(source.attempts.values()) == before, str(ve))
        pf.unlink()
        try:
            g.run_merged(5, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
            check("GAP3 missing payload rejected", False)
        except ValueError as ve:
            check("GAP3 payload缺失续跑拒绝 0请求",
                  "payload file missing" in str(ve) and sum(source.attempts.values()) == before, str(ve))
        pf.write_text(orig)
        held = g.FileLock(td / "crawl.lock").acquire()
        try:
            g.run_merged(6, first50, td, source, g.TokenBucket(clock), clock, wall_fn)
            check("GAP3 lock held rejected", False)
        except RuntimeError as re:
            check("GAP3 入口锁持有拒绝 0请求",
                  "lock held" in str(re) and sum(source.attempts.values()) == before, str(re))
        held.release()
        check("GAP3 锁释放后文件留存仍可重取 (flock为准)",
              (td / "crawl.lock").exists()
              and g.run_merged(7, first50, td, source, g.TokenBucket(clock), clock, wall_fn)["requested"] == 0)

    print("-- C 负对照: 旧格式/篡改参数/缺字段/损坏 --")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        legacy = g.Manifest(td / "legacy.jsonl")
        legacy.append({"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                       "turnover_nonempty": 6, "payload_hash": "a" * 64})
        try: legacy.load(); check("C1 legacy no-run_start rejected", False)
        except ValueError as e: check("C1 旧格式无run_start拒载", "run_start" in str(e), str(e))
        mm = g.Manifest(td / "param.jsonl"); mm.ensure_run_start(first50, 1, WALL0)
        lines = (td / "param.jsonl").read_text().replace('"batch": 50', '"batch": 25')
        (td / "param.jsonl").write_text(lines)
        try: mm.ensure_run_start(first50, 2, WALL0); check("C2 tampered batch rejected", False)
        except ValueError as e: check("C2 run_start参数篡改(batch25)续跑拒绝",
                                     "run_start mismatch batch" in str(e), str(e))
        for name, rec, frag in [
            ("C3 success缺payload字段拒绝", {"event": "success", "symbol": "x", "rows": 6}, "payload"),
            ("C4 success计数>rows拒绝",
             {"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 7,
              "turnover_nonempty": 6, "payload_hash": "a" * 64}, "out of range")]:
            m2 = g.Manifest(td / (name.split()[0] + ".jsonl"))
            m2.ensure_run_start(first50, 1, WALL0); m2.append(rec)
            try: m2.load(); check(name, False)
            except ValueError as e: check(name, frag in str(e), str(e))
        bad = td / "bad.jsonl"; bad.write_text("{not json\n")
        try: g.Manifest(bad).load(); check("C5 corrupt rejected", False)
        except ValueError: check("C5 损坏manifest fail-closed", True)
        fm = g.Manifest(td / "fsync.jsonl"); fm.ensure_run_start(first50, 1, WALL0)
        fm.append({"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                   "turnover_nonempty": 6, "payload_hash": "a" * 64})
        check("C6 fsync per append", fm.fsync_count == fm.append_count == 2,
              f"fsync={fm.fsync_count} appends={fm.append_count}")

    print("-- D 开抓GO/NO-GO门 (就绪判定, 非写死) --")
    body5715 = src5715.split('"""', 2)[2]  # 去docstring后源码
    real_adapter = any(k in body5715 for k in ("urllib", "requests.", "http.client", "urlopen"))
    non403 = "assert status == 200" not in body5715
    kill_switch = "kill_switch" in body5715 or "kill-switch" in body5715
    print(f"  gate inputs: gaps_closed=3/3 selection_ready=True checkpoint_clean=True "
          f"real_adapter={real_adapter} non403_handling={non403} kill_switch={kill_switch}(残项非硬门)")
    check("D1 5715只有MockSource无真抓fetch适配层 (urllib/requests/http全无)",
          not real_adapter and "class MockSource" in body5715)
    check("D2 非403/429状态无处置: status!=200走assert崩溃无熔断留痕 (适配层须补)",
          not non403 and "assert status == 200 and payload is not None" in body5715)
    check("D3 kill-switch未含 (5700提及5670设计有; 补法未列, 记残项未核实)",
          not kill_switch)
    verdict = gate(3, True, True, real_adapter, non403)
    check("D4 GO门负对照: 五项全真->GO, 任一假->NO-GO (门非写死)",
          gate(3, True, True, True, True) is True
          and gate(2, True, True, True, True) is False
          and gate(3, True, True, False, True) is False
          and gate(3, True, True, True, False) is False)
    check("D5 当前判定 NO-GO (三缺口副本层闭合但真抓入口不存在)",
          verdict is False)
    print("  verdict=NO-GO  blockers=[真抓fetch适配层未接(run_merged只接mock), "
          "非403/429失败处置未定, payload真实形态映射未核实]")
    print("  conditional-GO path: 适配层返回(status,payload行含amount/turnover)接run_merged"
          "+非403/429处置定版+离线fixture mock复验后, 仅首批50/串行/批50/冷却120s/全局熔断")
    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("结论: 5700三缺口在5715组装版副本层逐项闭合(首批50真实symbol mock复核), 选样sha复算一致/检查点干净; "
          "但真抓fetch适配层不存在+非403/429处置未定, 开抓判定NO-GO; 未核实: 真实限流阈值/冷却120s是否足够/"
          "令牌桶1.2s定版/payload真实形态/5680-5685重叠; formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
