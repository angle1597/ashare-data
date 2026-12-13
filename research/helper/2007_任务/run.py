#!/usr/bin/env python3
"""HELPER 2007: float-mcap quintile x turnover tercile, monthly EW.
Signal: month-end close. Characteristics: trailing 20 trading days mean
turnover (%) and float-mcap proxy = median(amt/(turn/100)) over same 20d
(no mcap field in data; proxy approx, unverified).
Buy next trading day close (T+1 executable), sell next rebalance buy-day close.
Cost 0.5% per monthly rebalance (full-turnover assumption).
Universe at signal: point-in-time non-ST, close>=3, finite amt/turn>0,
finite buy price. Delisted/suspended at exit: last available close carried.
Independent double sort (breakpoints from eligible universe each month).
Trials: 15 cells, no selection of best, no pass claim.
"""
import numpy as np, json, os
from collections import defaultdict

BASE=os.path.expanduser("~/workspace/18w-work")
c=np.load(f"{BASE}/data/cache_full5_v2.npz"); C=c['C']; days=list(c['days']); syms=c['syms']
b=np.load(f"{BASE}/bs_aligned_v2.npz"); isST=b['isST']; amt=b['amt'].astype(float)
t=np.load(f"{BASE}/turn_aligned_v2.npz"); turn=t['turn'].astype(float)
assert (b['days']==c['days']).all() and (t['days']==c['days']).all()
assert (b['syms']==syms).all() and (t['syms']==syms).all()
T,N=C.shape
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

# month-end signal indices: last trading day of each calendar month, signal in 2020-12..2026-10
# (buy in 2021-01..2026-11; last complete holding ends at Dec-2026 buy day if exists)
sig=[]
for i,d in enumerate(days):
    if i==T-1 or days[i+1][:7]!=d[:7]:
        sig.append(i)
# keep signals whose buy month >=2021-01 and a following signal exists (complete holding)
sig=[s for s in sig if days[min(s+1,T-1)][:7]>="2021-01"]
print("signals",len(sig),days[sig[0]],"->",days[sig[-1]])

# trailing 20d characteristics, precompute rolling means/medians via loops over signals only
def chars(s):
    lo=max(0,s-19)
    tw=turn[lo:s+1]; aw=amt[lo:s+1]
    with np.errstate(invalid='ignore',divide='ignore'):
        mcap_daily=np.where((tw>0)&np.isfinite(aw), aw/(tw/100.0), np.nan)
    turn20=np.nanmean(np.where(np.isfinite(tw),tw,np.nan),axis=0)
    mcap20=np.nanmedian(mcap_daily,axis=0)
    cnt=np.sum(np.isfinite(tw)&np.isfinite(aw),axis=0)
    return turn20,mcap20,cnt

cells=[(q,tr) for q in range(5) for tr in range(3)]
def add_week(store,bd,r):
    import datetime
    k=datetime.date.fromisoformat(days[bd]).isocalendar()[:2]
    store[k]=store.get(k,1.0)*(1+r)
monthly={k:[] for k in cells}; weekly_raw={k:{} for k in cells}  # ISO week -> compounded gross factor
bench_m=[]; bench_w_raw={}; periods=[]; avgN=defaultdict(list); funnel=[]
missing_exit=0; total_hold=0

for j in range(len(sig)-1):
    s=sig[j]; buy=s+1; sell=sig[j+1]+1
    if sell>=T: break
    turn20,mcap20,cnt=chars(s)
    elig=(~isST[s])&(C[s]>=3)&np.isfinite(C[s])&np.isfinite(turn20)&(turn20>0)&np.isfinite(mcap20)&(mcap20>0)&(cnt>=10)&np.isfinite(C[buy])
    idx=np.where(elig)[0]
    funnel.append((days[s],int((~isST[s]).sum()),int(((~isST[s])&(C[s]>=3)).sum()),len(idx)))
    mq=np.quantile(mcap20[idx],[.2,.4,.6,.8]); tq=np.quantile(turn20[idx],[1/3,2/3])
    q=np.digitize(mcap20[idx],mq); tr=np.digitize(turn20[idx],tq)
    # exit price: C[sell] else last finite in (buy, sell]
    exitp=C[sell].copy()
    miss=~np.isfinite(exitp[idx])
    if miss.any():
        for ii in idx[miss]:
            seg=C[buy:sell+1,ii]; fin=np.where(np.isfinite(seg))[0]
            exitp[ii]=seg[fin[-1]] if len(fin) else np.nan
    ok=np.isfinite(exitp[idx])&(exitp[idx]>0)
    idx,q,tr=idx[ok],q[ok],tr[ok]
    ret_m=exitp[idx]/C[buy,idx]-1
    # weekly subperiod boundaries: last trading day of each ISO week within (buy,sell], plus sell
    import datetime
    bounds=[]
    for d_i in range(buy+1,sell+1):
        if d_i==sell or datetime.date.fromisoformat(days[d_i]).isocalendar()[:2]!=datetime.date.fromisoformat(days[d_i+1]).isocalendar()[:2] if d_i+1<T else True:
            bounds.append(d_i)
    # price matrix at bounds with carry-forward from buy
    prev=C[buy,idx].copy(); wk_rets=[]
    for bd in bounds:
        p=C[bd,idx].copy(); m=~np.isfinite(p)
        if m.any(): # carry last finite since buy
            for k in np.where(m)[0]:
                seg=C[buy:bd+1,idx[k]]; fin=np.where(np.isfinite(seg))[0]
                p[k]=seg[fin[-1]] if len(fin) else prev[k]
        wk_rets.append(p/prev-1); prev=p
    label=days[buy][:7]; periods.append(label)
    bench_m.append(float(np.mean(ret_m))-0.005)  # approx: cost subtracted (multiplicative diff negligible, applied uniformly below too)
    # NOTE use multiplicative cost properly:
    bench_m[-1]=float((1+np.mean(ret_m))*0.995-1)
    for wi,wr in enumerate(wk_rets):
        r=float(np.mean(wr)); add_week(bench_w_raw,bounds[wi],(1+r)*0.995-1 if wi==0 else r)
    for k in cells:
        m=(q==k[0])&(tr==k[1]); avgN[k].append(int(m.sum())); total_hold+=int(m.sum())
        if m.sum()==0:
            monthly[k].append(0.0); continue
        monthly[k].append(float((1+np.mean(ret_m[m]))*0.995-1))
        for wi,wr in enumerate(wk_rets):
            r=float(np.mean(wr[m])); add_week(weekly_raw[k],bounds[wi],(1+r)*0.995-1 if wi==0 else r)
    missing_exit+=int(miss.sum())

print(f"periods {len(periods)} {periods[0]}..{periods[-1]} missing_exit_carried={missing_exit} total_cell_holdings={total_hold}")
print("funnel first/mid/last (signal, nonST, +price>=3, eligible):",funnel[0],funnel[len(funnel)//2],funnel[-1])
print("eligible N min/med/max:",min(f[3] for f in funnel),int(np.median([f[3] for f in funnel])),max(f[3] for f in funnel))

def finalize(store):  # drop first/last partial ISO weeks
    ks=sorted(store); return [store[k]-1 for k in ks[1:-1]]
weekly={k:finalize(weekly_raw[k]) for k in cells}; bench_w=finalize(bench_w_raw)
def stats(m,w):
    m=np.array(m); w=np.array(w)
    seg1=[r for p,r in zip(periods,m) if p<="2023-12"]; seg2=[r for p,r in zip(periods,m) if p>="2024-01"]
    term=float(np.prod(1+m)); s1=float(np.prod(1+np.array(seg1))); s2=float(np.prod(1+np.array(seg2)))
    cum=np.cumprod(1+m); dd=float(np.min(cum/np.maximum.accumulate(cum)-1))
    wt=float(np.mean(w)/(np.std(w,ddof=1)/np.sqrt(len(w)))) if len(w)>1 else float('nan')
    return term,s1,s2,float(np.mean(m)),float(np.mean(w)),wt,len(w),dd

print("\ncell  avgN  terminal  2021-23  2024-26  mMean%  wMean%  w_t  nWk  maxDD%")
rows={}
for k in cells:
    st=stats(monthly[k],weekly[k]); rows[f"Q{k[0]+1}T{k[1]+1}"]=dict(avgN=float(np.mean(avgN[k])),terminal=st[0],seg2123=st[1],seg2426=st[2],mMean=st[3],wMean=st[4],w_t=st[5],nWk=st[6],maxDD=st[7])
    print(f"Q{k[0]+1}T{k[1]+1}  {np.mean(avgN[k]):6.1f}  {st[0]:8.3f}  {st[1]:7.3f}  {st[2]:7.3f}  {st[3]*100:6.2f}  {st[4]*100:6.3f}  {st[5]:5.2f}  {st[6]}  {st[7]*100:6.1f}")
st=stats(bench_m,bench_w)
print(f"BENCH(EW all) {np.mean([f[3] for f in funnel]):6.1f}  {st[0]:8.3f}  {st[1]:7.3f}  {st[2]:7.3f}  {st[3]*100:6.2f}  {st[4]*100:6.3f}  {st[5]:5.2f}  {st[6]}  {st[7]*100:6.1f}")
rows['BENCH']=dict(terminal=st[0],seg2123=st[1],seg2426=st[2],mMean=st[3],wMean=st[4],w_t=st[5],nWk=st[6],maxDD=st[7])
# marginal means (descriptive only)
print("\nterminal matrix rows=mcap Q1(small)->Q5, cols=turn T1(low)->T3(high)")
for q in range(5):
    print("Q%d"%(q+1), " ".join(f"{rows[f'Q{q+1}T{tr+1}']['terminal']:.3f}" for tr in range(3)))
print("weekly t matrix")
for q in range(5):
    print("Q%d"%(q+1), " ".join(f"{rows[f'Q{q+1}T{tr+1}']['w_t']:.2f}" for tr in range(3)))
json.dump(dict(periods=periods,rows=rows,missing_exit_carried=missing_exit),open(os.path.join(os.path.dirname(__file__),'result.json'),'w'),indent=1)
print("\ntrials=15 cells (+1 benchmark descriptive); no best-cell selection; no pass claim")
