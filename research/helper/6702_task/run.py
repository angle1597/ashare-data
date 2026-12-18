#!/usr/bin/env python3
"""HELPER 6702 diagnosis: daily 16:30 crawl not yet landed locally.
Read-only: PAT list-runs + local data-3y mtime/gap/log/process. No cron change.
403/429 -> stop and record (none seen)."""
import json, os, subprocess, time
from datetime import datetime, timezone, timedelta
CST = timezone(timedelta(hours=8))
def cst(ts): return datetime.fromtimestamp(ts, CST).strftime("%Y-%m-%d %H:%M:%S CST")
print("now", datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST"), "formal_pass=0")

# 1) GitHub fetch-daily (distinct from local 16:30 Sina increment)
p = subprocess.run(["python3", os.path.expanduser(
    "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),
    "list-runs", "angle1597", "ashare-data"], capture_output=True, text=True)
print("PAT list-runs rc", p.returncode)
if p.returncode == 0:
    d = json.loads(p.stdout); print("PAT status", d.get("status"))
    if d.get("status") in (403, 429):
        print("STOP 403/429 recorded, no retry")
    for r in d["payload"]["workflow_runs"]:
        print(" run", r["name"], r["id"], r["event"], r["status"], r["conclusion"],
              r["created_at"], "->", r["updated_at"])
else:
    print("PAT error", p.stderr[:500])

# 2) local files
base = os.path.expanduser("~/workspace/data-3y")
for f in ["ashare_mainboard_daily_20231212_20261211.csv.gz", "manifest.md",
          "gap_20261218.csv", "gap_20261218_done.txt", "gap_20261218_failures.txt",
          "gap_20261217.csv"]:
    fp = os.path.join(base, f)
    if os.path.exists(fp):
        st = os.stat(fp)
        n = sum(1 for _ in open(fp, errors="ignore")) if f.endswith((".csv", ".txt")) else "-"
        print(f"local {f} size={st.st_size} mtime={cst(st.st_mtime)} lines={n}")
    else:
        print(f"local {f} MISSING")
print("bak-20261217 exists:",
      os.path.exists(os.path.join(base, "ashare_mainboard_daily_20231212_20261211.csv.gz.bak-20261217")))

# 3) increment script/log/process
log = os.path.expanduser("~/workspace/goals/goal/hidden_files/daily-increment-2026-12-18.log")
print("--- log tail ---"); print("\n".join(open(log).read().splitlines()[-3:]))
ps = subprocess.run(["bash", "-c", "ps aux | grep daily_increment_20261218 | grep -v grep"],
                    capture_output=True, text=True)
print("--- process ---"); print(ps.stdout.strip() or "NOT RUNNING")
for f in ["daily_increment_20261218.py", "append_daily_20261218.py"]:
    fp = os.path.expanduser(f"~/workspace/goals/goal/hidden_files/{f}")
    print(f, "exists", os.path.exists(fp),
          "mtime", cst(os.stat(fp).st_mtime) if os.path.exists(fp) else "-")
print("fetch-daily.yml schedule: cron 30 10 UTC = 18:30 CST (local clone, unverified vs remote)")
print("diagnosis: local increment in-progress, append not started; isST blank by design")
