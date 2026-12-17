import datetime
from pathlib import Path
root=Path.home()/"workspace"
hits=[p for p in root.rglob("*scoreboard*") if p.is_file() and ".hatch-browser" not in str(p) and "__pycache__" not in str(p)]
hits=sorted(hits,key=lambda p:p.stat().st_mtime,reverse=True)
print("now_check_date 2026-12-17 evening; 6120 target edition 2026-12-18 09:00 not yet due")
print("scoreboard_named_files",len(hits))
for p in hits[:6]: print(p.name,datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"))
print("dated_1218",[p.name for p in hits if "1218" in p.name or "20261218" in p.name])
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("latest_collection_exists",latest.exists())
if latest.exists(): print(latest.read_text(encoding="utf-8",errors="replace").strip())
print("verdict: no 2026-12-18 edition on disk (pre-due) -> HOLD, old 2026-12-16 edition banned for picking/exclusion; collect after 2026-12-18 09:00 per 6100 checklist")
print("formal_pass=0")
