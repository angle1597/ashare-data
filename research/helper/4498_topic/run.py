#!/usr/bin/env python3
"""4498 548同日多事件取舍敏感性: 69事件日中随机取一 vs 全取等权篮子.
机制一句: 若548终值主要靠同日多事件中随机抽中赢家, 随机取一的终值分布应很宽(p90/p10大、
 相当比例种子终值<=1或远低于篮子), 且全取等权篮子终值应明显偏离随机中位; 若分布窄且篮子
 接近随机中位, 单票顺序押注的取舍运气小, 终值主要来自事件池平均漂移.
构造(事先写明不扫): (a)基线=原模拟30种子(0-29)单票顺序押注, assert复现扣0.5%终值中位1.9259
 (事件153/69日); (b)同日多事件随机取一=同一引擎2000种子(0-1999, 含基线30种子为子集),
 故b与a机制完全相同、差异仅种子数/抽样误差, b分布即取舍运气分布; (c)同日全取等权篮子=
 顺序单槽(持有期内的事件日跳过, 同a/b), 取仓日全部事件等权, 腿收益等权平均mean(r-cost),
 篮子离场日=成分股最晚离场日(跌停顺延各自计), 确定性单条曲线. 诊断(事后界,不可交易):
 同日取事后最优/最差一票的顺序终值, 给取舍运气上下界.
统一标准: 主板/含退市/PIT isST剔除/T+1(pub后首日t开盘->t+4收盘, 跌停顺延)/封涨停不可买/
 成本0.25,0.5,1%(主报0.5%)/周t/两段/逐年/对照组=b分布vs c篮子配对份额.
只判定不改冻结, formal_pass=0. 复跑: python3 run.py > output.txt (只读本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
from collections import Counter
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=3 prespecified arms (a baseline30 / b random-one 2000 seeds / c equal-weight basket) +2 ex-post oracle/worst bounds diagnostic, no threshold scanning")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} seg_split={days[t23]} universe=mainboard(via 548 event construction as 4486/4492) PIT_isST<0.5 incl_delisted_in_panel")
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
                week_t=tstat(wret),nweeks=len(wret),legs=float(np.median(legs_list)),terms=eqs[:,-1].copy())

# ---------- 548 events (4492 construction verbatim) ----------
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

# ---------- 同日多事件结构 ----------
sizes=np.array([len(v) for v in by.values()])
hist=Counter(sizes.tolist())
print("DAY_SIZE_HIST "+" ".join(f"k{k}={hist[k]}" for k in sorted(hist))+
      f" single_days={int((sizes==1).sum())} multi_days={int((sizes>1).sum())} events_on_multi_days={int(sizes[sizes>1].sum())} share_events_multi={sizes[sizes>1].sum()/len(ev):.3f} mean_k={sizes.mean():.3f}")
multi=[v for v in by.values() if len(v)>1]
spreads=np.array([max(x['r'] for x in v)-min(x['r'] for x in v) for v in multi])
sds=np.array([np.std([x['r'] for x in v],ddof=1) for v in multi])
straddle=np.mean([(max(x['r'] for x in v)-0.005>0) and (min(x['r'] for x in v)-0.005<0) for v in multi])
print(f"WITHIN_DAY multi_days={len(multi)} leg_r_spread_best_minus_worst_mean={spreads.mean():.4f} med={np.median(spreads):.4f} p90={np.percentile(spreads,90):.4f} within_sd_mean={sds.mean():.4f} med={np.median(sds):.4f} share_days_best_pos_worst_neg_net05={straddle:.3f}")
for lab,sub in [("single_day_events",[v[0] for v in by.values() if len(v)==1]),
                ("multi_day_events",[x for v in multi for x in v]),
                ("all_events",ev)]:
    rn=np.array([x['r']-0.005 for x in sub])
    print(f"EVENT_NET05 {lab} n={len(sub)} mean={rn.mean():.4f} med={np.median(rn):.4f} winrate={np.mean(rn>0):.3f}")

# ---------- engines ----------
def run_random(seed,cost):
    """原模拟: 顺序单槽, 取仓日同日事件均匀随机取一, 整手f, 扣cost."""
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        b=by[t][int(rng.integers(len(by[t])))]
        taken.append(b); free=b['ex']
    return eq_single(taken,cost),len(taken),taken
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
def run_pick(cost,mode):
    """诊断界: 取仓日取事后r最优/最差一票 (mode=max/min), 其余同原模拟."""
    taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        b=(max if mode=='max' else min)(by[t],key=lambda x:x['r'])
        taken.append(b); free=b['ex']
    return eq_single(taken,cost),len(taken)
def run_basket(cost,f_adj=False):
    """顺序单槽全取篮子: 取仓日全部事件等权, 腿收益mean(r-cost) (f_adj时mean(f*(r-cost))),
    离场=成分最晚ex; 持有期标记=成分标记等权平均(已离场成分按其ex收盘锁定, 未扣成本, 离场日统一扣)."""
    eq=np.ones(e-s+1); nav=1.0; prev_k=0; nb=0; nlegs=0; skipped_days=0; skipped_ev=0; ks=[]
    free=-1
    for t in sorted(by):
        if t<=free:
            skipped_days+=1; skipped_ev+=len(by[t]); continue
        lst=by[t]; exb=max(x['ex'] for x in lst); free=exb; nb+=1; nlegs+=len(lst); ks.append(len(lst))
        en_k=max(t-s,0); ex_k=exb-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,e-s+1)
        if hi>en_k:
            tt=np.arange(t,t+(hi-en_k))
            marks=np.array([Cf[np.minimum(tt,x['ex']),x['i']]/x['o']-1 for x in lst])
            w=np.array([x['f'] for x in lst])[:,None] if f_adj else 1.0
            eq[en_k:hi]=nav*(1+np.mean(w*marks,axis=0))
        leg=np.mean([(x['f'] if f_adj else 1.0)*(x['r']-cost) for x in lst])
        nav_after=nav*(1+leg)
        if ex_k<=e-s: eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else: prev_k=e-s+1; nav=nav_after
    if prev_k<e-s+1: eq[prev_k:]=nav
    return eq,dict(baskets=nb,legs=nlegs,skipped_days=skipped_days,skipped_ev=skipped_ev,
                   k_mean=float(np.mean(ks)),k_max=int(np.max(ks)),multi_baskets=int(sum(1 for k in ks if k>1)))

def cell_line(name,bycost,extra=""):
    mm=bycost[0.005]
    yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"CELL {name} term_c025={bycost[0.0025]['term']:.4f} term_c05={mm['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
          f"p10={mm['p10']:.4f} p90={mm['p90']:.4f} dd_med={mm['dd']:.4f} seg1_2021_23={mm['seg1']:.4f} seg2_2024_26={mm['seg2']:.4f} "
          f"week_t={mm['week_t']:.3f} nweeks={mm['nweeks']} legs_med={mm['legs']:.0f} {yrf} {extra}".rstrip())

# (a) baseline 30 seeds
a={}; 
for cost in (0.0025,0.005,0.01):
    rr=[run_random(sd,cost) for sd in range(30)]
    a[cost]=metrics(np.array([x[0] for x in rr]),[x[1] for x in rr])
cell_line("a_baseline30",a)
assert abs(a[0.005]['term']-1.9259)<0.00005, f"548 replica failed {a[0.005]['term']}"
print(f"REPLICA_OK 548 baseline30 term_c05={a[0.005]['term']:.4f}")

# (b) random-one 2000 seeds (superset of a)
b={}
for cost in (0.0025,0.005,0.01):
    rr=[run_random(sd,cost) for sd in range(2000)]
    b[cost]=metrics(np.array([x[0] for x in rr]),[x[1] for x in rr])
cell_line("b_random_one_2000seeds",b)
tb=b[0.005]['terms']
print(f"DIST_B term_c05 nseeds=2000 mean={tb.mean():.4f} sd={tb.std(ddof=1):.4f} min={tb.min():.4f} p5={np.percentile(tb,5):.4f} p10={np.percentile(tb,10):.4f} p25={np.percentile(tb,25):.4f} med={np.median(tb):.4f} p75={np.percentile(tb,75):.4f} p90={np.percentile(tb,90):.4f} p95={np.percentile(tb,95):.4f} max={tb.max():.4f} iqr={np.percentile(tb,75)-np.percentile(tb,25):.4f} p90_div_p10={np.percentile(tb,90)/np.percentile(tb,10):.4f} share_term_le1={np.mean(tb<=1):.4f} share_term_lt1.5={np.mean(tb<1.5):.4f} share_term_ge2={np.mean(tb>=2):.4f}")
print(f"B_VS_A med_diff_b_minus_a={np.median(tb)-a[0.005]['term']:.4f} ratio={np.median(tb)/a[0.005]['term']:.4f} baseline30_med_percentile_in_b={np.mean(tb<=a[0.005]['term']):.3f} (same engine, b seeds 0-1999 superset of a 0-29; diff is seed-count sampling error only)")

# (c) equal-weight basket (+ f-adjusted robustness)
c={}; cinfo=None
for cost in (0.0025,0.005,0.01):
    eq,info=run_basket(cost); cinfo=info
    c[cost]=metrics(eq,[info['legs']])
cell_line("c_basket_eq",c,extra=f"baskets={cinfo['baskets']} legs_total={cinfo['legs']} multi_baskets={cinfo['multi_baskets']} k_mean={cinfo['k_mean']:.3f} k_max={cinfo['k_max']} skipped_days={cinfo['skipped_days']} skipped_events={cinfo['skipped_ev']} (deterministic: p10=p90=term)")
cf={}
for cost in (0.0025,0.005,0.01):
    eq,_=run_basket(cost,f_adj=True); cf[cost]=metrics(eq,[cinfo['legs']])
cell_line("c_basket_f_adj_robustness",cf)

# 配对对照 b vs c (三档成本)
for cost in (0.0025,0.005,0.01):
    tt=b[cost]['terms']; tc=c[cost]['term']
    print(f"PAIRED_B_VS_C cost={cost:.4f} basket_term={tc:.4f} random_med={np.median(tt):.4f} med_ratio_b_div_c={np.median(tt)/tc:.4f} med_log_diff={np.median(np.log(tt))-np.log(tc):.4f} share_seeds_below_basket={np.mean(tt<tc):.4f} share_seeds_above_basket={np.mean(tt>tc):.4f} basket_percentile_in_b={np.mean(tt<=tc):.3f}")

# 诊断界 oracle/worst (事后, 不可交易)
for mode in ('max','min'):
    oc={}
    for cost in (0.0025,0.005,0.01):
        eq,nl=run_pick(cost,mode); oc[cost]=metrics(eq,[nl])
    cell_line(f"diag_pick_{mode}_expost",oc)

print("NOTE a and b are the SAME sequential random-one engine; a=30-seed median (frozen reporting), b=2000-seed distribution (luck distribution); c differs only in taking all same-day events equal-weight instead of one")
print("NOTE basket leg=mean(r-cost) fractional equal weight (no whole-lot f, no per-name lot rounding on split capital); f_adj robustness applies single-name f inside the mean; real split-capital lot rounding/slippage unverified")
print("NOTE all arms sequential single slot: event days during holding are skipped (basket skipped counts printed); overlapping-basket capital reuse not modelled")
print("NOTE oracle/worst pick uses ex-post r, bounds only, not tradable and not a candidate")
print("NOTE pubDate intraday time unverified; restatement write-back leakage unverified (4486 boundary); rolling OOS unverified")
print("formal_pass=0 (same-day pick sensitivity audit only; frozen paper-only 548 unchanged, basket not adopted)")
