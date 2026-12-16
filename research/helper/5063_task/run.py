#!/usr/bin/env python3
"""5063: 62 seed0 ledger same-entry holding-period sensitivity 3/5/10/20d.
Local daily starts 2023-12-12, so only entries >= that date are recomputable.
Same entries (slot-occupancy/selection change from different holds NOT re-simulated:
that needs engine rerun). Entry = ledger entry_date close (T+1 close buy in 5017),
exit = market-calendar date entry+h trading days, close. No limit-down/suspension
deferral modelling in recompute; missing close counted. Costs flat per round trip.
"""
import csv, gzip, statistics as st, collections, math

LEDGER = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
DAILY = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HOLDS = [3, 5, 10, 20]
COSTS = [0.0025, 0.005, 0.01]

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
codes = {r["code"] for r in closed}
print(f"ledger rows={len(rows)} closed={len(closed)} entry_years={dict(sorted(collections.Counter(r['entry_date'][:4] for r in closed).items()))}")

px, tov, cal_set = {}, {}, set()
with gzip.open(DAILY, "rt") as f:
    for r in csv.DictReader(f):
        cal_set.add(r["date"])
        if r["symbol"] in codes:
            px[(r["symbol"], r["date"])] = float(r["close"])
            try: tov[(r["symbol"], r["date"])] = float(r["turnover"])
            except Exception: pass
cal = sorted(cal_set); cal_i = {d: i for i, d in enumerate(cal)}
print(f"daily calendar {cal[0]}..{cal[-1]} ndays={len(cal)} codes_needed={len(codes)} px_rows={len(px)}")

elig = [r for r in closed if r["entry_date"] >= cal[0]]
print(f"closed entries in daily coverage (>={cal[0]}): {len(elig)}/{len(closed)} "
      f"({len(elig)/len(closed):.3f}); earlier {len(closed)-len(elig)} not recomputable (no local daily)")

def stats(vals):
    if not vals: return "n=0"
    s = sorted(vals)
    return (f"n={len(s)} mean={st.mean(s):+.5f} med={st.median(s):+.5f} "
            f"win={sum(v>0 for v in s)/len(s):.4f} p10={s[int(0.10*(len(s)-1))]:+.5f} p90={s[int(0.90*(len(s)-1))]:+.5f}")

res = {}
for h in HOLDS:
    gross, miss, tov_list = [], 0, []
    for r in elig:
        i = cal_i.get(r["entry_date"])
        if i is None or i + h >= len(cal): miss += 1; continue
        pe = px.get((r["code"], r["entry_date"])); pxit = px.get((r["code"], cal[i+h]))
        if not pe or not pxit: miss += 1; continue
        gross.append(pxit / pe - 1)
        if (r["code"], r["entry_date"]) in tov: tov_list.append((tov[(r["code"], r["entry_date"])], pxit/pe-1))
    res[h] = (gross, miss, tov_list)
    print(f"\nhold={h}d missing={miss} gross: {stats(gross)}")
    for c in COSTS:
        net = [g - c for g in gross]
        print(f"  cost={c:.4f} net: {stats(net)} mean_per_hold_day={st.mean(net)/h:+.6f}")
    # turnover terciles (entry-day turnover as in daily file, unit as-is)
    if len(tov_list) >= 30:
        ts = sorted(t for t, _ in tov_list); q1, q2 = ts[len(ts)//3], ts[2*len(ts)//3]
        for name, sel in [("tov_low", [g for t, g in tov_list if t <= q1]),
                          ("tov_mid", [g for t, g in tov_list if q1 < t <= q2]),
                          ("tov_high", [g for t, g in tov_list if t > q2])]:
            print(f"  {name} (q1={q1:.4f} q2={q2:.4f}) gross_net05: {stats([g-0.005 for g in sel])}")

# validate h=10 recompute vs ledger gross_r (same entries; ledger may defer exit)
diffs, pairs = [], []
for r in elig:
    i = cal_i.get(r["entry_date"])
    if i is None or i + 10 >= len(cal): continue
    pe = px.get((r["code"], r["entry_date"])); pxit = px.get((r["code"], cal[i+10]))
    if pe and pxit:
        g = pxit/pe - 1; diffs.append(g - float(r["gross_r"])); pairs.append((g, float(r["gross_r"])))
if pairs:
    mg = st.mean(p[0] for p in pairs); ml = st.mean(p[1] for p in pairs)
    cov = sum((a-mg)*(b-ml) for a, b in pairs); corr = cov / math.sqrt(sum((a-mg)**2 for a,_ in pairs)*sum((b-ml)**2 for _,b in pairs))
    print(f"\nvalidate h10 vs ledger gross_r: n={len(pairs)} corr={corr:.4f} diff_mean={st.mean(diffs):+.5f} "
          f"diff_med={st.median(diffs):+.5f} |diff|>0.01 share={sum(abs(d)>0.01 for d in diffs)/len(diffs):.4f} "
          f"(defer/复权口径差异未核实)")

# implied turnover: ledger entries/year, cap_ent sum; hypothetical if hold changes
# slot cycle scales ~ (10+h?) -- report observed only + simple scaling labelled approx
by_year = collections.Counter(r["entry_date"][:4] for r in closed)
cap_year = collections.defaultdict(float)
for r in closed: cap_year[r["entry_date"][:4]] += float(r["cap_ent"])
print(f"\nobserved entries/year={dict(sorted(by_year.items()))}")
print("cap_ent sum/year (compounding NAV units, NOT turnover rate; do not use as turnover):",
      {y: round(cap_year[y], 3) for y in sorted(cap_year)})
full_years = [y for y in sorted(by_year) if y not in ("2021", "2026")]
avg_trades = st.mean(by_year[y] for y in full_years)
print(f"avg trades/full-year 2022-25={avg_trades:.1f}; at 8 slots, cycles/yr implied by hold h "
      f"(250/h*8 slots, upper bound ignoring signal scarcity): " +
      ", ".join(f"h{h}={250/h*8:.0f}" for h in HOLDS))
print("formal_pass=0 (same-entry sensitivity only; no engine re-sim, no five-line/split-half)")
