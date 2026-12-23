import csv, hashlib, json, pathlib
home=pathlib.Path.home()
ledger=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(ledger.open()))
sha=hashlib.sha256(ledger.read_bytes()).hexdigest()
tencent=home/"workspace/data-3y/gapfill_work/tencent_20261223.csv"
tlines=sum(1 for _ in tencent.open(errors='ignore')) if tencent.exists() else 0
done=home/"workspace/data-3y/gapfill_work/tencent_20261223_done.txt"
dlines=sum(1 for _ in done.open(errors='ignore')) if done.exists() else 0
log=home/"workspace/goals/goal-4/hidden_files/paper-append-runs/gapfill-20261223.log"
logtext=log.read_text(errors='ignore') if log.exists() else ""
m548=json.loads((home/"workspace/goals/goal-4/hidden_files/disclosure-wiring/manifest_548.json").read_text())
cron_files=[p for p in (home/"workspace/goals/goal-4/crons").rglob("*") if p.is_file()]
writer=[p for p in cron_files if "daily-gap-fill" in p.name][0].read_text(errors='ignore')
checks={
 "ledger_rows_33": len(rows)==33,
 "all_pending_entry": all(r["status"]=="pending_entry" for r in rows),
 "entry_price_blank_all": all(not r["entry_price"] for r in rows),
 "ledger_sha_unchanged": sha.startswith("64e8619729c12ea0"),
 "tencent_grew_vs_7339_56851": tlines>56851,
 "manifest_548_daily_2026-12-23": m548.get("daily")=="2026-12-23",
 "writer_no_settle": "settle" not in writer,
 "writer_no_apply_slot62": "--apply" not in writer and "slot62" not in writer,
 "cron_33_files": len(cron_files)==33,
 "no_632_cron_file": not any("632" in p.name for p in cron_files),
}
print(f"ledger_rows={len(rows)} pending={sum(r['status']=='pending_entry' for r in rows)} entry_filled={sum(bool(r['entry_price']) for r in rows)} sha256={sha}")
print(f"tencent_20261223_lines={tlines} done_lines={dlines} manifest_548_daily={m548.get('daily')}")
print(f"gapfill_log_lines={logtext.count(chr(10))} amount_fillable_in_log={'amount fillable rows in pull: 42500' in logtext} ambiguous_flip_lines={logtext.count('AMBIGUOUS flip')} second_tencent_pull={'tencent pull: 1627 symbols, 1700 done, 1537 todo' in logtext}")
print(f"cron_files={len(cron_files)} writer_settle={'settle' in writer} formal_pass=0")
for k,v in checks.items(): print(k, "PASS" if v else "FAIL")
print(f"checks {sum(checks.values())}/{len(checks)}")
