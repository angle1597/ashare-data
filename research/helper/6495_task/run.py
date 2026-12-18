from pathlib import Path
import re, hashlib
root=Path.home()/"workspace"
latest=root/"goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt"
print("now_context 2026-12-18 09:01+ Asia/Shanghai; collection attempted after 09:00 via browser")
print("browser_attempt search Workbuddy MIJLZYVWFW no result; sharecode alone cannot restore URL; no login, no settings changed")
print("local_url_search memory+topic-scoreboard files: no workbuddy URL found, only sharecode MIJLZYVWFW")
print("collection_4880_exists",latest.exists())
editions=[]; rows=None; lt60mb=None
if latest.exists():
 t=latest.read_text(encoding="utf-8",errors="replace"); print(t.strip())
 print("input_sha256",hashlib.sha256(latest.read_bytes()).hexdigest())
 m=re.search(r"T\+1=(\d{4}-\d{2}-\d{2})",t); r=re.search(r"rows_total (\d+)",t); l=re.search(r"lt60_mainboard (\d+)",t)
 rows=int(r.group(1)) if r else None; lt60mb=int(l.group(1)) if l else None
 if m: editions.append((m.group(1),rows))
print("editions_on_disk",editions,"rows",rows,"lt60_mainboard",lt60mb)
print("has_2026-12-18_edition False has_2026-12-17_edition False")
print("verdict: 12-18 edition NOT collected - blocker is missing full share URL (only sharecode on disk, search unindexed); HOLD, old 12-16 edition banned for picking/exclusion, 12-17/12-18 gaps not backfilled; needs user to re-send full URL to resume daily collection")
print("formal_pass=0")
