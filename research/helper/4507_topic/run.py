#!/usr/bin/env python3
"""4507 62扩槽容量敏感性审计(续4502): 预注册12/16槽 vs 冻结8槽.
机制: 4502显示错过占可行动候选0.7698且同日配对质量差~0, 机会成本在容量不在选票;
 若容量真是绑定约束, 扩槽(单槽权重1/K等比缩放、总资金=1、其余全部冻结)应提高
 占用暴露与终值且回撤不失控; 若供给/相关性使边际腿摊薄, 终值增益小或回撤恶化.
 只测预注册12/16两格, 不扫其它槽数/阈值; 样本内敏感性不采纳为新规则, formal_pass=0.
口径同4502: 主板/PIT isST<0.5剔真实ST/含面板内退市/上市>=120日/bad60=0/价>=3;
 信号u=t-1, t收盘入场->t+10收盘离场(跌停封死/停牌顺延, 入场封涨停剔除);
 爆发日raw>20弃权; 已持同票剔除; 随机抽取30种子; 成本0.25/0.5/1%.
 基线8槽assert复现终值2.7307/911腿. 占用率=每日入场后占用槽数/K均值;
 暴露=占用槽市值/净值均值. 对照=主板合格池等权腿+同日同量随机腿.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=2 (preregistered K=12,16 only; no other slot count, no threshold scan)")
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
                week_t=tstat(wret),nweeks=len(wret),legs=float(np.median(legs_list)),
                term_p10_seed=float(np.percentile(eqs[:,-1],10)))

# candidate pool identical to 4502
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
cv={}; raw_cnt={}
for t in range(s,e):
    raw_cnt[t]=int(mask[t-1].sum())
    if raw_cnt[t]>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_total=sum(len(v) for v in cv.values())
print(f"CAND62 total={cand_total} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f}")
assert cand_total==6258 and len(cv)==1182

def run62(seed,cost,K):
    w0=1.0/K
    rng=np.random.default_rng(seed)
    cap=np.full(K,w0); state=np.zeros(K,int)
    hold_i=np.full(K,-1); ent_day=np.zeros(K,int); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]; fate=[]
    occ=np.zeros(e-s+1); expo=np.zeros(e-s+1)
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
                    fate.append((t,i,'entered' if i in pickset else 'missed_overflow'))
                for j,i in zip(free,pick):
                    i=int(i); hold_i[j]=i; exd[j]=t+10; state[j]=1
                    ent_day[j]=t; ent_f[j]=P[t,i]
            elif cl:
                for i in cl: fate.append((t,i,'missed_full'))
        v=cap.copy()
        for j in range(K):
            if state[j]==1: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum(); occ[t-s]=float((state==1).sum())
        expo[t-s]=float(v[state==1].sum()/eq[t-s]) if eq[t-s]>0 else 0.0
    return eq,legs,fate,occ,expo

results={}
for K in (8,12,16):
    bycost={}; daily=None
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,K) for sd in range(30)]
        eqs=np.array([x[0] for x in rr])
        bycost[cost]=(metrics(eqs,[len(x[1]) for x in rr]),eqs,rr)
        if cost==0.005: daily=rr
    m,eqs,_=bycost[0.005]
    # occupancy / fate / leg stats at cost 0.5% (fate & occ cost-independent)
    occ_rate=np.array([x[3].mean()/K for x in daily])
    occ_slots=np.array([x[3].mean() for x in daily])
    full_share=np.array([(x[3]>=K).mean() for x in daily])
    expo=np.array([x[4].mean() for x in daily])
    cats={}
    for c in ('entered','missed_full','missed_overflow','held_dup'):
        cats[c]=float(np.median([sum(1 for _,_,cc in x[2] if cc==c) for x in daily]))
    missed=cats['missed_full']+cats['missed_overflow']
    leg_net=np.array([np.mean([mult-1 for _,_,_,mult in x[1]]) for x in daily])
    leg_win=np.array([np.mean([mult>1 for _,_,_,mult in x[1]]) for x in daily])
    leg_hit50=np.array([np.mean([mult-1>=0.5 for _,_,_,mult in x[1]]) for x in daily])
    for x in daily: assert len(x[2])==cand_total
    yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"K{K} w0={1/K:.4f} term_c025={bycost[0.0025][0]['term']:.4f} term_c05={m['term']:.4f} term_c10={bycost[0.01][0]['term']:.4f} "
          f"p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} "
          f"week_t={m['week_t']:.3f} nweeks={m['nweeks']} legs_med={m['legs']:.0f} {yrf}")
    print(f"K{K}_OCC occ_slots_mean_med={np.median(occ_slots):.4f} occ_rate_med={np.median(occ_rate):.4f} "
          f"full_day_share_med={np.median(full_share):.4f} expo_mean_med={np.median(expo):.4f} idle_cash_share_med={1-np.median(expo):.4f} "
          f"entered_med={cats['entered']:.0f} missed_full_med={cats['missed_full']:.0f} missed_overflow_med={cats['missed_overflow']:.0f} "
          f"missed_all_med={missed:.0f} held_dup_med={cats['held_dup']:.0f} "
          f"missed_share_entered_plus_missed_med={missed/(cats['entered']+missed):.4f} "
          f"leg_mean_net_c05_med={np.median(leg_net):.4f} leg_win_med={np.median(leg_win):.4f} leg_hit50_med={np.median(leg_hit50):.4f}")
    results[K]=dict(m=m,eqs=eqs,daily=daily,bycost=bycost,cats=cats,missed=missed,
                    occ_rate=float(np.median(occ_rate)),expo=float(np.median(expo)))

base=results[8]['m']
assert abs(base['term']-2.7307)<0.00005 and base['legs']==911, "62 replica failed"
print(f"REPLICA_OK 62 baseline K8 term_c05={base['term']:.4f} legs_med={base['legs']:.0f}")

for K in (12,16):
    m=results[K]['m']
    ratio_seeds=results[K]['eqs'][:,-1]/results[8]['eqs'][:,-1]
    dd_k=np.array([np.min(q/np.maximum.accumulate(q)-1) for q in results[K]['eqs']])
    dd_8=np.array([np.min(q/np.maximum.accumulate(q)-1) for q in results[8]['eqs']])
    print(f"DIFF K{K}_vs_K8 term_ratio_med={m['term']/base['term']:.4f} term_diff={m['term']-base['term']:+.4f} "
          f"dd_diff={m['dd']-base['dd']:+.4f} seg1_ratio={m['seg1']/base['seg1']:.4f} seg2_ratio={m['seg2']/base['seg2']:.4f} "
          f"week_t_diff={m['week_t']-base['week_t']:+.3f} legs_diff={m['legs']-base['legs']:+.0f} "
          f"occ_rate_diff={results[K]['occ_rate']-results[8]['occ_rate']:+.4f} expo_diff={results[K]['expo']-results[8]['expo']:+.4f} "
          f"paired_seed_term_ratio_med={np.median(ratio_seeds):.4f} paired_seed_ratio_p10={np.percentile(ratio_seeds,10):.4f} "
          f"paired_seed_ratio_p90={np.percentile(ratio_seeds,90):.4f} share_seeds_K_beats_K8={np.mean(ratio_seeds>1):.4f} "
          f"share_seeds_dd_shallower={np.mean(dd_k>dd_8):.4f} (same seed index, rng stream differs by draw size; descriptive)")

# controls: mainboard eligible EW leg + matched random (same as 4502)
def leg_stats_gross(gross,cost=0.005):
    g=np.asarray(gross,float); net=g-1-cost
    return dict(n=len(g),mean=float(net.mean()),med=float(np.median(net)),win=float((net>0).mean()),hit50=float((net>=0.5).mean()))
ar=np.arange(N); ew_gross_by_day={}; pool_by_day={}
for t in sorted(cv):
    pool=np.where(elig[t-1]&traded[t]&elig[t]&~luS[t])[0]
    ex=np.full(N,min(t+10,e),dtype=int)
    for _ in range(60):
        blocked=(ex<e)&(~traded[ex,ar]|dnS[ex,ar])
        if not blocked.any(): break
        ex[blocked]+=1
    gross_all=P[ex,ar]/P[t,ar]
    ew_gross_by_day[t]=gross_all[pool]; pool_by_day[t]=(pool,gross_all[pool])
ew_day_mean=np.array([ew_gross_by_day[t].mean() for t in sorted(cv)])
ew_leg=leg_stats_gross(np.concatenate([ew_gross_by_day[t] for t in sorted(cv)]))
print(f"CTRL_EW mainboard_elig_EW_leg n_stockdays={ew_leg['n']} cand_days={len(cv)} pool_per_day_mean={np.mean([len(pool_by_day[t][0]) for t in cv]):.1f} "
      f"mean_net_c025={ew_leg['mean']+0.0025:.4f} mean_net_c05={ew_leg['mean']:.4f} mean_net_c10={ew_leg['mean']-0.005:.4f} "
      f"daymean_net_c05={ew_day_mean.mean()-1-0.005:.4f} med_net_c05={ew_leg['med']:.4f} win={ew_leg['win']:.4f} hit50={ew_leg['hit50']:.4f}")
# candidate leg gross for entered weekly-vs-EW
def leg_gross(t,i):
    x=min(t+10,e)
    while x<e and not (traded[x,i] and not dnS[x,i]): x+=1
    return float(P[x,i]/P[t,i])
cand_gross={(t,int(i)):leg_gross(t,int(i)) for t,ii in cv.items() for i in ii}
ewmap={t:ew_gross_by_day[t].mean() for t in cv}
for K in (8,12,16):
    daily=results[K]['daily']
    rand=[]; wts=[]; wmeans=[]; wn=[]
    for sd,x in enumerate(daily):
        rng=np.random.default_rng(10000+sd)
        ent_cnt=Counter(t for t,i,c in x[2] if c=='entered')
        ge=[]
        for t in sorted(cv):
            if ent_cnt.get(t,0): ge.extend(rng.choice(pool_by_day[t][1],ent_cnt[t],replace=False))
        rand.append(leg_stats_gross(ge))
        wk=defaultdict(list)
        for t,i,c in x[2]:
            if c=='entered': wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]].append(cand_gross[(t,i)]-ewmap[t])
        wv=[float(np.mean(v)) for v in wk.values()]
        wts.append(tstat(wv)); wmeans.append(float(np.mean(wv))); wn.append(len(wv))
    leg_mean_med=float(np.median([np.mean([mult-1 for _,_,_,mult in x[1]]) for x in daily]))
    print(f"CTRL K{K} entered_leg_mean_net_c05_med={leg_mean_med:.4f} minus_EWdaymean={leg_mean_med-(ew_day_mean.mean()-1-0.005):+.4f} "
          f"matched_random_mean_net_c05_med={float(np.median([r['mean'] for r in rand])):.4f} "
          f"entered_minus_random_med={float(np.median([np.mean([mult-1 for _,_,_,mult in daily[k][1]])-rand[k]['mean'] for k in range(30)])):+.4f} "
          f"weekly_entered_minus_EW nweeks_med={float(np.median(wn)):.0f} weekly_diff_mean_med={float(np.median(wmeans)):.4f} weekly_t_med={float(np.median(wts)):.3f}")

print("NOTE K variants: total capital=1, w0=1/K, idle slot cash earns 0, all other rules frozen; entered fate partitions sum to 6258 per seed per K (assert)")
print("NOTE in-sample capacity sensitivity only; adopting 12/16 would need preregistered OOS/paper evidence, not this run")
print("NOTE 2026 partial to 2026-11-30; rolling OOS not applicable to same-sample sensitivity")
print("formal_pass=0 (capacity sensitivity audit only; frozen paper-only 62 K=8 unchanged, 12/16 not adopted as new rule)")
