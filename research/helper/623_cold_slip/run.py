"""623 cold-pool slippage stress (619/614/598 caliber), descriptive only.
Event construction verbatim from 619 (588 lineage, zero new selection params):
9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/
suspended), sell +10d close (defer sealed limit-down/suspended <=60d),
gate-open events only, base net=gross-0.5%.
Stress (pre-specified, not searched for a winner):
 flat extra buy slippage 0.3/0.5/1.0% ON TOP of 0.5% base (total 0.8/1.0/1.5%);
 near-limit-up penalty by ENTRY-DAY return R[t] (close vs prev close, known
 at the t-close buy moment in daily-bar approximation; intraday queue/封单
 unobserved, approximation unverified): tier A +0.5% if R>=5%, +1.0% if R>=7%
 (max tier, not stacked); tier B = 2x A. Combined flat+penalty also shown.
Week-cluster-robust t for event-weighted mean (cluster=ISO week), as 619.
Overlapping event pool is NOT a portfolio: no terminal value/drawdown.
Paper only, no candidate, no filter derived."""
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
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

ev_t=[]; ev_gross=[]; ev_eret=[]; ev_ch=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if not len(idx): continue
    ev_t.extend([t]*len(idx))
    ev_gross.extend((P[exit_idx[t,idx],idx]/P[t,idx]-1.0).tolist())
    ev_eret.extend(R[t,idx].tolist())                 # entry-day return
    ev_ch.extend((Cf[t,idx]/Hf[t,idx]).tolist())      # close/high proximity
ev_t=np.array(ev_t); gross=np.array(ev_gross); eret=np.array(ev_eret); ch=np.array(ev_ch)
base=gross-0.005
years=np.array([int(days[t][:4]) for t in ev_t])
wk=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
print(f"REPRO n={len(base)} net_mean={base.mean()*100:+.3f}% net_med={np.median(base)*100:+.3f}% win={(base>0).mean()*100:.1f}% (619 ref n=7923 mean +0.104% med -0.230% win 48.6%)")
assert len(base)==7923 and round(base.mean()*100,3)==0.104

def stats(net,sel):
    x=net[sel]; w=wk[sel]; n=len(x); m=x.mean()
    S=pd.Series(x-m).groupby(w).sum().values; G=len(S)
    se=np.sqrt((G/(G-1))*np.sum(S**2))/n
    # day-equal mean
    dd=pd.Series(x).groupby(ev_t[sel]).mean().values
    return dict(n=n,weeks=G,days=len(dd),mean=m,se=se,t=m/se,med=np.median(x),
                win=(x>0).mean()*100,dayeq=dd.mean(),sum_pp=x.sum()*100)

SEGS=[("all",np.ones(len(base),bool)),
      ("2021-23",(years>=2021)&(years<=2023)),
      ("2024-26",years>=2024),
      ("2025",years==2025),
      ("all_excl2025",years!=2025)]+[(str(y),years==y) for y in range(2018,2027) if (years==y).any()]

# penalty unit (tier A) per event
penA=np.where(eret>=0.07,0.010,np.where(eret>=0.05,0.005,0.0))
penB=2*penA
SCEN=[("base_total0.50%",base,0.005),
      ("flat+0.30%_total0.80%",base-0.003,0.008),
      ("flat+0.50%_total1.00%",base-0.005,0.010),
      ("flat+1.00%_total1.50%",base-0.010,0.015),
      ("penA_only",base-penA,None),
      ("penB_only",base-penB,None),
      ("flat+0.30%+penA",base-0.003-penA,None),
      ("flat+0.50%+penB",base-0.005-penB,None),
      ("flat+1.00%+penB",base-0.010-penB,None)]

print("\n=== entry-day return distribution (near-limit-up proxy, daily bar, unverified) ===")
bins=[(-9,-0.05),(-0.05,0),(0,0.03),(0.03,0.05),(0.05,0.07),(0.07,0.09),(0.09,9)]
for lo,hi in bins:
    sel=(eret>=lo)&(eret<hi)
    if sel.sum():
        s=stats(base,sel)
        print(f"ERETBIN [{lo*100:+.0f}%,{hi*100:+.0f}%) n={sel.sum()} share={sel.mean()*100:.1f}% base_mean={s['mean']*100:+.3f}% med={s['med']*100:+.3f}% win={s['win']:.1f}% sum={s['sum_pp']:+.1f}pp penA_mean={penA[sel].mean()*100:.3f}%")
for thr in (0.03,0.05,0.07,0.09):
    sel=eret>=thr
    print(f"ERET>={thr*100:.0f}% n={sel.sum()} share={sel.mean()*100:.1f}% base_mean={base[sel].mean()*100:+.3f}% sum_share_of_all={base[sel].sum()/base.sum()*100:.1f}% (raw; all sum near zero)")
sel=(eret>=0.07)&(ch>=0.99)
print(f"NEARLU_STRICT eret>=7% & close/high>=0.99 n={sel.sum()} share={sel.mean()*100:.1f}% base_mean={base[sel].mean()*100:+.3f}% med={np.median(base[sel])*100:+.3f}% win={(base[sel]>0).mean()*100:.1f}%")
print(f"PEN mean_penA_all={penA.mean()*100:.3f}% mean_penB_all={penB.mean()*100:.3f}% share_penalized_A={(penA>0).mean()*100:.1f}% share_tier1%={(penA>=0.01).mean()*100:.1f}%")
for lab,sel in SEGS[:5]:
    print(f"PENSEG {lab} mean_penA={penA[sel].mean()*100:.3f}% share_penalized={(penA[sel]>0).mean()*100:.1f}% share_eret>=7%={(eret[sel]>=0.07).mean()*100:.1f}%")

print("\n=== slippage stress: mean / week-cluster t / median / win / dayeq (terminal N/A overlapping pool) ===")
for name,net,tot in SCEN:
    extra_mean=(base-net).mean()*100
    print(f"-- {name} avg_extra_vs_base={extra_mean:.3f}%"+(f" total_cost={tot*100:.2f}%" if tot else " total_cost=0.50%+heterogeneous_penalty"))
    for lab,sel in SEGS:
        s=stats(net,sel)
        print(f"SLIP {name} {lab} n={s['n']} days={s['days']} weeks={s['weeks']} mean={s['mean']*100:+.3f}% se={s['se']*100:.3f}% t={s['t']:+.3f} med={s['med']*100:+.3f}% win={s['win']:.1f}% dayeq={s['dayeq']*100:+.3f}% sum={s['sum_pp']:+.1f}pp")

print("\n=== breakeven (balance) slippage ===")
print("# flat: mean=0 and t=0 at same extra = base mean (SE unchanged by flat shift);")
print("# flat extra where t falls to +1.96: extra = base_mean - 1.96*se (only if base t>1.96).")
for lab,sel in SEGS:
    s=stats(base,sel)
    be=s['mean']*100
    t196=(s['mean']-1.96*s['se'])*100
    print(f"BREAKEVEN_FLAT {lab} base_mean={be:+.3f}% base_t={s['t']:+.3f} se={s['se']*100:.3f}% extra_for_mean0_t0={be:+.3f}% (total_cost={0.5+be:.3f}%) extra_for_t1.96={t196:+.3f}% {'(already below 1.96 at base)' if s['t']<1.96 else ''}")
print("# penalty scale k (net=base-k*penA): mean=0/t=0 at k=base_mean/mean(penA);")
print("# k for t=1.96 by bisection on k in [0,50] when base t>1.96 (SE varies with k).")
for lab,sel in SEGS:
    s=stats(base,sel); mp=penA[sel].mean()
    k0=s['mean']/mp if mp>0 else np.nan
    k196=np.nan
    if s['t']>1.96:
        lo,hi=0.0,50.0
        for _ in range(60):
            mid=(lo+hi)/2
            if stats(base-mid*penA,sel)['t']>1.96: lo=mid
            else: hi=mid
        k196=(lo+hi)/2
    print(f"BREAKEVEN_PEN {lab} mean_penA={mp*100:.3f}% k_for_mean0_t0={k0:.2f}xA (avg_extra_at_k0={k0*mp*100:+.3f}%) k_for_t1.96={('>50 (bisection bound)' if k196>=49.99 else round(k196,2)) if not np.isnan(k196) else 'nan'} {'(already below 1.96 at base)' if s['t']<1.96 else ''}")

print("\nTRIALS 1 frozen rule; 9 pre-specified cost scenarios (base+3 flat+2 penalty+3 combined) x 14 segments, descriptive stress only; 0 new selection parameter sets, 0 filters derived, no winner picked")
print("NOTE overlapping 10d event pool is not a portfolio: terminal value/drawdown N/A, sum_pp is event-sum not compounded wealth; flat slippage shifts mean only (SE unchanged); near-limit-up = entry-day return tiers from daily bars, intraday queue/封单/actual fill unverified, sealed limit-up already skipped so eret>=9% is non-sealed; week-cluster t uncorrected for 10d overlap/HAC/multiple testing; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
