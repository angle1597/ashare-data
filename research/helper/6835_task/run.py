import subprocess,json
out=subprocess.check_output(["python3","/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py","list-runs","angle1597","ashare-data"],text=True)
d=json.loads(out); print("status",d["status"],"total_count",d["payload"]["total_count"])
for r in d["payload"]["workflow_runs"]:
 print(r["name"],r["created_at"],r["status"],r["conclusion"],r["id"])
fd=[r for r in d["payload"]["workflow_runs"] if r["name"]=="fetch-daily"]
print("fetch_daily_latest",fd[0]["created_at"] if fd else None, fd[0]["conclusion"] if fd else None)
print("today_2026-12-18_fetch_daily_present", any(r["created_at"].startswith("2026-12-18") for r in fd))
print("note delay_not_failure no_manual_trigger 6712_6725_not_checked formal_pass=0")
