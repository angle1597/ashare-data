#!/usr/bin/env python3
"""5062: 62 seed0 ledger yearly hit/loss comparison (entry-year grouping).
Reads ledger_62_seed0.csv (5017 export, copied locally). Closed trades only.
Hit = net_r_05 > 0, loss = net_r_05 < 0. Weekly t: ISO entry week,
week-mean net -> one-sample t (overlapping holds, descriptive only).
"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CANDS = [os.path.join(HERE, "ledger_62_seed0.csv"),
         os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv")]
path = next((p for p in CANDS if os.path.exists(p)), None)
if not path:
    print("HOLD: ledger_62_seed0.csv not found in", CANDS); raise SystemExit(2)
print("ledger:", path)

rows = list(csv.DictReader(open(path)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
print(f"rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")

def stats(rs, label):
    net = [float(r["net_r_05"]) for r in rs]
    gross = [float(r["gross_r"]) for r in rs]
    hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    zeros = len(net) - len(hits) - len(losses)
    weeks = defaultdict(list)
    for r, x in zip(rs, net):
        d = date.fromisoformat(r["entry_date"]); iso = d.isocalendar()
        weeks[(iso[0], iso[1])].append(x)
    wm = [st.mean(v) for v in weeks.values()]
    wt = st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm))) if len(wm) > 1 and st.stdev(wm) > 0 else float("nan")
    pf = sum(hits) / abs(sum(losses)) if losses else float("nan")
    print(f"{label}: n={len(net)} hit={len(hits)} loss={len(losses)} zero={zeros} "
          f"winrate={len(hits)/len(net):.4f} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"gross_mean={st.mean(gross):+.6f} avg_hit={st.mean(hits) if hits else float('nan'):+.6f} "
          f"avg_loss={st.mean(losses) if losses else float('nan'):+.6f} "
          f"payoff={abs(st.mean(hits)/st.mean(losses)) if hits and losses else float('nan'):.4f} "
          f"profit_factor={pf:.4f} net_sum={sum(net):+.4f} hit_sum={sum(hits):+.4f} loss_sum={sum(losses):+.4f} "
          f"weeks={len(wm)} week_mean={st.mean(wm):+.6f} week_t={wt:+.4f} "
          f"ge10pct={sum(1 for x in net if x>=0.10)} le-10pct={sum(1 for x in net if x<=-0.10)}")
    return net

print("\n== entry-year ==")
by_year = defaultdict(list)
for r in closed: by_year[int(r["entry_date"][:4])].append(r)
for y in sorted(by_year): stats(by_year[y], str(y))

print("\n== segments (entry-year) ==")
stats([r for r in closed if int(r["entry_date"][:4]) <= 2023], "2021-23")
stats([r for r in closed if int(r["entry_date"][:4]) >= 2024], "2024-26")
stats([r for r in closed if int(r["entry_date"][:4]) <= 2025], "2021-25")
stats(closed, "ALL")

print("\n== exit-year sensitivity ==")
by_exit = defaultdict(list)
for r in closed: by_exit[int(r["exit_date"][:4])].append(r)
for y in sorted(by_exit): stats(by_exit[y], f"exit{y}")

# reconciliation vs 5017
net = [float(r["net_r_05"]) for r in closed]
print(f"\nreconcile: closed={len(closed)} net_mean={st.mean(net):.6f} net_med={st.median(net):.6f} "
      f"win={sum(1 for x in net if x>0)/len(net):.4f} (5017: 913 / 0.009518 / -0.000246 / 0.4984)")
print("entry_range:", min(r["entry_date"] for r in closed), max(r["entry_date"] for r in closed),
      "exit_max:", max(r["exit_date"] for r in closed),
      "uniq_codes:", len({r['code'] for r in closed}))
