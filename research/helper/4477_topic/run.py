#!/usr/bin/env python3
"""4477 低价分档(3-5/5-10/10元以上)收益与t值: 62爆发日变体 + 548季报epsTTM负转正x低位冷票.
机制一句: 低价本身无现金流机制, 若低价档更强多半是小盘/低流动性/高波动代理, 不可作买入信号.
口径沿4471: 主板/含退市/PIT isST<0.5/价格>=3/T+1(62信号t-1入场t收盘,548披露后首日开盘)/涨跌停限制
 (62入场剔封涨停、出场跌停顺延;548入场剔>=涨停开盘、出场跌停顺延)/成本0.25,0.5,1%/30种子中位.
分档: 62按入场日收盘价Cf[t]; 548按入场开盘价O[t]. 每档=候选/事件只保留该档后原组合规则重跑(描述性拆分).
指标: 样本数/占比/amt20中位(流动性代理,62为信号日amt20,548为入场前amt20)/三成本终值/0.5%两段/逐年/
 周t(62中位种子权益周log收益t;548事件净收益按入场ISO周等权均值t)/事件级净收益均值与周t(62持10,548持5).
对照: 62全档baseline; 548同信号日全场可买随机(种子1000-1029,按档信号日).
基线assert复现62=2.7307/548=1.9259. trials_new=6(3档x2候选,预定拆分全报不挑档), formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} tiers=3-5,5-10,10+ candidates=62,548 trials_new=6 (prespecified price-tier split, all reported, no selection)")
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
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 price>=3 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
TIERS=[("3-5",3.0,5.0),("5-10",5.0,10.0),("10+",10.0,np.inf)]
def tier_of(p):
    return "3-5" if p<5 else ("5-10" if p<10 else "10+")

# ---------- 62 ----------
elig=main&traded&(nhist>=120)&(Cf>=3.0)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cand={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cand[t]=ii
def run62(seed,cv,cost,hold=10,slots=8):
    rng=np.random.default_rng(seed); K=slots
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); entries=0
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entries+=1
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,entries
def seg62(eqs):
    def ratio(t0,t1): return float(np.median(eqs[:,t1-s]/eqs[:,t0-s])) if t0>s else float(np.median(eqs[:,t1-s]))
    last={y:max(t for t in range(s,e+1) if yrs[t]==y) for y in range(2021,2027)}
    seg=(ratio(s,last[2023]), float(np.median(eqs[:,e-s]/eqs[:,last[2023]-s])))
    yr={y:(ratio(s,last[y]) if y==2021 else float(np.median(eqs[:,last[y]-s]/eqs[:,last[y-1]-s]))) for y in range(2021,2027)}
    return seg,yr
def weekt62(eqs):
    med=np.median(eqs,axis=0); wk={}
    for k,t in enumerate(range(s,e+1)):
        iso=datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[iso]=med[k]
    vals=np.array(list(wk.values())); return tstat(np.diff(np.log(vals))), len(vals)-1
# event-level 62: hold10, exit defer past dnS/nontraded (cap e)
def ev62(cv):
    out=[]
    for t,ii in cv.items():
        for i in ii:
            ex=min(t+10,e)
            while ex<e and (not traded[ex,i] or dnS[ex,i]): ex+=1
            out.append((t,int(i),float(P[ex,i]/P[t,i]-1-0.005)))
    return out
def report62(name,cv):
    ncand=sum(len(v) for v in cv.values())
    med={}; eqs5=None; terms=None
    for cost in (0.0025,0.005,0.01):
        eqs=np.array([run62(sd,cv,cost)[0] for sd in range(30)])
        med[cost]=float(np.median(eqs[:,-1]))
        if cost==0.005: eqs5,terms=eqs,eqs[:,-1]
    seg,yr=seg62(eqs5); wt,nwk=weekt62(eqs5)
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs5]))
    ev=ev62(cv); wk={}
    for t,i,r in ev: wk.setdefault(datetime.date.fromisoformat(days[t]).isocalendar()[:2],[]).append(r)
    evr=np.array([r for _,_,r in ev]) if ev else np.array([np.nan])
    amt=np.median([amt20[t-1,i] for t,ii in cv.items() for i in ii]) if ncand else np.nan
    print(f"TIER62 {name} candidates={ncand} amt20_med={amt:.3e} term_c025={med[0.0025]:.4f} term_c05={med[0.005]:.4f} term_c10={med[0.01]:.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={dd:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          f"yr=" + ",".join(f"{y}:{yr[y]:.4f}" for y in yr) +
          f" week_t={wt:.3f} nweeks={nwk} ev_mean_net05={np.nanmean(evr):.4f} ev_hit={np.nanmean(evr>0):.4f} ev_week_t={tstat([np.mean(v) for v in wk.values()]):.3f} ev_nweeks={len(wk)}")
    return med[0.005],ncand
base62,n62=report62("ALL(control)",cand)
assert abs(base62-2.7307)<0.00005,"62 replica failed"; print("REPLICA_OK 62 baseline=2.7307")
for name,lo,hi in TIERS:
    cv={t:np.array([i for i in ii if lo<=Cf[t,i]<hi]) for t,ii in cand.items()}
    cv={t:v for t,v in cv.items() if len(v)}
    _,n=report62(name,cv); print(f"SHARE62 {name} share={n/n62:.4f}")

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
def events548():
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
        ex_tgt=t+4
        if ex_tgt>=T: continue
        ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
        ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
        lst=[]
        for i in np.where(sig[t])[0]:
            o=O[t,i]
            if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<3.0 or o>=1.095*Cf[t-1,i] or not ok[i]: continue
            sh=int(CAP//(o*100))*100
            if sh<=0: continue
            lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),
                            yr=int(yrs[t]),date=days[t],price=float(o),amt=float(amt20[t-1,i])))
        if lst: by[t]=lst
    return by
def basket548(by,seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
    return cap,taken
def control548(by,cost=0.005):
    terms=[]
    for sd in range(1000,1030):
        rng=np.random.default_rng(sd); free=-1; cap=1.0
        for t in sorted(by):
            if t<=free: continue
            ex_tgt=t+4
            if ex_tgt>=T: continue
            ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
            ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
            elig2=np.where(np.isfinite(O[t])&(O[t]>0)&(ISST[t]<0.5)&(Cf[t-1]>=3.0)&(O[t]<1.095*Cf[t-1])&ok)[0]
            elig2=np.array([i for i in elig2 if int(CAP//(O[t,i]*100))>0])
            if len(elig2)==0: continue
            i=int(elig2[int(rng.integers(len(elig2)))])
            o=O[t,i]; f=int(CAP//(o*100))*100*o/CAP; r=float(C[ex_all[i],i]/o-1)
            cap*=1+f*(r-cost); free=int(ex_all[i])
        terms.append(cap)
    return np.array(terms)
def report548(name,by):
    nev=sum(len(v) for v in by.values()); med={}; runs=None; terms=None
    for cost in (0.0025,0.005,0.01):
        rr=[basket548(by,sd,cost) for sd in range(30)]; med[cost]=float(np.median([x[0] for x in rr]))
        if cost==0.005: runs=rr; terms=np.array([x[0] for x in rr])
    def prod_yr(y0,y1):
        vals=[float(np.prod([1+x['f']*(x['r']-0.005) for x in tr if y0<=x['yr']<=y1])) if any(y0<=x['yr']<=y1 for x in tr) else np.nan for _,tr in runs]
        return float(np.nanmedian(vals))
    yr={y:prod_yr(y,y) for y in range(2021,2027)}
    dds=[]
    for _,tr in runs:
        eq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in tr]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    ev=[x for v in by.values() for x in v]; wk={}
    for x in ev: wk.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(x['r']-0.005)
    ctrl=control548(by)
    print(f"TIER548 {name} events={nev} days={len(by)} trades_med={int(np.median([len(tr) for _,tr in runs]))} "
          f"amt20_med={float(np.median([x['amt'] for x in ev])):.3e} price_med={float(np.median([x['price'] for x in ev])):.4f} "
          f"term_c025={med[0.0025]:.4f} term_c05={med[0.005]:.4f} term_c10={med[0.01]:.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={float(np.median(dds)):.4f} "
          f"seg21-23={prod_yr(2021,2023):.4f} seg24-26={prod_yr(2024,2026):.4f} "
          f"yr=" + ",".join(f"{y}:{yr[y]:.4f}" for y in yr) +
          f" ev_mean_net05={float(np.mean([x['r']-0.005 for x in ev])):.4f} ev_hit={float(np.mean([x['r']>0.005 for x in ev])):.4f} "
          f"week_t={tstat([np.mean(v) for v in wk.values()]):.3f} nweeks={len(wk)} ctrl_med={float(np.median(ctrl)):.4f} diff_vs_ctrl_paired_t={tstat(terms-ctrl):.3f}")
    return med[0.005],nev
by=events548()
base548,n548=report548("ALL",by)
assert abs(base548-1.9259)<0.00005,"548 replica failed"; print("REPLICA_OK 548 baseline=1.9259")
for name,lo,hi in TIERS:
    sub={t:[x for x in v if lo<=x['price']<hi] for t,v in by.items()}
    sub={t:v for t,v in sub.items() if v}
    _,n=report548(name,sub); print(f"SHARE548 {name} share={n/n548:.4f}")
print("NOTE price-tier descriptive split only; low price has no cash-flow mechanism, tier strength (if any) is small-cap/liquidity/volatility proxy, not a buy signal; do not select best tier")
print("formal_pass=0 (price-tier descriptive audit only; frozen rules unchanged, paper-only candidates unchanged)")
