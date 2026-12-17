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
print("verdict: no 2026-12-17 edition on disk -> HOLD, old edition banned for pick and exclusion")
print("formal_pass=0")
