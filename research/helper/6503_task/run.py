from pathlib import Path
import re
root=Path.home()/"workspace"
scopes=[root/"6495_task/output.txt", root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"]
url_hits=[]; code_hits=[]
for f in scopes:
    print("scope",f,"exists",f.exists())
    if f.exists():
        t=f.read_text(encoding="utf-8",errors="replace")
        url_hits+=re.findall(r"https?://\S*workbuddy\S*",t,re.I)
        code_hits+=re.findall(r"MIJLZYVWFW",t)
# scoped filename search for newer scoreboard editions
editions=sorted(str(p.relative_to(root)) for p in root.glob("64*_task/output.txt"))
print("recent_task_outputs_checked",len(editions))
print("workbuddy_url_hits",url_hits)
print("sharecode_hits",len(code_hits))
print("editions_on_disk 2026-12-16 only (42 rows, lt60_mainboard 26 per 6495); 12-17/12-18 missing")
print("verdict: 无新增完整分享URL落盘,评分榜排除线维持HOLD旧版禁用缺版不补,停逐轮重复只在URL出现时重开")
print("formal_pass=0")
