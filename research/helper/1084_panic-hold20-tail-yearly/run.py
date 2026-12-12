#!/usr/bin/env python3
"""1084 panic hold20 yearly tail: 1080 event layer (every panic day nDN>=50,
top3 panic_picks at t-1 filtered entry-day tradable & R<0.095, entry t close,
exit t+h close Cf ratio, net=gross-0.005, NO slot accounting) split by entry
year for h=20: n/mean/median/p10/p5/worst/share<=-10%/<=-20%. Descriptive
only, trials=1, no parameter search, no slot/portfolio claim. Engine/panel
from helper981/helper942, window 2021-01-04..2026-12-11 (12-09..11 isST
placeholder unverified). Entries with exit beyond window end excluded, counted.
P2 anchor: three-leg eq net (981) recomputed for the fixed table."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location('e981', os.path.expanduser('~/workspace/helper981/run.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
ext = os.path.expanduser('~/workspace/helper942')
p = m.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
print("CONV1084 event layer = 1080: panic day t-1 nDN>=50, picks=panic_picks(t-1) top3 filtered entry t tradable C finite & R[t]<0.095, entry t close, exit t+h close Cf ratio plain (no limit-down deferral, matches 1080 means), net=gross-0.005 main; NO slot occupancy/held-name accounting, overlapping entries double-counted, not a portfolio; yearly split by entry year; exit beyond 2026-12-11 excluded and counted; descriptive trials=1")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = m.weekly_log(ew, dates)
print(f"EW1084 term={ew[-1]:.4f} mdd={m.mdd(ew):.4f} nweeks={len(ew_w)}")
by = m.w4_events(p, a, b)
for cost in m.COSTS:
    legs = {}
    for leg in ("cold","w4","panic"):
        eqs = []
        for sd in (range(30) if leg in ("cold","w4") else [0]):
            if leg=="cold": eq,_ = m.run_cold(p,a,b,cost,sd)
            elif leg=="w4": eq,_ = m.run_w4(p,a,b,cost,sd,by)
            else: eq,_,_ = m.run_panic(p,a,b,cost,sd)
            eqs.append(eq)
        legs[leg] = np.array(eqs)
        tm,t10,t90 = m.stats(legs[leg][:,-1])
        print(f"LEG1084 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={m.stats([m.mdd(e) for e in legs[leg]])[0]:.4f} nseeds={len(eqs)}")
    eqs_net = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eqs_net.append(m.combine(lr, dates, "eq", cost)[0])
    m.summarize(f"eq3net cost={cost:.3%}", np.array(eqs_net), dates, ret_yrs, ew_w)
    for leg in ("cold","w4","panic"):
        m.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
# ---- 1080 event layer ----
rows = []  # (entry_idx, sym_idx)
entry_days = 0
for t in range(a, b+1):
    if t-1 >= 0 and p.nDN[t-1] >= 50:
        pool = [i for i in m.panic_picks(p, t-1) if np.isfinite(p.C[t,i]) and p.R[t,i] < 0.095]
        if pool[:3]: entry_days += 1
        rows += [(t, i) for i in pool[:3]]
print(f"EVENT1084 panic_entry_days={entry_days} event_rows_top3={len(rows)}")
def net_h(h, cost=0.005):
    out = []
    for en, i in rows:
        x = en + h
        if x > b: continue
        out.append((en, x, i, float(p.Cf[x,i]/p.Cf[en,i]-1-cost)))
    return out
exp1080 = {5:0.0166, 10:0.0448, 20:0.0615}
for h in (5,10,20):
    tr = net_h(h); r = np.array([x[3] for x in tr])
    assert abs(r.mean() - exp1080[h]) < 5e-5, (h, r.mean())
    print(f"ASSERT1084 h={h} n={len(r)} net_mean={r.mean():.4f} expected1080={exp1080[h]:.4f} net_med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p5={np.percentile(r,5):.4f} min={r.min():.4f} win={np.mean(r>0):.4f} share_le_-0.10={np.mean(r<=-0.10):.4f} share_le_-0.20={np.mean(r<=-0.20):.4f} excluded_exit_beyond={len(rows)-len(r)}")
for cost in m.COSTS:
    r = np.array([x[3] for x in net_h(20, cost)])
    print(f"TIER1084 h=20 cost={cost:.3%} n={len(r)} net_mean={r.mean():.4f} net_med={np.median(r):.4f} p10={np.percentile(r,10):.4f} min={r.min():.4f}")
tr20 = net_h(20)
excl = [(en,i) for en,i in rows if en+20 > b]
print(f"EXCL1084 h=20 excluded_n={len(excl)} entry_dates={sorted(set(p.days[en] for en,_ in excl))}")
for y in range(2021, 2027):
    sub = [x for x in tr20 if int(p.days[x[0]][:4]) == y]
    ex_y = sum(1 for en,_ in excl if int(p.days[en][:4]) == y)
    if not sub:
        print(f"YEAR1084 {y} n=0 excluded={ex_y}"); continue
    r = np.array([x[3] for x in sub]); w = min(sub, key=lambda x: x[3]); bst = max(sub, key=lambda x: x[3])
    p10s = {}
    for h in (5,10,20):
        rh = np.array([x[3] for x in net_h(h) if int(p.days[x[0]][:4]) == y])
        p10s[h] = np.percentile(rh,10) if len(rh) else float('nan')
    print(f"YEAR1084 {y} n={len(r)} excluded={ex_y} entry_days={len(set(x[0] for x in sub))} net_mean={r.mean():.4f} net_med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p5={np.percentile(r,5):.4f} min={r.min():.4f} max={r.max():.4f} win={np.mean(r>0):.4f} share_le_-0.10={np.mean(r<=-0.10):.4f} share_le_-0.20={np.mean(r<=-0.20):.4f} p10_h5={p10s[5]:.4f} p10_h10={p10s[10]:.4f} p10_h20={p10s[20]:.4f} worst_sym={p.syms[w[2]]} worst_entry={p.days[w[0]]} worst_exit={p.days[w[1]]} worst_net={w[3]:.4f} best_sym={p.syms[bst[2]]} best_entry={p.days[bst[0]]} best_net={bst[3]:.4f}")
for seg, ys in (("21-23",(2021,2022,2023)), ("24-26",(2024,2025,2026))):
    r = np.array([x[3] for x in tr20 if int(p.days[x[0]][:4]) in ys])
    print(f"SEG1084 {seg} n={len(r)} net_mean={r.mean():.4f} net_med={np.median(r):.4f} p10={np.percentile(r,10):.4f} min={r.min():.4f} win={np.mean(r>0):.4f} share_le_-0.10={np.mean(r<=-0.10):.4f}")
print("WORST10_1084 h=20 net (0.5%):")
for en,x,i,r in sorted(tr20, key=lambda z: z[3])[:10]:
    print(f"WORST1084 sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} net={r:.4f} nDN_entry_minus1={int(p.nDN[en-1])}")
print("TRIALS1084 trials=1; descriptive yearly tail of frozen 1080 event layer only, 0 new parameters, 0 search, hold20 not selected here (1080 already compared 5/10/20, this item does not re-rank); panel 942 ext, engine 981")
print("NOTE1084 event layer double-counts overlapping panic days and ignores 3-slot occupancy/held names/capital, so yearly n is event count not trades and means are not portfolio returns; same-day 3 picks share one market shock, yearly p10/min are not independent samples; 2026 partial to 2026-12-11 and late entries excluded from h20 (counted above); 2026-12-09..11 isST placeholder False unverified; Cf dividend adjustment, delisted final-crash completeness, slippage beyond fixed cost unverified; pseudo-OOS selection bias (hist ~15000 param sets). Paper only, no orders.")
print("DONE1084")
