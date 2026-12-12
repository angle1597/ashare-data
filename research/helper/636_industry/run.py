"""636 cold-pool concentration (descriptive): industry field UNVERIFIED (no point-in-time industry in local panels; only static snapshot mapping exists, not used). Proxy caliber: code-prefix segment + symbol-level concentration, ex-largest-group weekly t. Construction copied verbatim from 626 run.py (619 caliber). Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# ---- 636 appended ----
print("INDUSTRY_FIELD status=UNVERIFIED panels cache_full5_9y.npz keys=O/C/H/L/V/days/syms, bs_aligned_9y.npz keys=isST/amt/close_bs/days/syms, meta.csv cols=code/name/ipoDate/outDate/type/status: no industry/sector column. Only known mapping is a static current-constituent snapshot (48 Sina boards, ~64% coverage per 24_ta30_crowding.py header), not point-in-time, survivorship-biased, unsafe pickle format: NOT loaded/used here. Industry distribution = 未核实.")
rows=[]
for t in range(1,T-1):
    if not gate_open_entry[t] or not cand_cold[t].any(): continue
    idx=np.where(cand_cold[t])[0]
    for i in idx:
        g=P[exit_idx[t,i],i]/P[t,i]-1.0
        bench=lvl[min(t+10,T-1)]/lvl[t]-1.0
        rows.append(dict(entry_date=days[t],year=int(days[t][:4]),sym=syms[i],prefix=syms[i][-6:][:3],gross=g,net=g-0.005,bench=bench,excess=g-0.005-bench))
df=pd.DataFrame(rows)
print(f"REPRO636 gate_open_cold_events={len(df)} entry {df.entry_date.min()}..{df.entry_date.max()} net_mean={df.net.mean()*100:+.3f}% (626 ref n=7923 mean+0.104%)")
assert len(df)==7923 and abs(df.net.mean()*100-0.104)<0.0005
def wk_t(dates,vals):
    wk={}
    for d,v in zip(dates,vals):
        y,w,_=_dt.date.fromisoformat(d).isocalendar(); wk.setdefault((y,w),[]).append(v)
    m=np.array([np.mean(v) for _,v in sorted(wk.items())])
    return (float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))),len(m)) if len(m)>=3 and m.std(ddof=1)>0 else (float("nan"),len(m))
for c in (0.0025,0.005,0.01):
    print(f"COST cost={c*100:.2f}% net_mean={(df.gross.mean()-c)*100:+.3f}% excess_mean={(df.gross.mean()-c-df.bench.mean())*100:+.3f}%")
print(f"EVENT net_med={df.net.median()*100:+.3f}% net_p10={df.net.quantile(.1)*100:+.3f}% net_p90={df.net.quantile(.9)*100:+.3f}% win={(df.net>0).mean()*100:.1f}% excess_mean={df.excess.mean()*100:+.3f}% weekly_t_excess={wk_t(df.entry_date,df.excess.values)[0]:+.3f} weeks={wk_t(df.entry_date,df.excess.values)[1]} weekly_t_net={wk_t(df.entry_date,df.net.values)[0]:+.3f}")
# proxy 1: code-prefix segment distribution
g=df.groupby("prefix").agg(n=("net","size"),net_mean=("net","mean"),excess_mean=("excess","mean"),win=("net",lambda x:(x>0).mean())).sort_values("n",ascending=False)
g["share"]=g.n/len(df)*100
for p,r in g.iterrows():
    print(f"PREFIX {p} n={int(r.n)} share={r.share:.2f}% net_mean={r.net_mean*100:+.3f}% excess_mean={r.excess_mean*100:+.3f}% win={r.win*100:.1f}%")
maxp=g.index[0]; print(f"MAX_PREFIX {maxp} share={g.share.iloc[0]:.2f}% HHI_prefix={float(((g.n/len(df))**2).sum()):.4f} effective_groups={1/float(((g.n/len(df))**2).sum()):.2f}")
sub=df[df.prefix!=maxp]
print(f"EX_MAX_PREFIX drop={maxp} n={len(sub)} net_mean={sub.net.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}% weekly_t_excess={wk_t(sub.entry_date,sub.excess.values)[0]:+.3f} weeks={wk_t(sub.entry_date,sub.excess.values)[1]} weekly_t_net={wk_t(sub.entry_date,sub.net.values)[0]:+.3f}")
# proxy 2: symbol concentration
sc=df.groupby("sym").size().sort_values(ascending=False)
shares=sc/len(df)
print(f"SYMBOL distinct={len(sc)} top1={sc.index[0]} n={int(sc.iloc[0])} share={shares.iloc[0]*100:.2f}% top5_share={shares.iloc[:5].sum()*100:.2f}% top10_share={shares.iloc[:10].sum()*100:.2f}% top20_share={shares.iloc[:20].sum()*100:.2f}% HHI_symbol={float((shares**2).sum()):.5f} effective_symbols={1/float((shares**2).sum()):.1f} events_per_symbol_med={sc.median():.0f} max={int(sc.iloc[0])}")
for k in (1,5,10):
    drop=set(sc.index[:k]); s2=df[~df.sym.isin(drop)]
    print(f"EX_TOP{k}_SYMBOL n={len(s2)} net_mean={s2.net.mean()*100:+.3f}% excess_mean={s2.excess.mean()*100:+.3f}% weekly_t_excess={wk_t(s2.entry_date,s2.excess.values)[0]:+.3f}")
# entry-day concentration (same-day clustering proxy for common-factor crowding)
dc=df.groupby("entry_date").size()
print(f"ENTRYDAY days={len(dc)} per_day_med={dc.median():.0f} p90={dc.quantile(.9):.0f} max={int(dc.max())} max_day={dc.idxmax()} max_day_share={dc.max()/len(df)*100:.2f}%")
for lab,m in [("2021-23",(df.year>=2021)&(df.year<=2023)),("2024-26",df.year>=2024)]+[(str(y),df.year==y) for y in sorted(df.year.unique())]:
    s3=df[m]
    if len(s3):
        gg=s3.groupby("prefix").size(); print(f"SEG {lab} n={len(s3)} net_mean={s3.net.mean()*100:+.3f}% excess_mean={s3.excess.mean()*100:+.3f}% max_prefix={gg.idxmax()} max_prefix_share={gg.max()/len(s3)*100:.2f}% distinct_syms={s3.sym.nunique()}")
for y0 in range(2018,2025):
    s3=df[(df.year>=y0)&(df.year<=y0+2)]
    if len(s3)>=20: print(f"ROLL3Y {y0}-{y0+2} n={len(s3)} excess_mean={s3.excess.mean()*100:+.3f}% net_mean={s3.net.mean()*100:+.3f}%")
print("\nTRIALS 1 descriptive concentration audit, 0 filters derived, 0 scan; proxies predeclared (prefix segment, symbol, entry-day); costs deterministic shifts")
print("NOTE prefix segment is exchange/board code block, NOT industry; symbol/entry-day concentration only bounds single-name/same-day crowding, cannot rule out industry crowding (未核实). Bench excess approx lvl t->t+10 ignoring deferral. Overlapping holds, weekly t no HAC. Survivorship/delisted unverified. Paper only, no candidate claimed.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
