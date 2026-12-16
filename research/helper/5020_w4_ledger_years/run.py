#!/usr/bin/env python3
"""5020 W4 ledger yearly / 2026-segment audit (continuation of 5012).
Input: ledger_W4_events.csv pulled via PAT from
research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv
r = gross event return (5012: engine event layer is gross).
net@cost = r - cost. Weekly t: ISO-week mean of net, t = mean/(sd/sqrt(nweeks)).
No re-screening, no revival claim. formal_pass=0.
"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "ledger_W4_events.csv"))))
for x in rows:
    x["r"] = float(x["r"]); x["yr"] = int(x["yr"])
    x["net"] = x["r"] - 0.005
    y, m, d = map(int, x["entry_date"].split("-"))
    iso = date(y, m, d).isocalendar()
    x["week"] = (iso[0], iso[1])
rows.sort(key=lambda x: x["entry_date"])
print(f"funnel: ledger rows={len(rows)} days={len(set(x['entry_date'] for x in rows))} "
      f"range={rows[0]['entry_date']}..{rows[-1]['entry_date']} lot0_rows(f=0)={sum(1 for x in rows if float(x['f'])==0)}")

def weekly_t(sub):
    wk = defaultdict(list)
    for x in sub: wk[x["week"]].append(x["net"])
    means = [sum(v)/len(v) for v in wk.values()]
    if len(means) < 2: return len(means), float("nan"), float("nan")
    mu, sd = st.mean(means), st.stdev(means)
    return len(means), mu, (mu/(sd/math.sqrt(len(means))) if sd else float("nan"))

def seg(name, sub):
    if not sub:
        print(f"{name}: n=0"); return
    nets = [x["net"] for x in sub]
    nw, wmu, wt = weekly_t(sub)
    comp = math.prod(1+x for x in nets)
    print(f"{name}: n={len(sub)} days={len(set(x['entry_date'] for x in sub))} "
          f"gross_mean={st.mean([x['r'] for x in sub]):+.4%} net_mean@0.5%={st.mean(nets):+.4%} "
          f"net_median={st.median(nets):+.4%} win_net={sum(1 for x in nets if x>0)/len(nets):.3f} "
          f"weeks={nw} week_mean={wmu:+.4%} week_t={wt:.2f} event_compound_diag={comp:.4f}")

print("\n== yearly ==")
for yr in range(2021, 2027):
    seg(str(yr), [x for x in rows if x["yr"] == yr])
print("\n== segments ==")
seg("2021-23", [x for x in rows if x["yr"] <= 2023])
seg("2024-26", [x for x in rows if x["yr"] >= 2024])
seg("2024-25", [x for x in rows if 2024 <= x["yr"] <= 2025])
seg("2026only", [x for x in rows if x["yr"] == 2026])
seg("ALL", rows)

# cost columns at event level + sequential-compound diagnostic drawdown
print("\n== cost columns (event net mean / sequential compound diag) ==")
for c in (0.0025, 0.005, 0.01):
    nets = [x["r"]-c for x in rows]
    print(f"cost {c:.2%}: net_mean={st.mean(nets):+.4%} compound_diag={math.prod(1+x for x in nets):.4f}")
eq, peak, mdd = 1.0, 1.0, 0.0
for x in rows:
    eq *= 1+x["net"]; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
print(f"sequential event-compound diag @0.5%: final={eq:.4f} maxDD={mdd:.2%} (NOT basket terminal; overlaps/lot ignored)")

# decay concentration: share of total net sum by period
tot = sum(x["net"] for x in rows)
for name, sub in [("2021-23", [x for x in rows if x["yr"]<=2023]),
                  ("2024-25", [x for x in rows if 2024<=x["yr"]<=2025]),
                  ("2026", [x for x in rows if x["yr"]==2026])]:
    print(f"net-sum share {name}: {sum(x['net'] for x in sub):+.4f} / total {tot:+.4f} = {sum(x['net'] for x in sub)/tot:.1%}  n_share={len(sub)/len(rows):.1%}")

print("\n== 5012 basket aggregates (reference constants, ledger-reconciled there) ==")
print("terminal median/p10/p90 @0.5% = 3.7996/2.8857/4.7324; cost medians 0.25/0.5/1% = 5.3617/3.7996/1.9034")
print("two-seg basket 2021-23/2024-26 = 2.6825/1.3892; random control median=0.6756 (diff t unverified)")
print("rolling OOS @0.5% terminal=0.7375 (prior HELPER robustness, cited in MEMORY; not recomputed here)")
print("formal_pass=0  W4 remains observation/paper only, no revival")
