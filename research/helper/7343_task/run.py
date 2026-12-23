import csv, hashlib, json, pathlib, collections
home=pathlib.Path.home(); base=home/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"; rows=list(csv.DictReader(ledger.open()))
sha=hashlib.sha256(ledger.read_bytes()).hexdigest()
by=collections.Counter(r["signal_date"] for r in rows)
selected={}
for d in sorted(by):
    codes=[r["code"] for r in rows if r["signal_date"]==d]
    selected[d]=sorted(codes,key=lambda c:hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())[:8]
slots=sum(len(v) for v in selected.values()); distinct=len({c for v in selected.values() for c in v})
f62=(base/"paper-append-runs/formal62-20261223.log").read_text(errors="ignore")
a632=(base/"paper-append-runs/ann632-20261223.log").read_text(errors="ignore")
shadow=(base/"paper-append-runs/shadow-20261223.log").read_text(errors="ignore")
plog=(base/"paper-append-log.md").read_text(errors="ignore")
m548=json.loads((base/"disclosure-wiring/manifest_548.json").read_text())
cron=[p for p in (home/"workspace/goals/goal-4/crons").rglob("*") if p.is_file()]
writer=[p for p in cron if "daily-gap-fill" in p.name][0].read_text(errors="ignore")
checks={
 "ledger_50_18_15_17": len(rows)==50 and by=={"2026-12-21":18,"2026-12-22":15,"2026-12-23":17},
 "all_pending_entry_blank": all(r["status"]=="pending_entry" and not r["entry_price"] and not r["exit_price"] for r in rows),
 "selected_24_distinct17_days3": slots==24 and distinct==17 and len(selected)==3,
 "selected_1223_matches_log": selected["2026-12-23"]==["603125","001336","603937","603798","603655","001231","002295","002188"],
 "formal62_log_17_total50": "candidates=17" in f62 and "new_legs=17 total_after=50" in f62,
 "ann632_formal0": "formal_leg_candidates(>=2026-12-21)=0" in a632,
 "shadow_87_separate": '"legs_added": 17' in shadow and '"legs_total": 87' in shadow and '"formal_legs_touched": 0' in shadow,
 "paper_log_1223_line": "- 2026-12-23 |" in plog and "入选槽累计24" in plog,
 "manifest_548_daily_2026-12-23": m548.get("daily")=="2026-12-23",
 "writer_no_settle_apply_slot62": "settle" not in writer and "--apply" not in writer and "slot62" not in writer,
 "cron_33_no_632": len(cron)==33 and not any("632" in p.name for p in cron),
}
print(f"ledger_rows={len(rows)} by_date={dict(sorted(by.items()))} pending={sum(r['status']=='pending_entry' for r in rows)} entry_filled={sum(bool(r['entry_price']) for r in rows)} sha256={sha}")
print(f"selected={selected} slots={slots} distinct={distinct} signal_days={len(selected)} closed=0")
print(f"manifest_548_daily={m548.get('daily')} cron_files={len(cron)} writer_settle={'settle' in writer} formal_pass=0")
for k,v in checks.items(): print(k,"PASS" if v else "FAIL")
print(f"checks {sum(checks.values())}/{len(checks)}")
