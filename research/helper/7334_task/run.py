#!/usr/bin/env python3
"""7334 gate check: read-only, no ledger/EM writes. 17:40 job in progress check."""
import csv, collections, hashlib, pathlib, re, json
home=pathlib.Path.home()
ledger=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
sha=hashlib.sha256(ledger.read_bytes()).hexdigest()
gap=home/"workspace/data-3y/gap_20261223.csv"
gap_lines=sum(1 for _ in open(gap)) if gap.exists() else 0
manifest=(home/"workspace/data-3y/manifest.md").read_text(errors="replace")
latest="2026-12-23" if "增量记录 2026-12-23" in manifest else "2026-12-22"
crons=list((home/"workspace/goals/goal-4/crons").rglob("*.md"))
writer=[p for p in crons if p.name.startswith("daily-gap-fill")][0].read_text(errors="replace")
todo=(home/"workspace/goals/goal-4/hidden_files/helper-1747-1223/HELPER_TODO.md").read_text(errors="replace").splitlines()
unchecked=[int(re.match(r"^(\d+)\.",l).group(1)) for l in todo if re.match(r"^\d+\.",l) and "✅" not in l]
log=(home/"workspace/goals/goal-4/hidden_files/paper-append-runs/gapfill-20261223.log").read_text(errors="replace")
m548=json.loads((home/"workspace/goals/goal-4/hidden_files/disclosure-wiring/manifest_548.json").read_text())
tencent=home/"workspace/data-3y/gapfill_work/tencent_20261223.csv"
t_lines=sum(1 for _ in open(tencent)) if tencent.exists() else 0
checks=[
 ("ledger_rows_33", len(rows)==33),
 ("all_pending_entry", all(r["status"]=="pending_entry" for r in rows)),
 ("entry_price_filled_0", sum(1 for r in rows if r["entry_price"].strip())==0),
 ("ledger_sha_unchanged", sha.startswith("64e8619729c12ea0")),
 ("writer_no_settle_apply_slot62", all(k not in writer for k in ("settle","--apply","slot62"))),
 ("cron_files_33_no_632_timer", len(crons)==33 and not any("632" in p.name for p in crons)),
 ("unchecked_11_old", unchecked==[3,5,17,39,41,51,92,94,96,99,100]),
 ("daily_appended_20261223", gap_lines==3187 and latest=="2026-12-23" and "2,338,751" in manifest),
 ("gapfill_1740_started_tencent_pull", "tencent pull: 3237 symbols" in log and "isST fillable 3186 / 3186" in log),
 ("manifest548_daily_20261223", m548.get("daily")=="2026-12-23"),
]
for name,ok in checks: print(f"{name}={'PASS' if ok else 'FAIL'}")
print(f"ledger_rows={len(rows)} status={dict(collections.Counter(r['status'] for r in rows))} sha256={sha}")
print(f"gap_20261223_lines={gap_lines} manifest_latest_close={latest} tencent_lines={t_lines}")
print(f"cron_files={len(crons)} unchecked={unchecked} manifest548_daily={m548.get('daily')} updated_at={m548.get('updated_at')}")
print(f"acceptance={sum(ok for _,ok in checks)}/{len(checks)} formal_pass=0")
