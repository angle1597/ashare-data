#!/usr/bin/env python3
"""5695 腾讯定版参数守卫副本干跑 (mock only, no network).

定版参数 (5690 TODO 结论): 批50 / 串行 / 冷却120s / 全局熔断 + 令牌桶.
注: 本地无 5675/5690 脚本, TODO 结论未载令牌桶速率; 本副本取容量1、
1令牌/1.2s (5670 串行间隔), 该速率与5690定版是否一致未核实.
虚拟时钟: mock 单只耗时 22.8s (5680均23.01/5685均22.59 的均值, 仅作干跑节拍).
"""
import hashlib, json, socket, tempfile
from collections import Counter
from pathlib import Path

BATCH = 50
COOLDOWN = 120.0          # 批间冷却 & 熔断冷却 (虚拟秒)
BUCKET_CAP = 1
BUCKET_REFILL_S = 1.2     # 1 token / 1.2s (未核实, 见上)
MOCK_LATENCY = 22.8
FAIL_LATENCY = 0.9
N = 175                   # 50+50+50+25, 覆盖批边界与尾批
FAULTS = {73: 403, 131: 429}   # 0-based index, 仅首次尝试触发

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

class VirtualClock:
    def __init__(self): self.t = 0.0
    def advance(self, dt): assert dt >= -1e-9; self.t += dt

class TokenBucket:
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

class Manifest:
    """Append-only JSONL checkpoint; success set rebuilt on resume. Fail-closed on dup/corrupt."""
    def __init__(self, path): self.path = Path(path)
    def load(self):
        done, events = {}, []
        if not self.path.exists(): return done, events
        for i, line in enumerate(self.path.read_text().splitlines(), 1):
            try: rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"manifest corrupt line {i}: {e}")
            events.append(rec)
            if rec.get("event") == "success":
                s = rec["symbol"]
                if s in done: raise ValueError(f"manifest duplicate success: {s}")
                done[s] = rec
        return done, events
    def append(self, rec):
        with self.path.open("a") as f: f.write(json.dumps(rec, sort_keys=True) + "\n")

class MockSource:
    """No network. Faults fire once per symbol index, then succeed."""
    def __init__(self, clock, symbols):
        self.clock, self.symbols = clock, symbols
        self.attempts, self.inflight, self.max_inflight = Counter(), 0, 0
        self.request_log = []          # (run_id, symbol, status, t_start)
        self._faulted = set()
    def fetch(self, run_id, symbol):
        idx = self.symbols.index(symbol)
        self.inflight += 1; self.max_inflight = max(self.max_inflight, self.inflight)
        t0 = self.clock.t; self.attempts[symbol] += 1
        try:
            if idx in FAULTS and idx not in self._faulted:
                self._faulted.add(idx); self.clock.advance(FAIL_LATENCY)
                status = FAULTS[idx]
            else:
                self.clock.advance(MOCK_LATENCY); status = 200
            self.request_log.append((run_id, symbol, status, round(t0, 3)))
            return status
        finally:
            self.inflight -= 1

class CircuitOpen(Exception):
    def __init__(self, status, symbol, opened_at):
        self.status, self.symbol, self.opened_at = status, symbol, opened_at

def batches(symbols, size=BATCH):
    return [symbols[i:i + size] for i in range(0, len(symbols), size)]

def run_once(run_id, symbols, manifest, source, bucket, clock, circuit):
    """One process lifetime. circuit = dict(opened_at=..|None). Raises CircuitOpen on 403/429."""
    if circuit["opened_at"] is not None:
        elapsed = clock.t - circuit["opened_at"]
        if elapsed < COOLDOWN:
            raise RuntimeError(f"resume rejected: circuit cooldown {elapsed:.1f}s < {COOLDOWN}s")
        circuit["opened_at"] = None   # manual resume after cooldown (caller advances clock)
    done, _ = manifest.load()
    todo_batches = batches(symbols)
    stats = {"run": run_id, "requested": 0, "skipped_done": 0, "batch_cooldowns": 0}
    for bi, batch in enumerate(todo_batches):
        pending = [s for s in batch if s not in done]
        stats["skipped_done"] += len(batch) - len(pending)
        if not pending:
            continue
        # fresh batch after a completed previous batch -> cooldown (also across process
        # lifetimes; mid-batch resume has done>0 in current batch and skips it)
        if bi > 0 and all(s in done for s in todo_batches[bi - 1]) and \
           not any(s in done for s in batch):
            clock.advance(COOLDOWN); stats["batch_cooldowns"] += 1
            manifest.append({"event": "batch_cooldown", "run": run_id, "before_batch": bi,
                             "seconds": COOLDOWN, "t": round(clock.t, 3)})
        for s in pending:
            bucket.acquire()
            status = source.fetch(run_id, s); stats["requested"] += 1
            if status in (403, 429):
                circuit["opened_at"] = clock.t
                manifest.append({"event": "circuit_open", "run": run_id, "symbol": s,
                                 "status": status, "t": round(clock.t, 3)})
                raise CircuitOpen(status, s, clock.t)
            assert status == 200, status
            rec = {"event": "success", "run": run_id, "symbol": s, "status": 200,
                   "batch": bi, "t": round(clock.t, 3),
                   "hash": hashlib.sha256(s.encode()).hexdigest()[:12]}
            manifest.append(rec); done[s] = rec
        manifest.append({"event": "batch_done", "run": run_id, "batch": bi,
                         "size": len(batch), "t": round(clock.t, 3)})
    return stats

def main():
    # hard no-network guard for the whole dry run
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden in mock"))
    print("== 5695 定版守卫 mock 干跑 ==")
    print(f"params batch={BATCH} serial=1 bucket_cap={BUCKET_CAP} refill=1/{BUCKET_REFILL_S}s "
          f"cooldown={COOLDOWN}s circuit=403/429-global N={N} faults={FAULTS}")

    print("-- 批边界 partition --")
    for n, want in [(0, []), (1, [1]), (49, [49]), (50, [50]), (51, [50, 1]),
                    (100, [50, 50]), (101, [50, 50, 1]), (175, [50, 50, 50, 25])]:
        got = [len(b) for b in batches([f"s{i}" for i in range(n)])]
        check(f"partition n={n}", got == want, f"got={got}")

    print("-- 令牌桶 unit (虚拟时钟) --")
    c = VirtualClock(); b = TokenBucket(c)
    b.acquire(); t_first = c.t
    b.acquire(); spacing = c.t - t_first
    check("bucket second acquire waits refill", abs(spacing - BUCKET_REFILL_S) < 1e-9, f"spacing={spacing}s")
    c.advance(1000.0)  # long idle must not accumulate burst beyond cap=1
    b.acquire(); t_idle = c.t; b.acquire()
    check("bucket cap=1 no burst after idle", abs((c.t - t_idle) - BUCKET_REFILL_S) < 1e-9,
          f"spacing={c.t - t_idle}s")

    print("-- 集成: 175只 403/429 全局熔断 + manifest 续跑 --")
    symbols = [f"mock{ i:06d}" for i in range(N)]
    clock = VirtualClock(); bucket = TokenBucket(clock)
    source = MockSource(clock, symbols); circuit = {"opened_at": None}
    run_stats, circuit_events = [], []
    with tempfile.TemporaryDirectory() as td:
        manifest = Manifest(Path(td) / "manifest.jsonl")
        run_id = 0
        while True:
            run_id += 1
            try:
                st = run_once(run_id, symbols, manifest, source, bucket, clock, circuit)
                run_stats.append(st); print(f"  run{run_id} completed {st} t={clock.t:.1f}")
                break
            except CircuitOpen as e:
                circuit_events.append((run_id, e.status, e.symbol))
                req_this_run = [r for r in source.request_log if r[0] == run_id]
                print(f"  run{run_id} CIRCUIT OPEN status={e.status} at {e.symbol} "
                      f"requests_this_run={len(req_this_run)} t={clock.t:.1f}")
                check(f"run{run_id} {e.status} is last request (global stop, no retry)",
                      req_this_run[-1][2] == e.status and req_this_run[-1][1] == e.symbol)
                done_now, _ = manifest.load()
                check(f"run{run_id} faulted symbol not marked success", e.symbol not in done_now,
                      f"done={len(done_now)}")
                # resume too early must be rejected
                try:
                    run_once(99, symbols, manifest, source, bucket, clock, circuit)
                    check(f"run{run_id} early resume rejected", False)
                except RuntimeError as re:
                    check(f"run{run_id} early resume rejected", "cooldown" in str(re), str(re))
                clock.advance(COOLDOWN)  # circuit cooldown, then manual resume
                print(f"  cooldown {COOLDOWN}s elapsed (virtual), manual resume")
            assert run_id < 10
        done, events = manifest.load()
        succ = [e for e in events if e["event"] == "success"]
        per_symbol = Counter(e["symbol"] for e in succ)
        print(f"  funnel: symbols={N} attempts={sum(source.attempts.values())} "
              f"success_events={len(succ)} unique_done={len(done)} "
              f"circuit_open={sum(1 for e in events if e['event']=='circuit_open')} "
              f"batch_done={sum(1 for e in events if e['event']=='batch_done')} "
              f"batch_cooldown={sum(1 for e in events if e['event']=='batch_cooldown')}")
        check("all symbols done", len(done) == N, f"{len(done)}/{N}")
        check("each symbol exactly 1 success", len(per_symbol) == N and set(per_symbol.values()) == {1})
        check("attempts = N + 2 faults", sum(source.attempts.values()) == N + 2,
              f"attempts={sum(source.attempts.values())}")
        check("faulted symbols attempted twice, others once",
              all(source.attempts[symbols[i]] == 2 for i in FAULTS) and
              all(source.attempts[s] == 1 for j, s in enumerate(symbols) if j not in FAULTS))
        check("403 and 429 both tripped circuit", [e[1] for e in circuit_events] == [403, 429],
              f"{circuit_events}")
        check("serial max_inflight=1", source.max_inflight == 1)
        check("batch_done events = 4 batches", sum(1 for e in events if e['event'] == 'batch_done') == 4)
        bc = [e for e in events if e['event'] == 'batch_cooldown']
        check("batch cooldowns = 3 x 120s (not after tail batch)",
              len(bc) == 3 and all(e['seconds'] == COOLDOWN for e in bc), f"n={len(bc)}")
        check("success batch sizes 50/50/50/25",
              [sum(1 for e in succ if e['batch'] == i) for i in range(4)] == [50, 50, 50, 25])
        check("token bucket acquired per attempt", bucket.acquires == N + 2, f"{bucket.acquires}")
        print(f"  token_wait_total={bucket.total_wait:.3f}s (serial latency {MOCK_LATENCY}s >> refill, bucket non-binding integrated)")
        # idempotent rerun on completed manifest: zero new requests
        before = sum(source.attempts.values())
        st = run_once(50, symbols, manifest, source, bucket, clock, circuit)
        check("idempotent rerun: 0 new requests", st["requested"] == 0 and
              sum(source.attempts.values()) == before and st["skipped_done"] == N, f"{st}")
        # fail-closed guards
        dup = Manifest(Path(td) / "dup.jsonl")
        dup.append({"event": "success", "symbol": "x"}); dup.append({"event": "success", "symbol": "x"})
        try: dup.load(); check("duplicate success fail-closed", False)
        except ValueError: check("duplicate success fail-closed", True)
        bad = Manifest(Path(td) / "bad.jsonl"); Path(td, "bad.jsonl").write_text("{not json\n")
        try: bad.load(); check("corrupt manifest fail-closed", False)
        except ValueError: check("corrupt manifest fail-closed", True)
        manifest_hash = hashlib.sha256(Path(td, "manifest.jsonl").read_bytes()).hexdigest()[:16]
    expected_t = N * MOCK_LATENCY + 2 * FAIL_LATENCY + 3 * COOLDOWN + 2 * COOLDOWN
    print(f"  virtual_total={clock.t:.1f}s expected={expected_t:.1f}s manifest_sha256[:16]={manifest_hash}")
    check("virtual clock total matches analytic", abs(clock.t - expected_t) < 1e-6)
    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("未核实: 真实限流阈值/403-429真实响应/令牌桶定版速率/长时劣化; 不真抓不全量不回填 formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
