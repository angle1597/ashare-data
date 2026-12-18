import subprocess,json,os,datetime
# 机制: 6712/6725收口须18:30后实查fetch-daily今日运行与daily_bs资产,延迟不等于失败,403/429停记
helper=os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
def call(*a):
    r=subprocess.run(["python3",helper,*a],capture_output=True,text=True)
    return json.loads(r.stdout)
runs=call("list-runs","angle1597","ashare-data")
print("list-runs status",runs.get("status"))
today=[]
for x in runs["payload"]["workflow_runs"]:
    print(x["name"],x["created_at"],x["status"],x["conclusion"],x["id"],x["event"])
    if x["name"]=="fetch-daily" and x["created_at"]>="2026-12-18T10:30:00Z":
        today.append(x)
print("fetch-daily今日(>=2026-12-18T10:30Z)运行数",len(today))
rel=call("get-release","angle1597","ashare-data","data-latest")
p=rel.get("payload") or rel
print("release",p.get("tag_name"),"updated",p.get("updated_at"))
for a in p.get("assets",[]):
    if a["name"] in ("daily_bs.parquet","meta.csv"):
        print(a["name"],a["size"],a["updated_at"],a.get("digest"))
print("formal_pass=0")
