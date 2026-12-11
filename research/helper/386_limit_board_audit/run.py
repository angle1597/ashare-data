#!/usr/bin/env python3
"""386: limit-up/down board-difference audit.
Current proxies: W4 LU = adj R>=9.5% (valid |R|<=25%); 62 luS = traded & R>=9.5%
& close~high; dnS mirror -9.5% & close~low.
Truth proxy: unadjusted close_bs == round_half_up(prev_traded_close_bs*(1+-lim),2)
(sealed adds close~high/low from adj panel; no unadj H/L in data).
lim: main non-ST 10%, ST(PIT isST[t]) 5%; IPO age0: pre-2023-04-10 main-board
+44%/-36% first day, from 2023-04-10 (registration reform) first 5 sessions no
limit; age1-4 same split. Resume-after-suspension: normal lim (special
no-limit resumptions unidentifiable -> outliers flagged, 未核实).
Corp-action/reference-price days (|R_adj-R_bs|>0.2pp) excluded from confusion
denominators, counted separately. Paper only, no orders."""
import os, hashlib, math, time, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/meta.csv"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); CBS=bs["close_bs"].astype(float); T,N=C.shape; di={x:i for i,x in enumerate(days)}
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str)
ipo={r.code.replace(".",""):r.ipoDate for r in meta.itertuples()}; name_of={r.code.replace(".",""):r.name for r in meta.itertuples()}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
S=di[next(x for x in days if x>="2021-01-04")]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[S]}..{days[E]} meta_missing={sum(s not in ipo for s in syms)}")
# prev traded close_bs + gap
prev_bs=np.full_like(CBS,np.nan); gap=np.full((T,N),999,dtype=int)
last=np.full(N,np.nan); last_i=np.full(N,-999)
for t in range(T):
    prev_bs[t]=last; gap[t]=t-last_i
    m=np.isfinite(CBS[t])&traded[t]; last=np.where(m,CBS[t],last); last_i=np.where(m,t,last_i)
# listing age (traded sessions since IPO; pre-panel IPO -> 999)
age=np.full((T,N),999,dtype=int); cum=np.cumsum(traded,0)
for j,s in enumerate(syms):
    ip=ipo.get(s)
    if ip and ip>=days[0]: age[:,j]=cum[:,j]-1
ipo_arr=np.array([ipo.get(s,"1900-01-01") for s in syms])
post_reform_ipo=np.array([x>="2023-04-10" for x in ipo_arr])  # first-5-no-limit regime
# limit fractions (nan = no limit)
st_lim=np.where(np.array(days)[:,None]>="2026-07-06",0.10,0.05)  # empirical: ST |Rbs|>5.6% mass starts 2026-07-06 (see STREGIME print); rule source 未核实
lim_up=np.where(ISST,st_lim,0.10); lim_dn=lim_up.copy()
age0=traded&(age==0); age14=traded&(age>=1)&(age<=4)
pre=~post_reform_ipo[None,:]
lim_up=np.where(age0&pre,0.44,lim_up); lim_dn=np.where(age0&pre,0.36,lim_dn)
nolimit=(age0|age14)&(~pre)
lim_up=np.where(nolimit,np.nan,lim_up); lim_dn=np.where(nolimit,np.nan,lim_dn)
def rhu(x): return np.floor(x*100+0.5+1e-4)/100.0  # round half up to cent (eps: float32/binary, decimal grid is 0.05c+)
with np.errstate(all="ignore"):
    up_px=rhu(prev_bs*(1+lim_up)); dn_px=rhu(prev_bs*(1-lim_dn))
    Rbs=CBS/prev_bs-1
corp=traded&np.isfinite(prev_bs)&(np.abs(R-Rbs)>0.002)
base=main&traded&np.isfinite(prev_bs)&np.isfinite(CBS)
# truth (close at limit price); no-limit days truth=False by construction
truth_up=base&np.isfinite(up_px)&(np.abs(CBS-up_px)<0.0051)
truth_dn=base&np.isfinite(dn_px)&(np.abs(CBS-dn_px)<0.0051)
sealed_up_t=truth_up&(Cf>=Hf*0.999); sealed_dn_t=truth_dn&(Cf<=Lf*1.001)
# current proxies
LU_p=valid&(R>=0.095); DN_p=valid&(R<=-0.095)
luS_p=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS_p=traded&(R<=-0.095)&(Cf<=Lf*1.001)
imposs=base&np.isfinite(up_px)&((CBS>up_px+0.011)|(CBS<dn_px-0.011))  # close beyond limit px => ref-price/corp/no-limit day, lim assumption wrong
corp=corp|imposs
win=np.zeros((T,N),bool); win[S:E+1]=True
# ST regime evidence + IPO age0 (no prev_bs, proxy R=0 by construction)
with np.errstate(all="ignore"): Rbs_all=CBS/prev_bs-1
for lab,dm in [("ST_before_2026-07-06",np.array(days)<"2026-07-06"),("ST_from_2026-07-06",np.array(days)>="2026-07-06")]:
    m=ISST&traded&dm[:,None]&win
    print(f"STREGIME {lab}: n={int(m.sum())} share_|Rbs|>5.6%={np.nanmean(np.abs(Rbs_all[m])>0.056):.4f} share_close_at_5pct_limit={np.mean(truth_up[m]|truth_dn[m]):.4f} (truth uses 5% pre / 10% post)")
for lab,cm in [("IPO_age0_pre2023",age0&pre),("IPO_age0_post2023",age0&~pre),("IPO_age1-4_post2023",age14&~pre)]:
    m=cm&win
    print(f"IPOAGE {lab}: cells={int(m.sum())} proxyLU={int((LU_p&m).sum())} proxyDN={int((DN_p&m).sum())} R_adj_med={np.median(R[m]) if m.sum() else float('nan'):.4f} "
          f"share_|R_adj|>=9.5%={np.mean(np.abs(R[m])>=0.095) if m.sum() else float('nan'):.3f} close_bs_med={np.nanmedian(CBS[m]) if m.sum() else float('nan'):.2f}")
print(f"IMPOSS beyond_limit_px_cells_window={int((imposs&win).sum())} ST={int((imposs&ISST&win).sum())} resume_gap>1={int((imposs&(gap>1)&win).sum())}")
print(f"FUNNEL window_cells={int(win.sum())} base(main&traded&prev_bs)={int((base&win).sum())} corp_excluded={int((base&corp&win).sum())} "
      f"({(base&corp&win).sum()/(base&win).sum():.4f}) audit_cells={int((base&~corp&win).sum())}")
print(f"FUNNEL truth_up_close={int((truth_up&~corp&win).sum())} truth_dn_close={int((truth_dn&~corp&win).sum())} "
      f"sealed_up_t={int((sealed_up_t&~corp&win).sum())} sealed_dn_t={int((sealed_dn_t&~corp&win).sum())}")
print(f"FUNNEL proxy LU={int((LU_p&win).sum())} luS={int((luS_p&win).sum())} DN={int((DN_p&win).sum())} dnS={int((dnS_p&win).sum())}")
# mutually exclusive categories (priority IPO > resume > ST > non-ST)
resume=base&(gap>1)
cats=[("IPO_age0_pre2023_44pct",age0&pre),("IPO_age0_post2023_nolimit",age0&~pre),
      ("IPO_age1-4_pre2023_10pct",age14&pre),("IPO_age1-4_post2023_nolimit",age14&~pre),
      ("resume_gap>1_nonIPO",resume&(age>4)),
      ("ST_5pct_pre20260706",ISST&(age>4)&~resume&(np.array(days)<"2026-07-06")[:,None]),
      ("ST_10pct_from20260706_empirical",ISST&(age>4)&~resume&(np.array(days)>="2026-07-06")[:,None]),
      ("main_nonST_10pct",~ISST&(age>4)&~resume)]
def confusion(catmask,proxy,truth):
    m=base&~corp&win&catmask
    tp=int((m&proxy&truth).sum()); fp=int((m&proxy&~truth).sum()); fn=int((m&~proxy&truth).sum()); tn=int((m&~proxy&~truth).sum())
    miss=fn/(tp+fn) if tp+fn else float('nan'); fshare=fp/(tp+fp) if tp+fp else float('nan')
    return dict(n=int(m.sum()),tp=tp,fp=fp,fn=fn,tn=tn,miss=miss,fshare=fshare)
for lab,cm in cats:
    for plab,proxy,truth in [("LU9.5_vs_closeAtLimitUp",LU_p,truth_up),("luS_vs_sealedUp",luS_p,sealed_up_t),
                             ("DN-9.5_vs_closeAtLimitDn",DN_p,truth_dn),("dnS_vs_sealedDn",dnS_p,sealed_dn_t)]:
        c=confusion(cm,proxy,truth)
        print(f"CONF {lab} {plab}: n={c['n']} TP={c['tp']} FP={c['fp']} FN={c['fn']} TN={c['tn']} "
              f"miss_rate={c['miss']:.4f} fp_share_of_proxy={c['fshare']:.4f} corp_in_cat={int((base&corp&win&cm).sum())}")
# resume split by gap & ST cross
for lab,cm in [("resume_gap2-5",resume&(age>4)&(gap<=5)),("resume_gap6-20",resume&(age>4)&(gap>5)&(gap<=20)),
               ("resume_gap>20",resume&(age>4)&(gap>20)),("resume_ST",resume&(age>4)&ISST),("ST_all_incl_resume",ISST&(age>4)),
               ("nonST_all_incl_resume",~ISST&(age>4))]:
    for plab,proxy,truth in [("LU",LU_p,truth_up),("DN",DN_p,truth_dn)]:
        c=confusion(cm,proxy,truth)
        print(f"CONF2 {lab} {plab}: n={c['n']} TP={c['tp']} FP={c['fp']} FN={c['fn']} miss={c['miss']:.4f} fp_share={c['fshare']:.4f}")
# rounding: effective limit % by prev price band (non-ST 10%, ST 5%)
for lab,cm,lim in [("nonST10",~ISST&(age>4),0.10),("ST5",ISST&(age>4),0.05)]:
    for lo,hi in [(0,2),(2,3),(3,5),(5,10),(10,1e9)]:
        m=base&~corp&win&cm&(prev_bs>=lo)&(prev_bs<hi)
        if m.sum()==0: continue
        eff=up_px[m]/prev_bs[m]-1; effd=1-dn_px[m]/prev_bs[m]
        print(f"ROUND {lab} prev[{lo},{hi}): n={int(m.sum())} eff_up p5={np.percentile(eff,5):.4f} med={np.median(eff):.4f} p95={np.percentile(eff,95):.4f} "
              f"share_eff_up<9.5%={np.mean(eff<0.095):.4f} share_eff_dn<9.5%={np.mean(effd<0.095):.4f} "
              f"truth_up_in_band={int((truth_up&m).sum())} proxy_miss_of_them={int((truth_up&m&~LU_p).sum())}")
# R distribution of FN/FP main non-ST (why)
m=base&~corp&win&~ISST&(age>4)&~resume
for lab,sel in [("FN_up_nonST",m&truth_up&~LU_p),("FP_up_nonST",m&LU_p&~truth_up),
                ("FN_dn_nonST",m&truth_dn&~DN_p),("FP_dn_nonST",m&DN_p&~truth_dn),
                ("FN_up_ST",base&~corp&win&ISST&(age>4)&truth_up&~LU_p),
                ("FP_up_age0pre",base&~corp&win&age0&pre&LU_p&~truth_up)]:
    idx=np.argwhere(sel)
    if len(idx)==0: print(f"WHY {lab} n=0"); continue
    rr=R[sel]; pp=prev_bs[sel]
    print(f"WHY {lab} n={len(idx)} R_adj med={np.median(rr):.4f} p5={np.percentile(rr,5):.4f} p95={np.percentile(rr,95):.4f} "
          f"prev_bs med={np.median(pp):.2f} share_prev<3={np.mean(pp<3):.3f} share_prev<5={np.mean(pp<5):.3f}")
    for t,j in idx[:5]:
        print(f"  EX {lab} {syms[j]} {name_of.get(syms[j],'未核实')} {days[t]} prev_bs={prev_bs[t,j]:.2f} close_bs={CBS[t,j]:.2f} "
              f"R_adj={R[t,j]:+.4f} isST={bool(ISST[t,j])} age={age[t,j]} gap={gap[t,j]} lim_up={lim_up[t,j]}")
# outliers beyond limit (possible no-limit resume / data error): close beyond limit px by >1 cent, non-corp
beyond_up=base&~corp&win&np.isfinite(up_px)&(CBS>up_px+0.011)&(age>4)
beyond_dn=base&~corp&win&np.isfinite(dn_px)&(CBS<dn_px-0.011)&(age>4)
print(f"BEYOND close>limit_up_px+1c n={int(beyond_up.sum())} (resume {int((beyond_up&resume).sum())}, ST {int((beyond_up&ISST).sum())}); "
      f"close<limit_dn_px-1c n={int(beyond_dn.sum())} (resume {int((beyond_dn&resume).sum())}, ST {int((beyond_dn&ISST).sum())})")
for lab,sel in [("BEYOND_UP",beyond_up),("BEYOND_DN",beyond_dn)]:
    for t,j in np.argwhere(sel)[:8]:
        print(f"  EX {lab} {syms[j]} {name_of.get(syms[j],'未核实')} {days[t]} prev_bs={prev_bs[t,j]:.2f} close_bs={CBS[t,j]:.2f} R_adj={R[t,j]:+.4f} isST={bool(ISST[t,j])} gap={gap[t,j]}")

# ---------- W4 impact ----------
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(all="ignore"): rp60=(Cf-L60)/(H60-L60)
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
def w4_sig(LU):
    sig={}
    for t in range(max(2,S),E):
        a=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
            if len(keep): sig[t]=keep.astype(int)
    return sig
def w4_prep(sig,dnbad):
    out={}
    for en,idx in sig.items():
        x=np.full(len(idx),en+1,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1); bad=(x<T)&(~np.isfinite(C[xc,idx])|dnbad[xc,idx])
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        out[en]=(x,r,np.where(sh>0,sh*p/10000.0,0.0),ok)
    return out
# EW bench + weeks
elig_ew=np.zeros_like(valid); elig_ew[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_ew.sum(1); ew_r=np.where(cnt>0,np.where(elig_ew,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
wk_key={t:dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(S,E+1)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(S,E+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
ew_term=float(np.prod(1+ew_r[S:E+1])); ew_eq=np.cumprod(1+ew_r[S:E+1])
print(f"BENCH EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")
def w4_sim(sig,prep_,seed=386001,n=5000,entry_days=None):
    rng=np.random.default_rng(seed); free=np.full(n,S,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks)))
    for en in (entry_days or sorted(sig)):
        idx=sig.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok=prep_[en]; j=rng.integers(len(idx),size=n); active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
dnbad_p=valid&(R<=-0.095); dnbad_t=sealed_dn_t
w4_variants=[("W4_BASE_proxyLU_proxyDNexit",LU_p,dnbad_p),
             ("W4_truthCloseLU",truth_up&~corp,dnbad_p),
             ("W4_truthSealedLU",sealed_up_t&~corp,dnbad_p),
             ("W4_proxyLU_truthSealedDNexit",LU_p,dnbad_t),
             ("W4_truthCloseLU_truthDNexit",truth_up&~corp,dnbad_t)]
sig_base=None; w4_res={}
for lab,LU,dnb in w4_variants:
    sig=w4_sig(LU); prep_=w4_prep(sig,dnb); o=w4_sim(sig,prep_); w4_res[lab]=(sig,o)
    cells={(t,int(i)) for t,idx in sig.items() for i in idx}
    if sig_base is None: sig_base=cells; dplus=dminus=0
    else: dplus=len(cells-sig_base); dminus=len(sig_base-cells)
    ev=np.array([prep_[en][1][k] for en,idx in sig.items() for k in range(len(idx)) if prep_[en][3][k]])
    print(f"W4VAR {lab}: signals={sum(len(v) for v in sig.values())} days={len(sig)} vs_base +{dplus}/-{dminus} "
          f"ntr_med={np.median(o['ntr']):.0f} event_n={len(ev)} event_mean={ev.mean():+.4f} win={np.mean(ev>0):.3f}")
    for ci in range(3):
        print(f"W4VAR {lab} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} MDDmed={np.median(o['mdd'][:,ci]):.4f} share>2={np.mean(o['term'][:,ci]>2):.3f}")
    diff=o['wk']-ew_wk[None,:]; mi=int(np.argsort(o['term'][:,1])[2500]); tt,pp=stats.ttest_1samp(diff[mi],0)
    print(f"W4VAR {lab} weekly_vs_EW median_draw t={tt:.2f} p={pp:.4f} weeks={len(weeks)}")
    for lab2,yset in [("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})]:
        ed=[t for t in sorted(sig) if int(days[t][:4]) in yset]
        oo=w4_sim(sig,prep_,seed=386050,entry_days=ed)
        print(f"W4VAR {lab} SEG {lab2} signals={sum(len(sig[t]) for t in ed)} fin05 {q3(oo['term'][:,1])} ntr_med={np.median(oo['ntr']):.0f}")

# ---------- 62 luS/dnS impact ----------
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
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
mret=np.array([Rc[t,(main&traded&~bad)[t]].mean() if (main&traded&~bad)[t].any() else 0 for t in range(T)]); mret[0]=0
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
print(f"62FUNNEL mask={int(mask[S-1:E].sum())} elig_base={int(elig[S-1:E].sum())}")
def run62(luS_,dnS_,entry="anchor",start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s0=di[next(x for x in days if x>=start)]; e0=max(i for i,x in enumerate(days) if x<=end)
    cands={}
    for t in range(s0,e0):
        if entry=="anchor":
            if not above[t]: continue
            mm=mask[t-1]&traded[t]&~luS_[t]&elig[t]
        else:
            if not above[t-1]: continue
            mm=mask[t-1]&traded[t]&~luS_[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    ncand=sum(len(v) for v in cands.values())
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e0-s0+1,3))
        for t in range(s0,e0+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==e0 or (traded[t,i] and not dnS_[t,i])):
                    cap[j]*=(1+(P[t,i]/P[ent[j],i]-1)-COSTS); hold[j]=-1; ntr[k]+=1
            if t<e0 and t in cands:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0)
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,ncand=ncand,curves=curves,s=s0,e=e0)
luS_t=sealed_up_t&~corp; dnS_t=sealed_dn_t&~corp
# candidate-cell diffs (anchor/clean) from luS swap alone
for entry in ("anchor","clean"):
    def candcells(luS_):
        cells=set()
        for t in range(S,E):
            if entry=="anchor":
                if not above[t]: continue
                mm=mask[t-1]&traded[t]&~luS_[t]&elig[t]
            else:
                if not above[t-1]: continue
                mm=mask[t-1]&traded[t]&~luS_[t]
            cells|={(t,int(i)) for i in np.where(mm)[0]}
        return cells
    a,b=candcells(luS_p),candcells(luS_t)
    print(f"62CAND {entry}: proxy={len(a)} truth={len(b)} +{len(b-a)}/-{len(a-b)}")
for entry in ("anchor","clean"):
    for lab,lu,dn in [("BASE_proxy",luS_p,dnS_p),("truthLuS",luS_t,dnS_p),("truthDnS",luS_p,dnS_t),("truthBoth",luS_t,dnS_t)]:
        o=run62(lu,dn,entry=entry,curve=True)
        print(f"62VAR {entry}_{lab}: cand={o['ncand']} ntr_med={np.median(o['ntr']):.0f} "+
              " ".join(f"fin{CLAB[ci]} {q3(o['fin'][:,ci])}" for ci in range(3))+
              f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
        if lab in ("BASE_proxy","truthBoth"):
            cur=np.median(np.array(o['curves'])[:,:,1],axis=0)
            wk={}
            for i,ds in enumerate(days[o['s']+1:o['e']+1]):
                key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+np.log(cur[i+1]/cur[i])
            keys=sorted(wk); a=np.array([wk[k] for k in keys])
            wkb={}
            for i,ds in enumerate(days[o['s']+1:o['e']+1]):
                key=dt.date.fromisoformat(ds).isocalendar()[:2]; wkb[key]=wkb.get(key,0.0)+mret[o['s']+1+i]
            tt,pp=stats.ttest_rel(a,np.array([wkb[k] for k in keys]))
            print(f"62VAR {entry}_{lab} weekly_vs_mainEQ weeks={len(keys)} t={tt:.2f} p={pp:.4f}")
            for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
                oo=run62(lu,dn,entry=entry,**kw)
                print(f"62VAR {entry}_{lab} SEG {seg} fin05 {q3(oo['fin'][:,1])} ntr_med={np.median(oo['ntr']):.0f}")
print("TRIALS audit_variants=5 W4 + 8 62 (+segments); no parameter search; inherited selection ~15000 sets (62) / W4 full-sample choice")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE truth=close-at-limit-price proxy from close_bs; intraday touch-and-open not counted as close-at-limit; sealed uses adj close~high (no unadj H/L); "
      "ex-div reference-price days excluded as corp; special no-limit resumption / ST-effective-day timing 未核实; 2023-04-10 regime split by ipoDate. Paper only.")
