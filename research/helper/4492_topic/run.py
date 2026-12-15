#!/usr/bin/env python3
"""4492 548披露滞后分档: lag=pubDate-statDate(天; fin_bs无reportDate列, statDate=报告期末日).
机制一句: 若早披露=管理层信心/信息未被提前定价, 早披露档事件收益与只取该档终值应高于晚披露档;
 若滞后只是报告类型代理(Q1/Q3截止约30天/Q2约60天), 固定档差异应主要由statDate月份构成解释.
预定分档(事先写明不扫): 主档 lag<=30 / 31-60 / 61-90 / >90 天; 去混杂副档=同statDate月份内
 lag<=该月事件中位(早) vs >中位(晚). 每档: 事件数/日数/单笔净收益(r-0.5%)均值中位/胜率,
 只取该档重跑顺序单票整手终值(同4486引擎, 30种子), 对照组=全样本基线+该档vs补集事件净收益Welch t.
统一标准: 主板/含退市/PIT isST剔除/T+1(pub后首日t开盘->t+4收盘, 跌停顺延)/封涨停不可买/
 成本0.25,0.5,1%(主报0.5%)/周t/两段/逐年. 基线assert复现548扣0.5%终值1.9259(事件153/69日), 不符停.
只判定不改冻结规则, formal_pass=0. 复跑: python3 run.py > output.txt (只读本地面板+fin_bs)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=6 (4 prespecified lag bins + 2 within-statMonth median-split cells, baseline=control, no threshold scanning)")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R)
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} seg_split={days[t23]} universe=mainboard(via 548 event construction as 4486) PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def welch(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float)
    if len(a)<3 or len(b)<3: return float('nan')
    va,vb=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/np.sqrt(va+vb)) if va+vb>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list):
    med=np.median(eqs,axis=0); wk={}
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

# ---------- 548 events (4486 construction verbatim, +lag/statMonth carried) ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
m['lag']=(m.pubDate-m.statDate).dt.days; m['smon']=m.statDate.dt.month
allr=m[['code6','pub','lag','smon']].sort_values(['code6','pub'])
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
for c,sd,lag,smon in zip(allr.code6,allr.pub,allr.lag,allr.smon):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd,int(lag),int(smon))); last[c]=dd
sig=np.zeros((T,N),bool); meta={}
for code,sd,lag,smon in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx:
        sig[bi,code_idx[code]]=True; meta[(bi,code_idx[code])]=(lag,smon,sd)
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
        lag,smon,pub=meta[(t,int(i))]
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),o=float(o),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t],lag=lag,smon=smon,pub=pub))
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)} events_per_day_max={max(len(v) for v in by.values())}")
assert len(ev)==153 and len(by)==69, f"event replica failed {len(ev)}/{len(by)}"
lags=np.array([x['lag'] for x in ev],float); nets=np.array([x['r']-0.005 for x in ev])
print(f"LAG_DIST n={len(ev)} mean={lags.mean():.2f} med={np.median(lags):.1f} p10={np.percentile(lags,10):.1f} p90={np.percentile(lags,90):.1f} min={lags.min():.0f} max={lags.max():.0f}")
for smon in (3,6,9):
    sub=[x for x in ev if x['smon']==smon]; lg=np.array([x['lag'] for x in sub],float)
    print(f"LAG_BY_STATMONTH smon={smon} n={len(sub)} lag_mean={lg.mean():.2f} lag_med={np.median(lg):.1f} lag_min={lg.min():.0f} lag_max={lg.max():.0f} event_net_mean={np.mean([x['r']-0.005 for x in sub]):.4f} event_net_med={np.median([x['r']-0.005 for x in sub]):.4f}")
def rankdata(a):
    a=np.asarray(a,float); o=np.argsort(a); rk=np.empty(len(a),float); rk[o]=np.arange(len(a))
    # average ties
    sa=a[o]; i=0
    while i<len(a):
        j=i
        while j+1<len(a) and sa[j+1]==sa[i]: j+=1
        if j>i: rk[o[i:j+1]]=rk[o[i:j+1]].mean()
        i=j+1
    return rk
print(f"LAG_CORR pearson_lag_net={np.corrcoef(lags,nets)[0,1]:.4f} spearman_lag_net={np.corrcoef(rankdata(lags),rankdata(nets))[0,1]:.4f} n={len(ev)}")

def run_by(bb,seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(bb):
        if t<=free: continue
        b=bb[t][int(rng.integers(len(bb[t])))]
        taken.append(b); free=b['ex']
    eq=np.ones(e-s+1); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,e-s+1)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['o']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<=e-s:
            eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else:
            prev_k=e-s+1; nav=nav_after
    if prev_k<e-s+1: eq[prev_k:]=nav
    return eq,len(taken)

def cell(name,bb):
    sub=[x for v in bb.values() for x in v]
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run_by(bb,sd,cost) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); mm=metrics(eqs,[x[1] for x in rr]); mm['terms']=eqs[:,-1]
        bycost[cost]=mm
    mm=bycost[0.005]
    if sub:
        sn=np.array([x['r']-0.005 for x in sub]); lg=np.array([x['lag'] for x in sub],float)
        sub_ids={id(x) for x in sub}
        comp=np.array([x['r']-0.005 for x in ev if id(x) not in sub_ids]) if len(sub)<len(ev) else np.array([])
        mix=" ".join(f"m{sm}={sum(1 for x in sub if x['smon']==sm)}" for sm in (3,6,9))
        evline=(f"n={len(sub)} days={len(bb)} share={len(sub)/len(ev):.3f} lag_mean={lg.mean():.2f} lag_med={np.median(lg):.1f} {mix} "
                f"event_net_mean={sn.mean():.4f} event_net_med={np.median(sn):.4f} winrate={np.mean(sn>0):.3f} "
                f"vs_complement_mean_diff={sn.mean()-comp.mean():.4f} welch_t={welch(sn,comp):.3f}" if len(comp) else
                f"n={len(sub)} days={len(bb)} share={len(sub)/len(ev):.3f} lag_mean={lg.mean():.2f} lag_med={np.median(lg):.1f} {mix} "
                f"event_net_mean={sn.mean():.4f} event_net_med={np.median(sn):.4f} winrate={np.mean(sn>0):.3f}")
    else:
        evline=f"n=0 days=0 share=0.000 (empty bin, terminal=1 by construction)"
    yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"BIN {name} {evline}")
    print(f"CELL {name} term_c025={bycost[0.0025]['term']:.4f} term_c05={mm['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
          f"p10={mm['p10']:.4f} p90={mm['p90']:.4f} dd_med={mm['dd']:.4f} seg1_2021_23={mm['seg1']:.4f} seg2_2024_26={mm['seg2']:.4f} "
          f"week_t={mm['week_t']:.3f} nweeks={mm['nweeks']} legs_med={mm['legs']:.0f} {yrf}")
    return bycost

base=cell("base_all",by)
assert abs(base[0.005]['term']-1.9259)<0.00005, f"548 replica failed {base[0.005]['term']}"
print(f"REPLICA_OK 548 baseline={base[0.005]['term']:.4f}")
BINS=[("lag_le30",lambda x:x['lag']<=30),("lag_31_60",lambda x:31<=x['lag']<=60),
      ("lag_61_90",lambda x:61<=x['lag']<=90),("lag_gt90",lambda x:x['lag']>90)]
for name,pred in BINS:
    bb={t:[x for x in lst if pred(x)] for t,lst in by.items()}
    bb={t:v for t,v in bb.items() if v}
    cell(name,bb)
# within-statMonth median split (deconfounding diagnostic, prespecified)
med_by={sm:float(np.median([x['lag'] for x in ev if x['smon']==sm])) for sm in (3,6,9)}
print("WITHIN_STATMONTH_MEDIAN "+" ".join(f"m{sm}={med_by[sm]:.1f}" for sm in (3,6,9)))
for name,pred in [("within_early_le_med",lambda x:x['lag']<=med_by[x['smon']]),
                  ("within_late_gt_med",lambda x:x['lag']>med_by[x['smon']])]:
    bb={t:[x for x in lst if pred(x)] for t,lst in by.items()}
    bb={t:v for t,v in bb.items() if v}
    cell(name,bb)
print("NOTE lag=pubDate-statDate calendar days; fin_bs has no reportDate column, statDate=period end (3/6/9 only in 548, no annual Dec); disclosure deadlines differ by report type so fixed bins proxy statMonth")
print("NOTE bin-only terminal reruns sequential single-stock on that bin subset: fewer events = more idle time and different leg count, terminal not directly comparable as per-event edge; event_net is primary, terminal secondary")
print("NOTE pubDate intraday time unverified; restatement write-back leakage unverified (4486 boundary); rolling OOS unverified")
print("formal_pass=0 (lag-bin audit only; frozen paper-only 548 unchanged, no bin adopted as filter)")
