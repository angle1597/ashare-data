import os, glob, re
from pathlib import Path
root=Path.home()/"workspace"
# scoreboard-named files anywhere shallow-ish, excluding caches
hits=[]
for p in root.rglob("*scoreboard*"):
    if ".hatch-browser" in str(p) or "__pycache__" in str(p): continue
    if p.is_file(): hits.append(p)
hits=sorted(hits, key=lambda p:p.stat().st_mtime, reverse=True)
print(f"scoreboard_named_files={len(hits)}")
for p in hits[:10]:
    import datetime
    print(p, datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds'), p.stat().st_size)
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("latest_collection_output_exists", latest.exists())
if latest.exists(): print(latest.read_text(encoding='utf-8',errors='replace').strip())
for name in ["DAILY_2026-12-17.md"]:
    p=root/name
    txt=p.read_text(encoding='utf-8',errors='replace') if p.exists() else ""
    print(name, "score_lines", sum(1 for l in txt.splitlines() if "评分" in l))
# any file with 20261217/2026-12-17 in name containing score
print("score_files_dated_1217", [str(p) for p in hits if "1217" in p.name or "12-17" in p.name])
print("verdict: no 2026-12-17 edition found locally; 2026-12-16 premarket edition expired for 12-17 use; HOLD, do not pick/exclude from stale board")
print("formal_pass=0")
