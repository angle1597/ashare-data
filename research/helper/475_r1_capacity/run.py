#!/usr/bin/env python3
"""475 R1 capacity: participation caps 5%/10% of daily amount, accounts 1e4/1e5/1e6.
R1 = 09_pool_split_tradable S9A (647 trades), already falsified (439: terminal 0.0037x).
Capacity arithmetic only; no new strategy backtest, no parameter search.
Amount: bs_aligned_v2 amt (yuan), fallback C*V*100 (V in lots, prior convention 20_cost_split).
Impact: Y*sigma20*sqrt(F/amt) per side, Y=1.0 main / 0.5 sensitivity -- coefficient UNVERIFIED.
"""
import csv, math, os
import numpy as np

HOME = os.path.expanduser("~")
TRADES = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/09-r1/trades_s9a.csv"
CACHE = f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz"
BS = f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"

d = np.load(CACHE); b = np.load(BS)
C, V = d['C'].astype(float), d['V'].astype(float)
amt_bs = b['amt'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in b['days']] and syms == [str(s) for s in b['syms']]
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(Cf); R[1:] = Cf[1:] / Cf[:-1] - 1

rows = list(csv.DictReader(open(TRADES)))
print(f"funnel trades_in={len(rows)}")
recs, miss = [], {'amt_entry_fallback': 0, 'amt_exit_fallback': 0, 'amt_missing': 0}
for r in rows:
    j, te, tx = si[r['sym']], di[r['entry_date']], di[r['exit_date']]
    def amount(t, key):
        a = amt_bs[t, j]
        if np.isfinite(a) and a > 0: return a
        miss[key] += 1
        a = C[t, j] * V[t, j] * 100
        return a if np.isfinite(a) and a > 0 else np.nan
    ae, ax = amount(te, 'amt_entry_fallback'), amount(tx, 'amt_exit_fallback')
    # ex-ante liquidity: median amount over 20 trading days before entry day
    pre = amt_bs[max(0, te-20):te, j]; pre = pre[np.isfinite(pre) & (pre > 0)]
    apre = float(np.median(pre)) if len(pre) >= 10 else np.nan
    sig = float(np.std(R[te-20:te, j], ddof=1)) if te >= 20 else np.nan
    if not (np.isfinite(ae) and np.isfinite(ax)): miss['amt_missing'] += 1; continue
    recs.append(dict(sym=r['sym'], entry=r['entry_date'], exit=r['exit_date'],
                     ae=ae, ax=ax, apre=apre, sig=sig, price=float(r['entry_open'])))
print(f"funnel usable={len(recs)} missing={miss}")
ae = np.array([r['ae'] for r in recs]); ax = np.array([r['ax'] for r in recs])
apre = np.array([r['apre'] for r in recs]); sig = np.array([r['sig'] for r in recs])
bottle = np.minimum(ae, ax)          # entry+exit bottleneck, ex-post amount
bottle_pre = np.minimum(apre, ax)    # entry ex-ante (20d median), exit ex-post
def q(a, ps=(5, 10, 25, 50, 75, 90)):
    a = a[np.isfinite(a)]; return {p: float(np.percentile(a, p)) for p in ps}
for nm, a in [('amt_entry', ae), ('amt_exit', ax), ('amt_pre20med', apre),
              ('bottleneck_entry_exit', bottle), ('bottleneck_pre_exit', bottle_pre)]:
    print(nm, {p: round(v/1e6, 2) for p, v in q(a).items()}, "(million yuan)")
print(f"sigma20 median={np.nanmedian(sig):.4f} p90={np.nanpercentile(sig,90):.4f} n_sig={np.isfinite(sig).sum()}")

# signal supply / concurrency if taking every signal
from collections import Counter
weeks = Counter(r['entry'][:4] for r in recs)
ent_days = Counter(r['entry'] for r in recs)
conc = []
for day in days:
    conc.append(sum(1 for r in recs if r['entry'] <= day <= r['exit']))
conc = np.array(conc); active = conc[conc > 0]
print(f"entry_dates={len(ent_days)} trades_per_entrydate_max={max(ent_days.values())} "
      f"concurrent_mean_active={active.mean():.2f} concurrent_max={conc.max()} by_year={dict(sorted(weeks.items()))}")

ACCOUNTS = [10_000, 100_000, 1_000_000]
print("\n== single slot (whole account in one stock): participation & impact ==")
for A in ACCOUNTS:
    for nm, a in [('entry', ae), ('exit', ax), ('bottleneck', bottle), ('pre20', apre)]:
        part = A / a
        print(f"A={A} {nm}: part_med={np.median(part)*100:.3f}% part_p90={np.percentile(part,90)*100:.3f}% "
              f"part_max={part.max()*100:.2f}% over5%={np.mean(part>0.05)*100:.1f}% over10%={np.mean(part>0.10)*100:.1f}%")
    for Y in (1.0, 0.5):
        imp = Y * sig * (np.sqrt(A/ae) + np.sqrt(A/ax))  # roundtrip fraction
        print(f"A={A} impact_roundtrip Y={Y} (UNVERIFIED): med={np.nanmedian(imp)*100:.3f}% "
              f"p90={np.nanpercentile(imp,90)*100:.3f}% max={np.nanmax(imp)*100:.3f}%")

print("\n== capacity under participation cap: max slot size = cap * quantile(bottleneck) ==")
print("coverage = share of historical trades whose bottleneck amount fits the slot at the cap")
for nm, bot in [('expost_bottleneck', bottle), ('pre20_bottleneck', bottle_pre)]:
    for cov in (0.90, 0.95, 1.00):
        amt_q = float(np.percentile(bot[np.isfinite(bot)], (1-cov)*100)) if cov < 1 else float(np.nanmin(bot))
        for cap in (0.05, 0.10):
            slot_max = cap * amt_q
            slots = {A: math.ceil(A / slot_max) for A in ACCOUNTS}
            print(f"{nm} cov={cov:.0%} amt_q={amt_q/1e6:.2f}M cap={cap:.0%} slot_max={slot_max:,.0f} "
                  f"min_slots_to_deploy={slots} max_deployable_1slot={slot_max:,.0f}")

print("\n== impact if split into min slots (cov=95%, expost bottleneck) ==")
amt_q95 = float(np.percentile(bottle, 5))
for cap in (0.05, 0.10):
    slot_max = cap * amt_q95
    for A in ACCOUNTS:
        S = math.ceil(A / slot_max); F = A / S
        imp = sig * (np.sqrt(F/ae) + np.sqrt(F/ax))
        print(f"cap={cap:.0%} A={A} slots={S} per_slot={F:,.0f} impact_Y1_med={np.nanmedian(imp)*100:.3f}% p90={np.nanpercentile(imp,90)*100:.3f}% (UNVERIFIED)")

print("\n== lot-size floor: 100-share lot cost at entry price ==")
lot = np.array([r['price']*100 for r in recs])
print({p: round(v) for p, v in q(lot).items()}, "yuan; share lot>10000:", f"{np.mean(lot>10000)*100:.1f}%")
print("NOTE R1 falsified (439 terminal 0.0037x @0.5%); capacity does not upgrade it. Impact Y unverified.")
