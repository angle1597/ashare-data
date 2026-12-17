#!/usr/bin/env python3
"""5705 腾讯熔断留痕3缺口最小修复副本干跑 (mock only, socket封禁, 不联网).

修复前: 直接 import 5695 守卫本体复现三缺口.
修复后: 本文件内守卫副本最小修复:
 1) circuit_open 落墙钟 opened_at, load 重建未解除熔断, 冷却未满拒绝续跑;
 2) 首行 run_start 绑定选样 sha256+参数, 续跑不一致/旧manifest无run_start fail-closed;
 3) success 绑定 rows/amount_nonempty/turnover_nonempty/payload_hash,
    append flush+fsync, 启动文件锁 (flock 非阻塞).
补丁未合入 5695 源, 本项不推仓库/不真抓/不全量/不回填.
"""
import fcntl, hashlib, importlib.util, json, os, socket, tempfile
from collections import Counter
from pathlib import Path

HOME = Path.home()
G5695 = HOME / "workspace/5695_task/run.py"
BATCH, COOLDOWN, BUCKET_CAP, BUCKET_REFILL_S = 50, 120.0, 1, 1.2
WALL0 = 1_800_000_000.0  # 固定假墙钟, 保证复跑逐字一致

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def sel_sha(symbols):
    return hashlib.sha256("\n".join(symbols).encode()).hexdigest()

def payload_for(symbol):
    return [{"date": f"2026-12-{d:02d}", "amount": 1000 + i, "turnover": 0.5 + i / 10}
            for i, d in enumerate([9, 10, 11, 14, 15, 16])]

def payload_hash(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

# ---------- 修复后守卫副本 ----------
class FileLock:
    def __init__(self, path): self.path, self.f = Path(path), None
    def acquire(self):
        self.f = self.path.open("a+")
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.f.close(); self.f = None
            raise RuntimeError(f"lock held: {self.path.name}")
        return self
    def release(self):
        if self.f:
            fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close(); self.f = None

class ManifestFixed:
    """Append-only JSONL + fsync; load 重建 done/run_start/未解除熔断. Fail-closed."""
    PAYLOAD_FIELDS = {"rows", "amount_nonempty", "turnover_nonempty", "payload_hash"}
    def __init__(self, path):
        self.path, self.fsync_count, self.append_count = Path(path), 0, 0
    def append(self, rec):
        with self.path.open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
            f.flush(); os.fsync(f.fileno()); self.fsync_count += 1
        self.append_count += 1
    def load(self):
        done, events, run_start, circuit = {}, [], None, None
        if not self.path.exists() or self.path.stat().st_size == 0:
            return done, events, run_start, circuit
        for i, line in enumerate(self.path.read_text().splitlines(), 1):
            try: rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"manifest corrupt line {i}: {e}")
            events.append(rec)
            ev = rec.get("event")
            if i == 1 and ev != "run_start":
                raise ValueError("manifest lacks run_start first line (legacy/unbound)")
            if ev == "run_start":
                if run_start is not None: raise ValueError("duplicate run_start")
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
        want = {"event": "run_start", "selection_sha256": sel_sha(symbols),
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

class MockFixed:
    def __init__(self, symbols, fault_idx=None):
        self.symbols, self.fault_idx = symbols, fault_idx
        self.attempts, self._faulted = Counter(), False
    def fetch(self, symbol):
        self.attempts[symbol] += 1
        if self.fault_idx is not None and symbol == self.symbols[self.fault_idx] and not self._faulted:
            self._faulted = True; return 403, None
        return 200, payload_for(symbol)

class CircuitOpenFixed(Exception):
    def __init__(self, status, symbol, opened_at):
        self.status, self.symbol, self.opened_at = status, symbol, opened_at

def run_fixed(run_id, symbols, manifest, source, wall):
    """单进程一次运行; 跨进程状态全从 manifest 重建 (不靠内存 dict)."""
    done, events, run_start, circuit = manifest.ensure_run_start(symbols, run_id, wall)
    if circuit is not None:
        elapsed = wall - circuit["opened_at"]
        if elapsed < COOLDOWN:
            raise RuntimeError(f"resume rejected: circuit cooldown {elapsed:.1f}s < {COOLDOWN}s "
                               f"(opened_at={circuit['opened_at']})")
        manifest.append({"event": "circuit_cleared", "run": run_id, "wall": wall,
                         "opened_at": circuit["opened_at"], "elapsed": elapsed})
    stats = {"run": run_id, "requested": 0, "skipped_done": 0}
    for s in symbols:
        if s in done:
            stats["skipped_done"] += 1; continue
        status, payload = source.fetch(s); stats["requested"] += 1
        if status in (403, 429):
            manifest.append({"event": "circuit_open", "run": run_id, "symbol": s,
                             "status": status, "opened_at": wall})
            raise CircuitOpenFixed(status, s, wall)
        assert status == 200
        rec = {"event": "success", "run": run_id, "symbol": s, "status": 200,
               "rows": len(payload),
               "amount_nonempty": sum(1 for r in payload if r.get("amount") not in (None, "")),
               "turnover_nonempty": sum(1 for r in payload if r.get("turnover") not in (None, "")),
               "payload_hash": payload_hash(payload)}
        manifest.append(rec); done[s] = rec
    return stats

def main():
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden: 5705 mock only"))
    print("== 5705 熔断留痕3缺口最小修复副本干跑 (mock, 不联网) ==")
    spec = importlib.util.spec_from_file_location("g5695", G5695)
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    src5695 = G5695.read_text()
    symbols = [f"mock{i:06d}" for i in range(6)]

    print("-- 修复前复现 (5695 本体) --")
    with tempfile.TemporaryDirectory() as td:
        # 缺口1: 熔断后换新进程 (新 circuit dict) 立即续跑, 冷却被绕过
        clock = g.VirtualClock(); bucket = g.TokenBucket(clock)
        src = g.MockSource(clock, symbols); circuit = {"opened_at": None}
        m_old = g.Manifest(Path(td) / "old1.jsonl")
        # 借 5695 FAULTS 语义: 直接手工落 circuit_open 再新 dict 续跑更小更准
        m_old.append({"event": "success", "run": 1, "symbol": symbols[0], "status": 200,
                      "batch": 0, "t": 22.8, "hash": hashlib.sha256(symbols[0].encode()).hexdigest()[:12]})
        m_old.append({"event": "circuit_open", "run": 1, "symbol": symbols[1], "status": 403, "t": 23.7})
        done_old, ev_old = m_old.load()
        new_circuit = {"opened_at": None}  # 新进程内存态
        st = g.run_once(2, symbols, m_old, src, bucket, clock, new_circuit)
        print(f"  BEFORE gap1: circuit_open persisted t={ev_old[1]['t']} no opened_at; "
              f"new-process resume requested={st['requested']} at elapsed_cooldown=0s")
        check("BEFORE gap1 reproduced: restart loses cooldown, immediate resume allowed",
              st["requested"] == 5 and "opened_at" not in ev_old[1])
        # 缺口2: 换选样名单续跑不被发现
        m_old2 = g.Manifest(Path(td) / "old2.jsonl")
        m_old2.append({"event": "success", "run": 1, "symbol": symbols[0], "status": 200,
                       "batch": 0, "t": 22.8, "hash": "x" * 12})
        changed = ["other00000", "other00001"]
        src2 = g.MockSource(g.VirtualClock(), changed)
        st2 = g.run_once(2, changed, m_old2, src2, g.TokenBucket(g.VirtualClock()),
                         g.VirtualClock(), {"opened_at": None})
        print(f"  BEFORE gap2: changed selection {changed} resume requested={st2['requested']} no error")
        check("BEFORE gap2 reproduced: changed selection undetected (no run_start)",
              st2["requested"] == 2 and "run_start" not in src5695)
        # 缺口3: success 无 payload 绑定 + 无 fsync/锁
        succ_keys = sorted(ev_old[0].keys())
        print(f"  BEFORE gap3: success keys={succ_keys}")
        check("BEFORE gap3 reproduced: success lacks payload fields, no fsync/flock in source",
              not {"rows", "amount_nonempty", "turnover_nonempty", "payload_hash"} & set(succ_keys)
              and "fsync" not in src5695 and "flock" not in src5695)

    print("-- 修复后 (副本) --")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # 锁: 第二持有者被拒, 释放后可取
        lock1 = FileLock(td / "crawl.lock").acquire()
        try:
            FileLock(td / "crawl.lock").acquire(); check("lock: second holder rejected", False)
        except RuntimeError as e:
            check("lock: second holder rejected", "lock held" in str(e), str(e))
        lock1.release()
        lock2 = FileLock(td / "crawl.lock").acquire(); lock2.release()
        check("lock: reacquire after release", True)

        m = ManifestFixed(td / "manifest.jsonl")
        src = MockFixed(symbols, fault_idx=2)
        try:
            run_fixed(1, symbols, m, src, WALL0); check("run1 circuit opens at idx2", False)
        except CircuitOpenFixed as e:
            check("run1 circuit opens at idx2", e.status == 403 and e.symbol == symbols[2]
                  and e.opened_at == WALL0, f"{e.status} {e.symbol} opened_at={e.opened_at}")
        done, events, run_start, circuit = m.load()  # 模拟新进程重建
        print(f"  events={[e['event'] for e in events]} selection_sha256={run_start['selection_sha256']}")
        check("run_start first line binds selection sha + params",
              events[0]["event"] == "run_start"
              and run_start["selection_sha256"] == sel_sha(symbols)
              and (run_start["batch"], run_start["cooldown"], run_start["bucket_cap"],
                   run_start["bucket_refill_s"]) == (50, 120.0, 1, 1.2))
        check("circuit state rebuilt from disk (opened_at wall)",
              circuit is not None and circuit["opened_at"] == WALL0 and len(done) == 2)
        # 冷却未满新进程续跑: 拒绝且 0 请求
        before = sum(src.attempts.values())
        try:
            run_fixed(2, symbols, ManifestFixed(td / "manifest.jsonl"), src, WALL0 + 30)
            check("early resume after restart rejected", False)
        except RuntimeError as e:
            check("early resume after restart rejected, 0 requests",
                  "cooldown 30.0s < 120.0s" in str(e) and sum(src.attempts.values()) == before, str(e))
        # 换选样续跑: fail-closed 且 0 请求 (冷却已满时也先查绑定)
        try:
            run_fixed(3, ["other00000"] + symbols[1:], ManifestFixed(td / "manifest.jsonl"),
                      src, WALL0 + 200)
            check("changed selection rejected", False)
        except ValueError as e:
            check("changed selection rejected, 0 requests",
                  "run_start mismatch selection_sha256" in str(e)
                  and sum(src.attempts.values()) == before, str(e))
        # 冷却满续跑完成
        m2 = ManifestFixed(td / "manifest.jsonl")
        st = run_fixed(4, symbols, m2, src, WALL0 + 120)
        done, events, run_start, circuit = m2.load()
        succ = [e for e in events if e["event"] == "success"]
        print(f"  resume stats={st} events={[e['event'] for e in events]}")
        check("resume after 120s completes, circuit cleared",
              st == {"run": 4, "requested": 4, "skipped_done": 2} and circuit is None
              and sum(1 for e in events if e["event"] == "circuit_cleared") == 1)
        check("each symbol exactly 1 success, attempts=7 (6+1 fault)",
              len(done) == 6 and set(Counter(e["symbol"] for e in succ).values()) == {1}
              and sum(src.attempts.values()) == 7, f"attempts={sum(src.attempts.values())}")
        # payload 绑定核验
        rec0 = done[symbols[0]]
        print(f"  success[0] rows={rec0['rows']} amount_nonempty={rec0['amount_nonempty']} "
              f"turnover_nonempty={rec0['turnover_nonempty']} payload_hash={rec0['payload_hash'][:16]}...")
        check("success payload fields bound (6/6/6)",
              (rec0["rows"], rec0["amount_nonempty"], rec0["turnover_nonempty"]) == (6, 6, 6)
              and all(ManifestFixed.PAYLOAD_FIELDS <= set(e) for e in succ))
        check("payload verify passes on original payload",
              ManifestFixed.verify_payload(rec0, payload_for(symbols[0]))["payload_hash"]
              == rec0["payload_hash"])
        tampered = payload_for(symbols[0]); tampered[0]["amount"] = 999999
        try:
            ManifestFixed.verify_payload(rec0, tampered); check("tampered payload detected", False)
        except ValueError as e:
            check("tampered payload detected", "payload_hash" in str(e), str(e))
        # fsync: 本进程 m2 append 数 == fsync 数; 全文件 append 总数与行数一致
        check("fsync per append (resume process)",
              m2.fsync_count == m2.append_count and m2.append_count == 5,
              f"fsync={m2.fsync_count} appends={m2.append_count}")
        # 幂等重跑同选样 0 请求
        before = sum(src.attempts.values())
        st = run_fixed(5, symbols, ManifestFixed(td / "manifest.jsonl"), src, WALL0 + 999)
        check("idempotent rerun same selection: 0 requests",
              st["requested"] == 0 and st["skipped_done"] == 6
              and sum(src.attempts.values()) == before, f"{st}")
        # 旧 manifest 无 run_start / success 缺 payload / 计数越界 / 重复 / 损坏: fail-closed
        legacy = ManifestFixed(td / "legacy.jsonl")
        legacy.append({"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                       "turnover_nonempty": 6, "payload_hash": "a" * 64})
        try: legacy.load(); check("legacy manifest without run_start rejected", False)
        except ValueError as e: check("legacy manifest without run_start rejected",
                                     "run_start" in str(e), str(e))
        for name, rec, frag in [
            ("success missing payload field rejected",
             {"event": "success", "symbol": "x", "rows": 6}, "payload"),
            ("success count>rows rejected",
             {"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 7,
              "turnover_nonempty": 6, "payload_hash": "a" * 64}, "out of range")]:
            mm = ManifestFixed(td / (name.split()[1] + ".jsonl"))
            mm.ensure_run_start(symbols, 1, WALL0); mm.append(rec)
            try: mm.load(); check(name, False)
            except ValueError as e: check(name, frag in str(e), str(e))
        dup = ManifestFixed(td / "dup.jsonl"); dup.ensure_run_start(symbols, 1, WALL0)
        ok_rec = {"event": "success", "symbol": "x", "rows": 6, "amount_nonempty": 6,
                  "turnover_nonempty": 6, "payload_hash": "a" * 64}
        dup.append(ok_rec); dup.append(ok_rec)
        try: dup.load(); check("duplicate success still fail-closed", False)
        except ValueError: check("duplicate success still fail-closed", True)
        bad = td / "bad.jsonl"; bad.write_text("{not json\n")
        try: ManifestFixed(bad).load(); check("corrupt manifest still fail-closed", False)
        except ValueError: check("corrupt manifest still fail-closed", True)
        manifest_hash = hashlib.sha256((td / "manifest.jsonl").read_bytes()).hexdigest()[:16]
        print(f"  manifest_sha256[:16]={manifest_hash} lines={len(events)}")

    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("结论: 3缺口修复前可复现/修复后拦截或恢复; 补丁未合入5695源; "
          "未核实: 真实限流阈值/冷却120s是否足够/令牌桶定版速率/fsync后断电语义; "
          "不真抓不全量不回填 formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
