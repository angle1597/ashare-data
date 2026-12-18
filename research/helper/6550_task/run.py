#!/usr/bin/env python3
"""6550: diagnose crawl-auction zero runs today. Read-only via gh_pat helper."""
import json, subprocess, pathlib, datetime
H=str(pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
def call(*a): return json.loads(subprocess.check_output(["python3",H,*a]))
wf=call("get-file","angle1597","ashare-data",".github/workflows/crawl-auction.yml")["content"]
crons=[l.strip() for l in wf.splitlines() if "cron:" in l]
runs=call("list-runs","angle1597","ashare-data")["payload"]["workflow_runs"]
print("crons:",crons)
for r in runs: print(r["name"],r["id"],r["event"],r["conclusion"],r["created_at"])
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")
print("today_beijing",today,"runs_today_in_latest5",sum(r["created_at"][:10]==today for r in runs))
print("note=UTC01:30=Beijing09:30; compare created_at vs schedule to measure delay")
print("formal_pass=0")
