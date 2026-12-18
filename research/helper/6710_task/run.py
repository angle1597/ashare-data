import subprocess,json
def call(*a):
    out=subprocess.check_output(["python3",__import__("os").path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),*a],text=True)
    return json.loads(out)
rel=call("get-release","angle1597","ashare-data","auction")
print("release_status",rel["status"])
for a in rel["payload"]["assets"]:
    if a["name"]=="aucseries_202612.parquet":
        print("asset",a["name"],a["size"],a["created_at"],a["updated_at"])
runs=call("list-runs","angle1597","ashare-data")
print("runs_status",runs["status"],"total",runs["payload"]["total_count"])
for r in runs["payload"]["workflow_runs"]:
    print("run",r["name"],r["id"],r["created_at"],r["status"],r["conclusion"])
print("baseline_6700 size=1962693 updated=2026-12-18T06:56:32Z close_rows_1218=0")
print("formal_pass=0")
