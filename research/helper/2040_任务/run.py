#!/usr/bin/env python3
"""2040 r_low within-group rise monthly decomposition (descriptive only).
Frozen 2035/2030口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&Cf[s]>=3
&rp60 finite; low=U&rp60<=0.5; cand=LU[s]>=9.5%&no LU[s-1],LU[s-2]&low;
r_low=|cand|/|low| (stock-days pooled). A=entry 2026-01_05, B=2026-06_11.
2035 ret60-bin Bennet shift-share: delta_r=+0.006680, composition +38.9%,
within-group +61.1% (within=+0.004081). This item decomposes that within
term month by month: for each B month m (2026-06..11) vs pooled A, same
Bennet exact split by the same fixed ret60 bins (ret60 ending s-1):
delta_r_m = comp_m + within_m, per-group comp/within contributions,
group rates r_g and ratios vs A, and within-group ret60 distribution
(low pool and cand mean/med/p10/p90) by month. Jan-May 2026 monthly r_low
printed as context only. Fixed bins, no scan/selection/returns.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,time
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive monthly Bennet decomposition of 2035 ret60 within term, frozen口径, no scan/no selection/no returns")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool);T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]);Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25);LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan;L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"):
    rp60=(Cf-L60)/(H60-L60)
ret60=np.full_like(Cf,np.nan);ret60[60:]=Cf[60:]/Cf[:-60]-1
def ret_bin(x):
    if not np.isfinite(x):return "missing"
    return "<-30%" if x<-0.30 else "-30-<-15%" if x<-0.15 else "-15-<0%" if x<0 else ">=0%"
ORDER=["<-30%","-30-<-15%","-15-<0%",">=0%","missing"]
rec=[];tdays={}
for t in range(di["2026-01-01"] if "2026-01-01" in di else di["2025-12-31"]+1,di["2026-11-30"]+1):
    s=t-1;ym=days[t][:7]
    if not ym.startswith("2026") or int(ym[5:7])>11:continue
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5)
    cand=LU[s]&~LU[s-1]&~LU[s-2]&low
    tdays[ym]=tdays.get(ym,0)+1
    idx=np.where(low)[0]
    rec.append(pd.DataFrame(dict(ym=ym,cand=cand[idx].astype(int),ret60=ret60[s-1,idx])))
df=pd.concat(rec,ignore_index=True)
df["ret60_bin"]=df.ret60.map(ret_bin)
df["per"]=np.where(df.ym<="2026-05","A","B")
A=df[df.per=="A"];B=df[df.per=="B"]
rA,rB=A.cand.mean(),B.cand.mean();dr=rB-rA
print("\n== RECONCILE 2035 ==")
print(f"HEADLINE r_low A={rA:.6f} B={rB:.6f} delta={dr:+.6f} ratio_B_over_A={rB/rA:.4f} nA={len(A)} candA={int(A.cand.sum())} nB={len(B)} candB={int(B.cand.sum())}")
def bennet(sub,label):
    """Bennet vs pooled A by ret60 bins; returns (comp,within,rows)."""
    r=sub.cand.mean();comp_tot=within_tot=0.0;rows=[]
    for g in ORDER:
        a=A[A.ret60_bin==g];b=sub[sub.ret60_bin==g]
        wA,wM=len(a)/len(A),len(b)/len(sub)
        rgA=a.cand.mean() if len(a) else 0.0;rgM=b.cand.mean() if len(b) else 0.0
        comp=(wM-wA)*(rgA+rgM)/2;within=(wA+wM)/2*(rgM-rgA)
        comp_tot+=comp;within_tot+=within
        rows.append((g,len(b),int(b.cand.sum()),wA,wM,rgA,rgM,comp,within))
    print(f"BENNET {label} n={len(sub)} cand={int(sub.cand.sum())} r={r:.6f} delta_vs_A={r-rA:+.6f} ratio_vs_A={r/rA:.4f} "
          f"comp={comp_tot:+.6f} comp_share={(comp_tot/(r-rA)*100 if r!=rA else float('nan')):+.1f}% "
          f"within={within_tot:+.6f} within_share={(within_tot/(r-rA)*100 if r!=rA else float('nan')):+.1f}% residual={comp_tot+within_tot-(r-rA):+.2e}")
    for g,nm,cm,wA,wM,rgA,rgM,comp,within in rows:
        print(f"  GRP {label} ret60={g} n={nm} cand={cm} wA={wA:.4f} w={wM:.4f} rA={rgA:.6f} r={rgM:.6f} "
              f"r_ratio={(rgM/rgA if rgA>0 else float('nan')):.4f} comp={comp:+.6f} comp_share_delta={(comp/(r-rA)*100 if r!=rA else float('nan')):+.1f}% "
              f"within={within:+.6f} within_share_delta={(within/(r-rA)*100 if r!=rA else float('nan')):+.1f}%")
    return comp_tot,within_tot,rows
compB,withinB,_=bennet(B,"B_2026-06_11_pooled")
print(f"RECONCILE_2035 within={withinB:+.6f} within_share={withinB/dr*100:+.1f}% comp_share={compB/dr*100:+.1f}% (2035: within +0.004081 +61.1%, comp +38.9%)")
print("\n== MONTHLY r_low 2026-01..11 (Jan-May context, Jun-Nov focus) ==")
for ym in sorted(df.ym.unique()):
    sub=df[df.ym==ym]
    print(f"MONTH {ym} tdays={tdays[ym]} low={len(sub)} cand={int(sub.cand.sum())} low_per_day={len(sub)/tdays[ym]:.1f} "
          f"cand_per_day={sub.cand.sum()/tdays[ym]:.4f} r_low={sub.cand.mean():.6f} delta_vs_A={sub.cand.mean()-rA:+.6f} ratio_vs_A={sub.cand.mean()/rA:.4f}")
print("\n== MONTHLY BENNET vs A by ret60 bins, 2026-06..11 ==")
checks=[("reconcile_2035_r_low",round(rA,6)==0.003962 and round(rB,6)==0.010642),
        ("reconcile_2035_within61.1",round(withinB,6)==0.004081 and round(withinB/dr*100,1)==61.1),
        ("months_sum_B",sum(len(df[df.ym==ym]) for ym in df.ym.unique() if ym>="2026-06")==len(B)
         and sum(int(df[df.ym==ym].cand.sum()) for ym in df.ym.unique() if ym>="2026-06")==int(B.cand.sum())),
        ("months_sum_A",sum(len(df[df.ym==ym]) for ym in df.ym.unique() if ym<="2026-05")==len(A)
         and sum(int(df[df.ym==ym].cand.sum()) for ym in df.ym.unique() if ym<="2026-05")==int(A.cand.sum()))]
wcomp=wwithin=0.0
for ym in [f"2026-{m:02d}" for m in range(6,12)]:
    sub=df[df.ym==ym];comp,within,rows=bennet(sub,ym)
    wcomp+=comp*len(sub)/len(B);wwithin+=within*len(sub)/len(B)
    checks.append((f"{ym}_partition",sum(r[1] for r in rows)==len(sub) and sum(r[2] for r in rows)==int(sub.cand.sum())))
    checks.append((f"{ym}_bennet_exact",abs(comp+within-(sub.cand.mean()-rA))<1e-12))
print(f"WEIGHTED_MONTHLY (weights n_m/nB) comp={wcomp:+.6f} within={wwithin:+.6f} sum={wcomp+wwithin:+.6f} pooled_delta={dr:+.6f} "
      f"pooled_comp={compB:+.6f} pooled_within={withinB:+.6f} note=weighted monthly Bennet need not equal pooled Bennet (weights use monthly group rates)")
checks.append(("weighted_monthly_sum_eq_pooled_delta",abs(wcomp+wwithin-dr)<1e-12))
print("\n== WITHIN-GROUP ret60 DISTRIBUTION (ret60 ending s-1; low pool vs cand) ==")
def q(x,p):return float(np.nanquantile(x,p)) if np.isfinite(x).any() else float("nan")
def mn(x):return float(np.nanmean(x)) if np.isfinite(x).any() else float("nan")
def md(x):return float(np.nanmedian(x)) if np.isfinite(x).any() else float("nan")
for label,sub in [("A_2026-01_05",A)]+[(ym,df[df.ym==ym]) for ym in [f"2026-{m:02d}" for m in range(6,12)]]+[("B_2026-06_11_pooled",B)]:
    ca=sub[sub.cand==1]
    print(f"DIST {label} ALL low_ret60_mean={sub.ret60.mean():+.4f} med={sub.ret60.median():+.4f} p10={q(sub.ret60,.1):+.4f} p90={q(sub.ret60,.9):+.4f} "
          f"cand_ret60_mean={ca.ret60.mean():+.4f} med={ca.ret60.median():+.4f} p10={q(ca.ret60,.1):+.4f} p90={q(ca.ret60,.9):+.4f}")
    for g in ORDER:
        gb=sub[sub.ret60_bin==g];gc=gb[gb.cand==1]
        print(f"  DIST {label} ret60={g} low_n={len(gb)} low_share={len(gb)/len(sub):.4f} cand_n={len(gc)} cand_share={(len(gc)/len(ca) if len(ca) else float('nan')):.4f} "
              f"r={(gb.cand.mean() if len(gb) else float('nan')):.6f} low_ret60_mean={mn(gb.ret60):+.4f} med={md(gb.ret60):+.4f} "
              f"cand_ret60_mean={mn(gc.ret60):+.4f} med={md(gc.ret60):+.4f}")
print("\n== CHECKS ==")
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; Bennet is accounting not causal; fixed ret60 bins from 2035, no scan/selection; no returns/pass claim; paper only.")
