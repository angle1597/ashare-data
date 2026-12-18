
from pathlib import Path
import json
root=Path.home()/"workspace"
for f in sorted(root.glob("goals/goal-4/hidden_files/helper-0907-1218/auction_2026-12-*.json")):
    d=json.loads(f.read_text()); print(f.name,"snapshot_time",d.get("snapshot_time"),"test_mode",d.get("test_mode"),"note",d.get("note"))
print("repo .github/workflows/crawl-auction.yml (PAT API 2026-12-18): cron '30 1 * * 1-5' = Beijing 09:30 main run; cron '30 8 * * 1-5' = Beijing 16:30 backfill")
print("repo crawl/auction.py: eltdx opening_match_history = 09:25 formal match fetched retrospectively, publishes Release 'auction' auc_YYYYMM.parquet + aucseries; updated_at 2026-12-17T15:24:11Z")
print("diagnosis: 15:36 files are research/data/auction/auction_YYYY-MM-DD.json, a different collector stamping snapshot_time at collection moment; run/dispatch at 15:36 => volume is intraday cumulative, not auction (its own note says so). Producing script/workflow for that path: unverified in repo listing checked")
print("fix_list_minimal: 1) point item96 judge to Release auc_202612.parquet 09:25 formal match (backfillable, no 09:25 attendance needed); 2) if keeping research collector, schedule 09:26-09:30 Beijing and reject snapshot_time>09:31 as non-auction; 3) stamp source+trigger event in json; 4) do not count 12-14/16 15:36 files")
print("verdict: crawl-auction本身09:30/16:30双跑且可回溯09:25撮合,15:36系另一采集器迟跑打戳,96项改指Release auc文件最小修复,不改工作流")
print("formal_pass=0")
