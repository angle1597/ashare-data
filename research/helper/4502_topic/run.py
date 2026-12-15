#!/usr/bin/env python3
"""4502 62槽位满错过候选审计: 八槽满/溢出被错过候选假设腿 vs 实际入槽腿.
机制: 62入槽为候选池随机抽取(无排序技能), 槽位约束若只是截断供给, 错过腿与入槽腿
 同分布、机会成本只在数量(供给浪费)不在质量; 若错过腿系统性更好/更差, 则满槽时点/
 状态与候选质量相关, 约束有真实机会成本或反而起过滤作用. 只判定不改冻结规则.
口径: 候选6258条逐条归类 entered/missed_full(空槽0)/missed_overflow(0<空槽<候选数
 未抽中)/held_dup(已持有同票,非槽位错过); 爆发日raw>20弃权单独计数不入错过.
 错过假设腿同口径 t收盘入场->t+10收盘(跌停封死/停牌顺延) 成本0.25/0.5/1%, 标注
 非可执行组合(无资金槽位/重叠/同票重复). 30种子逐种子统计取中位; 同日配对差与
 按周等权t; 对照=主板合格池等权腿+同日同量随机抽取. 主板/PIT isST/含退市/T+1
 涨跌停限制同4497. 基线assert复现2.7307/911腿. formal_pass=0, 不测槽位数变体.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板)
"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import Counter, defaultdict
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (slot-missed audit only, no rule variant, no threshold scan)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} entry_days={e-s} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list):
    med=np.median(eqs,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(eqs.shape[0])
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
                week_t=tstat(wret),nweeks=len(wret),legs=float(np.median(legs_list)))

# ---------- 62 candidate pool (identical to 4493) ----------
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}; raw_cnt={}; elig_cnt={}
for t in range(s,e):
    raw_cnt[t]=int(mask[t-1].sum()); elig_cnt[t]=int(elig[t-1].sum())
    if raw_cnt[t]>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_total=sum(len(v) for v in cv.values())
print(f"CAND62 total={cand_total} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f} cand_per_day_med={np.median([len(v) for v in cv.values()]):.1f}")
assert cand_total==6258 and len(cv)==1182, f"candidate replica failed {cand_total} {len(cv)}"

# ---------- hypothetical leg gross (same entry/exit/cost basis as engine) ----------
def leg_gross(t,i):
    x=min(t+10,e)
    while x<e and not (traded[x,i] and not dnS[x,i]): x+=1
    return float(P[x,i]/P[t,i]), x
# precompute gross for all candidate instances
cand_gross={}
for t,ii in cv.items():
    for i in ii:
        cand_gross[(t,int(i))]=leg_gross(t,int(i))[0]

# ---------- 62 engine (identical to 4497/4493 base) + candidate fate records ----------
def run62(seed,cost):
    K=8; w0=0.125
    rng=np.random.default_rng(seed)
    cap=np.full(K,w0); state=np.zeros(K,int)
    hold_i=np.full(K,-1); ent_day=np.zeros(K,int); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]; fate=[]  # fate: (t,i,cat) cat entered/missed_full/missed_overflow/held_dup
    for t in range(s,e+1):
        for j in range(K):
            if state[j]!=1 or t<exd[j]: continue
            i=hold_i[j]
            if (traded[t,i] and not dnS[t,i]) or t==e:
                mult=float(P[t,i]/ent_f[j]-cost)
                cap[j]*=mult; legs.append((int(ent_day[j]),int(i),int(t),mult))
                state[j]=0; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if state[j]==0]
            held=set(h for h in hold_i if h>=0)
            cl=[]
            for i in cv[t]:
                i=int(i)
                if i in held: fate.append((t,i,'held_dup'))
                else: cl.append(i)
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                pickset=set(int(x) for x in pick)
                for i in cl:
                    if i in pickset: fate.append((t,i,'entered'))
                    else: fate.append((t,i,'missed_overflow'))  # 0<free<len(cl), not drawn
                for j,i in zip(free,pick):
                    i=int(i); hold_i[j]=i; exd[j]=t+10; state[j]=1
                    ent_day[j]=t; ent_f[j]=P[t,i]
            elif cl:
                for i in cl: fate.append((t,i,'missed_full'))  # free==0
        v=cap.copy()
        for j in range(K):
            if state[j]==1: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs,fate

bycost={}; daily=None
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr])
    bycost[cost]=metrics(eqs,[len(x[1]) for x in rr])
    if cost==0.005: daily=rr
m=bycost[0.005]
yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
print(f"BASE62 term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
      f"p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} "
      f"week_t={m['week_t']:.3f} nweeks={m['nweeks']} legs_med={m['legs']:.0f} {yrf}")
assert abs(m['term']-2.7307)<0.00005 and m['legs']==911, "62 replica failed"
print(f"REPLICA_OK 62 baseline={m['term']:.4f} legs_med={m['legs']:.0f}")

# fate partition assert + entered gross matches engine legs (cost 0.5%)
for eq,legs,fate in daily:
    assert len(fate)==cand_total, len(fate)
    legmap={(en,i):mult for en,i,_,mult in legs}
    open_end=[(t,i) for t,i,c in fate if c=='entered' and (t,i) not in legmap]
    assert all(t+10>e for t,i in open_end)  # engine: entered within 10d of e, still open/marked at e
    assert sum(1 for _,_,c in fate if c=='entered')==len(legs)+len(open_end)
    for t,i,c in fate:
        if c=='entered' and (t,i) in legmap:
            assert abs((cand_gross[(t,i)]-0.005)-legmap[(t,i)])<1e-9
print(f"FATE_CHECK entered+missed_full+missed_overflow+held_dup=6258 per seed; entered closed-leg gross-cost matches engine mult (assert); "
      f"open_at_e_med={float(np.median([sum(1 for t,i,c in fate if c=='entered' and t+10>e) for _,_,fate in daily])):.0f} entered within 10d of window end still open in engine, hypothetical gross truncated at e same basis for missed")
burst_days=[t for t in range(s,e) if raw_cnt[t]>20]
print(f"BURST_SEPARATE burst_days={len(burst_days)} burst_raw_total={sum(raw_cnt[t] for t in burst_days)} "
      f"(>20 abstention by frozen rule, excluded from slot-missed; raw unfiltered, not fate-counted)")

def leg_stats(gross,cost=0.005):
    g=np.asarray(gross,float); net=g-1-cost
    if len(g)==0: return dict(n=0,mean=np.nan,med=np.nan,win=np.nan,hit50=np.nan,p10=np.nan,p90=np.nan,meanlog=np.nan,sumn=np.nan)
    return dict(n=len(g),mean=float(net.mean()),med=float(np.median(net)),win=float((net>0).mean()),
                hit50=float((net>=0.5).mean()),p10=float(np.percentile(net,10)),p90=float(np.percentile(net,90)),
                meanlog=float(np.log(np.maximum(g-cost,1e-9)).mean()),sumn=float(net.sum()))
def med_seed(vals): return float(np.median(vals))
CATS=['entered','missed_full','missed_overflow','missed_all','held_dup']
# per-seed stats
per={c:[] for c in CATS}; diffs=[]; daydiffs_all=[]; weekdiffs_all=[]
for eq,legs,fate in daily:
    g={c:[] for c in CATS}; byday=defaultdict(lambda: defaultdict(list))
    for t,i,c in fate:
        gg=cand_gross[(t,i)]; g[c].append(gg); byday[t][c].append(gg)
        if c in ('missed_full','missed_overflow'): g['missed_all'].append(gg); byday[t]['missed_all'].append(gg)
    st={c:leg_stats(g[c]) for c in CATS}
    for c in CATS: per[c].append(st[c])
    diffs.append(st['entered']['mean']-st['missed_all']['mean'])
    dd=[]
    for t,dmap in byday.items():
        if dmap['entered'] and dmap['missed_all']:
            dd.append((t,float(np.mean(dmap['entered'])-np.mean(dmap['missed_all']))))
    daydiffs_all.append(dd)
    wk=defaultdict(list)
    for t,v in dd: wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]].append(v)
    weekdiffs_all.append([float(np.mean(v)) for v in wk.values()])
for c in CATS:
    for cost in (0.0025,0.005,0.01):
        # mean net shifts by cost exactly; recompute median-seed mean at each cost from gross mean
        pass
    n=med_seed([x['n'] for x in per[c]])
    print(f"FATE {c} n_med={n:.0f} n_p10={np.percentile([x['n'] for x in per[c]],10):.0f} n_p90={np.percentile([x['n'] for x in per[c]],90):.0f} "
          f"share_cand_med={med_seed([x['n']/cand_total for x in per[c]]):.4f} "
          f"mean_net_c025_med={med_seed([x['mean']+0.0025 for x in per[c]]):.4f} mean_net_c05_med={med_seed([x['mean'] for x in per[c]]):.4f} "
          f"mean_net_c10_med={med_seed([x['mean']-0.005 for x in per[c]]):.4f} med_net_c05_med={med_seed([x['med'] for x in per[c]]):.4f} "
          f"win_med={med_seed([x['win'] for x in per[c]]):.4f} hit50_med={med_seed([x['hit50'] for x in per[c]]):.4f} "
          f"hit50_n_med={med_seed([x['hit50']*x['n'] for x in per[c]]):.1f} "
          f"p10_net_med={med_seed([x['p10'] for x in per[c]]):.4f} p90_net_med={med_seed([x['p90'] for x in per[c]]):.4f} "
          f"meanlog_c05_med={med_seed([x['meanlog'] for x in per[c]]):.4f} sum_net_c05_med={med_seed([x['sumn'] for x in per[c]]):.4f}")
ent_n=med_seed([x['n'] for x in per['entered']]); mis_n=med_seed([x['n'] for x in per['missed_all']])
print(f"WASTE missed_share_of_entered_plus_missed_med={med_seed([per['missed_all'][k]['n']/(per['entered'][k]['n']+per['missed_all'][k]['n']) for k in range(30)]):.4f} "
      f"missed_per_entered_med={med_seed([per['missed_all'][k]['n']/per['entered'][k]['n'] for k in range(30)]):.4f} "
      f"missed_per_candday_med={mis_n/len(cv):.4f}")
# day-type counts per seed
for label,cat in [('full_days','missed_full'),('overflow_days','missed_overflow'),('any_missed_days','missed_all')]:
    cnts=[]
    for eq,legs,fate in daily:
        cnts.append(len(set(t for t,i,c in fate if c==cat or (cat=='missed_all' and c in ('missed_full','missed_overflow')))))
    print(f"DAYS {label}_med={med_seed(cnts):.0f} share_canddays_med={med_seed(cnts)/len(cv):.4f} share_entrydays_med={med_seed(cnts)/(e-s):.4f}")
print(f"DIFF entered_minus_missed mean_net_diff_med={med_seed(diffs):.4f} diff_p10={np.percentile(diffs,10):.4f} diff_p90={np.percentile(diffs,90):.4f} "
      f"share_seeds_entered_better={np.mean([d>0 for d in diffs]):.4f} (30 seeds share same data, descriptive not independent-sample t)")
dd_med=[float(np.median([v for _,v in dd])) for dd in daydiffs_all]
dd_mean=[float(np.mean([v for _,v in dd])) for dd in daydiffs_all]
dd_t=[tstat([v for _,v in dd]) for dd in daydiffs_all]
dd_n=[len(dd) for dd in daydiffs_all]
wk_t=[tstat(w) for w in weekdiffs_all]; wk_mean=[float(np.mean(w)) for w in weekdiffs_all]; wk_n=[len(w) for w in weekdiffs_all]
print(f"SAMEDAY_PAIR days_both_med={med_seed(dd_n):.0f} daily_mean_gross_diff_mean_med={med_seed(dd_mean):.4f} daily_diff_median_med={med_seed(dd_med):.4f} "
      f"daily_diff_t_med={med_seed(dd_t):.3f} share_days_entered_better_med={med_seed([np.mean([v>0 for _,v in dd]) for dd in daydiffs_all]):.4f}")
print(f"WEEK_PAIR nweeks_med={med_seed(wk_n):.0f} weekly_eqwt_diff_mean_med={med_seed(wk_mean):.4f} weekly_diff_t_med={med_seed(wk_t):.3f} "
      f"weekly_t_p10={np.percentile(wk_t,10):.3f} weekly_t_p90={np.percentile(wk_t,90):.3f}")

# segment / yearly (per-seed, median across seeds)
def slice_stats(ts,label):
    ts=set(ts); rows=[]
    for eq,legs,fate in daily:
        ge=[cand_gross[(t,i)] for t,i,c in fate if c=='entered' and t in ts]
        gm=[cand_gross[(t,i)] for t,i,c in fate if c in ('missed_full','missed_overflow') and t in ts]
        se,sm=leg_stats(ge),leg_stats(gm)
        rows.append((se,sm))
    print(f"SLICE {label} entered_n_med={med_seed([r[0]['n'] for r in rows]):.0f} entered_mean_net_c05_med={med_seed([r[0]['mean'] for r in rows]):.4f} "
          f"entered_win_med={med_seed([r[0]['win'] for r in rows]):.4f} entered_hit50_med={med_seed([r[0]['hit50'] for r in rows]):.4f} "
          f"missed_n_med={med_seed([r[1]['n'] for r in rows]):.0f} missed_mean_net_c05_med={med_seed([r[1]['mean'] for r in rows]):.4f} "
          f"missed_win_med={med_seed([r[1]['win'] for r in rows]):.4f} missed_hit50_med={med_seed([r[1]['hit50'] for r in rows]):.4f} "
          f"diff_mean_med={med_seed([r[0]['mean']-r[1]['mean'] for r in rows]):.4f} "
          f"missed_share_med={med_seed([r[1]['n']/(r[0]['n']+r[1]['n']) if r[0]['n']+r[1]['n'] else np.nan for r in rows]):.4f}")
slice_stats([t for t in range(s,e) if yrs[t]<=2023],"seg1_2021_23")
slice_stats([t for t in range(s,e) if yrs[t]>=2024],"seg2_2024_26")
for yr in range(2021,2027):
    slice_stats([t for t in range(s,e) if yrs[t]==yr],f"y{yr}")

# ---------- controls: mainboard eligible EW leg + matched random ----------
# pool per candidate entry day: elig[t-1]&traded[t]&elig[t]&~luS[t] (same timing filters, no cold mask)
ar=np.arange(N)
ew_gross_by_day={}; pool_by_day={}
for t in sorted(cv):
    pool=np.where(elig[t-1]&traded[t]&elig[t]&~luS[t])[0]
    pool_by_day[t]=pool
    ex=np.full(N,min(t+10,e),dtype=int)
    for _ in range(60):
        blocked=(ex<e)&(~traded[ex,ar]|dnS[ex,ar])
        if not blocked.any(): break
        ex[blocked]+=1
    gross_all=P[ex,ar]/P[t,ar]
    ew_gross_by_day[t]=gross_all[pool]
    pool_by_day[t]=(pool,gross_all[pool])
ew_day_mean=np.array([ew_gross_by_day[t].mean() for t in sorted(cv)])
ew_leg=leg_stats(np.concatenate([ew_gross_by_day[t] for t in sorted(cv)]))
print(f"CTRL_EW mainboard_elig_EW_leg n_stockdays={ew_leg['n']} cand_days={len(cv)} pool_per_day_mean={np.mean([len(pool_by_day[t][0]) for t in cv]):.1f} "
      f"mean_net_c025={ew_leg['mean']+0.0025:.4f} mean_net_c05={ew_leg['mean']:.4f} mean_net_c10={ew_leg['mean']-0.005:.4f} "
      f"daymean_net_c05={ew_day_mean.mean()-1-0.005:.4f} med_net_c05={ew_leg['med']:.4f} win={ew_leg['win']:.4f} hit50={ew_leg['hit50']:.4f}")
# matched random: per seed draw entered-count per day from pool; also missed-count draw for missed comparison
rand_ent=[]; rand_mis=[]
for sd,(eq,legs,fate) in enumerate(daily):
    rng=np.random.default_rng(10000+sd)
    ent_cnt=Counter(t for t,i,c in fate if c=='entered')
    mis_cnt=Counter(t for t,i,c in fate if c in ('missed_full','missed_overflow'))
    ge=[]; gm=[]
    for t in sorted(cv):
        pool,gross=pool_by_day[t]
        if ent_cnt.get(t,0): ge.extend(rng.choice(gross,ent_cnt[t],replace=False))
        if mis_cnt.get(t,0): gm.extend(rng.choice(gross,mis_cnt[t],replace=False))
    rand_ent.append(leg_stats(ge)); rand_mis.append(leg_stats(gm))
print(f"CTRL_RAND matched_random_enteredcount n_med={med_seed([x['n'] for x in rand_ent]):.0f} mean_net_c05_med={med_seed([x['mean'] for x in rand_ent]):.4f} "
      f"win_med={med_seed([x['win'] for x in rand_ent]):.4f} hit50_med={med_seed([x['hit50'] for x in rand_ent]):.4f}")
print(f"CTRL_RAND matched_random_missedcount n_med={med_seed([x['n'] for x in rand_mis]):.0f} mean_net_c05_med={med_seed([x['mean'] for x in rand_mis]):.4f} "
      f"win_med={med_seed([x['win'] for x in rand_mis]):.4f} hit50_med={med_seed([x['hit50'] for x in rand_mis]):.4f}")
print(f"CTRL_DIFF entered_minus_EWdaymean={med_seed([x['mean'] for x in per['entered']])-(ew_day_mean.mean()-1-0.005):.4f} "
      f"missed_minus_EWdaymean={med_seed([x['mean'] for x in per['missed_all']])-(ew_day_mean.mean()-1-0.005):.4f} "
      f"entered_minus_random_med={med_seed([per['entered'][k]['mean']-rand_ent[k]['mean'] for k in range(30)]):.4f} "
      f"missed_minus_random_med={med_seed([per['missed_all'][k]['mean']-rand_mis[k]['mean'] for k in range(30)]):.4f}")
# weekly entered/missed leg mean minus EW (weeks with legs), per seed median t
for cat in ('entered','missed_all'):
    wts=[]; wmeans=[]; wn=[]
    ewmap={t:ew_gross_by_day[t].mean() for t in cv}
    for eq,legs,fate in daily:
        wk=defaultdict(list)
        for t,i,c in fate:
            hit=(c==cat) or (cat=='missed_all' and c in ('missed_full','missed_overflow'))
            if hit: wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]].append(cand_gross[(t,i)]-ewmap[t])
        wv=[float(np.mean(v)) for v in wk.values()]
        wts.append(tstat(wv)); wmeans.append(float(np.mean(wv))); wn.append(len(wv))
    print(f"WEEK_CTRL {cat}_minus_EW nweeks_med={med_seed(wn):.0f} weekly_diff_mean_med={med_seed(wmeans):.4f} weekly_t_med={med_seed(wts):.3f}")
print("NOTE missed hypothetical legs use identical t close entry, t+10 close exit with dnS/nontraded deferral, same cost; they are NOT an executable portfolio (no capital/slot, overlapping, same stock may repeat across days/seeds)")
print("NOTE entered vs missed within same candidate pool is random-draw vs not-drawn/full-slot: ex-ante no selection skill in engine, so mean diff near 0 is the mechanism null; full-slot days differ by timing/state, overflow days are pure random non-draw")
print("NOTE 2026 partial to 2026-11-30; rolling OOS not applicable to same-sample audit")
print("formal_pass=0 (slot-missed opportunity-cost audit only; frozen paper-only 62 unchanged, no slot-count variant tested)")
