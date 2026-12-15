#!/usr/bin/env python3
"""4497 62候选供给结构逐年审计: 候选日/爆发日(>20弃权)/枯竭日占比与槽位占用率逐年, 判定供给是否衰减.
机制一句: 若62供给衰减, 逐年候选/日与候选日占比应下行、爆发/枯竭占比上行、8槽占用率与入槽腿密度
 下滑; 若逐年大体稳定或仅随合格池规模同比例波动, 供给未衰减, 终值波动另有原因. 只判定不改冻结
 规则, formal_pass=0.
口径: 入场日t in [s,e-1](信号u=t-1收盘已知,t收盘入场)为供给分母, 按t所在年归属(2026至11-30
 部分年); raw=mask[u]计数; 爆发日 raw>20(弃权,候选清零); 候选日 非爆发且过滤后候选>0;
 枯竭日 非爆发且过滤后候选=0(附raw=0子集); 三类划分全部入场日. 对照组=同日合格池elig[u]规模,
 候选/千合格与raw/千合格逐年, 区分供给衰减与合格池收缩. 槽位占用率=30种子8槽基线模拟逐日
 (入场后占用槽/8)逐年均值取种子中位; 附空槽/候选/实际填入逐日中位与入槽腿/百入场日.
统一标准: 主板前缀/含面板内退市/PIT isST<0.5剔真实ST/T+1(入场封涨停luS剔除可替补,离场收盘
 跌停封死dnS顺延)/成本0.25,0.5,1%(主报0.5%)/周等权t/两段(2021-23 vs 2024-26).
基线assert复现: 候选6258、1182日、扣0.5%终值中位2.7307、腿中位911, 不符停. formal_pass=0.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (supply audit only, no rule variant, no threshold scan)")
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

# ---------- 62 engine (identical to 4493 base) + daily slot records ----------
def run62(seed,cost):
    K=8; w0=0.125
    rng=np.random.default_rng(seed)
    cap=np.full(K,w0); state=np.zeros(K,int)
    hold_i=np.full(K,-1); ent_day=np.zeros(K,int); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]
    occ_day=np.zeros(e-s+1); free_day=np.zeros(e-s+1); fill_day=np.zeros(e-s+1)
    for t in range(s,e+1):
        for j in range(K):
            if state[j]!=1 or t<exd[j]: continue
            i=hold_i[j]
            if (traded[t,i] and not dnS[t,i]) or t==e:
                mult=float(P[t,i]/ent_f[j]-cost)
                cap[j]*=mult; legs.append((int(ent_day[j]),int(i),int(t),mult))
                state[j]=0; hold_i[j]=-1
        if t<e:
            free=[j for j in range(K) if state[j]==0]
            free_day[t-s]=len(free)
            if t in cv:
                held=set(h for h in hold_i if h>=0)
                cl=[int(i) for i in cv[t] if i not in held]
                if free and cl:
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    fill_day[t-s]=len(pick)
                    for j,i in zip(free,pick):
                        i=int(i); hold_i[j]=i; exd[j]=t+10; state[j]=1
                        ent_day[j]=t; ent_f[j]=P[t,i]
        occ_day[t-s]=float((state==1).sum())/K
        v=cap.copy()
        for j in range(K):
            if state[j]==1: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs,occ_day,free_day,fill_day

bycost={}; daily=None
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr])
    bycost[cost]=metrics(eqs,[len(x[1]) for x in rr])
    if cost==0.005:
        daily=rr
m=bycost[0.005]
yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
print(f"BASE62 term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
      f"p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} "
      f"week_t={m['week_t']:.3f} nweeks={m['nweeks']} legs_med={m['legs']:.0f} {yrf}")
assert abs(m['term']-2.7307)<0.00005, f"62 replica failed {m['term']}"
assert m['legs']==911, f"62 legs replica failed {m['legs']}"
print(f"REPLICA_OK 62 baseline={m['term']:.4f} legs_med={m['legs']:.0f}")

# ---------- supply structure by entry year / segment ----------
occ_all=np.array([x[2] for x in daily])    # 30 x (e-s+1), index t-s
free_all=np.array([x[3] for x in daily])
fill_all=np.array([x[4] for x in daily])
legs_by_seed=[x[1] for x in daily]
def supply(ts,label):
    ts=list(ts); n=len(ts)
    burst=[t for t in ts if raw_cnt[t]>20]
    cand=[t for t in ts if t in cv]
    dry=[t for t in ts if raw_cnt[t]<=20 and t not in cv]
    raw0=[t for t in ts if raw_cnt[t]==0]
    assert len(burst)+len(cand)+len(dry)==n
    ctot=sum(len(cv[t]) for t in cand)
    raw_tot=sum(raw_cnt[t] for t in ts)
    raw_nonburst=sum(raw_cnt[t] for t in ts if raw_cnt[t]<=20)
    elig_mean=np.mean([elig_cnt[t] for t in ts])
    occ_yr=np.median([occ_all[k,[t-s for t in ts]].mean() for k in range(30)])
    free_mean=np.median([free_all[k,[t-s for t in ts]].mean() for k in range(30)])
    fill_mean=np.median([fill_all[k,[t-s for t in ts]].mean() for k in range(30)])
    legs_yr=np.median([sum(1 for en,_,_,_ in legs if en in set(ts)) for legs in legs_by_seed])
    # unfilled free slot-days: free>fill on entry days (per seed mean, median)
    unfilled=np.median([(free_all[k,[t-s for t in ts]]-fill_all[k,[t-s for t in ts]]).mean() for k in range(30)])
    print(f"SUPPLY {label} entry_days={n} cand_days={len(cand)}({len(cand)/n:.4f}) burst_days={len(burst)}({len(burst)/n:.4f}) "
          f"dry_days={len(dry)}({len(dry)/n:.4f}) raw0_days={len(raw0)}({len(raw0)/n:.4f}) "
          f"cand_total={ctot} cand_per_entryday={ctot/n:.4f} cand_per_candday={ctot/len(cand) if cand else float('nan'):.4f} "
          f"cand_med_candday={np.median([len(cv[t]) for t in cand]) if cand else float('nan'):.1f} "
          f"raw_total={raw_tot} raw_per_entryday={raw_tot/n:.4f} raw_nonburst_per_entryday={raw_nonburst/n:.4f} "
          f"burst_raw_mean={np.mean([raw_cnt[t] for t in burst]) if burst else float('nan'):.2f} "
          f"elig_mean={elig_mean:.1f} cand_per_1000elig={ctot/n/elig_mean*1000:.4f} raw_per_1000elig={raw_tot/n/elig_mean*1000:.4f} "
          f"slot_occ_med={occ_yr:.4f} free_slots_per_day_med={free_mean:.4f} fill_per_day_med={fill_mean:.4f} "
          f"unfilled_free_per_day_med={unfilled:.4f} legs_entered_med={legs_yr:.0f} legs_per_100entrydays={legs_yr/n*100:.2f}")
    return dict(n=n,cand_share=len(cand)/n,burst_share=len(burst)/n,dry_share=len(dry)/n,
                cand_per_day=ctot/n,occ=float(occ_yr),elig=float(elig_mean),
                cand_per_1000elig=ctot/n/elig_mean*1000,legs100=legs_yr/n*100)
yearly={}
for yr in range(2021,2027):
    yearly[yr]=supply([t for t in range(s,e) if yrs[t]==yr],f"y{yr}")
supply([t for t in range(s,e) if yrs[t]==2021 and int(days[t][5:7])<=6],"y2021H1_warmup_check")
supply([t for t in range(s,e) if yrs[t]==2021 and int(days[t][5:7])>6],"y2021H2_warmup_check")
seg1=supply([t for t in range(s,e) if yrs[t]<=2023],"seg1_2021_23")
seg2=supply([t for t in range(s,e) if yrs[t]>=2024],"seg2_2024_26")
full=supply(list(range(s,e)),"full")
for k in ("cand_share","burst_share","dry_share","cand_per_day","cand_per_1000elig","occ","elig","legs100"):
    print(f"SEG_DIFF {k} seg1={seg1[k]:.4f} seg2={seg2[k]:.4f} diff={seg2[k]-seg1[k]:+.4f} ratio={seg2[k]/seg1[k]:.4f}")
# descriptive yearly trend (2021-2025 full years only; 2026 partial excluded), OLS slope/yr + corr
for k in ("cand_share","burst_share","dry_share","cand_per_day","cand_per_1000elig","occ","elig"):
    x=np.arange(2021,2026,dtype=float); y=np.array([yearly[yr][k] for yr in range(2021,2026)])
    slope=float(np.polyfit(x,y,1)[0]); corr=float(np.corrcoef(x,y)[0,1])
    print(f"TREND_2021_2025 {k} slope_per_year={slope:+.4f} corr={corr:+.3f} y2021={y[0]:.4f} y2025={y[-1]:.4f} y2026partial={yearly[2026][k]:.4f}")
# longest dry/burst stretches + max gap between candidate days, full window
cand_ts=sorted(cv)
gaps=np.diff(cand_ts)
print(f"GAP cand_day_gap_max={int(gaps.max())} cand_day_gap_p90={np.percentile(gaps,90):.1f} "
      f"share_gaps_gt5={(gaps>5).mean():.4f} share_gaps_gt10={(gaps>10).mean():.4f}")
for yr in range(2021,2027):
    ts=[t for t in range(s,e) if yrs[t]==yr]
    run=maxrun=0
    for t in ts:
        run=run+1 if t not in cv else 0; maxrun=max(maxrun,run)
    print(f"NOCAND_STREAK y{yr} max_consecutive_noncand_entrydays={maxrun}")
print("NOTE 2026 is partial (entry days to 2026-11-29, window ends 2026-11-30); yearly rates are per entry day, counts not directly comparable")
print("NOTE occupancy measured after entry each window day (incl. final day e in full-window sim; yearly/segment occupancy uses entry days only)")
print("NOTE burst days discard raw candidates by frozen rule; raw_total includes burst-day raw counts, cand_total is post-abstention post-filter supply actually usable")
print("formal_pass=0 (supply-structure audit only; frozen paper-only 62 unchanged)")
