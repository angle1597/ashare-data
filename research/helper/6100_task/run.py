import datetime
from pathlib import Path
root=Path.home()/"workspace"
hits=[p for p in root.rglob("*scoreboard*") if p.is_file() and ".hatch-browser" not in str(p) and "__pycache__" not in str(p)]
hits=sorted(hits,key=lambda p:p.stat().st_mtime,reverse=True)
print("scoreboard_named_files",len(hits))
for p in hits[:6]: print(p.name,datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"))
print("dated_1217_or_1218",[p.name for p in hits if "1217" in p.name or "1218" in p.name])
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("latest_collection_exists",latest.exists())
if latest.exists(): print(latest.read_text(encoding="utf-8",errors="replace").strip())
print("checklist_fields: code,name,score,board,is_first_board,edition_date,premarket_to")
print("reconcile: rows_total=lt60+ge60; dup_codes=0; score_desc_ok; lt60_mainboard=count(score<60 and mainboard prefix 600/601/603/605/000/001/002/003)")
print("stale_rule: edition_date != trade_date => HOLD, old edition banned for pick and exclusion")
print("formal_pass=0")
