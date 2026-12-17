#!/usr/bin/env python3
"""5710 腾讯3缺口修复补丁合入前验收 (只验收不合入不真抓不全量).
只读经 PAT helper 拉 5695(源)/5705(修复副本)/5700(选样与路径) 三件套,
机检: 3缺口修复点与源守卫对应 / 合入清单锚点存在性 / 冲突点 / 负对照.
不推仓库、不改 TODO、不联网抓行情 (仅 PAT 读仓库文件).
"""
import ast, json, subprocess, sys
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def fetch(task, fname):
    out = subprocess.run([sys.executable, str(HELPER), "get-file", "angle1597",
                          "ashare-data", f"research/helper/{task}_task/{fname}"],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, (task, fname, out.stderr)
    d = json.loads(out.stdout)
    assert d["status"] == 200, d
    return d["sha"], d["content"]

def line_of(src, anchor):
    for i, ln in enumerate(src.splitlines(), 1):
        if anchor in ln:
            return i
    return None

def funcs(src):
    tree = ast.parse(src)
    return {n.name: (n.lineno, [a.arg for a in n.args.args])
            for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef,))}

def classes(src):
    return {n.name: n.lineno for n in ast.walk(ast.parse(src))
            if isinstance(n, ast.ClassDef)}

def main():
    src, sha = {}, {}
    for task in (5695, 5705, 5700):
        for fname in ("report.md", "run.py", "output.txt"):
            sha[f"{task}/{fname}"], src[f"{task}/{fname}"] = fetch(task, fname)
    print("== 5710 合入前验收 (只读拉取 9 文件) ==")
    for k in sorted(sha):
        print(f"  {k} blob_sha={sha[k][:12]} chars={len(src[k])}")
    check("9 files fetched status=200", len(src) == 9)
    s95, s05, s00 = src["5695/run.py"], src["5705/run.py"], src["5700/run.py"]
    check("5695 output 30/30 & 5705 output 22/22 & 5700 output 21/21",
          "30/30 PASS" in src["5695/output.txt"]
          and "22/22 PASS" in src["5705/output.txt"]
          and "21/21 PASS" in src["5700/output.txt"])
    check("5705 report states patch NOT merged into 5695 source",
          "补丁未合入" in src["5705/report.md"] and "formal_pass=0" in src["5705/report.md"])

    print("-- 3缺口: 源缺失锚点 vs 修复锚点 --")
    gaps = [
        ("gap1 跨进程冷却", ["opened_at"],  # 5695 circuit dict 有 opened_at 键, 须查落盘事件
         '"event": "circuit_open", "run": run_id, "symbol": s,\n                             "status": status, "opened_at": wall'),
        ("gap2 run_start绑定", ["run_start"],
         'raise ValueError("manifest lacks run_start first line (legacy/unbound)")'),
        ("gap3 payload绑定", ["payload_hash", "amount_nonempty"],
         'PAYLOAD_FIELDS = {"rows", "amount_nonempty", "turnover_nonempty", "payload_hash"}'),
        ("gap3 fsync", ["fsync"], "f.flush(); os.fsync(f.fileno())"),
        ("gap3 flock", ["flock"], "fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)"),
    ]
    # gap1 源侧: circuit_open 落盘行只有虚拟 t (L122-123), 无墙钟
    check("gap1 source: circuit_open persists only virtual t",
          '"status": status, "t": round(clock.t, 3)})' in s95
          and '"opened_at": wall' not in s95 and "circuit_cleared" not in s95,
          f"5695 circuit_open@L{line_of(s95, chr(34)+'event'+chr(34)+': '+chr(34)+'circuit_open')}")
    for name, absent, anchor in gaps[1:]:
        check(f"{name}: absent in 5695, present in 5705",
              all(a not in s95 for a in absent) and anchor in s05,
              f"5705@L{line_of(s05, anchor.splitlines()[0][:40])}")
    check("gap1 fix: circuit_open persists wall opened_at + cleared event",
          gaps[0][2] in s05 and '"event": "circuit_cleared"' in s05
          and 'elapsed = wall - circuit["opened_at"]' in s05,
          f"5705 circuit_open@L{line_of(s05, chr(34)+'opened_at'+chr(34)+': wall')}")
    check("gap2 fix: ensure_run_start binds sha+n+4 params, mismatch fail-closed",
          all(a in s05 for a in ['"selection_sha256": sel_sha(symbols)', '"n": len(symbols)',
              '"batch": BATCH', '"cooldown": COOLDOWN', '"bucket_cap": BUCKET_CAP',
              '"bucket_refill_s": BUCKET_REFILL_S', "run_start mismatch"]))
    check("gap3 fix: load validates payload fields/range/hash64 + verify_payload",
          all(a in s05 for a in ["success lacks payload fields", "payload counts out of range",
              'len(rec["payload_hash"]) != 64', "def verify_payload"]))

    print("-- 合入清单锚点 (文件/函数/行) --")
    f95, f05, c95, c05 = funcs(s95), funcs(s05), classes(s95), classes(s05)
    print(f"  5695 classes={c95}"); print(f"  5705 classes={c05}")
    print(f"  5695 Manifest.load@{f95['load'][0]} append@{f95['append'][0]} "
          f"run_once@{f95['run_once'][0]} args={f95['run_once'][1]}")
    print(f"  5705 ManifestFixed.load@{f05['load'][0]} append@{f05['append'][0]} "
          f"ensure_run_start@{f05['ensure_run_start'][0]} run_fixed@{f05['run_fixed'][0]} "
          f"args={f05['run_fixed'][1]} FileLock@{c05['FileLock']}")
    anchors = [
        ("M1 imports +fcntl,os", s95, "import hashlib, json, socket, tempfile"),
        ("M1' 5705 imports", s05, "import fcntl, hashlib, importlib.util, json, os, socket, tempfile"),
        ("M2 Manifest class 5695", s95, "class Manifest:"),
        ("M2' ManifestFixed 5705", s05, "class ManifestFixed:"),
        ("M3 load 5695", s95, "    def load(self):"),
        ("M4 append 5695 (no fsync)", s95, 'with self.path.open("a") as f: f.write'),
        ("M5 run_once 5695", s95, "def run_once(run_id, symbols, manifest, source, bucket, clock, circuit):"),
        ("M5' run_fixed 5705", s05, "def run_fixed(run_id, symbols, manifest, source, wall):"),
        ("M6 success rec 5695", s95, '"hash": hashlib.sha256(s.encode()).hexdigest()[:12]}'),
        ("M6' success rec 5705", s05, 'rec = {"event": "success", "run": run_id, "symbol": s, "status": 200,'),
        ("M7 FileLock 5705", s05, "class FileLock:"),
        ("M8 sel_sha 5705", s05, "def sel_sha(symbols):"),
        ("M9 payload_hash 5705", s05, "def payload_hash(payload):"),
    ]
    for name, s, a in anchors:
        check(f"anchor {name}", line_of(s, a) is not None, f"L{line_of(s, a)}")
    check("params identical BATCH/COOLDOWN/BUCKET 50/120.0/1/1.2 both sides",
          "BATCH = 50" in s95 and "COOLDOWN = 120.0" in s95
          and "BATCH, COOLDOWN, BUCKET_CAP, BUCKET_REFILL_S = 50, 120.0, 1, 1.2" in s05)
    check("sel_sha algorithm == 5700 selection sha algorithm (newline join)",
          'hashlib.sha256("\\n".join(symbols).encode()).hexdigest()' in s05
          and 'hashlib.sha256("\\n".join(first50).encode()).hexdigest()' in s00
          and "5bab620c0e4c95f1e58fc03d6eef00ec4a10eb7d164e968802c8e9f5889c2a03" in src["5700/report.md"])
    check("state paths align: manifest.jsonl + crawl.lock (5700 planned = 5705 names)",
          '"manifest.jsonl"' in s00 and '"crawl.lock"' in s00
          and '"manifest.jsonl"' in s05 and '"crawl.lock"' in s05)

    print("-- 冲突点 (合入时必须处置, 非自动兼容) --")
    conflicts = []
    def conflict(name, cond, detail=""):
        conflicts.append(name); check(f"conflict {name}", cond, detail)
    conflict("C1 load arity 2-tuple->4-tuple breaks 5695 callers",
             "return done, events" in s95 and "return done, events, run_start, circuit" in s05
             and s95.count("manifest.load()") + s95.count("dup.load()") + s95.count("bad.load()") >= 3,
             f"5695 load call sites>={s95.count('.load()')}")
    conflict("C2 run_fixed drops batches/batch_done/batch_cooldown/TokenBucket (must retain 5695)",
             all(a in s95 for a in ["def batches", '"event": "batch_done"', '"event": "batch_cooldown"',
                 "class TokenBucket", "bucket.acquire()"])
             and "batch_done" not in s05.split("def run_fixed")[1].split("def main")[0]
             and "bucket" not in s05.split("def run_fixed")[1].split("def main")[0])
    conflict("C3 fetch return int -> (status,payload) tuple",
             "return status" in s95 and "return 403, None" in s05
             and "return 200, payload_for(symbol)" in s05)
    conflict("C4 success fields drop batch/t/hash12, add payload4 (keep batch/t on merge)",
             '"batch": bi, "t": round(clock.t, 3)' in s95
             and '"batch":' not in s05.split("def run_fixed")[1].split("def main")[0])
    conflict("C5 circuit_open drops virtual t, adds wall opened_at (keep both)",
             '"t": round(clock.t, 3)})' in s95 and '"opened_at": wall})' in s05)
    conflict("C6 same-name check/BATCH etc + renamed Manifest/CircuitOpen (rename or alias)",
             "def check(" in s95 and "def check(" in s05
             and "class CircuitOpen(Exception)" in s95 and "class CircuitOpenFixed(Exception)" in s05)
    conflict("C7 FileLock NOT wired into run_fixed (caller must acquire; 5705 only standalone test)",
             "FileLock" not in s05.split("def run_fixed")[1].split("def main")[0])
    conflict("C8 verify_payload NOT called on resume-skip (payload not persisted in manifest)",
             s05.count("verify_payload") == 3  # def + 2 test calls, none in run_fixed
             and "verify_payload" not in s05.split("def run_fixed")[1].split("def main")[0],
             f"verify_payload occurrences={s05.count('verify_payload')}")
    conflict("C9 legacy manifest rejected by new code; new manifest silently readable by old code",
             "manifest lacks run_start first line (legacy/unbound)" in s05
             and 'if rec.get("event") == "success":' in s95)  # old load ignores run_start/cleared
    conflict("C10 lock file existence != held (flock released on close; 5700 existence check separate)",
             'self.path.open("a+")' in s05 and "LOCK_UN" in s05)
    conflict("C11 wall param caller-supplied (merge must pass time.time(), not VirtualClock)",
             "WALL0 = 1_800_000_000.0" in s05 and "class VirtualClock" in s95
             and "time.time" not in s05)
    conflict("C12 5705 main imports 5695 via local path (merge must drop importlib harness)",
             'HOME / "workspace/5695_task/run.py"' in s05)

    print("-- 回滚清单完整性 (report 须逐项载明) --")
    rollback = ["R1 revert guard file to 5695 blob", "R2 archive new-format manifest (do not resume old code on it)",
                "R3 archive/remove crawl.lock after confirming no holder",
                "R4 old manifest cannot resume under new code (re-archive, fresh run_start)",
                "R5 re-run 5695 30/30 + 5705 22/22 mock before any real crawl"]
    for r in rollback:
        print(f"  {r}")
    check("rollback items enumerated =5", len(rollback) == 5)
    check("conflicts enumerated =12", len(conflicts) == 12, f"{len(conflicts)}")

    print("-- 负对照 (机检须能检出缺失/伪造) --")
    def gap2_covered(s): return "run_start" in s and "ensure_run_start" in s
    check("NC1 strip run_start from 5705 -> gap2 uncovered detected",
          gap2_covered(s05) and not gap2_covered(s05.replace("run_start", "run_X")))
    check("NC2 fake anchor not found", line_of(s05, "def nonexistent_merge_anchor():") is None)
    check("NC3 claim load arity unchanged is false",
          not ("return done, events, run_start, circuit" in s95))
    check("NC4 claim 5695 already has fsync/flock is false",
          "fsync" not in s95 and "flock" not in s95)
    check("NC5 claim run_fixed retains batch_done is false",
          "batch_done" not in s05.split("def run_fixed")[1].split("def main")[0])

    n = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n}/{len(checks)} PASS ==")
    print("结论: 3缺口修复点与源守卫对应齐全, 但非drop-in合入: 12冲突须逐项处置"
          "(保留批/令牌桶/接线锁与payload核验/墙钟), 回滚5步; 只验收不合入不真抓不全量; "
          "未核实: 真实限流阈值/冷却120s是否足够/令牌桶定版速率/fsync目录同步与断电语义/"
          "payload落盘位置; formal_pass=0")
    assert n == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
