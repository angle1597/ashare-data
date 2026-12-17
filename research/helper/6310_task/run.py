from pathlib import Path
import re, hashlib
root=Path.home()/"workspace"
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("now_context 2026-12-18 02:42+ Asia/Shanghai; 2026-12-18 edition collectable only after 2026-12-18 09:00")
print("collection_4880_exists",latest.exists())
editions=[]; rows=None; lt60mb=None
if latest.exists():
 t=latest.read_text(encoding="utf-8",errors="replace"); print(t.strip())
 print("input_sha256",hashlib.sha256(latest.read_bytes()).hexdigest())
 m=re.search(r"T\+1=(\d{4}-\d{2}-\d{2})",t); r=re.search(r"rows_total (\d+)",t); l=re.search(r"lt60_mainboard (\d+)",t)
 rows=int(r.group(1)) if r else None; lt60mb=int(l.group(1)) if l else None
 if m: editions.append((m.group(1),rows))
found={}
for d in ("20261217","20261218","1217","1218"):
 hits=sorted({str(p.relative_to(root)) for p in root.rglob(f"*{d}*") if "score" in p.name.lower() and p.is_file()})
 found[d]=hits; print("dated_named",d,hits)
print("editions_on_disk",editions)
has1218=bool(found["20261218"] or found["1218"]) or any(e[0]=="2026-12-18" for e in editions)
has1217=bool(found["20261217"] or found["1217"]) or any(e[0]=="2026-12-17" for e in editions)
print("has_2026-12-18_edition",has1218,"has_2026-12-17_edition",has1217)
if not has1218:
 print(f"verdict: 12-18 edition not yet due (before 09:00), no 12-18 file on disk, 12-17 {'present' if has1217 else 'missing'}, only editions_on_disk={editions} rows={rows} lt60_mainboard={lt60mb}; HOLD, old edition banned for picking and exclusion, gaps not backfilled")
else:
 print("verdict: 12-18 dated file found, needs row/lt60 reconciliation before use; HOLD until reconciled")
print("formal_pass=0")
