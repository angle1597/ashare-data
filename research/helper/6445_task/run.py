from pathlib import Path
import re, hashlib, os
root=Path.home()/"workspace"
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("now_context 2026-12-18 07:07+ Asia/Shanghai; 2026-12-18 edition collectable only after 2026-12-18 09:00")
print("collection_4880_exists",latest.exists())
editions=[]; rows=None; lt60mb=None
if latest.exists():
 t=latest.read_text(encoding="utf-8",errors="replace"); print(t.strip())
 print("input_sha256",hashlib.sha256(latest.read_bytes()).hexdigest())
 m=re.search(r"T\+1=(\d{4}-\d{2}-\d{2})",t); r=re.search(r"rows_total (\d+)",t); l=re.search(r"lt60_mainboard (\d+)",t)
 rows=int(r.group(1)) if r else None; lt60mb=int(l.group(1)) if l else None
 if m: editions.append((m.group(1),rows))
# scoped filename search: goal hidden_files (depth<=3) + workspace root files
hits=[]
for dirpath,dirnames,filenames in os.walk(root/"goals/goal-4/hidden_files"):
 depth=len(Path(dirpath).relative_to(root/"goals/goal-4/hidden_files").parts)
 if depth>=3: dirnames[:]=[]
 for fn in filenames:
  if "score" in fn.lower() and any(d in fn for d in ("20261217","20261218","1217","1218")):
   hits.append(str((Path(dirpath)/fn).relative_to(root)))
for fn in os.listdir(root):
 if "score" in fn.lower() and any(d in fn for d in ("20261217","20261218","1217","1218")): hits.append(fn)
print("dated_score_named_scoped",sorted(hits))
print("editions_on_disk",editions)
has1218=any("1218" in h for h in hits) or any(e[0]=="2026-12-18" for e in editions)
has1217=any("1217" in h for h in hits) or any(e[0]=="2026-12-17" for e in editions)
print("has_2026-12-18_edition",has1218,"has_2026-12-17_edition",has1217)
if not has1218:
 print(f"verdict: 12-18 edition not yet due (before 09:00), no 12-18 file on disk, 12-17 {'present' if has1217 else 'missing'}, only editions_on_disk={editions} rows={rows} lt60_mainboard={lt60mb}; HOLD, old edition banned for picking and exclusion, gaps not backfilled")
else:
 print("verdict: 12-18 dated file found, needs row/lt60 reconciliation before use; HOLD until reconciled")
print("formal_pass=0")
