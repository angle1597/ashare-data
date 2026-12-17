#!/usr/bin/env python3
"""5715 腾讯3缺口合入版整体副本组装干跑 (mock only, socket封禁, 不联网不真抓).

组装基线: 5695 批50/批冷却/batch_done/令牌桶骨架 (C2保留)
        + 5705 三修复 (跨进程冷却/run_start绑定/payload+fsync+flock)
        + 5710 十二冲突 C1-C12 逐项处置 (见 report.md 处置表).
只副本不合入源: 本文件自包含 (C12 无 5695 路径依赖), 不改 5695/5705 源.
墙钟: 生产默认 time.time (C11); 干跑注入假墙钟保证复跑逐字一致.
payload 本体落 payloads/<symbol>.json (C8), 续跑跳过前 verify_payload 复核.
"""
import fcntl, hashlib, json, os, socket, tempfile, time
from collections import Counter
from pathlib import Path

BATCH, COOLDOWN, BUCKET_CAP, BUCKET_REFILL_S = 50, 120.0, 1, 1.2  # 令牌桶速率未核实与5690定版一致
MOCK_LATENCY, FAIL_LATENCY, N = 22.8, 0.9, 175
FAULTS = {73: 403, 131: 429}
WALL0 = 1_800_000_000.0
FORMAT = 2  # C9: 新格式标记; 旧代码静默读新manifest无法由新代码阻止, 回滚须归档禁续跑

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def sel_sha(symbols):  # 与5700选样sha算法同构 ("\n".join sha256)
    return hashlib.sha256("\n".join(symbols).encode()).hexdigest()

def payload_for(symbol):
    return [{"date": f"2026-12-{d:02d}", "amount": 1000 + i, "turnover": 0.5 + i / 10}
            for i, d in enumerate([9, 10, 11, 14, 15, 16])]

def payload_hash(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)

class VirtualClock:
    def __init__(self): self.t = 0.0
    def advance(self, dt): assert dt >= -1e-9; self.t += dt

class TokenBucket:  # C2: 5695骨架原样保留
    def __init__(self, clock, cap=BUCKET_CAP, refill_s=BUCKET_REFILL_S):
        self.clock, self.cap, self.refill_s = clock, cap, refill_s
        self.tokens, self.last, self.total_wait, self.acquires = float(cap), clock.t, 0.0, 0
    def acquire(self):
        now = self.clock.t
        self.tokens = min(self.cap, self.tokens + (now - self.last) / self.refill_s)
        self.last = now
        if self.tokens < 1.0:
            wait = (1.0 - self.tokens) * self.refill_s
            self.clock.advance(wait); self.total_wait += wait
            self.tokens, self.last = 0.0, self.clock.t
        else:
            self.tokens -= 1.0
        self.acquires += 1

class FileLock:  # C10: flock持有为准, 文件存在!=被持有
    def __init__(self, path): self.path, self.f = Path(path), None
    def acquire(self):
        self.f = self.path.open("a+")
        try: fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.f.close(); self.f = None
            raise RuntimeError(f"lock held: {self.path.name}")
        return self
    def release(self):
        if self.f:
            fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close(); self.f = None

class Manifest:  # C6: 单一名 Manifest (非 ManifestFixed); C1: load() 统一4元组
    PAYLOAD_FIELDS = {"rows", "amount_nonempty", "turnover_nonempty", "payload_hash"}
    def __init__(self, path):
        self.path, self.fsync_count, self.append_count = Path(path), 0, 0
    def append(self, rec):
        existed = self.path.exists()
        with self.path.open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
            f.flush(); os.fsync(f.fileno()); self.fsync_count += 1
        if not existed: _fsync_dir(self.path.parent)
        self.append_count += 1
    def load(self):  # -> (done, events, run_start, circuit) 全调用点统一 (C1)
        done, events, run_start, circuit = {}, [], None, None
        if not self.path.exists() or self.path.stat().st_size == 0:
            return done, events, run_start, circuit
        for i, line in enumerate(self.path.read_text().splitlines(), 1):
            try: rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"manifest corrupt line {i}: {e}")
            events.append(rec); ev = rec.get("event")
            if i == 1 and ev != "run_start":
                raise ValueError("manifest lacks run_start first line (legacy/unbound)")
            if ev == "run_start":
                if run_start is not None: raise ValueError("duplicate run_start")
                if rec.get("format") != FORMAT:
                    raise ValueError(f"manifest format {rec.get('format')} != {FORMAT}")
                run_start = rec
            elif ev == "success":
                missing = self.PAYLOAD_FIELDS - set(rec)
                if missing: raise ValueError(f"success lacks payload fields {sorted(missing)}")
                if not (0 <= rec["amount_nonempty"] <= rec["rows"]
                        and 0 <= rec["turnover_nonempty"] <= rec["rows"]):
                    raise ValueError("success payload counts out of range")
                if len(rec["payload_hash"]) != 64:
                    raise ValueError("success payload_hash malformed")
                s = rec["symbol"]
                if s in done: raise ValueError(f"manifest duplicate success: {s}")
                done[s] = rec
            elif ev == "circuit_open":
                if "opened_at" not in rec: raise ValueError("circuit_open lacks wall opened_at")
                circuit = rec
            elif ev == "circuit_cleared":
                circuit = None
        return done, events, run_start, circuit
    def ensure_run_start(self, symbols, run_id, wall):
        done, events, run_start, circuit = self.load()
        want = {"event": "run_start", "format": FORMAT, "selection_sha256": sel_sha(symbols),
                "n": len(symbols), "batch": BATCH, "cooldown": COOLDOWN,
                "bucket_cap": BUCKET_CAP, "bucket_refill_s": BUCKET_REFILL_S}
        if run_start is None:
            self.append({**want, "run": run_id, "wall": wall})
            return self.load()
        for k, v in want.items():
            if run_start.get(k) != v:
                raise ValueError(f"run_start mismatch {k}: {run_start.get(k)} != {v}")
        return done, events, run_start, circuit
    @staticmethod
    def verify_payload(rec, payload):
        got = {"rows": len(payload),
               "amount_nonempty": sum(1 for r in payload if r.get("amount") not in (None, "")),
               "turnover_nonempty": sum(1 for r in payload if r.get("turnover") not in (None, "")),
               "payload_hash": payload_hash(payload)}
        for k, v in got.items():
            if rec.get(k) != v:
                raise ValueError(f"payload verify mismatch {k}: {rec.get(k)} != {v}")
        return got

class CircuitOpen(Exception):  # C6: 单一名
    def __init__(self, status, symbol, opened_at):
        self.status, self.symbol, self.opened_at = status, symbol, opened_at

class MockSource:  # C3: fetch 返回 (status, payload)
    def __init__(self, clock, symbols):
        self.clock, self.symbols = clock, symbols
        self.attempts, self.inflight, self.max_inflight = Counter(), 0, 0
        self.request_log, self._faulted = [], set()
    def fetch(self, run_id, symbol):
        idx = self.symbols.index(symbol)
        self.inflight += 1; self.max_inflight = max(self.max_inflight, self.inflight)
        t0 = self.clock.t; self.attempts[symbol] += 1
        try:
            if idx in FAULTS and idx not in self._faulted:
                self._faulted.add(idx); self.clock.advance(FAIL_LATENCY)
                status, payload = FAULTS[idx], None
            else:
                self.clock.advance(MOCK_LATENCY); status, payload = 200, payload_for(symbol)
            self.request_log.append((run_id, symbol, status, round(t0, 3)))
            return status, payload
        finally:
            self.inflight -= 1

def batches(symbols, size=BATCH):
    return [symbols[i:i + size] for i in range(0, len(symbols), size)]

def run_merged(run_id, symbols, workdir, source, bucket, clock, wall_fn=time.time):
    """合入版入口 (C7锁接线/C11墙钟默认time.time/C8续跑payload复核).
    跨进程状态全从 manifest 重建, 无进程内 circuit dict."""
    workdir = Path(workdir); workdir.mkdir(parents=True, exist_ok=True)
    payload_dir = workdir / "payloads"; payload_dir.mkdir(exist_ok=True)
    lock = FileLock(workdir / "crawl.lock").acquire()  # C7/C10
    try:
        manifest = Manifest(workdir / "manifest.jsonl")
        wall = wall_fn()
        done, events, run_start, circuit = manifest.ensure_run_start(symbols, run_id, wall)
        if circuit is not None:  # 跨进程冷却: 落盘 opened_at 重建
            elapsed = wall - circuit["opened_at"]
            if elapsed < 0:
                raise RuntimeError(f"wall clock skew: elapsed {elapsed:.1f}s < 0 (C11)")
            if elapsed < COOLDOWN:
                raise RuntimeError(f"resume rejected: circuit cooldown {elapsed:.1f}s < {COOLDOWN}s "
                                   f"(opened_at={circuit['opened_at']})")
            manifest.append({"event": "circuit_cleared", "run": run_id, "wall": wall,
                             "opened_at": circuit["opened_at"], "elapsed": elapsed})
        # C8: 跳过已完成前逐只复核落盘 payload (缺失/篡改 fail-closed)
        verified_skip = 0
        for s, rec in done.items():
            pf = payload_dir / f"{s}.json"
            if not pf.exists():
                raise ValueError(f"payload file missing for done symbol {s} (C8)")
            Manifest.verify_payload(rec, json.loads(pf.read_text()))
            verified_skip += 1
        stats = {"run": run_id, "requested": 0, "skipped_done": 0,
                 "batch_cooldowns": 0, "verified_skip": verified_skip,
                 "fsyncs": 0, "appends": 0}
        todo = batches(symbols)  # C2: 批50骨架
        for bi, batch in enumerate(todo):
            pending = [s for s in batch if s not in done]
            stats["skipped_done"] += len(batch) - len(pending)
            if not pending: continue
            if bi > 0 and all(s in done for s in todo[bi - 1]) and \
               not any(s in done for s in batch):
                clock.advance(COOLDOWN); stats["batch_cooldowns"] += 1
                manifest.append({"event": "batch_cooldown", "run": run_id, "before_batch": bi,
                                 "seconds": COOLDOWN, "t": round(clock.t, 3)})
            for s in pending:
                bucket.acquire()  # C2: 令牌桶
                status, payload = source.fetch(run_id, s); stats["requested"] += 1
                if status in (403, 429):
                    opened = wall_fn()
                    # C5: 双记 t(虚拟节拍)+opened_at(墙钟冷却)
                    manifest.append({"event": "circuit_open", "run": run_id, "symbol": s,
                                     "status": status, "t": round(clock.t, 3),
                                     "opened_at": opened})
                    raise CircuitOpen(status, s, opened)
                assert status == 200 and payload is not None, status
                # C8: payload 本体先落盘+fsync, 再落 success 绑定记录
                pf = payload_dir / f"{s}.json"
                with pf.open("w") as f:
                    f.write(json.dumps(payload, sort_keys=True)); f.flush(); os.fsync(f.fileno())
                _fsync_dir(payload_dir)
                # C4: 保留 batch/t/hash[:12] + 增 payload 四字段
                rec = {"event": "success", "run": run_id, "symbol": s, "status": 200,
                       "batch": bi, "t": round(clock.t, 3),
                       "hash": hashlib.sha256(s.encode()).hexdigest()[:12],
                       "rows": len(payload),
                       "amount_nonempty": sum(1 for r in payload if r.get("amount") not in (None, "")),
                       "turnover_nonempty": sum(1 for r in payload if r.get("turnover") not in (None, "")),
                       "payload_hash": payload_hash(payload)}
                manifest.append(rec); done[s] = rec
            manifest.append({"event": "batch_done", "run": run_id, "batch": bi,
                             "size": len(batch), "t": round(clock.t, 3)})
        stats["fsyncs"], stats["appends"] = manifest.fsync_count, manifest.append_count
        return stats
    finally:
        lock.release()

def main():
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden: 5715 mock only"))
    print("== 5715 合入版整体副本 mock 全量干跑 (只副本不合入源) ==")
    print(f"params batch={BATCH} serial=1 bucket_cap={BUCKET_CAP} refill=1/{BUCKET_REFILL_S}s "
          f"cooldown={COOLDOWN}s circuit=403/429-global N={N} faults={FAULTS} format={FORMAT}")
    src_self = Path(__file__).read_text()
    check("C12 self-contained: no 5695/5705 path import",
          "5695_task" not in src_self.split('"""')[2] and "importlib" not in src_self.split('"""')[2])
    check("C11 wall default is time.time", "wall_fn=time.time" in src_self)
    check("C6 single names Manifest/CircuitOpen (no *Fixed)",
          "class Manifest:" in src_self and ("class Manifest" + "Fixed") not in src_self
          and ("class CircuitOpen" + "Fixed") not in src_self)

    print("-- 批边界/令牌桶 (C2骨架) --")
    for n, want in [(0, []), (50, [50]), (51, [50, 1]), (175, [50, 50, 50, 25])]:
        got = [len(b) for b in batches([f"s{i}" for i in range(n)])]
        check(f"partition n={n}", got == want, f"got={got}")
    c = VirtualClock(); b = TokenBucket(c); b.acquire(); t1 = c.t; b.acquire()
    check("bucket second acquire waits refill", abs((c.t - t1) - BUCKET_REFILL_S) < 1e-9)
    c.advance(1000.0); b.acquire(); t2 = c.t; b.acquire()
    check("bucket cap=1 no burst after idle", abs((c.t - t2) - BUCKET_REFILL_S) < 1e-9)

    print("-- 集成: 175只双熔断 跨进程续跑 (每run新Manifest/新bucket, 状态只靠落盘) --")
    symbols = [f"mock{i:06d}" for i in range(N)]
    clock = VirtualClock(); source = MockSource(clock, symbols)
    wall_fn = lambda: WALL0 + clock.t  # 假墙钟随虚拟节拍推进 (注入, 非生产路径)
    circuit_events, total_acquires = [], 0
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); run_id = 0
        while True:
            run_id += 1
            bucket = TokenBucket(clock)  # 新进程: 桶/清单全新建
            try:
                st = run_merged(run_id, symbols, td, source, bucket, clock, wall_fn)
                total_acquires += bucket.acquires
                print(f"  run{run_id} completed {st} t={clock.t:.1f}")
                break
            except CircuitOpen as e:
                total_acquires += bucket.acquires
                circuit_events.append((run_id, e.status, e.symbol))
                req = [r for r in source.request_log if r[0] == run_id]
                print(f"  run{run_id} CIRCUIT OPEN status={e.status} at {e.symbol} "
                      f"requests_this_run={len(req)} t={clock.t:.1f}")
                check(f"run{run_id} {e.status} is last request (global stop)",
                      req[-1][2] == e.status and req[-1][1] == e.symbol)
                done_now, ev_now, rs_now, circ_now = Manifest(td / "manifest.jsonl").load()  # C1 4元组
                check(f"run{run_id} faulted not success, circuit rebuilt from disk",
                      e.symbol not in done_now and circ_now is not None
                      and circ_now["opened_at"] == e.opened_at and "t" in circ_now,
                      f"done={len(done_now)} opened_at={circ_now['opened_at']} t={circ_now['t']} (C5双记)")
                check(f"run{run_id} run_start first line binds selection+params+format",
                      ev_now[0]["event"] == "run_start" and rs_now["format"] == FORMAT
                      and rs_now["selection_sha256"] == sel_sha(symbols)
                      and (rs_now["n"], rs_now["batch"], rs_now["cooldown"],
                           rs_now["bucket_cap"], rs_now["bucket_refill_s"]) == (175, 50, 120.0, 1, 1.2))
                # 跨进程冷却未满: 新进程立即续跑拒绝且0请求
                before = sum(source.attempts.values())
                try:
                    run_merged(99, symbols, td, source, TokenBucket(clock), clock, wall_fn)
                    check(f"run{run_id} early cross-process resume rejected", False)
                except RuntimeError as re:
                    check(f"run{run_id} early cross-process resume rejected, 0 requests",
                          "cooldown" in str(re) and sum(source.attempts.values()) == before, str(re))
                # 换选样续跑拒绝 (冷却推进前先查绑定顺序: ensure_run_start 在冷却前)
                try:
                    run_merged(98, ["other00000"] + symbols[1:], td, source,
                               TokenBucket(clock), clock, wall_fn)
                    check(f"run{run_id} changed selection rejected", False)
                except ValueError as ve:
                    check(f"run{run_id} changed selection rejected, 0 requests",
                          "run_start mismatch selection_sha256" in str(ve)
                          and sum(source.attempts.values()) == before, str(ve))
                clock.advance(COOLDOWN)
                print(f"  cooldown {COOLDOWN}s elapsed, manual resume (new process)")
            assert run_id < 10
        done, events, run_start, circuit = Manifest(td / "manifest.jsonl").load()
        succ = [e for e in events if e["event"] == "success"]
        print(f"  funnel: symbols={N} attempts={sum(source.attempts.values())} "
              f"success={len(succ)} unique={len(done)} "
              f"circuit_open={sum(1 for e in events if e['event']=='circuit_open')} "
              f"circuit_cleared={sum(1 for e in events if e['event']=='circuit_cleared')} "
              f"batch_done={sum(1 for e in events if e['event']=='batch_done')} "
              f"batch_cooldown={sum(1 for e in events if e['event']=='batch_cooldown')} "
              f"payload_files={len(list((td/'payloads').glob('*.json')))}")
        check("all symbols done exactly once (续跑恰成功1次)",
              len(done) == N and len(succ) == N
              and set(Counter(e["symbol"] for e in succ).values()) == {1})
        check("attempts = N+2 faults, faulted twice others once",
              sum(source.attempts.values()) == N + 2
              and all(source.attempts[symbols[i]] == 2 for i in FAULTS)
              and all(source.attempts[s] == 1 for j, s in enumerate(symbols) if j not in FAULTS))
        check("403+429 both tripped, both cleared after cooldown",
              [e[1] for e in circuit_events] == [403, 429] and circuit is None
              and sum(1 for e in events if e["event"] == "circuit_cleared") == 2)
        check("C2 batch_done=4, batch_cooldown=3x120s, batch sizes 50/50/50/25",
              sum(1 for e in events if e["event"] == "batch_done") == 4
              and sum(1 for e in events if e["event"] == "batch_cooldown") == 3
              and [sum(1 for e in succ if e["batch"] == i) for i in range(4)] == [50, 50, 50, 25])
        check("C4 success retains batch/t/hash12 + payload four fields",
              all({"batch", "t", "hash"} | Manifest.PAYLOAD_FIELDS <= set(e)
                  and len(e["hash"]) == 12 and len(e["payload_hash"]) == 64
                  and (e["rows"], e["amount_nonempty"], e["turnover_nonempty"]) == (6, 6, 6)
                  for e in succ))
        check("C8 payload file per symbol, all verify against manifest",
              len(list((td / "payloads").glob("*.json"))) == N and all(
                  Manifest.verify_payload(done[s], json.loads((td / "payloads" / f"{s}.json").read_text()))
                  for s in symbols))
        check("serial max_inflight=1, bucket acquired per attempt",
              source.max_inflight == 1 and total_acquires == N + 2, f"acquires={total_acquires}")
        # 幂等重跑: 0请求, 跳过前175只payload全复核 (C8接线实锤)
        before = sum(source.attempts.values())
        st = run_merged(50, symbols, td, source, TokenBucket(clock), clock, wall_fn)
        check("idempotent rerun: 0 requests, verified_skip=175",
              st["requested"] == 0 and st["skipped_done"] == N and st["verified_skip"] == N
              and sum(source.attempts.values()) == before, f"{st}")
        # C8负对照: 篡改/删除落盘payload后续跑 fail-closed 0请求
        pf = td / "payloads" / f"{symbols[0]}.json"; orig = pf.read_text()
        tampered = json.loads(orig); tampered[0]["amount"] = 999999
        pf.write_text(json.dumps(tampered, sort_keys=True))
        try:
            run_merged(51, symbols, td, source, TokenBucket(clock), clock, wall_fn)
            check("C8 tampered payload on skip path rejected", False)
        except ValueError as ve:
            check("C8 tampered payload on skip path rejected, 0 requests",
                  "payload verify mismatch" in str(ve) and sum(source.attempts.values()) == before, str(ve))
        pf.unlink()
        try:
            run_merged(52, symbols, td, source, TokenBucket(clock), clock, wall_fn)
            check("C8 missing payload on skip path rejected", False)
        except ValueError as ve:
            check("C8 missing payload on skip path rejected, 0 requests",
                  "payload file missing" in str(ve) and sum(source.attempts.values()) == before, str(ve))
        pf.write_text(orig)
        # C7/C10 锁: 持有时入口拒绝; 释放后文件仍在仍可重取
        held = FileLock(td / "crawl.lock").acquire()
        try:
            run_merged(53, symbols, td, source, TokenBucket(clock), clock, wall_fn)
            check("C7 entry lock: second holder rejected at entry", False)
        except RuntimeError as re:
            check("C7 entry lock: second holder rejected at entry, 0 requests",
                  "lock held" in str(re) and sum(source.attempts.values()) == before, str(re))
        held.release()
        check("C10 lock file exists after release yet reacquirable (flock为准)",
              (td / "crawl.lock").exists()
              and run_merged(54, symbols, td, source, TokenBucket(clock), clock, wall_fn)["requested"] == 0)
        manifest_hash = hashlib.sha256((td / "manifest.jsonl").read_bytes()).hexdigest()[:16]
        print(f"  manifest_sha256[:16]={manifest_hash} lines={len(events)}")

    print("-- 负对照: 旧格式/损坏/重复/墙钟回拨 --")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        legacy = Manifest(td / "legacy.jsonl")  # C9: 旧格式无run_start拒载
        legacy.append({"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                       "turnover_nonempty": 6, "payload_hash": "a" * 64})
        try: legacy.load(); check("C9 legacy manifest without run_start rejected", False)
        except ValueError as e: check("C9 legacy manifest without run_start rejected",
                                     "run_start" in str(e), str(e))
        # C11 墙钟回拨 (elapsed<0) 拒绝
        sym6 = [f"mock{i:06d}" for i in range(6)]
        clk = VirtualClock(); src6 = MockSource(clk, sym6)
        m = Manifest(td / "skew.jsonl"); m.ensure_run_start(sym6, 1, WALL0)
        m.append({"event": "circuit_open", "run": 1, "symbol": sym6[0], "status": 403,
                  "t": 0.9, "opened_at": WALL0 + 1000})
        (td / "payloads").mkdir(exist_ok=True)
        # run_merged 用 workdir/manifest.jsonl, 故单独目录
        wd = td / "skewdir"; wd.mkdir()
        (wd / "manifest.jsonl").write_bytes((td / "skew.jsonl").read_bytes())
        try:
            run_merged(2, sym6, wd, src6, TokenBucket(clk), clk, lambda: WALL0)
            check("C11 wall clock skew rejected", False)
        except RuntimeError as e:
            check("C11 wall clock skew rejected, 0 requests",
                  "clock skew" in str(e) and sum(src6.attempts.values()) == 0, str(e))
        for name, rec, frag in [
            ("success missing payload field rejected", {"event": "success", "symbol": "x", "rows": 6}, "payload"),
            ("success count>rows rejected",
             {"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 7,
              "turnover_nonempty": 6, "payload_hash": "a" * 64}, "out of range")]:
            mm = Manifest(td / (name.split()[1] + ".jsonl"))
            mm.ensure_run_start(sym6, 1, WALL0); mm.append(rec)
            try: mm.load(); check(name, False)
            except ValueError as e: check(name, frag in str(e), str(e))
        dup = Manifest(td / "dup.jsonl"); dup.ensure_run_start(sym6, 1, WALL0)
        ok_rec = {"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                  "turnover_nonempty": 6, "payload_hash": "a" * 64}
        dup.append(ok_rec); dup.append(ok_rec)
        try: dup.load(); check("duplicate success fail-closed", False)
        except ValueError: check("duplicate success fail-closed", True)
        bad = td / "bad.jsonl"; bad.write_text("{not json\n")
        try: Manifest(bad).load(); check("corrupt manifest fail-closed", False)
        except ValueError: check("corrupt manifest fail-closed", True)
        # fsync计数: 每append一次fsync
        fm = Manifest(td / "fsync.jsonl"); fm.ensure_run_start(sym6, 1, WALL0)
        fm.append(ok_rec)
        check("fsync per append", fm.fsync_count == fm.append_count == 2,
              f"fsync={fm.fsync_count} appends={fm.append_count}")

    expected_t = N * MOCK_LATENCY + 2 * FAIL_LATENCY + 3 * COOLDOWN + 2 * COOLDOWN
    print(f"  virtual_total={clock.t:.1f}s expected={expected_t:.1f}s")
    check("virtual clock total matches analytic (5695节拍不变)", abs(clock.t - expected_t) < 1e-6)
    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("结论: 合入版副本组装干跑全过 (批50/熔断/跨进程冷却/run_start+payload绑定/fsync/锁/续跑恰1次); "
          "只副本不合入源不真抓不全量; 未核实: 真实限流阈值/冷却120s是否足够/令牌桶定版速率/"
          "fsync断电语义/真抓fetch接口与payload真实形态; formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
