#!/usr/bin/env python3
"""2045 2026-10 r_low fallback weekly decomposition (descriptive only).
Frozen 2035/2040口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&Cf[s]>=3
&rp60 finite; low=U&rp60<=0.5; cand=LU[s]>=9.5%&no LU[s-1],LU[s-2]&low;
r_low=|cand|/|low| (stock-days pooled). A=entry 2026-01_05 pooled (r=0.003962),
Oct=entry 2026-10 (r=0.003322, comp +0.000205 / within -0.000845 vs A, 2040).
Week definition (frozen here): ISO week of ENTRY day t (Mon-Sun, isocalendar),
truncated to entry days inside 2026-10 (cross-month week parts outside Oct are
NOT included; Sep/Nov weekly rows printed as context only, grouped by
(entry-month, ISO week)). For each Oct week w vs pooled A, same Bennet exact
shift-share by fixed ret60 bins (ret60 ending s-1): delta_r_w = comp_w +
within_w, per-group contributions, group rates/ratios, and ret60 distribution
(low pool / cand) by week. Fixed bins, no scan/selection/returns.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,time,datetime
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive weekly Bennet decomposition of 2026-10 r_low fallback, frozen 2035/2040口径, week=ISO week of entry day t truncated to Oct, no scan/no selection/no returns")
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
def iso_week(datestr):
    y,w,_=datetime.date.fromisoformat(datestr).isocalendar()
    return f"{y}-W{w:02d}"
rec=[];daily=[]
for t in range(di["2025-12-31"]+1,di["2026-11-30"]+1):
    s=t-1;ym=days[t][:7]
    if not ym.startswith("2026") or int(ym[5:7])>11:continue
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5)
    cand=LU[s]&~LU[s-1]&~LU[s-2]&low
    idx=np.where(low)[0];wk=iso_week(days[t])
    daily.append((days[t],ym,wk,len(idx),int(cand[idx].sum())))
    rec.append(pd.DataFrame(dict(ym=ym,wk=wk,cand=cand[idx].astype(int),ret60=ret60[s-1,idx])))
df=pd.concat(rec,ignore_index=True)
df["ret60_bin"]=df.ret60.map(ret_bin)
A=df[df.ym<="2026-05"];OCT=df[df.ym=="2026-10"]
rA,rO=A.cand.mean(),OCT.cand.mean()
oct_days=[x for x in daily if x[1]=="2026-10"]
oct_weeks=sorted(OCT.wk.unique())
print(f"\n== ANCHORS (2040) ==\nOCT_ENTRY_DAYS tdays={len(oct_days)} first={oct_days[0][0]} last={oct_days[-1][0]} weeks={oct_weeks}")
for dt,ym,wk,nl,nc in oct_days:
    print(f"DAY {dt} {wk} low={nl} cand={nc} r_low={(nc/nl if nl else float('nan')):.6f}")
print(f"HEADLINE r_low A_2026-01_05={rA:.6f} nA={len(A)} candA={int(A.cand.sum())} "
      f"OCT={rO:.6f} nOCT={len(OCT)} candOCT={int(OCT.cand.sum())} delta={rO-rA:+.6f} ratio={rO/rA:.4f}")
def bennet(sub,label):
    r=sub.cand.mean();comp_tot=within_tot=0.0;rows=[]
    for g in ORDER:
        a=A[A.ret60_bin==g];b=sub[sub.ret60_bin==g]
        wA,wM=len(a)/len(A),len(b)/len(sub)
        rgA=a.cand.mean() if len(a) else 0.0;rgM=b.cand.mean() if len(b) else 0.0
        comp=(wM-wA)*(rgA+rgM)/2;within=(wA+wM)/2*(rgM-rgA)
        comp_tot+=comp;within_tot+=within
        rows.append((g,len(b),int(b.cand.sum()),wA,wM,rgA,rgM,comp,within))
    print(f"BENNET {label} n={len(sub)} cand={int(sub.cand.sum())} r={r:.6f} delta_vs_A={r-rA:+.6f} ratio_vs_A={r/rA:.4f} "
          f"comp={comp_tot:+.6f} within={within_tot:+.6f} residual={comp_tot+within_tot-(r-rA):+.2e} "
          f"(shares of delta not read when delta<=0/small: comp_share={(comp_tot/(r-rA)*100 if r!=rA else float('nan')):+.1f}% within_share={(within_tot/(r-rA)*100 if r!=rA else float('nan')):+.1f}%)")
    for g,nm,cm,wA,wM,rgA,rgM,comp,within in rows:
        print(f"  GRP {label} ret60={g} n={nm} cand={cm} wA={wA:.4f} w={wM:.4f} rA={rgA:.6f} r={rgM:.6f} "
              f"r_ratio={(rgM/rgA if rgA>0 else float('nan')):.4f} comp={comp:+.6f} within={within:+.6f}")
    return comp_tot,within_tot,rows
compO,withinO,_=bennet(OCT,"OCT_2026-10_pooled")
print(f"RECONCILE_2040 comp={compO:+.6f} within={withinO:+.6f} (2040: comp +0.000205, within -0.000845)")
print("\n== CONTEXT WEEKLY r_low 2026-09..11 by (entry-month, ISO week of entry t) ==")
for (ym,wk),sub in df[df.ym>="2026-09"].groupby(["ym","wk"],sort=True):
    nd=len([x for x in daily if x[1]==ym and x[2]==wk])
    print(f"WEEKCTX {ym} {wk} tdays={nd} low={len(sub)} cand={int(sub.cand.sum())} cand_per_day={sub.cand.sum()/nd:.4f} "
          f"r_low={sub.cand.mean():.6f} delta_vs_A={sub.cand.mean()-rA:+.6f} ratio_vs_A={sub.cand.mean()/rA:.4f}")
print("\n== OCT WEEKLY BENNET vs A by ret60 bins ==")
checks=[("anchor_A_r_low",round(rA,6)==0.003962),
        ("anchor_OCT_r_low",round(rO,6)==0.003322),
        ("anchor_OCT_comp_within",round(compO,6)==0.000205 and round(withinO,6)==-0.000845),
        ("oct_daily_sum",sum(x[3] for x in oct_days)==len(OCT) and sum(x[4] for x in oct_days)==int(OCT.cand.sum())),
        ("oct_weeks_sum",sum(len(OCT[OCT.wk==w]) for w in oct_weeks)==len(OCT)
         and sum(int(OCT[OCT.wk==w].cand.sum()) for w in oct_weeks)==int(OCT.cand.sum()))]
wcomp=wwithin=0.0
for wk in oct_weeks:
    sub=OCT[OCT.wk==wk];comp,within,rows=bennet(sub,f"OCT_{wk}")
    wcomp+=comp*len(sub)/len(OCT);wwithin+=within*len(sub)/len(OCT)
    checks.append((f"{wk}_partition",sum(r[1] for r in rows)==len(sub) and sum(r[2] for r in rows)==int(sub.cand.sum())))
    checks.append((f"{wk}_bennet_exact",abs(comp+within-(sub.cand.mean()-rA))<1e-12))
print(f"WEIGHTED_WEEKLY (weights n_w/nOCT) comp={wcomp:+.6f} within={wwithin:+.6f} sum={wcomp+wwithin:+.6f} pooled_delta={rO-rA:+.6f} "
      f"pooled_comp={compO:+.6f} pooled_within={withinO:+.6f} note=weighted weekly Bennet need not equal pooled Oct Bennet (weights use weekly group rates)")
checks.append(("weighted_weekly_sum_eq_pooled_delta",abs(wcomp+wwithin-(rO-rA))<1e-12))
print("\n== ret60 DISTRIBUTION by Oct week (ret60 ending s-1; low pool vs cand) ==")
def q(x,p):return float(np.nanquantile(x,p)) if np.isfinite(x).any() else float("nan")
def mn(x):return float(np.nanmean(x)) if np.isfinite(x).any() else float("nan")
def md(x):return float(np.nanmedian(x)) if np.isfinite(x).any() else float("nan")
for label,sub in [("A_2026-01_05",A)]+[(f"OCT_{wk}",OCT[OCT.wk==wk]) for wk in oct_weeks]+[("OCT_pooled",OCT)]:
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
print("NOTE descriptive only; Bennet is accounting not causal; week=ISO week of entry t truncated to Oct; fixed ret60 bins from 2035/2040, no scan/selection; no returns/pass claim; paper only.")
