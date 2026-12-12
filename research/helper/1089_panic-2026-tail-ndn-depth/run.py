#!/usr/bin/env python3
"""1089 panic 2026 tail vs trigger depth: 1080/1084 event layer (panic day
t-1 nDN>=50, top3 panic_picks(t-1) filtered entry t tradable & R[t]<0.095,
entry t close, exit t+20 close Cf ratio, net=gross-0.005, NO slot accounting),
2026 entries only: nDN (=limit-down count on trigger day t-1) distribution of
worst-10 / worst-6 (~decile) hold20 rows vs all 2026 rows and vs the rest.
Descriptive only, trials=1, no filter/threshold proposed, no search.
Bins fixed round numbers [50,60),[60,80),[80,100),[100,150),[150,inf).
Assert vs 1084: 2026 n=63 p10=-0.1785 min=-0.2996. Engine helper981,
panel helper942, window 2021-01-04..2026-12-11 (12-09..11 isST unverified).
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
print("CONV1089 event layer = 1080/1084: panic day t-1 nDN>=50 (nDN=LD & ~ISST & valid count that day, 981 Panel), picks=panic_picks(t-1) top3 filtered entry t tradable C finite & R[t]<0.095, entry t close, exit t+20 close Cf ratio plain (no limit-down deferral), net=gross-0.005; NO slot accounting, overlapping entries double-counted, not a portfolio; 2026 entries with exit beyond 2026-12-11 excluded and counted; nDN taken on trigger day t-1 (entry-1); bins [50,60),[60,80),[80,100),[100,150),[150,inf) fixed round numbers; descriptive trials=1, no filter proposed")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = m.weekly_log(ew, dates)
print(f"EW1089 term={ew[-1]:.4f} mdd={m.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1089 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={m.stats([m.mdd(e) for e in legs[leg]])[0]:.4f} nseeds={len(eqs)}")
    eqs_net = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eqs_net.append(m.combine(lr, dates, "eq", cost)[0])
    m.summarize(f"eq3net cost={cost:.3%}", np.array(eqs_net), dates, ret_yrs, ew_w)
    for leg in ("cold","w4","panic"):
        m.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
# ---- 1080/1084 event layer, hold20, 2026 ----
rows = []
entry_days = 0
for t in range(a, b+1):
    if t-1 >= 0 and p.nDN[t-1] >= 50:
        pool = [i for i in m.panic_picks(p, t-1) if np.isfinite(p.C[t,i]) and p.R[t,i] < 0.095]
        if pool[:3]: entry_days += 1
        rows += [(t, i) for i in pool[:3]]
print(f"EVENT1089 panic_entry_days={entry_days} event_rows_top3={len(rows)}")
tr20 = [(en, en+20, i, float(p.Cf[en+20,i]/p.Cf[en,i]-1-0.005), int(p.nDN[en-1]))
        for en,i in rows if en+20 <= b]
excl26 = [(en,i) for en,i in rows if en+20 > b and int(p.days[en][:4])==2026]
r_all = np.array([x[3] for x in tr20])
print(f"ASSERT1089 h=20 all_years n={len(r_all)} net_mean={r_all.mean():.4f} expected1084=0.0615 p10={np.percentile(r_all,10):.4f} min={r_all.min():.4f}")
assert abs(r_all.mean()-0.0615) < 5e-5 and len(r_all)==219
s26 = sorted([x for x in tr20 if int(p.days[x[0]][:4])==2026], key=lambda z: z[3])
r26 = np.array([x[3] for x in s26]); ndn26 = np.array([x[4] for x in s26], dtype=float)
p10_26, min_26 = np.percentile(r26,10), r26.min()
print(f"ASSERT1089 2026 n={len(r26)} entry_days={len(set(x[0] for x in s26))} excluded_exit_beyond={len(excl26)} net_mean={r26.mean():.4f} expected1084=0.0067 net_med={np.median(r26):.4f} expected1084=-0.0081 p10={p10_26:.4f} expected1084=-0.1785 min={min_26:.4f} expected1084=-0.2996")
assert len(r26)==63 and abs(p10_26-(-0.1785))<5e-5 and abs(min_26-(-0.2996))<5e-5
assert abs(r26.mean()-0.0067)<5e-5 and abs(np.median(r26)-(-0.0081))<5e-5
BINS = [(50,60),(60,80),(80,100),(100,150),(150,10**9)]
def bin_counts(vals):
    return [int(((vals>=lo)&(vals<hi)).sum()) for lo,hi in BINS]
def describe(tag, sub):
    v = np.array([x[4] for x in sub], dtype=float); r = np.array([x[3] for x in sub])
    bc = bin_counts(v)
    print(f"DIST1089 {tag} n={len(sub)} entry_days={len(set(x[0] for x in sub))} "
          f"nDN_med={np.median(v):.1f} nDN_mean={v.mean():.1f} nDN_p25={np.percentile(v,25):.1f} "
          f"nDN_p75={np.percentile(v,75):.1f} nDN_min={int(v.min())} nDN_max={int(v.max())} "
          f"net_mean={r.mean():.4f} net_med={np.median(r):.4f} net_min={r.min():.4f} net_max={r.max():.4f} "
          f"bins50-59/60-79/80-99/100-149/150+={bc} "
          f"bin_shares={[round(c/len(sub),4) for c in bc]}")
    return v
describe("2026_all", s26)
describe("2026_worst10", s26[:10])
describe("2026_worst6_decile_approx", s26[:6])
describe("2026_rest53_excl_worst10", s26[10:])
describe("2026_rest57_excl_worst6", s26[6:])
# entry-day level (each entry day once; nDN identical for its 3 rows)
day_rows = {}
for x in s26: day_rows.setdefault(x[0], x)
days26 = [day_rows[k] for k in sorted(day_rows)]
v_day = np.array([x[4] for x in days26], dtype=float); bc = bin_counts(v_day)
print(f"DAY1089 2026_entry_days n_days={len(days26)} nDN_med={np.median(v_day):.1f} nDN_mean={v_day.mean():.1f} "
      f"nDN_min={int(v_day.min())} nDN_max={int(v_day.max())} bins50-59/60-79/80-99/100-149/150+={bc} "
      f"bin_shares={[round(c/len(days26),4) for c in bc]}")
worst_days = sorted(set(x[0] for x in s26[:10]))
print(f"DAY1089 worst10_distinct_entry_days={len(worst_days)} dates={[p.days[d] for d in worst_days]} "
      f"nDN={[int(p.nDN[d-1]) for d in worst_days]}")
print("WORST10_1089 2026 h=20 net (0.5%), nDN=trigger day entry-1:")
for en,x,i,r,nd in s26[:10]:
    print(f"WORST1089 sym={p.syms[i]} entry={p.days[en]} trigger={p.days[en-1]} exit={p.days[x]} net={r:.4f} nDN={nd}")
print("BEST5_1089 2026 h=20 net (0.5%) for symmetry of description only:")
for en,x,i,r,nd in s26[-5:][::-1]:
    print(f"BEST1089 sym={p.syms[i]} entry={p.days[en]} trigger={p.days[en-1]} exit={p.days[x]} net={r:.4f} nDN={nd}")
# shallow/deep split counts only as distribution bookkeeping (no net-by-bin, no filter)
for tag, sub in (("all63",s26),("worst10",s26[:10]),("worst6",s26[:6]),("rest53",s26[10:])):
    v = np.array([x[4] for x in sub], dtype=float)
    print(f"SHARE1089 {tag} share_nDN_lt60={np.mean(v<60):.4f} share_nDN_lt80={np.mean(v<80):.4f} share_nDN_ge100={np.mean(v>=100):.4f}")
print("TRIALS1089 trials=1; descriptive nDN distribution of frozen 1084 2026 hold20 tail only, 0 new parameters, 0 search, bins fixed round numbers, NO nDN filter/threshold proposed or tested (no net-by-bin ranking); panel 942 ext, engine 981")
print("NOTE1089 event layer double-counts overlapping panic days and ignores 3-slot occupancy/held names/capital, so n is event rows not trades; same entry day 3 rows share identical nDN and one market shock, worst10 rows cluster on few entry days (counted above) and are not independent; 2026 partial to 2026-12-11, 18 late-2026 rows excluded from hold20 (exit beyond window), their nDN/result unverified for hold20; 2026-12-09..11 isST placeholder False unverified; Cf dividend adjustment, delisted final-crash completeness, slippage beyond fixed cost unverified; pseudo-OOS selection bias (hist ~15000 param sets). Paper only, no orders.")
print("DONE1089")
