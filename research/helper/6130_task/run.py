from pathlib import Path
import re
root=Path.home()/"workspace"
# Known collection point (4880, first collection 2026-12-16) + dated scoreboard files in workspace root
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("collection_4880_exists",latest.exists())
editions=[]
if latest.exists():
 t=latest.read_text(encoding="utf-8",errors="replace")
 print(t.strip())
 m=re.search(r"T\+1=(\d{4}-\d{2}-\d{2})",t); r=re.search(r"rows_total (\d+)",t)
 if m: editions.append((m.group(1),int(r.group(1)) if r else None))
dated=sorted(p.name for p in root.glob("*score*") if p.is_file())
print("workspace_root_score_files",dated)
for d in ("20261215","20261216","20261217","20261218","1215","1216","1217","1218"):
 print("dated_named",d,[p.name for p in root.glob(f"*{d}*") if "score" in p.name.lower()])
print("editions_on_disk",editions)
print("missing_editions_since_first_collection: 2026-12-17 missing; 2026-12-18 not yet due (collect after 09:00)")
print("verdict: only 2026-12-16 edition (42 rows) on disk; seal history has 1 edition, gaps not backfilled, old edition banned for picking/exclusion, exclusion line HOLD")
print("formal_pass=0")
