#!/usr/bin/env python3
"""773 T+1与涨跌停约束下成交率逐年统计 (W4 + 冷门, 纸面, 零新参/零搜索).
W4冻结(761/44): t-1涨停(R>=9.5%)、t-2无涨停、主板、t-1 PIT非ST、价>=3、rp60<=0.5
  为开盘前候选(信号); 入场日t开盘∈前收[0.96,0.97]才触发买入(开盘价), 次日收盘卖,
  停牌(无收盘)/跌停收盘(R<=-9.5%)顺延(761 exit_day原样); 单票1万100股整手30seeds.
  注: 若以触发后信号为分母买入成交率恒=100%(同义反复), 故分母=开盘前候选,
  分开记: 停牌不可买 / 一字涨停不可买 / 开盘不在带内(触发未中, 非约束失败) / 带内成交.
冷门冻结(769/62): elig&mask候选, 入场日门(主板等权>MA20)开才计信号, 次日收盘买,
  跳过停牌/封涨停(luS: R>=9.5%且收盘贴最高)/入场日失效(elig不满足); 持10日收盘卖,
  跌停封死(dnS: R<=-9.5%且收盘贴最低)/停牌顺延; 8槽30seeds.
一字涨停=O=H=L且O/前收-1>=9.5%; 停牌=~traded(收盘非有限或量<=0).
卖出顺延天数=实际离场-计划离场(交易日); 未到期/面板外不进卖出分母, 单列pending.
咬合: 不可买/顺延子集的假设收益(封板价/顺延增量)只作反事实参照, 不可执行.
面板 cache_full5_v2+bs_aligned_v2 (~/workspace/18w-work, W4_DATA_DIR可覆盖), 止2026-12-08.
"""
import os, json, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE=os.environ.get('W4_DATA_DIR',os.path.expanduser('~/workspace/18w-work'))
d=np.load(f'{BASE}/data/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{BASE}/bs_aligned_v2.npz',allow_pickle=True); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
T,N=C.shape
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
LU=valid&(R>=0.095)
oneword=np.zeros_like(traded)
oneword[1:]=traded[1:]&np.isfinite(O[1:])&(np.abs(O[1:]-H[1:])<1e-9)&(np.abs(O[1:]-L[1:])<1e-9)&(O[1:]/Cf[:-1]-1>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
S,E=didx['2021-01-04'],didx['2026-11-30']
print(f'DATA773 panel {T}x{N} {days[0]}..{days[-1]} entry_window={days[S]}..{days[E-1]}(range(S,E)) main_all={bool(main.all())}')
P=np.cumprod(1+Rc,axis=0)
def f4(x): return 'nan' if x is None or (isinstance(x,float) and np.isnan(x)) else f'{x:.4f}'
def dist(a):
    a=np.array(a); return {int(k):int((a==k).sum()) for k in sorted(set(a.tolist()))} if len(a) else {}
def bite(name,rets):
    r=np.array([x for x in rets if np.isfinite(x)])
    print(f'BITE773 {name} n={len(r)} mean={f4(r.mean() if len(r) else np.nan)} median={f4(np.median(r) if len(r) else np.nan)} win={f4(np.mean(r>0) if len(r) else np.nan)}')

# ================= W4 =================
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def w4_exit(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
sig={}; cand_by={}
for t in range(S+1,E):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    cand_by[t]=[int(i) for i in cand]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]
        keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): sig[t]=[int(i) for i in keep]
print(f'FUNNEL773_W4 cand_preopen={sum(len(v) for v in cand_by.values())} triggered_signals={sum(len(v) for v in sig.values())} signal_days={len(sig)}')
# yearly fill stats, event level
w4_rows=[]
for t,cand in cand_by.items():
    for i in cand:
        halt=not traded[t,i] or not np.isfinite(O[t,i])
        ow=bool(oneword[t,i]); sealed=bool(luS[t,i])
        op=O[t,i]/Cf[t-1,i] if np.isfinite(O[t,i]) else np.nan
        inband=(not halt) and 0.96<=op<=0.97
        rec=dict(t=t,i=i,yr=int(yrs[t]),halt=halt,ow=ow,sealed=sealed,inband=inband,op=op)
        if inband:
            x=w4_exit(t,i); rec['x']=x; rec['intended']=t+1
            rec['defer']=(x-(t+1)) if x else None
            rec['ret']=(C[x,i]/O[t,i]-1) if x else np.nan
            rec['ret_sameday']=C[t,i]/O[t,i]-1
            rec['entry_sealed_lu']=bool(luS[t,i]); rec['entry_sealed_dn']=bool(dnS[t,i])
            xi=t+1
            rec['sell_halt']=not traded[xi,i]; rec['sell_sealed_dn']=bool(dnS[xi,i])
            rec['sell_ld_close']=bool(valid[xi,i] and R[xi,i]<=-0.095)
            rec['defer_inc']=(C[x,i]/Cf[xi,i]-1) if x else np.nan
        elif not halt and not ow:
            x=w4_exit(t,i)  # hypothetical same exit rule, not executable as strategy (trigger missed)
            rec['hyp_ret']=(C[x,i]/O[t,i]-1) if x and np.isfinite(O[t,i]) and O[t,i]>0 else np.nan
        w4_rows.append(rec)
def w4_year(rows,label):
    n=len(rows); halt=sum(r['halt'] for r in rows); ow=sum(r['ow'] for r in rows)
    sealed=sum(r['sealed'] for r in rows); fill=sum(r['inband'] for r in rows)
    outband=n-halt-ow-fill  # ow subset of not-inband; halt disjoint from ow by construction
    unbuy=halt+ow
    filled=[r for r in rows if r['inband']]
    sell=[r for r in filled if r['defer'] is not None]
    deferred=[r for r in sell if r['defer']>0]
    print(f'YEAR773_W4 {label} cand={n} halt_unbuy={halt} oneword_lu_unbuy={ow} sealed_lu_buyday={sealed} '
          f'outband_trigger_miss={outband} filled_inband={fill} fill_rate_cand={f4(fill/n if n else np.nan)} '
          f'constraint_unbuy_rate={f4(unbuy/n if n else np.nan)} fill_rate_given_traded_not_oneword={f4(fill/(n-unbuy) if n>unbuy else np.nan)} '
          f'sell_n={len(sell)} sell_halt_intended={sum(r["sell_halt"] for r in sell)} sell_sealed_dn_intended={sum(r["sell_sealed_dn"] for r in sell)} '
          f'sell_ldclose_intended={sum(r["sell_ld_close"] for r in sell)} deferred={len(deferred)} defer_rate={f4(len(deferred)/len(sell) if sell else np.nan)} '
          f'onschedule_sell_rate={f4(1-len(deferred)/len(sell) if sell else np.nan)} defer_dist={json.dumps(dist([r["defer"] for r in sell]))} '
          f'defer_mean_days_filled={f4(np.mean([r["defer"] for r in sell]) if sell else np.nan)} defer_max={max([r["defer"] for r in sell],default=0)} '
          f'pending_sell={len(filled)-len(sell)}')
    return rows
for y in range(2021,2027): w4_year([r for r in w4_rows if r['yr']==y],y)
w4_year(w4_rows,'TOTAL')
filled=[r for r in w4_rows if r['inband']]
bite('W4_filled_gross_ret',[r['ret'] for r in filled])
bite('W4_filled_sameday_close_hypothetical_Tplus1_blocked',[r['ret_sameday'] for r in filled])
bite('W4_Tplus1_diff_actual_minus_sameday',[r['ret']-r['ret_sameday'] for r in filled])
bite('W4_outband_hypothetical_ret_not_triggered',[r.get('hyp_ret',np.nan) for r in w4_rows if not r['inband']])
bite('W4_deferred_ret',[r['ret'] for r in filled if r['defer']])
bite('W4_onschedule_ret',[r['ret'] for r in filled if r['defer']==0])
bite('W4_defer_incremental_vs_intended_close_stale_if_halt',[r['defer_inc'] for r in filled if r['defer']])
print(f'TPLUS1_773_W4 entryday_sealed_lu={sum(r["entry_sealed_lu"] for r in filled)}/{len(filled)} entryday_sealed_dn={sum(r["entry_sealed_dn"] for r in filled)}/{len(filled)}')
# W4 portfolio anchor (761 exact)
CAP=10_000.0
def lot_frac(price):
    if not np.isfinite(price) or price<=0: return 0.0
    sh=int(CAP//(price*100))*100
    return sh*price/CAP if sh>0 else 0.0
pool={t:[int(i) for i in np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]] for t in range(S+1,E)}
def w4_run(sig_,cost=0.005,seeds=range(30),seed0=0,entry_days=None):
    out=[]
    for sd in seeds:
        rng=np.random.default_rng(seed0+sd); tl=[]; free=S
        for en in sorted(entry_days if entry_days is not None else sig_):
            if en<S or en>=E or en<free: continue
            idx=[i for i in sig_[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=w4_exit(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        trades=[]; free2=S
        for en,x,i in tl:
            if en<free2: continue
            bp=O[en,i]; f=lot_frac(bp)
            if f<=0: continue
            trades.append(dict(en=en,x=x,i=i,r=float(C[x,i]/bp-1),f=float(f),yr=int(yrs[en]),defer=x-en-1))
            free2=x+1
        eq=1.0; curve=[1.0]
        for tr in trades: eq*=1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq,trades=trades,curve=curve))
    return out
def w4_summ(runs,cost):
    terms=np.array([r['term'] for r in runs])
    med=runs[int(np.argsort(terms)[len(terms)//2])]
    curve=np.array(med['curve']); dd=float(np.min(curve/np.maximum.accumulate(curve)-1))
    seg={nm:float(np.nanmedian([float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]))
         for nm,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024))}
    yr={}
    for y in range(2021,2027):
        vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr']==y] or [np.nan])) for r in runs]
        yr[y]=None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)),4)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd=dd,seg=seg,yr=yr,ntr=int(np.median([len(r['trades']) for r in runs])),terms=terms,
                defer_trades_med=float(np.median([sum(t['defer']>0 for t in r['trades']) for r in runs])))
for cost in (0.0025,0.005,0.01):
    s=w4_summ(w4_run(sig,cost),cost)
    print(f"ANCHOR773_W4 cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} dd_medseed={s['dd']:.4f} "
          f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr_med={s['ntr']} defer_trades_med={s['defer_trades_med']:.1f} yr={json.dumps(s['yr'])}")
ev=[(r['t'],r['ret']) for r in filled]; evr=np.array([r for _,r in ev])
for cost in (0.0025,0.005,0.01):
    wk={}
    for (en,_),r in zip(ev,evr-cost):
        y,w,_=dt.date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y,w),[]).append(r)
    wm=np.array([np.mean(v) for v in wk.values()]); tt=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'WEEKLY773_W4 cost={cost:.3%} weeks={len(wm)} weekly_mean={wm.mean():.4f} t={tt:.2f} event_n={len(evr)} event_mean_gross={evr.mean():.4f}')
ew=[]
for t in range(S,E):
    m=main&valid[t]&~ISST[t-1]&(Cf[t-1]>=3); ew.append(float(np.mean(R[t,m])))
ew=np.array(ew); ewy=yrs[S:E]
print(f"CTRL773_W4 EW term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f} yr={json.dumps({int(y):round(float(np.prod(1+ew[ewy==y])),4) for y in range(2021,2027)})}")
rc=w4_summ(w4_run(pool,0.005,seed0=1000,entry_days=list(sig)),0.005)
w4b=w4_summ(w4_run(sig,0.005),0.005); diff=w4b['terms']-rc['terms']
print(f"CTRL773_W4 random_samedays cost=0.500% med={rc['med']:.4f} p10={rc['p10']:.4f} diff_med={w4b['med']-rc['med']:.4f} paired_seed_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30seeds not independent)")
# rolling 24m frozen (761)
def w4_run_win(lo,hi,cost=0.005):
    out=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=lo
        for en in sorted(sig):
            if en<lo or en>=hi or en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=w4_exit(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        eq=1.0; n=0; free2=lo
        for en,x,i in tl:
            if en<free2: continue
            f=lot_frac(O[en,i])
            if f<=0: continue
            eq*=1+f*(C[x,i]/O[en,i]-1-cost); n+=1; free2=x+1
        out.append((eq,n))
    terms=np.array([o[0] for o in out])
    return float(np.median(terms)),float(np.percentile(terms,10)),int(np.median([o[1] for o in out]))
for a in range(2021,2025):
    lo=next(i for i in range(S,E) if yrs[i]==a); hi=next((i for i in range(S,E) if yrs[i]==a+2),E)
    med,p10,n=w4_run_win(lo,hi)
    print(f'ROLL773_W4 {days[lo]}..{days[hi-1]} cost=0.500% med={med:.4f} p10={p10:.4f} ntr={n}')

# ================= 冷门 =================
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2)
_m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,_m[t]].mean() if _m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
print(f'FUNNEL773_COLD raw_cand_stockdays_allpanel={int(mask.sum())} raw_cand_days={int((mask.sum(1)>0).sum())}')
def cold_exit(e,i):
    x=e+10
    while x<T and not (traded[x,i] and not dnS[x,i]): x+=1
    return x if x<T else None
cold_rows=[]; raw_n=0; gated_days=0
for e in range(S,E):
    idx=np.where(mask[e-1])[0]; raw_n+=len(idx)
    if not above[e]: continue
    gated_days+=1
    for i in idx:
        i=int(i); halt=not traded[e,i]; sealed=bool(luS[e,i]); ow=bool(oneword[e,i])
        buyable=bool(traded[e,i] and not sealed and elig[e,i])
        inelig=bool(traded[e,i] and not sealed and not elig[e,i])
        rec=dict(e=e,i=i,yr=int(yrs[e]),halt=halt,sealed=sealed,ow=ow,buyable=buyable,inelig=inelig)
        # hypothetical/actual exit from entry (sealed uses sealed close, halt uses stale P: flagged)
        x=cold_exit(e,i); rec['x']=x; rec['intended']=e+10
        rec['defer']=(x-(e+10)) if x else None
        rec['ret_net']=(P[x,i]/P[e,i]-1-0.005) if x else np.nan
        if buyable:
            xi=e+10
            if xi<T:
                rec['sell_halt']=not traded[xi,i]; rec['sell_sealed_dn']=bool(dnS[xi,i])
                rec['defer_inc']=(P[x,i]/P[xi,i]-1) if x else np.nan
            rec['nextday_sealed_dn']=bool(dnS[e+1,i]) if e+1<T else None
            rec['nextday_halt']=bool(not traded[e+1,i]) if e+1<T else None
        cold_rows.append(rec)
print(f'FUNNEL773_COLD entry_window_raw_cand={raw_n} gated_entry_days={gated_days} gated_signals={len(cold_rows)}')
def cold_year(rows,label):
    n=len(rows); halt=sum(r['halt'] for r in rows); sealed=sum(r['sealed'] for r in rows)
    ow=sum(r['ow'] for r in rows); inelig=sum(r['inelig'] for r in rows); buy=sum(r['buyable'] for r in rows)
    unbuy=halt+sealed+inelig
    buyrows=[r for r in rows if r['buyable']]
    sell=[r for r in buyrows if r['defer'] is not None and 'sell_halt' in r]
    deferred=[r for r in sell if r['defer']>0]
    print(f'YEAR773_COLD {label} gated_signals={n} halt_unbuy={halt} sealed_lu_unbuy={sealed} oneword_lu_subset={ow} '
          f'inelig_unbuy={inelig} buyable_filled={buy} fill_rate={f4(buy/n if n else np.nan)} constraint_unbuy_rate={f4(unbuy/n if n else np.nan)} '
          f'sell_n={len(sell)} sell_halt_intended={sum(r["sell_halt"] for r in sell)} sell_sealed_dn_intended={sum(r["sell_sealed_dn"] for r in sell)} '
          f'deferred={len(deferred)} defer_rate={f4(len(deferred)/len(sell) if sell else np.nan)} '
          f'onschedule_sell_rate={f4(1-len(deferred)/len(sell) if sell else np.nan)} defer_dist={json.dumps(dist([r["defer"] for r in sell]))} '
          f'defer_mean_days_filled={f4(np.mean([r["defer"] for r in sell]) if sell else np.nan)} defer_max={max([r["defer"] for r in sell],default=0)} '
          f'pending_sell={len(buyrows)-len(sell)}')
for y in range(2021,2027): cold_year([r for r in cold_rows if r['yr']==y],y)
cold_year(cold_rows,'TOTAL')
buyrows=[r for r in cold_rows if r['buyable']]
bite('COLD_buyable_ret_net0.5',[r['ret_net'] for r in buyrows])
bite('COLD_sealed_lu_hypothetical_ret_net0.5_not_executable',[r['ret_net'] for r in cold_rows if r['sealed']])
bite('COLD_halt_hypothetical_ret_net0.5_stale_price_not_executable',[r['ret_net'] for r in cold_rows if r['halt']])
bite('COLD_inelig_hypothetical_ret_net0.5',[r['ret_net'] for r in cold_rows if r['inelig']])
bite('COLD_deferred_ret_net0.5',[r['ret_net'] for r in buyrows if r['defer']])
bite('COLD_onschedule_ret_net0.5',[r['ret_net'] for r in buyrows if r['defer']==0])
bite('COLD_defer_incremental_vs_intended',[r.get('defer_inc',np.nan) for r in buyrows if r['defer']])
nd=[r for r in buyrows if r.get('nextday_sealed_dn') is not None]
print(f'TPLUS1_773_COLD buyable_nextday_sealed_dn={sum(r["nextday_sealed_dn"] for r in nd)}/{len(nd)} nextday_halt={sum(r["nextday_halt"] for r in nd)}/{len(nd)} (hold10 by design, T+1 non-binding)')
# cold portfolio anchor (769 exact, +picks count)
def cold_run(mask_=None,start='2021-01-04',end='2026-11-30',nsim=30):
    mask_=mask if mask_ is None else mask_
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s,e):
        if not above[t]: continue
        idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    costs=(0.0025,0.005,0.01); fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); curves=[]; picks=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,3)); npick=0; ndefer_exit=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    if t>exd[j]: ndefer_exit+=1
                    cap[j]*=(P[t,i]/P[ent[j],i]-np.array(costs)); hold[j]=-1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    cl=[i for i in cands[t] if i not in set(h for h in hold if h>=0)]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; npick+=1
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq); picks.append((npick,ndefer_exit))
    return fin,mdd,np.array(curves),s,e,picks
def csumm(fin,mdd,ci=1):
    return (f'med={np.median(fin[:,ci]):.4f} p10={np.percentile(fin[:,ci],10):.4f} '
            f'p90={np.percentile(fin[:,ci],90):.4f} mdd_med={np.median(mdd[:,ci]):.4f}')
fin,mdd,cur,s,e,picks=cold_run()
print(f'ANCHOR773_COLD costs med 0.25%={np.median(fin[:,0]):.4f} 0.5%={np.median(fin[:,1]):.4f} 1%={np.median(fin[:,2]):.4f} | {csumm(fin,mdd)} '
      f'picks_med={np.median([p[0] for p in picks]):.1f} defer_exit_med={np.median([p[1] for p in picks]):.1f}')
for seg,kw in [('2021-23',dict(end='2023-12-29')),('2024-26',dict(start='2024-01-02'))]:
    f_,m_,_,_,_,_=cold_run(**kw); print(f'SEG773_COLD {seg} 0.5% {csumm(f_,m_)}')
dts=np.array(days[s:e+1]); med=np.median(cur[:,:,1],axis=0)
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0)
    print(f'YEAR773_COLD_CURVE {y} medcurve_ret={med[idx[-1]]/(med[i0] if y>2021 else 1.0)-1:.4f}')
lr=np.diff(np.log(med)); br=mret[s+1:e+1]; wk={}
for i,dd in enumerate(dts[1:]):
    k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); bb=np.array([wk[k][1] for k in sorted(wk)])
tt,pp=stats.ttest_rel(a,bb)
print(f'WEEKLY773_COLD n={len(a)} mean_excess={np.mean(a-bb):.4f} t={tt:.2f} p={pp:.4f} EW_terminal={np.exp(bb.sum()):.4f}')
fr,mr,_,_,_,_=cold_run(mask_=elig)
print(f'CTRL773_COLD random_gated_elig 0.5% {csumm(fr,mr)} diff_med={np.median(fin[:,1])-np.median(fr[:,1]):.4f}')
roll=[]
for y in range(2022,2027):
    f_,m_,_,_,_,_=cold_run(start=f'{y}-01-01',end=f'{y}-12-31'); roll.append(np.median(f_[:,1]))
    print(f'ROLL773_COLD {y} med={roll[-1]:.4f}')
print(f'ROLL773_COLD product2022-26={np.prod(roll):.4f} (pseudo-OOS, params full-sample)')
print('TRIALS773 zero new params, zero search; W4 frozen 761, cold frozen 769/62; event-level fill stats + anchor reproduction only')
print('NOTE773 paper only, no orders; auction/queue fillability unverified; sealed/halt hypothetical returns not executable')
print('DONE773')
