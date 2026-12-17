
from pathlib import Path
import re, hashlib
root=Path.home()/"workspace"
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("now_context 2026-12-18 01:20+ Asia/Shanghai; 2026-12-18 edition collectable only after 2026-12-18 09:00")
print("collection_4880_exists",latest.exists())
editions=[]
if latest.exists():
 t=latest.read_text(encoding="utf-8",errors="replace"); print(t.strip())
 print("input_sha256",hashlib.sha256(latest.read_bytes()).hexdigest())
 m=re.search(r"T\+1=(\d{4}-\d{2}-\d{2})",t); r=re.search(r"rows_total (\d+)",t)
 if m: editions.append((m.group(1),int(r.group(1)) if r else None))
for d in ("20261217","20261218","1217","1218"):
 print("dated_named",d,[p.name for p in root.glob(f"*{d}*") if "score" in p.name.lower()])
print("editions_on_disk",editions)
print("verdict: 12-18 edition not yet due, no 12-18 file on disk, 12-17 missing, only 12-16 edition 42 rows lt60_mainboard 26; HOLD, old edition banned for picking and exclusion, gaps not backfilled")
print("formal_pass=0")
