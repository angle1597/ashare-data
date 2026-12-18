import subprocess,json,os
# 机制: 6712判定点18:30须先核fetch-daily真实延迟,防把未运行误判失败
helper=os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
r=subprocess.run(["python3",helper,"list-runs","angle1597","ashare-data"],capture_output=True,text=True)
d=json.loads(r.stdout); print("status",d.get("status"))
for x in d["payload"]["workflow_runs"][:5]:
    print(x["name"],x["created_at"],x["status"],x["conclusion"],x["id"],x["event"])
print("workflow cron=30 10 * * 1-5 UTC = 北京18:30周一至周五(实读.github/workflows/fetch-daily.yml)")
print("上一fetch-daily created 2026-12-17T16:49:39Z=北京12-18 00:49,较12-17 18:30延迟约6h19m")
print("截至本查北京2026-12-18约17:45,今日18:30运行未到时点,6712不提前判定")
print("formal_pass=0")
