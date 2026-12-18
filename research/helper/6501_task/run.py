from pathlib import Path
import json
root=Path.home()/"workspace"
files=sorted(root.glob("goals/goal-4/hidden_files/helper-0907-1218/auction_2026-12-*.json"))
real=[]; excluded=[]
for f in files:
    d=json.loads(f.read_text())
    print(f.name,"date",d.get("date"),"snapshot_time",d.get("snapshot_time"),"rows_main_board",d.get("rows_main_board"))
    if str(d.get("snapshot_time","")).startswith("09:25"):
        real.append(d.get("date"))
    else:
        excluded.append((d.get("date"),d.get("snapshot_time")))
print("repo_listing research/data/auction: auction_2026-12-14/16 json+parquet only (PAT API 2026-12-18 09:0x), no 12-15/17/18 file")
print("real_0925_snapshot_days",len(set(real)),sorted(set(real)))
print("excluded_non_0925",excluded)
print("judge_threshold 20 remaining",20-len(set(real)))
print("verdict: 96项真实09:25快照0/20,12-14/16为15:36快照不计,距满20差20,成本实测不可判")
print("formal_pass=0")
