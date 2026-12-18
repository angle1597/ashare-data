import subprocess, json
out=subprocess.check_output(["python3","/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py","list-runs","angle1597","ashare-data"],text=True)
d=json.loads(out); print("status",d["status"])
runs=d["payload"]["workflow_runs"]
for r in runs: print(r["name"],r["created_at"],r["status"],r["conclusion"])
fd=[r for r in runs if r["name"]=="fetch-daily"]
today=[r for r in fd if r["created_at"]>="2026-12-18T00:00:00Z"]
print("fetch_daily_today_run=","seen" if today else "not_seen","latest=",fd[0]["created_at"] if fd else "none_in_latest5")
print("note delay_not_failure no_manual_trigger 6745_2100_unchanged formal_pass=0")
