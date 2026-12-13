#!/usr/bin/env python3
"""2055 W42 whole-week collapse: signal-day contrast (descriptive only).
Frozen 2035/2040/2045/2050口径: entry t, signal s=t-1; U=main&valid[s]&PIT
non-ST&Cf[s]>=3&rp60 finite; low=U&rp60<=0.5; cand=LU[s]>=9.5%&no LU[s-1],
LU[s-2]&low; r_low=cand/low (stock-days pooled); A=entry 2026-01_05 pooled
r=0.003962; week=ISO week of ENTRY day t truncated to 2026-10; ret60 fixed
bins ending s-1 (only for anchor Bennet reproduction).
This item: for W42's 5 entry days vs W41/W43/W44 (and A daily baseline),
signal-day s limit-up supply (main/U/low LU counts & rates, fresh share,
where LU sits in rp60), low-pool size (U/low, low/U), rp60 distribution
(U and low quantiles/shares). Judge descriptively whether W42 collapse
looks like signal-day supply shortage or pool composition/conversion.
No scan/selection/returns. trials=0.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,time,datetime
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive signal-day contrast for 2026-W42 collapse, frozen 2035/2040/2045/2050口径, week=ISO week of entry day t truncated to Oct, fixed ret60 bins, no scan/no selection/no returns")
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
def q(x,p): return float(np.quantile(x,p)) if len(x) else float('nan')
# per entry-day signal stats + low stock-day records (for anchors/pooled rp60)
day_rows=[];rec=[]
for t in range(di["2025-12-31"]+1,di["2026-11-30"]+1):
    s=t-1;ym=days[t][:7]
    if not ym.startswith("2026") or int(ym[5:7])>10:continue
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])  # U
    low=base&(rp60[s]<=0.5);high=base&(rp60[s]>0.5)
    fresh=LU[s]&~LU[s-1]&~LU[s-2]
    cand=fresh&low
    rpU=rp60[s][base];rpLow=rp60[s][low];rpLU=rp60[s][base&LU[s]]
    row=dict(entry=days[t],signal=days[s],ym=ym,wk=iso_week(days[t]),
      main_n=int(main.sum()),main_valid=int((main&valid[s]).sum()),
      LU_main=int((main&LU[s]).sum()),LU_main_fresh=int((main&fresh).sum()),
      U=int(base.sum()),low=int(low.sum()),high=int(high.sum()),
      LU_U=int((base&LU[s]).sum()),LU_low=int((low&LU[s]).sum()),LU_high=int((high&LU[s]).sum()),
      fresh_U=int((base&fresh).sum()),fresh_low=int(cand.sum()),fresh_high=int((high&fresh).sum()),
      cand=int(cand.sum()),
      rpU_mean=float(rpU.mean()),rpU_med=q(rpU,.5),rpU_p10=q(rpU,.1),rpU_p90=q(rpU,.9),
      rpU_le01=float((rpU<=0.1).mean()),rpU_le02=float((rpU<=0.2).mean()),
      rpU_gt08=float((rpU>0.8).mean()),
      rpLow_mean=float(rpLow.mean()),rpLow_med=q(rpLow,.5),rpLow_p90=q(rpLow,.9),
      rpLow_le01=float((rpLow<=0.1).mean()),rpLow_le02=float((rpLow<=0.2).mean()),
      rpLU_med=q(rpLU,.5),rpLU_mean=float(rpLU.mean()) if len(rpLU) else float('nan'),
      low_ret60_mean=float(np.nanmean(ret60[s-1][low])))
    row.update(low_share_U=row['low']/row['U'],
      LU_U_rate=row['LU_U']/row['U'],LU_low_rate=row['LU_low']/row['low'],
      LU_high_rate=row['LU_high']/row['high'] if row['high'] else float('nan'),
      LU_low_share_of_LU_U=row['LU_low']/row['LU_U'] if row['LU_U'] else float('nan'),
      cand_rate=row['cand']/row['low'],
      cand_share_LU_low=row['cand']/row['LU_low'] if row['LU_low'] else float('nan'),
      fresh_share_LU_U=row['fresh_U']/row['LU_U'] if row['LU_U'] else float('nan'))
    day_rows.append(row)
    idx=np.where(low)[0]
    rec.append(pd.DataFrame(dict(date=days[t],ym=ym,wk=iso_week(days[t]),
        cand=cand[idx].astype(int),ret60=ret60[s-1,idx],rp60=rp60[s,idx])))
D=pd.DataFrame(day_rows);df=pd.concat(rec,ignore_index=True)
df["ret60_bin"]=df.ret60.map(ret_bin)
A=df[df.ym<="2026-05"];OCT=df[df.ym=="2026-10"]
DA=D[D.ym<="2026-05"];DO=D[D.ym=="2026-10"]
rA,rO=A.cand.mean(),OCT.cand.mean()
WEEKS=["2026-W41","2026-W42","2026-W43","2026-W44"]
print(f"\nHEADLINE r_low A_2026-01_05={rA:.6f} nA={len(A)} candA={int(A.cand.sum())} "
      f"OCT={rO:.6f} nOCT={len(OCT)} candOCT={int(OCT.cand.sum())} A_entry_days={len(DA)} OCT_entry_days={len(DO)}")
# anchor Bennet (2050 reproduction)
Ag={}
for g in ORDER:
    a=A[A.ret60_bin==g];Ag[g]=(len(a)/len(A),a.cand.mean())
def bennet(sub):
    r=sub.cand.mean();comp=within=0.0
    for g in ORDER:
        b=sub[sub.ret60_bin==g];wA,rgA=Ag[g]
        wM=len(b)/len(sub);rgM=b.cand.mean() if len(b) else 0.0
        comp+=(wM-wA)*(rgA+rgM)/2;within+=(wA+wM)/2*(rgM-rgA)
    return r,comp,within
week_bennet={}
for wk in WEEKS:
    r,comp,within=bennet(OCT[OCT.wk==wk]);week_bennet[wk]=(r,comp,within)
    print(f"ANCHOR2050 OCT_{wk} r={r:.6f} comp={comp:+.6f} within={within:+.6f}")
def fmt_day(r):
    return (f"DAY entry={r.entry} signal={r.signal} {r.wk} LU_main={r.LU_main} LU_main_fresh={r.LU_main_fresh} "
      f"U={r.U} low={r.low} low/U={r.low_share_U:.4f} LU_U={r.LU_U} LU_U_rate={r.LU_U_rate:.6f} "
      f"LU_low={r.LU_low} LU_low_rate={r.LU_low_rate:.6f} LU_high={r.LU_high} LU_high_rate={r.LU_high_rate:.6f} "
      f"LU_low_share_LU_U={r.LU_low_share_of_LU_U:.4f} fresh_U={r.fresh_U} cand={r.cand} r_low={r.cand_rate:.6f} "
      f"cand/LU_low={r.cand_share_LU_low:.4f} fresh/LU_U={r.fresh_share_LU_U:.4f} "
      f"rpU_mean={r.rpU_mean:.4f} rpU_med={r.rpU_med:.4f} rpU_p10={r.rpU_p10:.4f} rpU_p90={r.rpU_p90:.4f} "
      f"rpU_le0.1={r.rpU_le01:.4f} rpU_le0.2={r.rpU_le02:.4f} rpU_gt0.8={r.rpU_gt08:.4f} "
      f"rpLow_mean={r.rpLow_mean:.4f} rpLow_med={r.rpLow_med:.4f} rpLow_p90={r.rpLow_p90:.4f} "
      f"rpLow_le0.1={r.rpLow_le01:.4f} rpLow_le0.2={r.rpLow_le02:.4f} "
      f"rpLU_U_med={r.rpLU_med:.4f} rpLU_U_mean={r.rpLU_mean:.4f} low_ret60_mean={r.low_ret60_mean:+.4f}")
print("\n== SIGNAL-DAY ROWS W41..W44 (entry t, signal s=t-1) ==")
for wk in WEEKS:
    for r in DO[DO.wk==wk].itertuples(): print(fmt_day(r))
# summaries: pooled + daily median/min/max; A baseline same
SUMCOLS=["LU_main","LU_main_fresh","U","low","low_share_U","LU_U","LU_U_rate","LU_low",
 "LU_low_rate","LU_high_rate","LU_low_share_of_LU_U","fresh_U","cand","cand_rate",
 "cand_share_LU_low","fresh_share_LU_U","rpU_mean","rpU_med","rpU_le01","rpU_le02",
 "rpU_gt08","rpLow_mean","rpLow_med","rpLow_le01","rpLow_le02","rpLU_med","low_ret60_mean"]
def summarize(label,subD,subdf):
    pooled=dict(days=len(subD),U=int(subD.U.sum()),low=int(subD.low.sum()),
      LU_main=int(subD.LU_main.sum()),LU_U=int(subD.LU_U.sum()),LU_low=int(subD.LU_low.sum()),
      LU_high=int(subD.LU_high.sum()),fresh_U=int(subD.fresh_U.sum()),cand=int(subD.cand.sum()))
    pooled.update(low_share_U=pooled['low']/pooled['U'],LU_U_rate=pooled['LU_U']/pooled['U'],
      LU_low_rate=pooled['LU_low']/pooled['low'],
      LU_high_rate=pooled['LU_high']/(pooled['U']-pooled['low']),
      LU_low_share=pooled['LU_low']/pooled['LU_U'],cand_rate=pooled['cand']/pooled['low'],
      cand_share_LU_low=pooled['cand']/pooled['LU_low'],
      fresh_share_LU_U=pooled['fresh_U']/pooled['LU_U'],
      LU_main_per_day=pooled['LU_main']/pooled['days'],LU_U_per_day=pooled['LU_U']/pooled['days'],
      LU_low_per_day=pooled['LU_low']/pooled['days'],cand_per_day=pooled['cand']/pooled['days'],
      low_per_day=pooled['low']/pooled['days'],U_per_day=pooled['U']/pooled['days'],
      rpLow_pooled_mean=float(subdf.rp60.mean()),rpLow_pooled_med=q(subdf.rp60.to_numpy(),.5),
      rpLow_pooled_le01=float((subdf.rp60<=0.1).mean()),rpLow_pooled_le02=float((subdf.rp60<=0.2).mean()))
    print(f"SUM {label} days={pooled['days']} U={pooled['U']} low={pooled['low']} low/U={pooled['low_share_U']:.4f} "
      f"U/day={pooled['U_per_day']:.1f} low/day={pooled['low_per_day']:.1f} "
      f"LU_main={pooled['LU_main']} LU_main/day={pooled['LU_main_per_day']:.2f} "
      f"LU_U={pooled['LU_U']} LU_U/day={pooled['LU_U_per_day']:.2f} LU_U_rate={pooled['LU_U_rate']:.6f} "
      f"LU_low={pooled['LU_low']} LU_low/day={pooled['LU_low_per_day']:.2f} LU_low_rate={pooled['LU_low_rate']:.6f} "
      f"LU_high_rate={pooled['LU_high_rate']:.6f} LU_low_share_LU_U={pooled['LU_low_share']:.4f} "
      f"fresh_U={pooled['fresh_U']} fresh/LU_U={pooled['fresh_share_LU_U']:.4f} "
      f"cand={pooled['cand']} cand/day={pooled['cand_per_day']:.2f} r_low={pooled['cand_rate']:.6f} "
      f"cand/LU_low={pooled['cand_share_LU_low']:.4f} "
      f"rpLow_pooled_mean={pooled['rpLow_pooled_mean']:.4f} med={pooled['rpLow_pooled_med']:.4f} "
      f"le0.1={pooled['rpLow_pooled_le01']:.4f} le0.2={pooled['rpLow_pooled_le02']:.4f}")
    for c in SUMCOLS:
        v=subD[c].astype(float)
        print(f"  DAILY {label} {c} med={v.median():.6f} min={v.min():.6f} max={v.max():.6f} mean={v.mean():.6f}")
    return pooled
print("\n== WEEK SUMMARIES + A BASELINE (pooled; daily med/min/max) ==")
sums={"A_2026-01_05":summarize("A_2026-01_05",DA,A)}
for wk in WEEKS: sums[wk]=summarize(wk,DO[DO.wk==wk],OCT[OCT.wk==wk])
print("\n== W42 vs A / neighbours: ratios of pooled per-day & rates ==")
base=sums["A_2026-01_05"]
for wk in WEEKS:
    s=sums[wk]
    print(f"RATIO {wk}_vs_A LU_main/day={s['LU_main_per_day']/base['LU_main_per_day']:.4f} "
      f"LU_U/day={s['LU_U_per_day']/base['LU_U_per_day']:.4f} LU_U_rate={s['LU_U_rate']/base['LU_U_rate']:.4f} "
      f"low/day={s['low_per_day']/base['low_per_day']:.4f} low/U={s['low_share_U']/base['low_share_U']:.4f} "
      f"LU_low/day={s['LU_low_per_day']/base['LU_low_per_day']:.4f} LU_low_rate={s['LU_low_rate']/base['LU_low_rate']:.4f} "
      f"LU_low_share={s['LU_low_share']/base['LU_low_share']:.4f} cand/day={s['cand_per_day']/base['cand_per_day']:.4f} "
      f"r_low={s['cand_rate']/base['cand_rate']:.4f} cand/LU_low={s['cand_share_LU_low']/base['cand_share_LU_low']:.4f}")
w42=sums["2026-W42"]
for wk in ["2026-W41","2026-W43","2026-W44"]:
    s=sums[wk]
    print(f"RATIO W42_vs_{wk[-3:]} LU_main/day={w42['LU_main_per_day']/s['LU_main_per_day']:.4f} "
      f"LU_U_rate={w42['LU_U_rate']/s['LU_U_rate']:.4f} low/day={w42['low_per_day']/s['low_per_day']:.4f} "
      f"LU_low_rate={w42['LU_low_rate']/s['LU_low_rate']:.4f} LU_low_share={w42['LU_low_share']/s['LU_low_share']:.4f} "
      f"cand/day={w42['cand_per_day']/s['cand_per_day']:.4f} r_low={w42['cand_rate']/s['cand_rate']:.4f}")
print("\n== W42 DAY-BY-DAY vs A daily median (supply vs conversion signs) ==")
amed=DA[SUMCOLS].median()
for r in DO[DO.wk=="2026-W42"].itertuples():
    print(f"W42DAY entry={r.entry} signal={r.signal} LU_main={r.LU_main} (A_med={amed.LU_main:.1f},ratio={r.LU_main/amed.LU_main:.4f}) "
      f"LU_U={r.LU_U} (A_med={amed.LU_U:.1f},ratio={r.LU_U/amed.LU_U:.4f}) LU_U_rate={r.LU_U_rate:.6f} (A_med={amed.LU_U_rate:.6f}) "
      f"low={r.low} (A_med={amed.low:.1f},ratio={r.low/amed.low:.4f}) low/U={r.low_share_U:.4f} (A_med={amed.low_share_U:.4f}) "
      f"LU_low={r.LU_low} (A_med={amed.LU_low:.1f}) LU_low_share={r.LU_low_share_of_LU_U:.4f} (A_med={amed.LU_low_share_of_LU_U:.4f}) "
      f"cand={r.cand} cand/LU_low={r.cand_share_LU_low:.4f} (A_med={amed.cand_share_LU_low:.4f}) "
      f"rpU_med={r.rpU_med:.4f} (A_med={amed.rpU_med:.4f}) rpLow_mean={r.rpLow_mean:.4f} (A_med={amed.rpLow_mean:.4f}) "
      f"rpLU_med={r.rpLU_med:.4f} (A_med={amed.rpLU_med:.4f})")
w42d=DO[DO.wk=="2026-W42"]
print(f"W42_SIGNS days_LU_main_below_Amed={int((w42d.LU_main<amed.LU_main).sum())}/5 "
  f"days_LU_U_below_Amed={int((w42d.LU_U<amed.LU_U).sum())}/5 "
  f"days_LU_U_rate_below_Amed={int((w42d.LU_U_rate<amed.LU_U_rate).sum())}/5 "
  f"days_low_above_Amed={int((w42d.low>amed.low).sum())}/5 "
  f"days_LU_low_share_below_Amed={int((w42d.LU_low_share_of_LU_U<amed.LU_low_share_of_LU_U).sum())}/5 "
  f"days_cand_share_LU_low_below_Amed={int((w42d.cand_share_LU_low<amed.cand_share_LU_low).sum())}/5 "
  f"days_rpLow_mean_above_Amed={int((w42d.rpLow_mean>amed.rpLow_mean).sum())}/5")
# accounting identity: cand/day = low/day * LU_low_rate * cand/LU_low ; log-free ratio chain vs A
print("\n== ACCOUNTING CHAIN cand/day = (low/day)*(LU_low/low)*(cand/LU_low), ratio vs A ==")
for wk in WEEKS:
    s=sums[wk]
    print(f"CHAIN {wk} low/day_ratio={s['low_per_day']/base['low_per_day']:.4f} "
      f"LU_low_rate_ratio={s['LU_low_rate']/base['LU_low_rate']:.4f} "
      f"cand_per_LU_low_ratio={s['cand_share_LU_low']/base['cand_share_LU_low']:.4f} "
      f"product={(s['low_per_day']/base['low_per_day'])*(s['LU_low_rate']/base['LU_low_rate'])*(s['cand_share_LU_low']/base['cand_share_LU_low']):.4f} "
      f"cand/day_ratio={s['cand_per_day']/base['cand_per_day']:.4f}")
print("\n== CHECKS ==")
checks=[("anchor_A_r_low",round(rA,6)==0.003962 and len(A)==171882 and int(A.cand.sum())==681),
 ("anchor_OCT_r_low",round(rO,6)==0.003322),
 ("anchor_W42_within",round(week_bennet['2026-W42'][0],6)==0.001333
   and round(week_bennet['2026-W42'][1],6)==0.000517 and round(week_bennet['2026-W42'][2],6)==-0.003146),
 ("anchor_W41_W43_W44_within",round(week_bennet['2026-W41'][2],6)==-0.001527
   and round(week_bennet['2026-W43'][2],6)==-0.000200 and round(week_bennet['2026-W44'][2],6)==0.000591),
 ("w42_low_cand",sums['2026-W42']['low']==9004 and sums['2026-W42']['cand']==12),
 ("week_low_cand_2050",sums['2026-W41']['low']==3311 and sums['2026-W41']['cand']==12
   and sums['2026-W43']['low']==10950 and sums['2026-W43']['cand']==40
   and sums['2026-W44']['low']==11959 and sums['2026-W44']['cand']==53),
 ("partition_U_low_high",bool((D.U==D.low+D.high).all())),
 ("partition_LU_U",bool((D.LU_U==D.LU_low+D.LU_high).all())),
 ("partition_fresh_U",bool((D.fresh_U==D.fresh_low+D.fresh_high).all() and (D.fresh_low==D.cand).all())),
 ("cand_le_LU_low",bool((D.cand<=D.LU_low).all())),
 ("daily_sums_match_df",int(D.low.sum())==len(df) and int(D.cand.sum())==int(df.cand.sum())),
 ("chain_identity_W42",abs((w42['low_per_day']/base['low_per_day'])*(w42['LU_low_rate']/base['LU_low_rate'])
   *(w42['cand_share_LU_low']/base['cand_share_LU_low'])-w42['cand_per_day']/base['cand_per_day'])<1e-12)]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; supply/composition labels are accounting description of signal day s, not causal; no scan/selection; no returns/pass claim; paper only.")
