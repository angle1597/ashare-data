#!/usr/bin/env python3
"""7283: merge WRITER_BODY_V4 (7281) + WRITER_PATCH_V5 locked paths (7282)
into one paste-ready WRITER_BODY_V5.md; verify no stale path remains,
every referenced script exists/compiles, settle dry-run on real ledger
(read-only) still changed_rows=18 and ledger sha unchanged."""
import hashlib, os, py_compile, re, subprocess, sys

H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
OUT = os.path.dirname(os.path.abspath(__file__))
V4 = open(f"{H}/helper-0357-1223/7281_task/WRITER_BODY_V4.md", encoding="utf-8").read()

REPL = [
 ("helper-0327-1223/7278_task/formal_append_v2.py",
  "helper-0407-1223/7282_task/formal_append_v3.py", 1),
 ("helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py",
  "helper-0407-1223/7282_task/formal_append_548_632_v4.py", 1),
 ("helper-0337-1223/7279_task/settle_all_v3.py",
  "helper-0407-1223/7282_task/settle_all_v4.py", 2),
]
checks = []
def ck(name, ok, detail=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, detail)

body = V4
for old, new, n in REPL:
    ck(f"replace_{new.split('/')[-1]}_count{n}", body.count(old) == n, f"found={body.count(old)}")
    body = body.replace(old, new)

# runner command gains locked --append (7282 V5: default is old unlocked v3)
runner_old = "funnel632_provisional.py --apply"
runner_new = ("funnel632_provisional.py --append /home/hatch/workspace/goals/goal-4/"
              "hidden_files/helper-0407-1223/7282_task/formal_append_548_632_v4.py --apply")
ck("runner_cmd_once", body.count(runner_old) == 1)
body = body.replace(runner_old, runner_new)

body = body.replace("写者正文 V4 全文（7281，可整段粘贴替换）",
                    "写者正文 V5 全文（7283 合并定版，可整段粘贴替换）")
body = body.replace("2026-12-23 03:57 核验，17:40 写者现行定义仍是 2026-12-20 旧版",
                    "2026-12-23 05:07 复核，17:40 写者现行定义仍是 2026-12-20 旧版")
body = body.replace("（2026-12-23 V4：并入 7278/7279/7280\n入账守卫与结算步；",
                    "（2026-12-23 V5：并入 7278/7279/7280\n入账守卫与结算步 + 7282 flock 加锁三写者；")
body = body.replace("2. 正式账入账+结算（7280 V4 唯一命令清单",
                    "2. 正式账入账+结算（7283 V5 唯一命令清单")
# header note: V4+V5 manual merge no longer needed
body = body.replace("本文件为完整替换正文，调度侧粘贴时只换 body，id/时刻/owner 不变。",
                    "本文件已合并 7281 V4 全文与 7282 V5 加锁路径，调度侧整段粘贴\n只换 body（id/时刻/owner 不变），不得再手工拼 V4+V5。")

for stale in ["formal_append_v2.py", "formal_append_548_632_v3.py", "settle_all_v3.py"]:
    ck(f"no_stale_{stale}", stale not in body)

paths = sorted(set(re.findall(r"/home/hatch/workspace/[^\s`）]+?\.py", body)))
print("referenced_scripts=", len(paths))
for p in paths:
    ok = os.path.exists(p)
    if ok:
        try: py_compile.compile(p, doraise=True)
        except Exception as e: ok = False; print("compile_err", p, e)
    ck("exists_compile_" + os.path.basename(p), ok, p)

with open(f"{OUT}/WRITER_BODY_V5.md", "w", encoding="utf-8") as f:
    f.write(body)
ck("v5_written", os.path.getsize(f"{OUT}/WRITER_BODY_V5.md") > 1000)

ledger = f"{H}/paper-formal/formal_ledger.csv"
sha0 = hashlib.sha256(open(ledger, "rb").read()).hexdigest()
rows = sum(1 for _ in open(ledger, encoding="utf-8")) - 1
r = subprocess.run([sys.executable, f"{H}/helper-0407-1223/7282_task/settle_all_v4.py"],
                   capture_output=True, text=True, timeout=300)
print(r.stdout.strip()); print(r.stderr.strip()[-500:])
sha1 = hashlib.sha256(open(ledger, "rb").read()).hexdigest()
ck("ledger_rows33", rows == 33, f"rows={rows}")
ck("settle_dryrun_changed18", "changed_rows=18" in r.stdout)
ck("ledger_sha_unchanged", sha0 == sha1, sha0[:12])

npass = sum(1 for _, ok in checks if ok)
print(f"RESULT {npass}/{len(checks)} formal_pass=0")
sys.exit(0 if npass == len(checks) else 1)
