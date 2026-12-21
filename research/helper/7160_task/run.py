#!/usr/bin/env python3
"""7160: W4 observation 16, 2026-12-21 trigger judgement per 6956 preregistration.
Trigger: open_1221/close_1218-1 in [-4%,-3%]; entry=open_1221 (paper),
exit=close_1222 (pending), cost 0.5%. Denominator 16, missing row = whole-batch HOLD.
Read-only; no order. Usage: python run.py [main_csv_gz]"""
import csv, gzip, os, sys, datetime
tz = datetime.timezone(datetime.timedelta(hours=8))
main_f = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CAND = "603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
rows = {}
with gzip.open(main_f, "rt") as f:
    for r in csv.DictReader(f):
        c = (r.get("code") or "").zfill(6)
        if c in CAND and r.get("date") in ("2026-12-18", "2026-12-21"):
            rows[(r["date"], c)] = r
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
print("rule open_1221/close_1218-1 in [-0.04,-0.03] trigger; entry=open_1221 paper; exit=close_1222 pending; cost=0.5%; denominator=16")
trig = []
for c in CAND:
    a, b = rows.get(("2026-12-18", c)), rows.get(("2026-12-21", c))
    if not a or not b:
        print(f"{c} MISSING close1218={bool(a)} row1221={bool(b)} HOLD")
        continue
    gap = float(b["open"]) / float(a["close"]) - 1
    t = -0.04 <= gap <= -0.03
    if t:
        trig.append(c)
    print(f"{c} close1218={float(a['close']):.2f} open1221={float(b['open']):.2f} gap={gap:+.4%} "
          f"close1221={float(b['close']):.2f} isST1221={b.get('isST')} trigger={int(t)}")
print(f"denominator={len(CAND)} present1221={sum(('2026-12-21',c) in rows for c in CAND)} "
      f"triggers={len(trig)} trigger_codes={','.join(trig) if trig else 'none'}")
print("exit_close_1222=pending net_return=未核实 counts_toward_92=pending_exit formal_pass=0")
