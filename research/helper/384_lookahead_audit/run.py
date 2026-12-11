#!/usr/bin/env python3
"""384 lookahead audit: 62 (372 code) + W4 (377 code) field-by-field timing.
Audit, NOT a new backtest: terminals are baseline reproductions + lag-perturbation
sensitivities. Lag test: shift ONE field matrix by +1 day (value used at s becomes
value at s-1), recompute signal overlap (Jaccard/recall vs base signal cells) and
terminal median (62: 30 seeds anchor calibre; W4: 5000 draws). Forward-shift and
force variants are non-executable diagnostics only.
62 anchor known issue (348): gate above[t] + elig[t] + luS[t] use entry-day t close
info to buy at t close. Clean = gate at s=t-1, no elig[t] (luS[t] skip retained in
372 clean; here also variant dropping luS[t] -> luS[s]).
Financial 'no-loss' gate: check npz keys -- no such field in either input."""
import os, hashlib, math
import numpy as np, pandas as pd
W=os.path.expanduser("~/workspace/18w-work")
for f in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
print(f"KEYS cache={list(d.keys())} bs={list(bs.keys())}  # no financial/profit/announcement field in either")
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); CLOSE_BS=bs["close_bs"].astype(float); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} isST_cells={int(ISST.sum())} isST_transitions={int((ISST[1:]!=ISST[:-1]).sum())}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])  # ffill only: past info
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
def make_elig(isst=None,price=None):
    isst=ISST if isst is None else isst; price=Cf if price is None else price
    return main&traded&(nhist>=120)&(price>=3)&(~isst)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
elig=make_elig()
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p,amtp,offp=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} signal_days={E-S} mask_cells={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S):.2f}")
# price>=3 on crude back-adjusted Cf vs unadjusted close_bs (future corp actions scale past Cf)
both=np.isfinite(CLOSE_BS)&(CLOSE_BS>0)&traded
flip=both&(((Cf>=3)!=(CLOSE_BS>=3)))
print(f"PRICE_ADJ both_cells={int(both[S-1:E-1].sum())} gate_flip_cells={int(flip[S-1:E-1].sum())} "
      f"flip_share={flip[S-1:E-1].sum()/both[S-1:E-1].sum():.5f} mask_cells_flipped={int((flip&mask)[S-1:E-1].sum())}/{int(mask[S-1:E-1].sum())} "
      f"adj_ratio_med={np.median((Cf/CLOSE_BS)[both]):.4f}")
def shift1(x):  # lag: value at t := value at t-1
    y=np.zeros_like(x); y[1:]=x[:-1]; return y
def shift1f(x):
    y=np.full_like(x,np.nan); y[1:]=x[:-1]; return y
def overlap(a,b,sl):
    A,B=a[sl],b[sl]; inter=int((A&B).sum())
    return f"n={int(A.sum())} inter={inter} recall_of_base={inter/max(int(B.sum()),1):.4f} jaccard={inter/max(int((A|B).sum()),1):.4f}"

def run62(mask_,gate_lag=0,entry_check="anchor",nsim=30):
    """entry t close, 8 slots, hold10, defer susp/dn exit (372). gate_lag: above[t-gate_lag].
    entry_check anchor: elig[t]&~luS[t]; lag: elig[t-1]&~luS[t-1]; clean372: ~luS[t] only; none_lu: ~luS[t-1]."""
    cands={}
    for t in range(S,E):
        if not above[t-gate_lag]: continue
        if entry_check=="anchor": mm=mask_[t-1]&traded[t]&~luS[t]&elig[t]
        elif entry_check=="lag": mm=mask_[t-1]&traded[t]&~luS[t-1]&elig[t-1]
        elif entry_check=="clean372": mm=mask_[t-1]&traded[t]&~luS[t]
        elif entry_check=="clean_nolu": mm=mask_[t-1]&traded[t]&~luS[t-1]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    costs=np.array([0.0025,0.005,0.01]); fin=np.zeros((nsim,3)); mdd=np.zeros(nsim); ntr=np.zeros(nsim)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros(E-S+1)
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==E or (traded[t,i] and not dnS[t,i])):
                    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-costs); hold[j]=-1
            if t<E and t in cands:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap[:,1].copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j,1]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-S]=v.sum()
        fin[k]=cap.sum(0) if all(h<0 for h in hold) else np.array([np.sum([cap[j,c]*(P[E,hold[j]]/P[ent[j],hold[j]] if hold[j]>=0 else 1) for j in range(8)]) for c in range(3)])
        pk=np.maximum.accumulate(eq); mdd[k]=(eq/pk-1).min(); ntr[k]=0
    cand_cells=sum(len(v) for v in cands.values())
    return fin,mdd,cand_cells,cands
def s62(tag,mask_,**kw):
    fin,mdd,cc,cands=run62(mask_,**kw)
    print(f"62VAR {tag}: cand_cells={cc} term_med 0.25/0.5/1%={np.median(fin,0).round(3)} "
          f"p10_05={np.percentile(fin[:,1],10):.3f} p90_05={np.percentile(fin[:,1],90):.3f} mdd_med={np.median(mdd):.3f}",flush=True)
    return fin,cands
sl=slice(S-1,E-1)
base_fin,base_cand=s62("BASE_anchor(348_misaligned)",mask)
variants62=[
 ("lag_r20p", elig&(shift1f(r20p)>0.6)&(amtp<=0.2)&(offp<=0.2), {}),
 ("lag_amtp", elig&(r20p>0.6)&(shift1f(amtp)<=0.2)&(offp<=0.2), {}),
 ("lag_offp", elig&(r20p>0.6)&(amtp<=0.2)&(shift1f(offp)<=0.2), {}),
 ("lag_isST_in_elig", make_elig(isst=shift1(ISST))&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2), {}),
 ("lag_price3_in_elig", make_elig(price=shift1f(Cf))&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2), {}),
 ("lag_all_signal(mask_s-1)", shift1(mask), {}),
 ("lag_gate_only(above_s)", mask, dict(gate_lag=1)),
 ("lag_entrycheck_only(elig+luS_s)", mask, dict(entry_check="lag")),
 ("clean372(gate_s,no_elig_t,luS_t)", mask, dict(gate_lag=1,entry_check="clean372")),
 ("clean_nolu(gate_s,luS_s)", mask, dict(gate_lag=1,entry_check="clean_nolu")),
 ("all_lag(mask_s-1,gate_s,check_s)", shift1(mask), dict(gate_lag=1,entry_check="lag")),
]
for tag,mk,kw in variants62:
    print(f"62OVERLAP {tag}: mask {overlap(mk,mask,sl)}")
    s62(tag,mk,**kw)
# forward-shift diagnostic (leak upper bound, non-executable): mask from t (s+1)
fwd=np.zeros_like(mask); fwd[:-1]=mask[1:]
print(f"62OVERLAP fwd_mask_DIAG: mask {overlap(fwd,mask,sl)}")
s62("fwd_mask_DIAG_NONEXEC",fwd)
# gate flip anatomy
print(f"GATE above_t_days={int(above[S:E].sum())}/{E-S} above_s_days={int(above[S-1:E-1].sum())} flip_days={int((above[S:E]!=above[S-1:E-1]).sum())}")
ec_anchor=sum(int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum()) for t in range(S,E))
ec_lag=sum(int((mask[t-1]&traded[t]&~luS[t-1]&elig[t-1]).sum()) for t in range(S,E))
ec_inter=sum(int((mask[t-1]&traded[t]&~luS[t]&elig[t]&~luS[t-1]&elig[t-1]).sum()) for t in range(S,E))
print(f"ENTRYCHECK anchor_cells={ec_anchor} lag_cells={ec_lag} inter={ec_inter} anchor_only={ec_anchor-ec_inter} lag_only={ec_lag-ec_inter}")

# ---------------- W4 (377) ----------------
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
e0=E  # entry t<E as 377 (t<2026-11-30 idx)
def w4_sig(lu_lag=0,rp_lag=0,st_lag=0,band_lag=False):
    sig={}
    for t in range(max(S,2),e0):
        a=np.where(LU[t-1-lu_lag])[0]; a=a[~LU[t-2-lu_lag,a]]
        a=a[main[a]&valid[t-1-st_lag,a]&~ISST[t-1-st_lag,a]&(Cf[t-1-st_lag,a]>=3)]
        a=a[np.isfinite(rp60[t-1-rp_lag,a])&(rp60[t-1-rp_lag,a]<=0.5)]
        if band_lag:  # diagnostic: yesterday's gap in band, buy today open unconditionally
            g=O[t-1,a]/Cf[t-2,a]; a=a[(g>=0.96)&(g<=0.97)&np.isfinite(O[t,a])]
        else:
            g=O[t,a]/Cf[t-1,a]; a=a[(g>=0.96)&(g<=0.97)&np.isfinite(O[t,a])]
        if len(a): sig[t]=a.astype(int)
    return sig
def w4_run(sig,nsim=5000,seed=377001):
    # prep exit en+1 close defer missing/limit-down (377)
    PRE={}
    for en,idx in sig.items():
        x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not badx.any(): break
            x=np.where(badx,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        p=O[en,idx].copy(); r=np.where(ok,C[xc,idx]/p-1,0.)
        sh=np.where(np.isfinite(p)&(p>0),(10000//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.,0.); PRE[en]=(x,r,f,ok)
    rng=np.random.default_rng(seed); free=np.full(nsim,S,int)
    costs=np.array([0.0025,0.005,0.01]); logt=np.zeros((nsim,3)); eq=np.ones(nsim); peak=np.ones(nsim); mdd=np.zeros(nsim); ntr=np.zeros(nsim,int)
    for en in sorted(sig):
        idx=sig[en]; x,r,f,ok=PRE[en]; j=rng.integers(len(idx),size=nsim)
        act=(en>=free)&ok[j]
        if not act.any(): continue
        free=np.where(act,x[j]+1,free); rec=act&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-costs[None,:]),1.)
            logt+=np.log(fac); eq*=fac[:,1]; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
    return np.exp(logt),mdd,ntr
def sig_cells(sig): return {(t,int(i)) for t,v in sig.items() for i in v}
base_sig=w4_sig(); base_cells=sig_cells(base_sig)
def s_w4(tag,sig):
    cells=sig_cells(sig); inter=len(cells&base_cells)
    fin,mdd,ntr=w4_run(sig)
    print(f"W4VAR {tag}: signals={len(cells)} entry_days={len(sig)} inter={inter} recall_of_base={inter/max(len(base_cells),1):.4f} "
          f"jaccard={inter/max(len(cells|base_cells),1):.4f} term_med 0.25/0.5/1%={np.median(fin,0).round(4)} "
          f"p10_05={np.percentile(fin[:,1],10):.4f} p90_05={np.percentile(fin[:,1],90):.4f} mdd_med={np.median(mdd):.4f} ntr_med={np.median(ntr):.0f}",flush=True)
s_w4("BASE(377_repro)",base_sig)
s_w4("lag_LU(t-2/t-3)",w4_sig(lu_lag=1))
s_w4("lag_rp60(t-2)",w4_sig(rp_lag=1))
s_w4("lag_isST_price_valid(t-2)",w4_sig(st_lag=1))
s_w4("lag_band_DIAG(yday_gap)",w4_sig(band_lag=True))
s_w4("all_lag(LU+rp60+st)",w4_sig(lu_lag=1,rp_lag=1,st_lag=1))
# W4 price gate adj flip among base pool approx: LU prev & rp60 cells
pool=np.zeros_like(mask)
for t in range(S,e0):
    a=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(rp60[t-1]<=0.5))[0]; pool[t-1,a]=True
print(f"W4_POOL cells={int(pool.sum())} price3_adj_vs_unadj_flip={int((pool&flip).sum())} base_signals_price_flip={int(sum(1 for t,v in base_sig.items() for i in v if flip[t-1,i]))}")
print("TRIALS audit_variants=62:12 W4:6 (lag perturbations, no param search; baselines inherited)")
print("NOTE lag terminal change measures field freshness sensitivity, NOT leak size; leak verdict from timestamp semantics + 348 decomposition. Paper only.")
