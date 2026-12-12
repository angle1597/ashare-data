#!/usr/bin/env python3
"""1099 panic 2026 shallow-trigger tail entry days vs contemporaneous EW:
1089 event layer (panic day t-1 nDN>=50, top3 panic_picks(t-1) filtered entry
t tradable & R[t]<0.095, entry t close, exit t+20 close Cf ratio,
net=gross-0.005, NO slot accounting), 2026 hold20 worst-10 rows fall on
5 entry days (1089). For each of those 5 entry days: contemporaneous
main-board equal-weight 20d return = prod_{k=t+1..t+20}(1+p.mret[k])-1
(mret = 981 Panel daily mean Rc of main traded non-bad names; no cost on EW)
vs that day's picks net mean (all top3 that day, and worst-10 subset mean).
Judge systematic (EW fell together) vs selection (EW did not fall, picks fell
alone) descriptively only, trials=1, no filter/threshold proposed, no search.
Assert vs 1089: 2026 n=63, worst10 nDN med 58.5, 5 entry days
2026-02-02/06-01/06-24/09-29/10-23 nDN 55/59/50/72/58, no deep trigger.
Engine helper981, panel helper942, window 2021-01-04..2026-12-11
(12-09..11 isST unverified). P2 anchor: three-leg eq net (981) recomputed."""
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
print("CONV1099 event layer = 1089: panic day t-1 nDN>=50, picks=panic_picks(t-1) top3 filtered entry t tradable C finite & R[t]<0.095, entry t close, exit t+20 close Cf ratio plain (no limit-down deferral), net=gross-0.005; NO slot accounting, overlapping entries double-counted, not a portfolio; EW20(t)=prod_{k=t+1..t+20}(1+p.mret[k])-1, mret=981 Panel daily mean Rc (R clipped |R|>0.25 to 0) over main traded non-bad names, EW bears NO cost (picks net bears 0.005, so excess net-vs-EW is 0.005 lower than gross-vs-EW; both printed); descriptive trials=1, no filter proposed")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = m.weekly_log(ew, dates)
print(f"EW1099 term={ew[-1]:.4f} mdd={m.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1099 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={m.stats([m.mdd(e) for e in legs[leg]])[0]:.4f} nseeds={len(eqs)}")
    eqs_net = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eqs_net.append(m.combine(lr, dates, "eq", cost)[0])
    m.summarize(f"eq3net cost={cost:.3%}", np.array(eqs_net), dates, ret_yrs, ew_w)
    for leg in ("cold","w4","panic"):
        m.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
# ---- 1089 event layer, hold20, 2026 ----
rows = []
entry_days = 0
for t in range(a, b+1):
    if t-1 >= 0 and p.nDN[t-1] >= 50:
        pool = [i for i in m.panic_picks(p, t-1) if np.isfinite(p.C[t,i]) and p.R[t,i] < 0.095]
        if pool[:3]: entry_days += 1
        rows += [(t, i) for i in pool[:3]]
print(f"EVENT1099 panic_entry_days={entry_days} event_rows_top3={len(rows)}")
tr20 = [(en, en+20, i, float(p.Cf[en+20,i]/p.Cf[en,i]-1-0.005), int(p.nDN[en-1]))
        for en,i in rows if en+20 <= b]
excl26 = [(en,i) for en,i in rows if en+20 > b and int(p.days[en][:4])==2026]
r_all = np.array([x[3] for x in tr20])
print(f"ASSERT1099 h=20 all_years n={len(r_all)} net_mean={r_all.mean():.4f} expected1089=0.0615 p10={np.percentile(r_all,10):.4f} min={r_all.min():.4f}")
assert abs(r_all.mean()-0.0615) < 5e-5 and len(r_all)==219
s26 = sorted([x for x in tr20 if int(p.days[x[0]][:4])==2026], key=lambda z: z[3])
r26 = np.array([x[3] for x in s26])
print(f"ASSERT1099 2026 n={len(r26)} entry_days={len(set(x[0] for x in s26))} excluded_exit_beyond={len(excl26)} net_mean={r26.mean():.4f} expected1089=0.0067 net_med={np.median(r26):.4f} expected1089=-0.0081 p10={np.percentile(r26,10):.4f} expected1089=-0.1785 min={r26.min():.4f} expected1089=-0.2996")
assert len(r26)==63 and abs(np.percentile(r26,10)-(-0.1785))<5e-5 and abs(r26.min()-(-0.2996))<5e-5
assert abs(r26.mean()-0.0067)<5e-5 and abs(np.median(r26)-(-0.0081))<5e-5
worst10 = s26[:10]
w_ndn = np.array([x[4] for x in worst10], dtype=float)
worst_days = sorted(set(x[0] for x in worst10))
exp_dates = ['2026-02-02','2026-06-01','2026-06-24','2026-09-29','2026-10-23']
exp_ndn = [55,59,50,72,58]
print(f"ASSERT1099 worst10 n={len(worst10)} net_mean={np.mean([x[3] for x in worst10]):.4f} expected1089=-0.2158 nDN_med={np.median(w_ndn):.1f} expected1089=58.5 nDN_max={int(w_ndn.max())} distinct_entry_days={len(worst_days)} dates={[p.days[d] for d in worst_days]} nDN={[int(p.nDN[d-1]) for d in worst_days]}")
assert len(worst_days)==5 and [p.days[d] for d in worst_days]==exp_dates
assert [int(p.nDN[d-1]) for d in worst_days]==exp_ndn and abs(np.median(w_ndn)-58.5)<1e-9
assert int(w_ndn.max())==72  # no deep trigger (>=100) in worst10, per 1089
# EW level for identity check: lvl[t]=prod_{k<=t}(1+mret[k])
lvl = np.cumprod(1+p.mret)
def ew20(t):
    v = float(np.prod(1+p.mret[t+1:t+21])-1)
    assert abs(v-(lvl[t+20]/lvl[t]-1)) < 1e-12
    return v
# per entry-day table for the 5 worst days; also all 21 2026 entry days as context
by_day = {}
for x in s26: by_day.setdefault(x[0], []).append(x)
worst_set = set((x[0], x[2]) for x in worst10)
day_rec = {}
for t in sorted(by_day):
    sub = by_day[t]; nets = np.array([x[3] for x in sub]); e = ew20(t)
    wsub = [x for x in sub if (x[0], x[2]) in worst_set]
    day_rec[t] = dict(ew=e, net_mean=float(nets.mean()), net_med=float(np.median(nets)),
                      n=len(sub), wn=len(wsub),
                      wmean=float(np.mean([x[3] for x in wsub])) if wsub else float('nan'),
                      ndn=int(p.nDN[t-1]))
print("DAY1099 5 worst-10 entry days (EW20 no cost; picks net incl -0.005; excess=net_mean-EW20):")
for t in worst_days:
    d = day_rec[t]; sub = sorted(by_day[t], key=lambda z: z[3])
    picks = ",".join(f"{p.syms[x[2]]}:{x[3]:.4f}" + ("*" if (x[0],x[2]) in worst_set else "") for x in sub)
    print(f"DAY1099 entry={p.days[t]} trigger={p.days[t-1]} exit={p.days[t+20]} nDN={d['ndn']} "
          f"ew20={d['ew']:.4f} picks_n={d['n']} picks_net_mean={d['net_mean']:.4f} picks_net_med={d['net_med']:.4f} "
          f"picks_gross_mean={d['net_mean']+0.005:.4f} excess_net={d['net_mean']-d['ew']:.4f} excess_gross={d['net_mean']+0.005-d['ew']:.4f} "
          f"worst_n={d['wn']} worst_net_mean={d['wmean']:.4f} worst_excess_net={d['wmean']-d['ew']:.4f} picks[{picks}] (*=in worst10)")
def agg(tag, days):
    e = np.array([day_rec[t]['ew'] for t in days])
    pm = np.array([day_rec[t]['net_mean'] for t in days])
    print(f"AGG1099 {tag} n_days={len(days)} ew20_mean={e.mean():.4f} ew20_med={np.median(e):.4f} ew20_min={e.min():.4f} ew20_max={e.max():.4f} "
          f"ew20_neg_days={int((e<0).sum())}/{len(days)} ew20_le_-0.05_days={int((e<=-0.05).sum())}/{len(days)} "
          f"picks_daymean_mean={pm.mean():.4f} picks_daymean_med={np.median(pm):.4f} picks_daymean_min={pm.min():.4f} picks_daymean_max={pm.max():.4f} "
          f"excess_daymean_mean={np.mean(pm-e):.4f} excess_daymean_med={np.median(pm-e):.4f} excess_neg_days={int(((pm-e)<0).sum())}/{len(days)}")
    return e, pm
e5, pm5 = agg("worst5_entry_days", worst_days)
all_days = sorted(by_day); rest_days = [t for t in all_days if t not in worst_days]
agg("all21_2026_entry_days_context", all_days)
agg("rest16_2026_entry_days_context", rest_days)
# row-level pooled over the 5 days (all 15 picks vs worst10 subset)
rows5 = [x for x in s26 if x[0] in worst_days]
r5 = np.array([x[3] for x in rows5]); rw = np.array([x[3] for x in worst10])
ew_row = np.array([day_rec[x[0]]['ew'] for x in rows5])
ew_wrow = np.array([day_rec[x[0]]['ew'] for x in worst10])
print(f"POOL1099 worst5days_all_picks n={len(r5)} net_mean={r5.mean():.4f} net_med={np.median(r5):.4f} net_min={r5.min():.4f} net_max={r5.max():.4f} "
      f"row_weighted_ew20_mean={ew_row.mean():.4f} excess_net_mean={np.mean(r5-ew_row):.4f}")
print(f"POOL1099 worst10_rows n={len(rw)} net_mean={rw.mean():.4f} net_med={np.median(rw):.4f} "
      f"row_weighted_ew20_mean={ew_wrow.mean():.4f} excess_net_mean={np.mean(rw-ew_wrow):.4f} "
      f"ew_share_of_worst_mean={ew_wrow.mean()/rw.mean():.4f} (both negative => share of the fall matched by EW level; descriptive only)")
# sign classification per day, descriptive labels only (no threshold search)
for t in worst_days:
    d = day_rec[t]
    lab = "EW同跌" if d['ew'] < 0 else "EW未跌票独跌"
    print(f"CLASS1099 entry={p.days[t]} ew20={d['ew']:.4f} picks_net_mean={d['net_mean']:.4f} excess_net={d['net_mean']-d['ew']:.4f} label={lab}")
print(f"CLASS1099 worst5 ew_neg_days={int((e5<0).sum())}/5 picks_daymean_neg_days={int((pm5<0).sum())}/5 excess_neg_days={int(((pm5-e5)<0).sum())}/5")
print("WORST10_1099 2026 h=20 net (0.5%) with same-window EW20:")
for en,x,i,r,nd in worst10:
    print(f"WORST1099 sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} net={r:.4f} nDN={nd} ew20={day_rec[en]['ew']:.4f} excess_net={r-day_rec[en]['ew']:.4f}")
print("TRIALS1099 trials=1; descriptive EW20-vs-picks on frozen 1089 worst-10 5 entry days only, 0 new parameters, 0 search, NO filter/threshold proposed or tested; all21/rest16 printed as context only; panel 942 ext, engine 981")
print("NOTE1099 event layer double-counts overlapping panic days and ignores 3-slot occupancy/held names/capital, so n is event rows not trades; 5 entry days are selected ex post as worst-10 hosts (selection on outcome), EW comparison describes those days only and cannot estimate a rule's value; same-day 3 picks share one market shock, 20d windows of 2026-06-01/06-24 overlap, days not independent; EW20 bears no cost and mret clips |R|>0.25 to 0 and includes names the picks filter excludes (ST/price<3 etc), so EW is a market-level control not a tradable alternative, composition difference unverified; 2026 partial to 2026-12-11, 18 late-2026 rows excluded from hold20, unverified; 2026-12-09..11 isST placeholder False unverified; Cf dividend adjustment, delisted final-crash completeness, slippage beyond fixed cost unverified; pseudo-OOS selection bias (hist ~15000 param sets). Paper only, no orders.")
print("DONE1099")
