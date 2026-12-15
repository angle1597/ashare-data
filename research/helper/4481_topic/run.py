#!/usr/bin/env python3
"""4481 随机选股对照组1000次分布与候选所处分位 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若候选终值落在同日/同槽位随机选股分布的中间, 收益可由入场时点+槽位复利+盘面暴露解释,
 选股本身无证据; 若落在极右尾, 才说明选股超出同结构随机 (仍是样本内, 多重试验未校正).
对照构造 (只换选股, 其余全同):
 62: 同入场日 (候选日集合, 含爆发日候选>20不进槽的弃权日历), 同8槽/持10日/T+1/封涨停不买/跌停顺延卖/同成本;
     随机池=当日合格主板票 elig[t] (主板/上市>=120日/价>=3/PIT非ST/bad60=0/成交, 且当日成交非封涨停),
     排除已持有, 每日入场数封顶为配对候选种子日程当日实际入场数 (同数量: 候选池小+冷票跨日重复被已持有剔除
     使空槽闲置, 随机不许靠多交易改暴露/成本; 1000条候选种子日程与1000次随机一一配对).
     候选股本身也在随机池内 (不剔除).
 548: 同披露后入场日历 (69个事件日), 同单只1万整手/顺序不重叠/持5日/开盘封死不买/跌停顺延卖/同成本;
     随机池=当日合格主板票 (主板/PIT非ST/前收>=3/开盘非封死/整手可买/到期可卖), 不要求eps负转正也不要求低位冷票
     (二者正是被检验的选股条件), 每入场日随机抽1只.
 两候选基线assert复现4480: 62扣0.5%终值中位(30种子)2.7307, 548=1.9259, 不符停.
 随机1000次/候选, 种子1000000+sim. p值=(1+#{随机终值>=候选中位终值})/(1000+1), 分位=%随机<候选.
 成本三档0.25/0.5/1%由同一批腿的毛因子换算 (62: 槽内连乘(g-cost)后8槽均值; 548: 连乘1+f*(r-cost)), 主报0.5%.
 formal_pass=0: 本项是零假设对照审计, 不产生新策略, 不报过线.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
t0 = time.time()
W = pathlib.Path.home() / "workspace"
NRAND = 1000
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0_strategy_cells random_sims=2x{NRAND} (null-control audit only, no parameter search)")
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
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def dist_line(tag, arr, cand):
    a=np.asarray(arr,float)
    pct=float((a<cand).mean()*100); pval=float((1+(a>=cand).sum())/(len(a)+1))
    print(f"{tag} n={len(a)} mean={a.mean():.4f} sd={a.std(ddof=1):.4f} min={a.min():.4f} p5={np.percentile(a,5):.4f} "
          f"p10={np.percentile(a,10):.4f} p25={np.percentile(a,25):.4f} median={np.median(a):.4f} p75={np.percentile(a,75):.4f} "
          f"p90={np.percentile(a,90):.4f} p95={np.percentile(a,95):.4f} p99={np.percentile(a,99):.4f} max={a.max():.4f} "
          f"share_gt1={(a>1).mean():.4f} cand={cand:.4f} cand_percentile={pct:.2f} p_ge_cand={pval:.4f} "
          f"z_vs_rand={(cand-a.mean())/a.std(ddof=1):.3f} logz_vs_rand={(np.log(cand)-np.log(a).mean())/np.log(a).std(ddof=1):.3f}")
    return pct,pval

# checkpoints: year-end + ISO-week-end indices within window
ye={}; wk_end={}
for t in range(s,e+1):
    ye[yrs[t]]=t
    wk_end[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=t
wk_idx=np.array(sorted(wk_end.values()))
print(f"CHECKPOINTS year_ends=" + ",".join(f"{y}:{days[ye[y]]}" for y in sorted(ye)) + f" week_ends={len(wk_idx)}")

# ---------- 62 ----------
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
cv={}; rand_pool62={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii):
        cv[t]=ii
        rand_pool62[t]=np.where(elig[t]&~luS[t])[0]   # elig already implies traded
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)} "
      f"cand_pool_size_med={int(np.median([len(v) for v in cv.values()]))} "
      f"rand_pool_size_med={int(np.median([len(v) for v in rand_pool62.values()]))} "
      f"rand_pool_size_min={min(len(v) for v in rand_pool62.values())} rand_pool_size_max={max(len(v) for v in rand_pool62.values())} "
      f"note=same_entry_days_incl_burst_abstention_calendar")
def run62(seed, pool, candidate_mode, cap_dict=None):
    """8-slot engine identical to 4480 run62(cost) except pool; returns dict with
    slot gross leg factors (for 3 costs), daily eq at cost0.5% via slot caps, checkpoints, legs count.
    candidate_mode=True replicates 4480 RNG choice exactly (assert path)."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    slot_gross=[[] for _ in range(K)]; nlegs=0; entries={}
    eq_ye={}; eq_wk=[]; wk_set=set(wk_idx.tolist()); ye_set={v:k for k,v in ye.items()}
    peak=1.0; maxdd=0.0; eq_last=1.0
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                g=float(P[t,i]/P[ent[j],i]); cap[j]*=(g-0.005); slot_gross[j].append(g); nlegs+=1; hold_i[j]=-1
        if t<e and t in pool:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            if free:
                if candidate_mode:
                    cl=[i for i in pool[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                        entries[t]=len(pick)
                        for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+10
                else:
                    pl=pool[t]; chosen=set(); pick=[]
                    k=min(len(free),cap_dict.get(t,0))   # matched daily entry count from paired candidate schedule
                    free=free[:k]
                    while len(pick)<len(free):
                        i=int(pl[rng.integers(len(pl))])
                        if i in held or i in chosen: continue
                        chosen.add(i); pick.append(i)
                    entries[t]=len(pick)
                    for j,i in zip(free,pick): hold_i[j]=i; ent[j]=t; exd[j]=t+10
        v=float(cap.sum())
        for j in range(K):
            if hold_i[j]>=0: v+=cap[j]*(P[t,hold_i[j]]/P[ent[j],hold_i[j]]-1)
        eq_last=v; peak=max(peak,v); maxdd=min(maxdd,v/peak-1)
        if t in ye_set: eq_ye[ye_set[t]]=v
        if t in wk_set: eq_wk.append(v)
    # terminal eq marks still-open slots (entered <10d before e) to market with NO exit cost,
    # exactly as 4480 eq[-1]; closed legs carry (g-cost). Reproduce that for all 3 costs.
    open_gross=[float(P[e,hold_i[j]]/P[ent[j],hold_i[j]]) if hold_i[j]>=0 else 1.0 for j in range(K)]
    terms={}
    for cost in (0.0025,0.005,0.01):
        terms[cost]=float(np.mean([(np.prod([g-cost for g in slot_gross[j]]) if slot_gross[j] else 1.0)*open_gross[j]
                                   for j in range(K)]))
    return dict(terms=terms, eq_ye=eq_ye, eq_wk=np.array(eq_wk), maxdd=maxdd, nlegs=nlegs, eq_last=eq_last, entries=entries)

cand62=[run62(sd,cv,True) for sd in range(30)]
base62=float(np.median([x['terms'][0.005] for x in cand62]))
assert abs(base62-2.7307)<0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f} term_c025={np.median([x['terms'][0.0025] for x in cand62]):.4f} "
      f"term_c10={np.median([x['terms'][0.01] for x in cand62]):.4f} "
      f"p10_c05={np.percentile([x['terms'][0.005] for x in cand62],10):.4f} p90_c05={np.percentile([x['terms'][0.005] for x in cand62],90):.4f} "
      f"legs_med={int(np.median([x['nlegs'] for x in cand62]))} dd_med={np.median([x['maxdd'] for x in cand62]):.4f}")
cand_sched62=[run62(2000000+sim,cv,True) for sim in range(NRAND)]
print(f"CAND62_1000SEED term_c05_median={np.median([x['terms'][0.005] for x in cand_sched62]):.4f} "
      f"p10={np.percentile([x['terms'][0.005] for x in cand_sched62],10):.4f} p90={np.percentile([x['terms'][0.005] for x in cand_sched62],90):.4f} "
      f"legs_med={int(np.median([x['nlegs'] for x in cand_sched62]))} note=paired_schedules_for_random_entry_count_caps")
rand62=[run62(1000000+sim,rand_pool62,False,cap_dict=cand_sched62[sim]['entries']) for sim in range(NRAND)]
print(f"RAND62 done sims={len(rand62)} legs_med={int(np.median([x['nlegs'] for x in rand62]))} "
      f"legs_p10={int(np.percentile([x['nlegs'] for x in rand62],10))} legs_p90={int(np.percentile([x['nlegs'] for x in rand62],90))} "
      f"dd_med={np.median([x['maxdd'] for x in rand62]):.4f} dd_p10={np.percentile([x['maxdd'] for x in rand62],10):.4f}")
for cost,lab in [(0.0025,'c025'),(0.005,'c05'),(0.01,'c10')]:
    dist_line(f"DIST62 {lab}", [x['terms'][cost] for x in rand62],
              float(np.median([x['terms'][cost] for x in cand62])))
# candidate seed-level percentiles vs random (c05)
rt62=np.array([x['terms'][0.005] for x in rand62])
seed_pct62=[float((rt62<x['terms'][0.005]).mean()*100) for x in cand_sched62]
print(f"SEEDPCT62 cand_seed_percentile_vs_rand median={np.median(seed_pct62):.2f} p10={np.percentile(seed_pct62,10):.2f} "
      f"min={min(seed_pct62):.2f} max={max(seed_pct62):.2f} "
      f"note={NRAND}_candidate_RNG_seeds_each_vs_{NRAND}_random")
# segments + yearly (eq checkpoints, c05)
def seg_factors(eq_ye):
    out={'2021-2023':eq_ye[2023], '2024-2026':eq_ye[2026]/eq_ye[2023]}
    prev=1.0
    for y in range(2021,2027):
        out[str(y)]=eq_ye[y]/prev; prev=eq_ye[y]
    return out
cand_seg62={k:float(np.median([seg_factors(x['eq_ye'])[k] for x in cand62])) for k in seg_factors(cand62[0]['eq_ye'])}
for k in ['2021-2023','2024-2026']+[str(y) for y in range(2021,2027)]:
    a=np.array([seg_factors(x['eq_ye'])[k] for x in rand62]); c=cand_seg62[k]
    print(f"SEG62 {k} cand_med={c:.4f} rand_median={np.median(a):.4f} rand_p10={np.percentile(a,10):.4f} rand_p90={np.percentile(a,90):.4f} "
          f"cand_percentile={(a<c).mean()*100:.2f} p_ge_cand={(1+(a>=c).sum())/(len(a)+1):.4f}")
# weekly t per sim (log weekly eq returns)
def week_t(eq_wk):
    return tstat(np.diff(np.log(eq_wk)))
cand_wt62=np.array([week_t(x['eq_wk']) for x in cand62]); rand_wt62=np.array([week_t(x['eq_wk']) for x in rand62])
print(f"WEEKT62 cand_med={np.median(cand_wt62):.3f} cand_p10={np.percentile(cand_wt62,10):.3f} cand_p90={np.percentile(cand_wt62,90):.3f} "
      f"rand_median={np.median(rand_wt62):.3f} rand_p90={np.percentile(rand_wt62,90):.3f} rand_p99={np.percentile(rand_wt62,99):.3f} "
      f"cand_percentile={(rand_wt62<np.median(cand_wt62)).mean()*100:.2f} nweeks={len(wk_idx)-1}")

# ---------- 548 ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].sort_values(['code6','pub'])
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
sell=np.isfinite(C)&(R>-0.095); jdx=np.arange(N)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(sell[_t],_t,_nxt); _next[_t]=_nxt
CAP=10000.0
keep=[]; last={}
for c,sd in zip(allr.code6,allr.pub):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
sig=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: sig[bi,code_idx[code]]=True
sig[:s]=False; sig[e+1:]=False
low=np.zeros((T,N),bool); low[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig=sig&low
by={}; rand_pool548={}
for t in range(s,e+1):
    if not sig[t].any(): continue
    ex_tgt=t+5-1
    if ex_tgt>=T: continue
    ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
    ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
    lst=[]
    for i in np.where(sig[t])[0]:
        o=O[t,i]
        if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<3.0 or o>=1.095*Cf[t-1,i] or not ok[i]: continue
        sh=int(CAP//(o*100))*100
        if sh<=0: continue
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t])))
    if lst:
        by[t]=lst
        # random qualified pool same day: main/PIT-nonST/prevclose>=3/open finite not sealed/lot/exit-ok
        o=O[t]; elig548=main&np.isfinite(o)&(o>0)&(ISST[t]<0.5)&(Cf[t-1]>=3.0)&(o<1.095*Cf[t-1])&ok
        ii=np.where(elig548)[0]
        rl=[]
        for i in ii:
            sh=int(CAP//(o[i]*100))*100
            if sh<=0: continue
            rl.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o[i]/CAP),r=float(C[ex_all[i],i]/o[i]-1),yr=int(yrs[t])))
        rand_pool548[t]=rl
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)} rand_pool_size_med={int(np.median([len(v) for v in rand_pool548.values()]))} "
      f"rand_pool_size_min={min(len(v) for v in rand_pool548.values())} rand_pool_size_max={max(len(v) for v in rand_pool548.values())} "
      f"note=same_disclosure_entry_calendar_no_eps_no_lowcold_requirement_in_random_pool")
def basket548(seed, pool):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(pool):
        if t<=free: continue
        tr=pool[t][int(rng.integers(len(pool[t])))]; taken.append(tr); free=tr['ex']
    terms={cost:float(np.prod([1+x['f']*(x['r']-cost) for x in taken])) if taken else 1.0
           for cost in (0.0025,0.005,0.01)}
    eq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in taken])
    maxdd=float(np.min(eq/np.maximum.accumulate(eq)-1)) if len(eq)>1 else 0.0
    return dict(terms=terms,taken=taken,maxdd=maxdd)
cand548=[basket548(sd,by) for sd in range(30)]
base548=float(np.median([x['terms'][0.005] for x in cand548]))
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f} term_c025={np.median([x['terms'][0.0025] for x in cand548]):.4f} "
      f"term_c10={np.median([x['terms'][0.01] for x in cand548]):.4f} "
      f"p10_c05={np.percentile([x['terms'][0.005] for x in cand548],10):.4f} p90_c05={np.percentile([x['terms'][0.005] for x in cand548],90):.4f} "
      f"trades_med={int(np.median([len(x['taken']) for x in cand548]))} dd_med={np.median([x['maxdd'] for x in cand548]):.4f}")
rand548=[basket548(1000000+sim,rand_pool548) for sim in range(NRAND)]
print(f"RAND548 done sims={len(rand548)} trades_med={int(np.median([len(x['taken']) for x in rand548]))} "
      f"trades_p10={int(np.percentile([len(x['taken']) for x in rand548],10))} trades_p90={int(np.percentile([len(x['taken']) for x in rand548],90))} "
      f"dd_med={np.median([x['maxdd'] for x in rand548]):.4f} dd_p10={np.percentile([x['maxdd'] for x in rand548],10):.4f}")
for cost,lab in [(0.0025,'c025'),(0.005,'c05'),(0.01,'c10')]:
    dist_line(f"DIST548 {lab}", [x['terms'][cost] for x in rand548],
              float(np.median([x['terms'][cost] for x in cand548])))
rt548=np.array([x['terms'][0.005] for x in rand548])
seed_pct548=[float((rt548<x['terms'][0.005]).mean()*100) for x in cand548]
print(f"SEEDPCT548 cand_seed_percentile_vs_rand median={np.median(seed_pct548):.2f} min={min(seed_pct548):.2f} max={max(seed_pct548):.2f} "
      f"note=30_candidate_RNG_seeds_each_vs_{NRAND}_random")
def seg548(taken):
    out={}
    for lab,(y0,y1) in [('2021-2023',(2021,2023)),('2024-2026',(2024,2026))]+[(str(y),(y,y)) for y in range(2021,2027)]:
        f=[1+x['f']*(x['r']-0.005) for x in taken if y0<=x['yr']<=y1]
        out[lab]=float(np.prod(f)) if f else 1.0
    return out
for k in ['2021-2023','2024-2026']+[str(y) for y in range(2021,2027)]:
    a=np.array([seg548(x['taken'])[k] for x in rand548])
    c=float(np.median([seg548(x['taken'])[k] for x in cand548]))
    print(f"SEG548 {k} cand_med={c:.4f} rand_median={np.median(a):.4f} rand_p10={np.percentile(a,10):.4f} rand_p90={np.percentile(a,90):.4f} "
          f"cand_percentile={(a<c).mean()*100:.2f} p_ge_cand={(1+(a>=c).sum())/(len(a)+1):.4f}")
def week_t548(taken):
    wk={}
    for x in taken:
        wk.setdefault(datetime.date.fromisoformat(days[x['en']]).isocalendar()[:2],[]).append(x['r']-0.005)
    return tstat([np.mean(v) for v in wk.values()]), len(wk)
cand_wt548=np.array([week_t548(x['taken'])[0] for x in cand548])
rand_wt548=np.array([week_t548(x['taken'])[0] for x in rand548])
print(f"WEEKT548 cand_med={np.median(cand_wt548):.3f} cand_p10={np.percentile(cand_wt548,10):.3f} cand_p90={np.percentile(cand_wt548,90):.3f} "
      f"rand_median={np.median(rand_wt548):.3f} rand_p90={np.percentile(rand_wt548,90):.3f} rand_p99={np.percentile(rand_wt548,99):.3f} "
      f"cand_percentile={(rand_wt548<np.median(cand_wt548)).mean()*100:.2f} "
      f"note=basket_trades_grouped_ISOweek_mean_net_return_t")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
print("NOTE random control preserves entry calendar/slot/holding/cost/limit rules and changes only stock selection; "
      "it does NOT correct in-sample rule discovery or cumulative multiple testing (62 burst-day variant and 548 were both found in-sample), "
      "so a small p here is necessary-not-sufficient evidence, not out-of-sample proof")
print("formal_pass=0 (random-selection null-control audit only; frozen paper-only candidates unchanged, no pass claimed)")
