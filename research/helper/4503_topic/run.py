#!/usr/bin/env python3
"""4503 548事件后逐日收益曲线(入场后第1-10日).
机制一句: 若548收益是披露后数日内的信息扩散漂移, 累计净收益应在入场后数日逐步兑现并在
 某日后增量趋零(平台); 若第1日即兑现大部, 5日持有主要承担噪声; 若第6-10日增量仍显著为正,
 冻结5日可能截断漂移. 本项只描述曲线判定兑现时点与持有5日是否平台, 不扫持有期选最优:
 事后按曲线改持有期=新试验, 须另计试验并过五线+代码末位奇偶分半, 本项不改冻结.
口径(事先写明): 事件/入场同4498(548口径, assert复现153事件/69日/基线30种子扣0.5%终值1.9259);
 第k日(k=1..10)=入场日t起第k个交易日t+k-1收盘(第5日=t+4=冻结离场日), 累计毛收益
 C[exit_k]/O[t]-1, exit_k=目标日或其后首个可卖日(有限收盘且R>-9.5%, 跌停顺延, 上限+60日,
 同冻结离场规则), 净收益=毛收益-成本(主报0.5%, 另报0.25/1%); 逐日增量=累计_k-累计_{k-1}
 (k=1增量=累计_1毛收益, 成本只在离场扣一次故增量与成本档无关).
平台判定(描述性, 事先写明): 看第6-10日增量均值合计与逐日增量周t(按入场周等权)、
 第5日累计占第10日累计份额(均值口径)、均值/中位曲线峰值日; 增量合计接近0且逐日周t
 不显著为正称平台, 显著为正称未平台(漂移延续), 显著为负称回吐.
对照组: 同入场日主板等权(当日全部合格股: PIT非ST/昨收>=3/开盘未封涨停/有开盘价,
 同exit_k顺延规则的累计收益等权平均, 每事件一个对照值)与同期随机(每事件同日合格股中
 均匀抽一, 2000种子, 报种子均值曲线分布); 配对差=事件-同日等权, 周t按入场周等权.
统一标准: 主板/含退市/PIT isST剔除/T+1/封涨停不可买/跌停顺延/成本三档/周t/两段/逐年.
formal_pass=0, 纸面候选标签不变. 复跑: python3 run.py > output.txt (只读本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 descriptive curve k=1..10 prespecified, no holding-period scanning/selection")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} seg_split={days[t23]} universe=mainboard(via 548 event construction as 4486/4492/4498) PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list):
    eqs=np.atleast_2d(eqs); med=np.median(eqs,axis=0); wk={}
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

# ---------- 548 events (4498 construction verbatim) ----------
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
def next_arr(okmat):
    _next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
    for _t in range(T-1,-1,-1):
        _nxt=np.where(okmat[_t],_t,_nxt); _next[_t]=_nxt
    return _next
_next=next_arr(sell); CAP=10000.0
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
by={}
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
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),o=float(o),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)} events_per_day_max={max(len(v) for v in by.values())}")
assert len(ev)==153 and len(by)==69, f"event replica failed {len(ev)}/{len(by)}"
entry_weeks=sorted({datetime.date.fromisoformat(x['date']).isocalendar()[:2] for x in ev})
print(f"ENTRY_WEEKS independent_entry_weeks={len(entry_weeks)} entry_span={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)}")

# ---------- frozen baseline replica (P2 table) ----------
def eq_single(taken,cost):
    eq=np.ones(e-s+1); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,e-s+1)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['o']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<=e-s: eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else: prev_k=e-s+1; nav=nav_after
    if prev_k<e-s+1: eq[prev_k:]=nav
    return eq
def run_random(seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        b=by[t][int(rng.integers(len(by[t])))]
        taken.append(b); free=b['ex']
    return eq_single(taken,cost),len(taken)
base={}
for cost in (0.0025,0.005,0.01):
    rr=[run_random(sd,cost) for sd in range(30)]
    base[cost]=metrics(np.array([x[0] for x in rr]),[x[1] for x in rr])
mm=base[0.005]
yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
print(f"CELL frozen_baseline30 term_c025={base[0.0025]['term']:.4f} term_c05={mm['term']:.4f} term_c10={base[0.01]['term']:.4f} "
      f"p10={mm['p10']:.4f} p90={mm['p90']:.4f} dd_med={mm['dd']:.4f} seg1_2021_23={mm['seg1']:.4f} seg2_2024_26={mm['seg2']:.4f} "
      f"week_t={mm['week_t']:.3f} nweeks={mm['nweeks']} legs_med={mm['legs']:.0f} {yrf}")
assert abs(mm['term']-1.9259)<0.00005, f"548 replica failed {mm['term']}"
print(f"REPLICA_OK 548 baseline30 term_c05={mm['term']:.4f}")

# ---------- day1-10 executable curve + controls ----------
KS=list(range(1,11))
def fwd_returns(t, idx):
    """idx array -> (len(idx),10) gross cum returns, exit_k=next sellable from t+k-1 (cap +60), nan if unavailable."""
    out=np.full((len(idx),10),np.nan); defer=np.zeros((len(idx),10),int)
    for kk in KS:
        tgt=t+kk-1
        if tgt>=T: continue
        ex=np.minimum(_next[tgt,idx].astype(int),min(tgt+60,T-1))
        ok=np.isfinite(C[ex,idx])&(R[ex,idx]>-0.095)&np.isfinite(O[t,idx])&(O[t,idx]>0)
        vals=np.where(ok,C[ex,idx]/np.where(O[t,idx]>0,O[t,idx],np.nan)-1,np.nan)
        out[:,kk-1]=vals; defer[:,kk-1]=np.where(ok,ex-tgt,-1)
    return out,defer

ev_ret=np.full((len(ev),10),np.nan); ev_defer=np.full((len(ev),10),-1)
ew_ret=np.full((len(ev),10),np.nan)          # same-day eligible EW per event
rand_pool=[]                                  # per event eligible fwd matrix (for random draws)
elig_n=[]
for n,x in enumerate(ev):
    t=x['en']
    r1,df1=fwd_returns(t,np.array([x['i']]))
    ev_ret[n]=r1[0]; ev_defer[n]=df1[0]
    elig=np.where(np.isfinite(O[t])&(O[t]>0)&(ISST[t]<0.5)&(Cf[t-1]>=3.0)&(O[t]<1.095*Cf[t-1]))[0]
    elig_n.append(len(elig))
    fr,_=fwd_returns(t,elig)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); ew_ret[n]=np.nanmean(fr,axis=0)
    rand_pool.append(fr)
assert np.allclose(ev_ret[:,4],np.array([x['r'] for x in ev]),equal_nan=True), "day5 != frozen leg r"
print(f"CURVE_SETUP day5_equals_frozen_leg_r=1 elig_per_event_mean={np.mean(elig_n):.0f} min={min(elig_n)} max={max(elig_n)} "
      f"n_by_k={'/'.join(str(int(np.isfinite(ev_ret[:,k]).sum())) for k in range(10))} "
      f"deferred_by_k={'/'.join(str(int((ev_defer[:,k]>0).sum())) for k in range(10))} "
      f"missing_by_k={'/'.join(str(int((ev_defer[:,k]<0).sum())) for k in range(10))}")

# random control: 2000 seeds, one draw per event, seed mean curve
rng=np.random.default_rng(4503)
rand_seed_mean=np.full((2000,10),np.nan)
for sd in range(2000):
    draws=np.array([rand_pool[n][rng.integers(len(rand_pool[n]))] for n in range(len(ev))])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); rand_seed_mean[sd]=np.nanmean(draws,axis=0)

wk_key=[datetime.date.fromisoformat(x['date']).isocalendar()[:2] for x in ev]
def week_t(vals):
    """weekly equal-weight t: mean within entry week, t over weeks."""
    g={}
    for v,w in zip(vals,wk_key):
        if np.isfinite(v): g.setdefault(w,[]).append(v)
    wm=np.array([np.mean(v) for v in g.values()])
    return tstat(wm),len(wm),float(wm.mean()) if len(wm) else float('nan')

inc=np.full_like(ev_ret,np.nan); inc[:,0]=ev_ret[:,0]; inc[:,1:]=ev_ret[:,1:]-ev_ret[:,:-1]
diff=ev_ret-ew_ret
for k in KS:
    j=k-1; net=ev_ret[:,j]-0.005
    wt_inc,nw,_=week_t(inc[:,j]); wt_diff,_,_=week_t(diff[:,j]); wt_cum,_,_=week_t(net)
    print(f"CURVE k={k} n={int(np.isfinite(net).sum())} cum_net05_mean={np.nanmean(net):.4f} cum_net05_med={np.nanmedian(net):.4f} "
          f"cum_gross_mean={np.nanmean(ev_ret[:,j]):.4f} cum_gross_med={np.nanmedian(ev_ret[:,j]):.4f} "
          f"p10_net05={np.nanpercentile(net,10):.4f} p90_net05={np.nanpercentile(net,90):.4f} win_net05={np.nanmean(net>0):.3f} "
          f"inc_mean={np.nanmean(inc[:,j]):.4f} inc_med={np.nanmedian(inc[:,j]):.4f} inc_week_t={wt_inc:.3f} "
          f"cum_week_t={wt_cum:.3f} nweeks={nw} "
          f"ew_mean={np.nanmean(ew_ret[:,j]):.4f} ew_med={np.nanmedian(ew_ret[:,j]):.4f} "
          f"rand_seedmean_med={np.nanmedian(rand_seed_mean[:,j]):.4f} rand_seedmean_p10={np.nanpercentile(rand_seed_mean[:,j],10):.4f} rand_seedmean_p90={np.nanpercentile(rand_seed_mean[:,j],90):.4f} "
          f"diff_vs_ew_mean={np.nanmean(diff[:,j]):.4f} diff_vs_ew_med={np.nanmedian(diff[:,j]):.4f} diff_week_t={wt_diff:.3f} diff_event_t={tstat(diff[:,j]):.3f}")

for cost in (0.0025,0.005,0.01):
    print(f"COST_CURVE cost={cost:.4f} "+" ".join(
        f"k{k}_mean={np.nanmean(ev_ret[:,k-1]-cost):.4f}/med={np.nanmedian(ev_ret[:,k-1]-cost):.4f}" for k in (1,3,5,7,10)))

# plateau diagnostics
mean_curve=np.nanmean(ev_ret-0.005,axis=0); med_curve=np.nanmedian(ev_ret-0.005,axis=0)
inc_mean=np.nanmean(inc,axis=0)
def wk_t_range(a,b):  # sum of increments k=a..b per event
    v=np.nansum(np.where(np.isfinite(inc[:,a-1:b]),inc[:,a-1:b],np.nan),axis=1)
    v=np.where(np.isfinite(inc[:,a-1:b]).all(axis=1),v,np.nan)
    wt,nw,wm=week_t(v); return float(np.nanmean(v)),float(np.nanmedian(v)),wt,nw
for lab,a,b in [("inc_k1",1,1),("inc_k2_5",2,5),("inc_k6_10",6,10),("inc_k2_10",2,10)]:
    mn,md,wt,nw=wk_t_range(a,b)
    print(f"PLATEAU {lab} mean={mn:.4f} med={md:.4f} week_t={wt:.3f} nweeks={nw}")
print(f"PLATEAU diff_share_k5_of_k10_mean={np.nanmean(diff[:,4])/np.nanmean(diff[:,9]):.3f} diff_peak_k={int(np.argmax(np.nanmean(diff,axis=0)))+1} diff_peak_mean={np.nanmax(np.nanmean(diff,axis=0)):.4f} "
      f"inc6_10_weekmean={week_t(np.nansum(inc[:,5:10],axis=1))[2]:.4f} diff_inc6_10_weekmean={week_t(diff[:,9]-diff[:,4])[2]:.4f} "
      f"(weekmean=mean of weekly means, may differ in sign from event mean under weekly equal weighting)")
print(f"PLATEAU peak_k_mean={int(np.argmax(mean_curve))+1} peak_mean_net05={mean_curve.max():.4f} peak_k_med={int(np.argmax(med_curve))+1} peak_med_net05={med_curve.max():.4f} "
      f"k5_mean_net05={mean_curve[4]:.4f} k10_mean_net05={mean_curve[9]:.4f} k5_med_net05={med_curve[4]:.4f} k10_med_net05={med_curve[9]:.4f} "
      f"share_k1_of_k10_mean={(mean_curve[0]/mean_curve[9] if mean_curve[9]!=0 else float('nan')):.3f} "
      f"share_k5_of_k10_mean={(mean_curve[4]/mean_curve[9] if mean_curve[9]!=0 else float('nan')):.3f} "
      f"share_k5_of_peak_mean={mean_curve[4]/mean_curve.max():.3f}")
# diff plateau
dinc=np.full_like(diff,np.nan); dinc[:,0]=diff[:,0]; dinc[:,1:]=diff[:,1:]-diff[:,:-1]
for lab,a,b in [("diff_inc_k6_10",6,10),("diff_cum_k5",5,5),("diff_cum_k10",10,10)]:
    if lab.startswith("diff_inc"):
        v=np.where(np.isfinite(dinc[:,a-1:b]).all(axis=1),np.nansum(dinc[:,a-1:b],axis=1),np.nan)
    else:
        v=diff[:,a-1]
    wt,nw,wm=week_t(v)
    print(f"PLATEAU {lab} mean={np.nanmean(v):.4f} med={np.nanmedian(v):.4f} week_t={wt:.3f} nweeks={nw}")

# segments + yearly (curve)
entry_yr=np.array([x['yr'] for x in ev])
for lab,mask in [("seg1_2021_23",entry_yr<=2023),("seg2_2024_26",entry_yr>=2024)]:
    print(f"SEG_CURVE {lab} n={int(mask.sum())} "+" ".join(
        f"k{k}_mean_net05={np.nanmean(ev_ret[mask,k-1]-0.005):.4f}/med={np.nanmedian(ev_ret[mask,k-1]-0.005):.4f}" for k in (1,3,5,7,10))+
        f" inc6_10_mean={np.nanmean(np.nansum(inc[mask,5:10],axis=1)):.4f} diff_k5_mean={np.nanmean(diff[mask,4]):.4f} diff_k10_mean={np.nanmean(diff[mask,9]):.4f}")
for yr in range(2021,2027):
    mask=entry_yr==yr
    if mask.sum()==0:
        print(f"YEAR_CURVE y{yr} n=0"); continue
    print(f"YEAR_CURVE y{yr} n={int(mask.sum())} k1_mean_net05={np.nanmean(ev_ret[mask,0]-0.005):.4f} "
          f"k5_mean_net05={np.nanmean(ev_ret[mask,4]-0.005):.4f} k5_med_net05={np.nanmedian(ev_ret[mask,4]-0.005):.4f} "
          f"k10_mean_net05={np.nanmean(ev_ret[mask,9]-0.005):.4f} k10_med_net05={np.nanmedian(ev_ret[mask,9]-0.005):.4f} "
          f"inc6_10_mean={np.nanmean(np.nansum(inc[mask,5:10],axis=1)):.4f}")

print("NOTE curve is event-level (all 153 events, overlapping allowed), not the sequential single-slot portfolio; frozen portfolio numbers are CELL frozen_baseline30")
print("NOTE increments are gross pp differences (cost deducted once at exit); cum_net at each k assumes exit at k paying full cost")
print("NOTE control EW/random use same entry-day eligibility and same exit_k deferral rule; EW is fractional equal weight, lot rounding/slippage unverified")
print("NOTE ex-post choice of holding period from this curve = new trial, requires five-line + odd/even split-half before any candidate claim; frozen 5-day rule unchanged")
print("NOTE pubDate intraday time unverified; restatement write-back leakage unverified (4486 boundary); rolling OOS unverified")
print("formal_pass=0 (descriptive post-event curve audit only; frozen paper-only 548 unchanged)")
