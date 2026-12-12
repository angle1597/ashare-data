#!/usr/bin/env python3
"""1094 panic deep-trigger 2026 composition: subset of 1089's 2026 hold20
event rows with trigger-day nDN>=80 (expected 24 rows). Descriptive only:
net (hold20, -0.5%) distribution of the pooled deep subset and its entry-day
clustering. No filter/threshold proposed or tested, no sub-bin net ranking,
trials=1. Event layer identical to 1080/1084/1089: panic day t-1 nDN>=50,
panic_picks(t-1) top3 filtered entry t tradable & R[t]<0.095, entry t close,
exit t+20 close Cf ratio, net=gross-0.005, NO slot accounting.
Reconciliation asserts vs 1089 bins [33,6,3,9,12] (deep=3+9+12=24) and vs
1084 2026 n=63 net_mean=0.0067 p10=-0.1785 min=-0.2996.
Engine helper981, panel helper942, window 2021-01-04..2026-12-11
(12-09..11 isST unverified). P2 anchor three-leg eq net recomputed."""
import os, hashlib, warnings, importlib.util
from collections import Counter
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
print("CONV1094 event layer = 1080/1084/1089: panic day t-1 nDN>=50 (nDN=LD & ~ISST & valid count that day, 981 Panel), picks=panic_picks(t-1) top3 filtered entry t tradable C finite & R[t]<0.095, entry t close, exit t+20 close Cf ratio plain (no limit-down deferral), net=gross-0.005; NO slot accounting, overlapping entries double-counted, not a portfolio; 2026 entries with exit beyond 2026-12-11 excluded and counted; deep subset = 2026 hold20 rows with trigger-day (entry-1) nDN>=80, the 80 boundary inherited from 1089 fixed bins, not searched here; descriptive trials=1, no filter proposed/tested, no sub-bin net ranking")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = m.weekly_log(ew, dates)
print(f"EW1094 term={ew[-1]:.4f} mdd={m.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1094 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={m.stats([m.mdd(e) for e in legs[leg]])[0]:.4f} nseeds={len(eqs)}")
    eqs_net = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eqs_net.append(m.combine(lr, dates, "eq", cost)[0])
    m.summarize(f"eq3net cost={cost:.3%}", np.array(eqs_net), dates, ret_yrs, ew_w)
    for leg in ("cold","w4","panic"):
        m.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
# ---- 1080/1084/1089 event layer, hold20, 2026, deep subset nDN>=80 ----
rows = []
entry_days = 0
for t in range(a, b+1):
    if t-1 >= 0 and p.nDN[t-1] >= 50:
        pool = [i for i in m.panic_picks(p, t-1) if np.isfinite(p.C[t,i]) and p.R[t,i] < 0.095]
        if pool[:3]: entry_days += 1
        rows += [(t, i) for i in pool[:3]]
print(f"EVENT1094 panic_entry_days={entry_days} event_rows_top3={len(rows)}")
tr20 = [(en, en+20, i, float(p.Cf[en+20,i]/p.Cf[en,i]-1-0.005), int(p.nDN[en-1]))
        for en,i in rows if en+20 <= b]
excl26 = [(en,i) for en,i in rows if en+20 > b and int(p.days[en][:4])==2026]
r_all = np.array([x[3] for x in tr20])
print(f"ASSERT1094 h=20 all_years n={len(r_all)} net_mean={r_all.mean():.4f} expected1084=0.0615")
assert abs(r_all.mean()-0.0615) < 5e-5 and len(r_all)==219
s26 = sorted([x for x in tr20 if int(p.days[x[0]][:4])==2026], key=lambda z: z[3])
r26 = np.array([x[3] for x in s26])
print(f"ASSERT1094 2026 n={len(r26)} entry_days={len(set(x[0] for x in s26))} excluded_exit_beyond={len(excl26)} net_mean={r26.mean():.4f} expected1084=0.0067 net_med={np.median(r26):.4f} expected1084=-0.0081 p10={np.percentile(r26,10):.4f} expected1084=-0.1785 min={r26.min():.4f} expected1084=-0.2996")
assert len(r26)==63 and abs(r26.mean()-0.0067)<5e-5 and abs(np.median(r26)-(-0.0081))<5e-5
assert abs(np.percentile(r26,10)-(-0.1785))<5e-5 and abs(r26.min()-(-0.2996))<5e-5
BINS = [(50,60),(60,80),(80,100),(100,150),(150,10**9)]
v26 = np.array([x[4] for x in s26], dtype=float)
bc = [int(((v26>=lo)&(v26<hi)).sum()) for lo,hi in BINS]
print(f"RECON1094 2026 bins50-59/60-79/80-99/100-149/150+={bc} expected1089=[33, 6, 3, 9, 12] deep_ge80={sum(bc[2:])} shallow_lt80={sum(bc[:2])} total={sum(bc)}")
assert bc == [33,6,3,9,12] and sum(bc[2:])==24 and sum(bc[:2])==39 and sum(bc)==63
deep = sorted([x for x in s26 if x[4] >= 80], key=lambda z: z[3])  # by net
assert len(deep)==24
rd = np.array([x[3] for x in deep]); vd = np.array([x[4] for x in deep], dtype=float)
deep_days = sorted(set(x[0] for x in deep))
print(f"DEEP1094 n={len(deep)} entry_days={len(deep_days)} share_of_2026_rows={len(deep)/63:.4f} share_of_2026_entry_days={len(deep_days)/21:.4f} "
      f"nDN_med={np.median(vd):.1f} nDN_mean={vd.mean():.1f} nDN_min={int(vd.min())} nDN_max={int(vd.max())} "
      f"deep_bins80-99/100-149/150+={bc[2:]}")
print(f"NET1094 deep24 net_mean={rd.mean():.4f} net_med={np.median(rd):.4f} net_sd={rd.std(ddof=1):.4f} "
      f"p10={np.percentile(rd,10):.4f} p25={np.percentile(rd,25):.4f} p75={np.percentile(rd,75):.4f} p90={np.percentile(rd,90):.4f} "
      f"min={rd.min():.4f} max={rd.max():.4f} n_pos={int((rd>0).sum())} share_pos={np.mean(rd>0):.4f} "
      f"n_le_-0.10={int((rd<=-0.10).sum())} n_ge_0.10={int((rd>=0.10).sum())} n_ge_0.20={int((rd>=0.20).sum())}")
print(f"NET1094 deep24 sorted_nets={[round(float(x),4) for x in rd]}")
# entry-day clustering
by_day = {d: [x for x in deep if x[0]==d] for d in deep_days}
rows_per_day = [len(by_day[d]) for d in deep_days]
day_means = np.array([np.mean([x[3] for x in by_day[d]]) for d in deep_days])
gaps = [deep_days[k+1]-deep_days[k] for k in range(len(deep_days)-1)]  # trading days
months = Counter(p.days[d][:7] for d in deep_days)
rows_month = Counter(p.days[x[0]][:7] for x in deep)
syms = Counter(p.syms[x[2]] for x in deep)
repeats = {s:c for s,c in syms.items() if c>1}
print(f"CLUSTER1094 entry_days={len(deep_days)} dates={[p.days[d] for d in deep_days]} "
      f"trigger_nDN={[int(p.nDN[d-1]) for d in deep_days]} rows_per_day={rows_per_day} "
      f"span_first={p.days[deep_days[0]]} span_last={p.days[deep_days[-1]]} span_trading_days={deep_days[-1]-deep_days[0]}")
print(f"CLUSTER1094 gaps_trading_days_between_entry_days={gaps} n_gaps_le5={sum(g<=5 for g in gaps)} "
      f"n_gaps_le20_hold_overlap={sum(g<=20 for g in gaps)} of {len(gaps)} gaps; "
      f"entry_days_by_month={dict(sorted(months.items()))} rows_by_month={dict(sorted(rows_month.items()))}")
print(f"CLUSTER1094 unique_syms={len(syms)} of {len(deep)} rows repeat_syms={repeats}")
print(f"DAYMEAN1094 day_mean_net mean={day_means.mean():.4f} med={np.median(day_means):.4f} "
      f"min={day_means.min():.4f} max={day_means.max():.4f} n_days_pos={int((day_means>0).sum())}/{len(day_means)}")
for d in deep_days:
    sub = sorted(by_day[d], key=lambda z: z[3])
    print(f"DAY1094 entry={p.days[d]} trigger={p.days[d-1]} nDN={int(p.nDN[d-1])} exit={p.days[d+20]} "
          f"day_mean_net={np.mean([x[3] for x in sub]):.4f} "
          f"rows={[(p.syms[x[2]], round(x[3],4)) for x in sub]}")
print("WORST1094 deep24 worst5 (descriptive):")
for en,x,i,r,nd in deep[:5]:
    print(f"WORST1094 sym={p.syms[i]} entry={p.days[en]} trigger={p.days[en-1]} exit={p.days[x]} net={r:.4f} nDN={nd}")
print("BEST1094 deep24 best5 (descriptive):")
for en,x,i,r,nd in deep[-5:][::-1]:
    print(f"BEST1094 sym={p.syms[i]} entry={p.days[en]} trigger={p.days[en-1]} exit={p.days[x]} net={r:.4f} nDN={nd}")
print("TRIALS1094 trials=1; descriptive composition of frozen 1089 nDN>=80 subset only, 0 new parameters, 0 search, 80 boundary inherited from 1089 fixed bins, NO filter/threshold proposed or tested, no sub-bin net ranking; panel 942 ext, engine 981")
print("NOTE1094 event layer double-counts overlapping panic days and ignores 3-slot occupancy/held names/capital, so n is event rows not trades and mean is not portfolio return; same entry day rows share identical nDN and one market shock, deep rows cluster on few entry days (counted above) with overlapping 20d holds, not independent; 2026 partial to 2026-12-11, 18 late-2026 rows excluded from hold20 (exit beyond window), their deep/shallow membership and result unverified for hold20; 2026-12-09..11 isST placeholder False unverified; Cf dividend adjustment, delisted final-crash completeness, slippage beyond fixed cost, sealed-limit fillability unverified; pseudo-OOS selection bias (hist ~15000 param sets). Paper only, no orders.")
print("DONE1094")
