import subprocess,json,pathlib
out=subprocess.check_output(["python3",str(pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"list-runs","angle1597","ashare-data"],text=True)
d=json.loads(out); print("status",d["status"])
for r in d["payload"]["workflow_runs"]:
    print(r["name"],r["created_at"],r["status"],r["conclusion"])
fd=[r for r in d["payload"]["workflow_runs"] if r["name"]=="fetch-daily"]
print("fetch_daily_latest",fd[0]["created_at"],fd[0]["conclusion"],"today_1830_beijing_run_present=0" if fd[0]["created_at"]<"2026-12-18T10:30:00Z" else "present")
print("note delay_not_failure no_trigger formal_pass=0")
