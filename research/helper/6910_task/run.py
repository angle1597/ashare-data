import subprocess,json,pathlib
out=subprocess.check_output(["python3",str(pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"list-runs","angle1597","ashare-data"],text=True)
d=json.loads(out); print("status",d["status"])
for r in d["payload"]["workflow_runs"]:
    print(r["name"],r["created_at"],r["status"],r["conclusion"],r["id"])
