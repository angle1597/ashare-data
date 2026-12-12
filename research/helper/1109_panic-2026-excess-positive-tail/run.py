#!/usr/bin/env python3
"""1109 panic 2026 positive-tail composition (1104对照, reuses 1104 code/definitions verbatim):
top5 excess entry days + 2026-07-07 (+0.4004) decomposition, descriptive only.
Original 1104 docstring follows: panic 2026 ALL entry days excess distribution (1099对照):
same event layer as 1089/1099 (panic day t-1 nDN>=50, top3 panic_picks(t-1)
filtered entry t tradable & R[t]<0.095, entry t close, exit t+20 close Cf
ratio, net=gross-0.005, NO slot accounting). For ALL 21 entry days in 2026
with hold20 exit inside window: day-mean net of that day's top3 minus
contemporaneous main-board EW20 = prod_{k=t+1..t+20}(1+p.mret[k])-1
(mret = 981 Panel daily mean Rc of main traded non-bad names; EW no cost).
Report distribution (quantiles/sd/IQR/sign/bins/corr) of excess, picks
day-mean and EW20, and where the 1099 tail 5 days (worst-10 hosts
2026-02-02/06-01/06-24/09-29/10-23) rank inside the 21 (rank 1 = smallest).
Descriptive only, trials=1, no filter/threshold proposed or tested, no search.
Assert vs 1089/1099 aggregates. Engine helper981, panel helper942,
window 2021-01-04..2026-12-11 (12-09..11 isST unverified).
P2 anchor: three-leg eq net (981) recomputed, same as 1099."""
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
print("CONV1109 event layer = 1089: panic day t-1 nDN>=50, picks=panic_picks(t-1) top3 filtered entry t tradable C finite & R[t]<0.095, entry t close, exit t+20 close Cf ratio plain (no limit-down deferral), net=gross-0.005; NO slot accounting, overlapping entries double-counted, not a portfolio; EW20(t)=prod_{k=t+1..t+20}(1+p.mret[k])-1, mret=981 Panel daily mean Rc (R clipped |R|>0.25 to 0) over main traded non-bad names, EW bears NO cost (picks net bears 0.005, so excess net-vs-EW is 0.005 lower than gross-vs-EW; both printed); descriptive trials=1, no filter proposed")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = m.weekly_log(ew, dates)
print(f"EW1109 term={ew[-1]:.4f} mdd={m.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1109 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={m.stats([m.mdd(e) for e in legs[leg]])[0]:.4f} nseeds={len(eqs)}")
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
print(f"EVENT1109 panic_entry_days={entry_days} event_rows_top3={len(rows)}")
tr20 = [(en, en+20, i, float(p.Cf[en+20,i]/p.Cf[en,i]-1-0.005), int(p.nDN[en-1]))
        for en,i in rows if en+20 <= b]
excl26 = [(en,i) for en,i in rows if en+20 > b and int(p.days[en][:4])==2026]
r_all = np.array([x[3] for x in tr20])
print(f"ASSERT1109 h=20 all_years n={len(r_all)} net_mean={r_all.mean():.4f} expected1089=0.0615 p10={np.percentile(r_all,10):.4f} min={r_all.min():.4f}")
assert abs(r_all.mean()-0.0615) < 5e-5 and len(r_all)==219
s26 = sorted([x for x in tr20 if int(p.days[x[0]][:4])==2026], key=lambda z: z[3])
r26 = np.array([x[3] for x in s26])
print(f"ASSERT1109 2026 n={len(r26)} entry_days={len(set(x[0] for x in s26))} excluded_exit_beyond={len(excl26)} net_mean={r26.mean():.4f} expected1089=0.0067 net_med={np.median(r26):.4f} expected1089=-0.0081 p10={np.percentile(r26,10):.4f} expected1089=-0.1785 min={r26.min():.4f} expected1089=-0.2996")
assert len(r26)==63 and abs(np.percentile(r26,10)-(-0.1785))<5e-5 and abs(r26.min()-(-0.2996))<5e-5
assert abs(r26.mean()-0.0067)<5e-5 and abs(np.median(r26)-(-0.0081))<5e-5
worst10 = s26[:10]
w_ndn = np.array([x[4] for x in worst10], dtype=float)
worst_days = sorted(set(x[0] for x in worst10))
exp_dates = ['2026-02-02','2026-06-01','2026-06-24','2026-09-29','2026-10-23']
exp_ndn = [55,59,50,72,58]
print(f"ASSERT1109 worst10 n={len(worst10)} net_mean={np.mean([x[3] for x in worst10]):.4f} expected1089=-0.2158 nDN_med={np.median(w_ndn):.1f} expected1089=58.5 nDN_max={int(w_ndn.max())} distinct_entry_days={len(worst_days)} dates={[p.days[d] for d in worst_days]} nDN={[int(p.nDN[d-1]) for d in worst_days]}")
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
print("DAY1109 5 worst-10 entry days (EW20 no cost; picks net incl -0.005; excess=net_mean-EW20):")
for t in worst_days:
    d = day_rec[t]; sub = sorted(by_day[t], key=lambda z: z[3])
    picks = ",".join(f"{p.syms[x[2]]}:{x[3]:.4f}" + ("*" if (x[0],x[2]) in worst_set else "") for x in sub)
    print(f"DAY1109 entry={p.days[t]} trigger={p.days[t-1]} exit={p.days[t+20]} nDN={d['ndn']} "
          f"ew20={d['ew']:.4f} picks_n={d['n']} picks_net_mean={d['net_mean']:.4f} picks_net_med={d['net_med']:.4f} "
          f"picks_gross_mean={d['net_mean']+0.005:.4f} excess_net={d['net_mean']-d['ew']:.4f} excess_gross={d['net_mean']+0.005-d['ew']:.4f} "
          f"worst_n={d['wn']} worst_net_mean={d['wmean']:.4f} worst_excess_net={d['wmean']-d['ew']:.4f} picks[{picks}] (*=in worst10)")
def agg(tag, days):
    e = np.array([day_rec[t]['ew'] for t in days])
    pm = np.array([day_rec[t]['net_mean'] for t in days])
    print(f"AGG1109 {tag} n_days={len(days)} ew20_mean={e.mean():.4f} ew20_med={np.median(e):.4f} ew20_min={e.min():.4f} ew20_max={e.max():.4f} "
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
print(f"POOL1109 worst5days_all_picks n={len(r5)} net_mean={r5.mean():.4f} net_med={np.median(r5):.4f} net_min={r5.min():.4f} net_max={r5.max():.4f} "
      f"row_weighted_ew20_mean={ew_row.mean():.4f} excess_net_mean={np.mean(r5-ew_row):.4f}")
print(f"POOL1109 worst10_rows n={len(rw)} net_mean={rw.mean():.4f} net_med={np.median(rw):.4f} "
      f"row_weighted_ew20_mean={ew_wrow.mean():.4f} excess_net_mean={np.mean(rw-ew_wrow):.4f} "
      f"ew_share_of_worst_mean={ew_wrow.mean()/rw.mean():.4f} (both negative => share of the fall matched by EW level; descriptive only)")
# sign classification per day, descriptive labels only (no threshold search)
for t in worst_days:
    d = day_rec[t]
    lab = "EW同跌" if d['ew'] < 0 else "EW未跌票独跌"
    print(f"CLASS1109 entry={p.days[t]} ew20={d['ew']:.4f} picks_net_mean={d['net_mean']:.4f} excess_net={d['net_mean']-d['ew']:.4f} label={lab}")
print(f"CLASS1109 worst5 ew_neg_days={int((e5<0).sum())}/5 picks_daymean_neg_days={int((pm5<0).sum())}/5 excess_neg_days={int(((pm5-e5)<0).sum())}/5")
print("WORST10_1109 2026 h=20 net (0.5%) with same-window EW20:")
for en,x,i,r,nd in worst10:
    print(f"WORST1109 sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} net={r:.4f} nDN={nd} ew20={day_rec[en]['ew']:.4f} excess_net={r-day_rec[en]['ew']:.4f}")
# ---- 1109 main: distribution over ALL 21 2026 entry days + tail-5 position ----
# day_rec/all_days/worst_days already built above (1099口径); excess = picks day-mean net - EW20
exc = {t: day_rec[t]['net_mean'] - day_rec[t]['ew'] for t in all_days}
E = np.array([day_rec[t]['ew'] for t in all_days])
PM = np.array([day_rec[t]['net_mean'] for t in all_days])
X = np.array([exc[t] for t in all_days])
assert len(all_days) == 21 and len(worst_days) == 5
# assert vs 1099 AGG all21/rest16/worst5 (rounded 4dp in 1099 output)
print(f"ASSERT1109 vs1099 all21 ew_mean={E.mean():.4f} exp=0.0071 ew_med={np.median(E):.4f} exp=0.0227 "
      f"picks_mean={PM.mean():.4f} exp=0.0067 picks_med={np.median(PM):.4f} exp=-0.0106 "
      f"excess_mean={X.mean():.4f} exp=-0.0004 excess_med={np.median(X):.4f} exp=-0.0259 excess_neg={int((X<0).sum())}/21 exp=13/21")
assert abs(E.mean()-0.0071) < 5e-5 and abs(np.median(E)-0.0227) < 5e-5
assert abs(PM.mean()-0.0067) < 5e-5 and abs(np.median(PM)-(-0.0106)) < 5e-5
assert abs(X.mean()-(-0.0004)) < 5e-5 and abs(np.median(X)-(-0.0259)) < 5e-5 and int((X<0).sum()) == 13
def dist(tag, v):
    q = np.percentile(v, [0,10,25,50,75,90,100])  # linear interp, numpy default
    print(f"DIST1109 {tag} n={len(v)} mean={v.mean():.4f} sd_ddof1={v.std(ddof=1):.4f} "
          f"min={q[0]:.4f} p10={q[1]:.4f} p25={q[2]:.4f} med={q[3]:.4f} p75={q[4]:.4f} p90={q[5]:.4f} max={q[6]:.4f} "
          f"iqr={q[4]-q[2]:.4f} range={q[6]-q[0]:.4f} neg={int((v<0).sum())}/{len(v)} pos={int((v>0).sum())}/{len(v)}")
    return q
dist("excess_net_daymean_minus_EW20_all21", X)
dist("picks_net_daymean_all21", PM)
dist("EW20_all21", E)
print(f"DIST1109 excess_gross_note gross excess = net excess +0.005 exactly (EW no cost, picks net bears 0.005): "
      f"gross_mean={X.mean()+0.005:.4f} gross_med={np.median(X)+0.005:.4f} gross_neg={int(((X+0.005)<0).sum())}/21")
# fixed descriptive bins for excess (counting only, NOT a filter/threshold proposal)
edges = [(-np.inf,-0.10),(-0.10,-0.05),(-0.05,0.0),(0.0,0.05),(0.05,0.10),(0.10,np.inf)]
labels = ["<=-0.10","(-0.10,-0.05]","(-0.05,0]","(0,0.05]","(0.05,0.10]",">0.10"]
for (lo,hi),lab in zip(edges,labels):
    c = int(((X>lo)&(X<=hi)).sum()) if np.isfinite(lo) else int((X<=hi).sum())
    if lab==">0.10": c = int((X>0.10).sum())
    print(f"BIN1109 excess_net {lab} days={c}/21 share={c/21:.4f}")
def rankdata(v):  # average ranks, 1=smallest
    order = np.argsort(v, kind='stable'); r = np.empty(len(v), dtype=float); r[order] = np.arange(1, len(v)+1)
    return r
def corr(u, v): return float(np.corrcoef(u, v)[0,1])
print(f"CORR1109 n=21 pearson_picks_vs_EW20={corr(PM,E):.4f} pearson_excess_vs_EW20={corr(X,E):.4f} "
      f"spearman_picks_vs_EW20={corr(rankdata(PM),rankdata(E)):.4f} spearman_excess_vs_EW20={corr(rankdata(X),rankdata(E)):.4f} "
      f"(descriptive, overlapping 20d windows, not independent, no significance claim)")
# sorted all-21 table by excess ascending; * = 1099 tail-5 day
order = sorted(all_days, key=lambda t: exc[t])
ranks_x = {t:i+1 for i,t in enumerate(order)}
ranks_e = {t:i+1 for i,t in enumerate(sorted(all_days, key=lambda t: day_rec[t]['ew']))}
ranks_p = {t:i+1 for i,t in enumerate(sorted(all_days, key=lambda t: day_rec[t]['net_mean']))}
print("ALL21_1109 sorted by excess_net ascending (rank1=smallest; *=1099 tail5 worst-10 host day):")
for t in order:
    d = day_rec[t]
    print(f"ALL21_1109 excess_rank={ranks_x[t]}/21 entry={p.days[t]}{'*' if t in worst_days else ''} trigger={p.days[t-1]} exit={p.days[t+20]} nDN={d['ndn']} "
          f"ew20={d['ew']:.4f} ew_rank={ranks_e[t]}/21 picks_net_daymean={d['net_mean']:.4f} picks_rank={ranks_p[t]}/21 "
          f"excess_net={exc[t]:.4f} excess_gross={exc[t]+0.005:.4f} worst10_n={d['wn']}")
# tail-5 position summary
tx = np.array([exc[t] for t in worst_days]); rx = [ranks_x[t] for t in worst_days]
re_ = [ranks_e[t] for t in worst_days]; rp = [ranks_p[t] for t in worst_days]
print(f"TAIL5_1109 days={[p.days[t] for t in worst_days]} excess_ranks_asc={rx} ew_ranks_asc={re_} picks_ranks_asc={rp} "
      f"excess_mean={tx.mean():.4f} excess_med={np.median(tx):.4f} excess_min={tx.min():.4f} excess_max={tx.max():.4f} "
      f"in_bottom5_excess={int(sum(1 for r in rx if r<=5))}/5 in_bottom10_excess={int(sum(1 for r in rx if r<=10))}/5 "
      f"in_bottom5_picks={int(sum(1 for r in rp if r<=5))}/5 in_bottom5_EW={int(sum(1 for r in re_ if r<=5))}/5")
for t in worst_days:
    print(f"TAIL5_1109 entry={p.days[t]} excess_net={exc[t]:.4f} excess_rank={ranks_x[t]}/21 pct_rank_le={(ranks_x[t]-1)/20:.4f} "
          f"ew20={day_rec[t]['ew']:.4f} ew_rank={ranks_e[t]}/21 picks_net_daymean={day_rec[t]['net_mean']:.4f} picks_rank={ranks_p[t]}/21")
rest_x = np.array([exc[t] for t in rest_days])
print(f"REST16_1109 excess_mean={rest_x.mean():.4f} excess_med={np.median(rest_x):.4f} excess_min={rest_x.min():.4f} excess_max={rest_x.max():.4f} excess_neg={int((rest_x<0).sum())}/16 "
      f"(1099 exp mean=0.0260 med=0.0004 neg=8/16)")
assert abs(rest_x.mean()-0.0260) < 5e-5 and abs(np.median(rest_x)-0.0004) < 5e-5

# ---- 1109 main: positive tail composition vs 1104 (descriptive only) ----
# reuse exc/day_rec/by_day/all_days/X from 1104口径 above; excess=day-mean net - EW20
assert len(all_days)==21 and abs(X.mean()-(-0.0004))<5e-5 and abs(np.median(X)-(-0.0259))<5e-5 and int((X<0).sum())==13
top5 = sorted(all_days, key=lambda t: exc[t], reverse=True)[:5]
pos = X[X>0]; neg = X[X<0]
top5_x = np.array([exc[t] for t in top5])
print(f"ASSERT1109 vs1104 all21 excess_mean={X.mean():.4f} exp=-0.0004 excess_med={np.median(X):.4f} exp=-0.0259 excess_neg={int((X<0).sum())}/21 exp=13/21 excess_pos={int((X>0).sum())}/21")
print(f"TAILPOS1109 pos_days={len(pos)}/21 pos_sum={pos.sum():.4f} pos_mean={pos.mean():.4f} neg_days={len(neg)}/21 neg_sum={neg.sum():.4f} neg_mean={neg.mean():.4f} all21_sum={X.sum():.4f} top5_sum={top5_x.sum():.4f} top5_mean={top5_x.mean():.4f} top5_share_of_pos_sum={top5_x.sum()/pos.sum():.4f} rest_pos_sum={pos.sum()-top5_x.sum():.4f} rest_pos_days={len(pos)-5}")
for rk,t in enumerate(top5,1):
    d=day_rec[t]; sub=sorted(by_day[t], key=lambda z: z[3], reverse=True)
    picks=",".join(f"{p.syms[x[2]]}:{x[3]:.4f}" for x in sub)
    print(f"TOP5_1109 pos_rank={rk}/5 excess_rank_asc={ranks_x[t]}/21 entry={p.days[t]} trigger={p.days[t-1]} exit={p.days[t+20]} nDN={d['ndn']} picks_n={d['n']} picks_net_daymean={d['net_mean']:.4f} picks_net_med={d['net_med']:.4f} ew20={d['ew']:.4f} excess_net={exc[t]:.4f} excess_gross={exc[t]+0.005:.4f} share_of_pos_sum={exc[t]/pos.sum():.4f} share_of_top5_sum={exc[t]/top5_x.sum():.4f} picks[{picks}]")
t07=[t for t in all_days if p.days[t]=="2026-07-07"]
assert len(t07)==1; t07=t07[0]; d07=day_rec[t07]
assert abs(exc[t07]-0.4004)<5e-5, exc[t07]
sub07=sorted(by_day[t07], key=lambda z: z[3], reverse=True)
picks07=",".join(f"{p.syms[x[2]]}:{x[3]:.4f}" for x in sub07)
nets07=np.array([x[3] for x in sub07])
rest_x07=np.array([exc[t] for t in all_days if t!=t07])
print(f"DAY0707_1109 entry={p.days[t07]} trigger={p.days[t07-1]} exit={p.days[t07+20]} nDN={d07['ndn']} picks_n={d07['n']} picks_net_daymean={d07['net_mean']:.4f} picks_net_med={d07['net_med']:.4f} picks_net_min={nets07.min():.4f} picks_net_max={nets07.max():.4f} ew20={d07['ew']:.4f} excess_net={exc[t07]:.4f} excess_gross={exc[t07]+0.005:.4f} picks[{picks07}]")
print(f"DAY0707_1109 share_of_pos_sum={exc[t07]/pos.sum():.4f} share_of_top5_sum={exc[t07]/top5_x.sum():.4f} ratio_to_second={exc[t07]/exc[top5[1]]:.4f} second_excess={exc[top5[1]]:.4f} second_entry={p.days[top5[1]]} contribution_to_all21_mean={exc[t07]/21:.4f} offset_share_of_neg_sum_abs={exc[t07]/abs(neg.sum()):.4f} ex0707_n=20 ex0707_excess_mean={rest_x07.mean():.4f} ex0707_excess_med={np.median(rest_x07):.4f} ex0707_neg={int((rest_x07<0).sum())}/20 ex0707_pos_sum={rest_x07[rest_x07>0].sum():.4f}")
# per-pick decomposition on 07-07: each pick net-EW, mean = excess
for x in sub07:
    print(f"PICK0707_1109 sym={p.syms[x[2]]} net={x[3]:.4f} ew20={d07['ew']:.4f} pick_excess_net={x[3]-d07['ew']:.4f} contrib_to_day_excess={(x[3]-d07['ew'])/d07['n']:.4f} share_of_day_excess={(x[3]-d07['ew'])/d07['n']/exc[t07]:.4f}")
print(f"TOP5AGG1109 picks_n_total={sum(day_rec[t]['n'] for t in top5)} picks_daymean_mean={np.mean([day_rec[t]['net_mean'] for t in top5]):.4f} ew20_mean={np.mean([day_rec[t]['ew'] for t in top5]):.4f} excess_mean={top5_x.mean():.4f} ew_neg_days={int(sum(1 for t in top5 if day_rec[t]['ew']<0))}/5")
print("TRIALS1109 trials=1; positive-tail composition: top5 excess entry days + 2026-07-07 decomposition, reusing 1104 all-21 excess, 0 new parameters, 0 search, NO filter/threshold proposed or tested (bins are counting only); panel 942 ext, engine 981")
print("NOTE1109 event layer double-counts overlapping panic days and ignores 3-slot occupancy/held names/capital, so n is event rows not trades; tail 5 entry days are selected ex post as worst-10 hosts (selection on outcome), their ranks describe position only and cannot estimate a rule's value; all-21 distribution is 2026-only, small n=21; same-day 3 picks share one market shock, 20d windows of 2026-06-01/06-24 overlap, days not independent; EW20 bears no cost and mret clips |R|>0.25 to 0 and includes names the picks filter excludes (ST/price<3 etc), so EW is a market-level control not a tradable alternative, composition difference unverified; 2026 partial to 2026-12-11, 18 late-2026 rows excluded from hold20, unverified; 2026-12-09..11 isST placeholder False unverified; Cf dividend adjustment, delisted final-crash completeness, slippage beyond fixed cost unverified; pseudo-OOS selection bias (hist ~15000 param sets). Paper only, no orders.")
print("DONE1109")
