#!/usr/bin/env python3
"""2050 2026-10 W42 single-week daily decomposition (descriptive only).
Frozen 2035/2040/2045口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST
&Cf[s]>=3&rp60 finite; low=U&rp60<=0.5; cand=LU[s]>=9.5%&no LU[s-1],LU[s-2]
&low; r_low=|cand|/|low| (stock-days pooled). A=entry 2026-01_05 pooled
(r=0.003962). Week=ISO week of ENTRY day t truncated to 2026-10 (2045):
W41 2d / W42,W43,W44 5d each; W42 within vs A = -0.003146 (2045).
This item: daily low/cand and ret60-group composition inside W42, daily
Bennet vs A (same fixed ret60 bins, ret60 ending s-1), whether the W42
within term is one day or the whole week (daily within signs/magnitudes,
expected-cand shortfall shares at A rate, leave-one-day-out W42 recompute),
contrasted with daily rows of W41/W43/W44. Fixed bins, no scan/selection/
returns. LODO is accounting description only, not a rule.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,time,datetime
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive daily decomposition of 2026-W42 within=-0.003146, frozen 2035/2040/2045口径, week=ISO week of entry day t truncated to Oct, fixed ret60 bins, no scan/no selection/no returns")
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
rec=[]
for t in range(di["2025-12-31"]+1,di["2026-11-30"]+1):
    s=t-1;ym=days[t][:7]
    if not ym.startswith("2026") or int(ym[5:7])>10:continue
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5)
    cand=LU[s]&~LU[s-1]&~LU[s-2]&low
    idx=np.where(low)[0]
    rec.append(pd.DataFrame(dict(date=days[t],ym=ym,wk=iso_week(days[t]),
                                 cand=cand[idx].astype(int),ret60=ret60[s-1,idx])))
df=pd.concat(rec,ignore_index=True)
df["ret60_bin"]=df.ret60.map(ret_bin)
A=df[df.ym<="2026-05"];OCT=df[df.ym=="2026-10"]
rA,rO=A.cand.mean(),OCT.cand.mean()
WEEKS=["2026-W41","2026-W42","2026-W43","2026-W44"]
print(f"\nHEADLINE r_low A_2026-01_05={rA:.6f} nA={len(A)} candA={int(A.cand.sum())} "
      f"OCT={rO:.6f} nOCT={len(OCT)} candOCT={int(OCT.cand.sum())}")
# A group stats frozen
Ag={}
for g in ORDER:
    a=A[A.ret60_bin==g];Ag[g]=(len(a)/len(A),a.cand.mean())
    print(f"AGRP ret60={g} n={len(a)} cand={int(a.cand.sum())} wA={Ag[g][0]:.4f} rA={Ag[g][1]:.6f}")
def bennet(sub):
    r=sub.cand.mean();comp_tot=within_tot=0.0;rows=[]
    for g in ORDER:
        b=sub[sub.ret60_bin==g];wA,rgA=Ag[g]
        wM=len(b)/len(sub);rgM=b.cand.mean() if len(b) else 0.0
        comp=(wM-wA)*(rgA+rgM)/2;within=(wA+wM)/2*(rgM-rgA)
        comp_tot+=comp;within_tot+=within
        rows.append((g,len(b),int(b.cand.sum()),wM,rgM,comp,within))
    return r,comp_tot,within_tot,rows
def show(label,sub):
    r,comp,within,rows=bennet(sub)
    print(f"BENNET {label} n={len(sub)} cand={int(sub.cand.sum())} r={r:.6f} delta_vs_A={r-rA:+.6f} "
          f"ratio_vs_A={r/rA:.4f} comp={comp:+.6f} within={within:+.6f} residual={comp+within-(r-rA):+.2e}")
    for g,nm,cm,wM,rgM,c_,w_ in rows:
        print(f"  GRP {label} ret60={g} n={nm} cand={cm} w={wM:.4f} r={rgM:.6f} "
              f"r_ratio={(rgM/Ag[g][1] if Ag[g][1]>0 else float('nan')):.4f} comp={c_:+.6f} within={w_:+.6f}")
    return r,comp,within,rows
print("\n== WEEKLY ANCHORS (2045) ==")
week_res={}
for wk in WEEKS:
    week_res[wk]=show(f"OCT_{wk}",OCT[OCT.wk==wk])
print("\n== DAILY ROWS W41..W44: low/cand, Bennet vs A, expected cand at A rate ==")
day_res={}  # date -> dict
for wk in WEEKS:
    subw=OCT[OCT.wk==wk]
    for dt in sorted(subw.date.unique()):
        sub=subw[subw.date==dt];r,comp,within,rows=bennet(sub)
        exp=len(sub)*rA;short=exp-sub.cand.sum()
        day_res[dt]=dict(wk=wk,n=len(sub),cand=int(sub.cand.sum()),r=r,comp=comp,
                         within=within,exp=exp,short=short,rows=rows)
        print(f"DAY {dt} {wk} low={len(sub)} cand={int(sub.cand.sum())} r_low={r:.6f} "
              f"delta_vs_A={r-rA:+.6f} ratio_vs_A={r/rA:.4f} comp={comp:+.6f} within={within:+.6f} "
              f"exp_cand_at_rA={exp:.4f} shortfall={short:+.4f} "
              f"low_ret60_mean={sub.ret60.mean():+.4f} med={sub.ret60.median():+.4f}")
        for g,nm,cm,wM,rgM,c_,w_ in rows:
            print(f"  DAYGRP {dt} ret60={g} n={nm} share={wM:.4f} cand={cm} r={rgM:.6f} "
                  f"r_ratio={(rgM/Ag[g][1] if Ag[g][1]>0 else float('nan')):.4f} comp={c_:+.6f} within={w_:+.6f}")
print("\n== W42 CONCENTRATION: single day or whole week ==")
w42=OCT[OCT.wk=="2026-W42"];d42=sorted(w42.date.unique())
r42,comp42,within42,_=week_res["2026-W42"]
tot_short=sum(day_res[dt]["short"] for dt in d42)
# weighted daily Bennet (weights n_day/n_W42)
wd_comp=sum(day_res[dt]["comp"]*day_res[dt]["n"]/len(w42) for dt in d42)
wd_within=sum(day_res[dt]["within"]*day_res[dt]["n"]/len(w42) for dt in d42)
print(f"W42_POOLED r={r42:.6f} comp={comp42:+.6f} within={within42:+.6f} exp_cand_at_rA={len(w42)*rA:.4f} "
      f"cand={int(w42.cand.sum())} shortfall={tot_short:+.4f}")
print(f"W42_WEIGHTED_DAILY comp={wd_comp:+.6f} within={wd_within:+.6f} sum={wd_comp+wd_within:+.6f} "
      f"pooled_delta={r42-rA:+.6f} note=weighted daily Bennet need not equal pooled W42 Bennet (weights use daily group rates)")
for dt in d42:
    x=day_res[dt]
    print(f"W42SHARE {dt} shortfall={x['short']:+.4f} shortfall_share={x['short']/tot_short:.4f} "
          f"within={x['within']:+.6f} weighted_within_contrib={x['within']*x['n']/len(w42):+.6f} "
          f"weighted_within_share_of_weighted_total={(x['within']*x['n']/len(w42))/wd_within:.4f} "
          f"cand={x['cand']} cand_share_week={x['cand']/w42.cand.sum():.4f} low_share_week={x['n']/len(w42):.4f}")
print(f"W42_DAILY_SUMMARY days_below_rA={sum(day_res[dt]['r']<rA for dt in d42)}/{len(d42)} "
      f"days_within_negative={sum(day_res[dt]['within']<0 for dt in d42)}/{len(d42)} "
      f"daily_r_min={min(day_res[dt]['r'] for dt in d42):.6f} max={max(day_res[dt]['r'] for dt in d42):.6f} "
      f"med={float(np.median([day_res[dt]['r'] for dt in d42])):.6f} "
      f"daily_within_min={min(day_res[dt]['within'] for dt in d42):+.6f} max={max(day_res[dt]['within'] for dt in d42):+.6f} "
      f"cand_per_day_min={min(day_res[dt]['cand'] for dt in d42)} max={max(day_res[dt]['cand'] for dt in d42)} "
      f"max_shortfall_share={max(day_res[dt]['short'] for dt in d42)/tot_short:.4f}")
print("\n== W42 LEAVE-ONE-DAY-OUT (accounting only) ==")
for dt in d42:
    sub=w42[w42.date!=dt];r,comp,within,rows=bennet(sub)
    print(f"LODO drop={dt} n={len(sub)} cand={int(sub.cand.sum())} r={r:.6f} delta_vs_A={r-rA:+.6f} "
          f"ratio_vs_A={r/rA:.4f} comp={comp:+.6f} within={within:+.6f}")
print("\n== W42 GROUP x DAY cand matrix (rows=ret60 group) ==")
for g in ORDER:
    cells=[]
    for dt in d42:
        row=[x for x in day_res[dt]["rows"] if x[0]==g][0]
        cells.append(f"{dt[5:]}:n={row[1]},cand={row[2]},within={row[6]:+.6f}")
    gw=[x for x in week_res['2026-W42'][3] if x[0]==g][0]
    print(f"GRPDAY ret60={g} week_n={gw[1]} week_cand={gw[2]} week_within={gw[6]:+.6f} "
          f"days_cand_zero={sum([x for x in day_res[dt]['rows'] if x[0]==g][0][2]==0 for dt in d42)}/5 "
          f"days_within_negative={sum([x for x in day_res[dt]['rows'] if x[0]==g][0][6]<0 for dt in d42)}/5 | "+" ".join(cells))
print("\n== CONTRAST W41/W43/W44 DAILY SUMMARY (same口径) ==")
for wk in WEEKS:
    subw=OCT[OCT.wk==wk];dts=sorted(subw.date.unique())
    rs=[day_res[dt]['r'] for dt in dts];ws=[day_res[dt]['within'] for dt in dts]
    cs=[day_res[dt]['cand'] for dt in dts];sh=[day_res[dt]['short'] for dt in dts]
    wr,wcomp,wwithin,_=week_res[wk]
    print(f"WEEKSUM {wk} tdays={len(dts)} low={len(subw)} cand={int(subw.cand.sum())} r={wr:.6f} "
          f"ratio_vs_A={wr/rA:.4f} comp={wcomp:+.6f} within={wwithin:+.6f} "
          f"days_below_rA={sum(x<rA for x in rs)}/{len(dts)} days_within_negative={sum(x<0 for x in ws)}/{len(dts)} "
          f"daily_r_min={min(rs):.6f} med={float(np.median(rs)):.6f} max={max(rs):.6f} "
          f"daily_within_min={min(ws):+.6f} med={float(np.median(ws)):+.6f} max={max(ws):+.6f} "
          f"cand_per_day_min={min(cs)} med={float(np.median(cs)):.1f} max={max(cs)} "
          f"week_shortfall={sum(sh):+.4f} max_day_shortfall={max(sh):+.4f} min_day_shortfall={min(sh):+.4f}")
    # best/worst day by r
    print(f"  WEEKSUM {wk} worst_day={dts[int(np.argmin(rs))]} r={min(rs):.6f} cand={cs[int(np.argmin(rs))]} "
          f"best_day={dts[int(np.argmax(rs))]} r={max(rs):.6f} cand={cs[int(np.argmax(rs))]}")
print("\n== CHECKS ==")
checks=[("anchor_A_r_low",round(rA,6)==0.003962),
        ("anchor_OCT_r_low",round(rO,6)==0.003322),
        ("anchor_W42",round(r42,6)==0.001333 and round(within42,6)==-0.003146 and round(comp42,6)==0.000517),
        ("anchor_W41_W43_W44_within",round(week_res['2026-W41'][2],6)==-0.001527
         and round(week_res['2026-W43'][2],6)==-0.000200 and round(week_res['2026-W44'][2],6)==0.000591),
        ("oct_daily_sum",sum(v['n'] for v in day_res.values())==len(OCT)
         and sum(v['cand'] for v in day_res.values())==int(OCT.cand.sum())),
        ("w42_daily_sum",sum(day_res[dt]['n'] for dt in d42)==len(w42)
         and sum(day_res[dt]['cand'] for dt in d42)==int(w42.cand.sum())),
        ("w42_shortfall_sum",abs(tot_short-(len(w42)*rA-w42.cand.sum()))<1e-9),
        ("weighted_daily_sum_eq_pooled_delta",abs(wd_comp+wd_within-(r42-rA))<1e-12)]
for dt,x in day_res.items():
    checks.append((f"{dt}_partition_bennet_exact",
                   sum(r[1] for r in x['rows'])==x['n'] and sum(r[2] for r in x['rows'])==x['cand']
                   and abs(x['comp']+x['within']-(x['r']-rA))<1e-12))
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; Bennet is accounting not causal; LODO/shortfall shares are accounting description, not a rule; fixed ret60 bins from 2035/2040, no scan/selection; no returns/pass claim; paper only.")
