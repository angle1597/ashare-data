import numpy as np, pathlib
from collections import defaultdict
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,days,syms=d["O"],d["C"],d["days"].astype(str),d["syms"].astype(str)
isST=b["isST"]
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape} syms={len(syms)}")
print("W4 def (reuse 3052/3034): t limit ret>=9.8%, no limit t-1/t-2, rp60<=0.5, PIT non-ST, C>=3, gap t+1 open/C[t] in [-4%,-3%], sell C[t+2], cost 0.5%")
print("3057: filled trades split by rp60 band [0,.1) [.1,.2) [.2,.3) [.3,.4) [.4,.5]; 2026 vs 2021-25; attribution only, NO new filter")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
EDGES=[0,0.1,0.2,0.3,0.4,0.5000001]
def band(rp): return int(np.clip(np.digitize(rp,EDGES)-1,0,4))
trades=[]  # (year, rp, net, gross, gap)
cand_band=defaultdict(lambda: np.zeros(5))  # rp-pass & filter-pass candidates by year,band (pre-gap)
for t in range(60,len(days)-2):
    y=days[t][:4]
    if y<"2021": continue
    cand=np.where(limit[t] & ~limit[t-1] & ~limit[t-2])[0]
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]
    lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    keep=rp<=0.5
    cand,rp=cand[keep],rp[keep]
    if len(cand)==0: continue
    gap=O[t+1,cand]/C[t,cand]-1
    filt=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    for j in np.where(filt)[0]: cand_band[y][band(rp[j])]+=1
    fin=np.where((gap>=-0.04)&(gap<=-0.03)&filt)[0]
    for j in fin:
        jj=cand[j]; gross=C[t+2,jj]/O[t+1,jj]-1
        trades.append((y,rp[j],gross-0.005,gross,gap[j]))
T=trades
def sel(years): return [x for x in T if x[0] in years]
def stats(rows,label):
    r=np.array([x[2] for x in rows])*100
    if len(r)==0: print(f"{label} n=0"); return
    print(f"{label} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} win%={(r>0).mean()*100:.1f} "
          f"p10%={np.percentile(r,10):.3f} p25%={np.percentile(r,25):.3f} p75%={np.percentile(r,75):.3f} p90%={np.percentile(r,90):.3f} "
          f"std%={r.std(ddof=1) if len(r)>1 else 0:.3f} min%={r.min():.3f} max%={r.max():.3f} sum_pp={r.sum():.2f}")
print("\n== overall filled (net, cost0.5%) ==")
for y in [str(i) for i in range(2021,2027)]: stats(sel({y}),y)
stats(sel({str(i) for i in range(2021,2026)}),"2021-25")
stats(sel({"2026"}),"2026   ")
# rp distribution of filled
for lab,years in [("2021-25",{str(i) for i in range(2021,2026)}),("2026",{"2026"})]:
    rp=np.array([x[1] for x in sel(years)])
    print(f"rp filled {lab}: mean={rp.mean():.3f} median={np.median(rp):.3f} p25={np.percentile(rp,25):.3f} p75={np.percentile(rp,75):.3f}")

print("\n== by rp60 band: filled trades ==")
print("band | period n share% mean% median% win% p10% p90% std% sum_pp contrib_to_period_mean_pp")
band_data={}
for bi in range(5):
    for lab,years in [("2021-25",{str(i) for i in range(2021,2026)}),("2026",{"2026"})]:
        rows=[x for x in sel(years) if band(x[1])==bi]
        tot=len(sel(years)); r=np.array([x[2] for x in rows])*100
        band_data[(bi,lab)]=(len(rows), r.mean() if len(r) else np.nan)
        if len(r):
            print(f"[{EDGES[bi]:.1f},{min(EDGES[bi+1],0.5):.1f}{']' if bi==4 else ')'} {lab} n={len(r)} share={len(r)/tot*100:.1f} "
                  f"mean={r.mean():.3f} med={np.median(r):.3f} win={(r>0).mean()*100:.1f} p10={np.percentile(r,10):.3f} p90={np.percentile(r,90):.3f} "
                  f"std={r.std(ddof=1) if len(r)>1 else 0:.3f} sum={r.sum():.2f} contrib={r.sum()/tot:.3f}")
        else:
            print(f"band{bi} {lab} n=0")

print("\n== Oaxaca-Blinder decomposition of mean diff (2026 - 2021-25), pp ==")
# mean = sum share_b * mean_b ; diff = composition (dshare*mean_base) + within (share_base*dmean) + interaction (dshare*dmean)
nb=sum(band_data[(i,'2021-25')][0] for i in range(5)); nc=sum(band_data[(i,'2026')][0] for i in range(5))
mb=sum(band_data[(i,'2021-25')][0]/nb*band_data[(i,'2021-25')][1] for i in range(5))
mc=sum(band_data[(i,'2026')][0]/nc*band_data[(i,'2026')][1] for i in range(5))
print(f"mean_base%={mb:.3f} mean_2026%={mc:.3f} diff_pp={mc-mb:.3f} n_base={nb} n_2026={nc}")
comp=within=inter=0
for bi in range(5):
    sb=band_data[(bi,'2021-25')][0]/nb; sc=band_data[(bi,'2026')][0]/nc
    ub=band_data[(bi,'2021-25')][1]; uc=band_data[(bi,'2026')][1]
    c=(sc-sb)*ub; w=sb*(uc-ub); ix=(sc-sb)*(uc-ub)
    comp+=c; within+=w; inter+=ix
    print(f" band{bi} [{EDGES[bi]:.1f},{min(EDGES[bi+1],0.5):.1f}) share {sb*100:.1f}%->{sc*100:.1f}% mean {ub:.3f}->{uc:.3f} comp={c:.3f} within={w:.3f} inter={ix:.3f} total_band={(sc*uc-sb*ub):.3f}")
print(f"TOTAL comp={comp:.3f} within={within:.3f} inter={inter:.3f} sum={comp+within+inter:.3f} (diff {mc-mb:.3f})")
if abs(mc-mb)>1e-9:
    print(f"shares of diff: comp={comp/(mc-mb)*100:.1f}% within={within/(mc-mb)*100:.1f}% inter={inter/(mc-mb)*100:.1f}%")
# counterfactual means
print(f"counterfactual 2026 shares x base band means = {mb+comp:.3f}% ; base shares x 2026 band means = {mb+within:.3f}%")

print("\n== upstream: rp-pass&filter-pass candidates (pre-gap) band shares ==")
for lab,years in [("2021-25",[str(i) for i in range(2021,2026)]),("2026",["2026"])]:
    v=sum((cand_band[y] for y in years),np.zeros(5))
    print(f"{lab} denom={v.sum():.0f} bands_n={v.astype(int).tolist()} shares%={[round(x/v.sum()*100,1) for x in v]}")
for y in [str(i) for i in range(2021,2027)]:
    v=cand_band[y]; print(f" {y} denom={v.sum():.0f} shares%={[round(x/v.sum()*100,1) if v.sum() else 0 for x in v]}")

print("\n== filled hit rate by band (filled / pre-gap candidates) ==")
for lab,years in [("2021-25",[str(i) for i in range(2021,2026)]),("2026",["2026"])]:
    v=sum((cand_band[y] for y in years),np.zeros(5))
    ns=[band_data[(i,lab)][0] for i in range(5)]
    print(f"{lab} hit%={[round(ns[i]/v[i]*100,2) if v[i] else 0 for i in range(5)]} filled_n={ns}")

print("\n== yearly by band mean% (n) ==")
for y in [str(i) for i in range(2021,2027)]:
    cells=[]
    for bi in range(5):
        r=np.array([x[2] for x in sel({y}) if band(x[1])==bi])*100
        cells.append(f"{r.mean():.2f}({len(r)})" if len(r) else "-(0)")
    print(f"{y} "+" ".join(cells))

print("\n== tail shares filled net ==")
for lab,years in [("2021-25",{str(i) for i in range(2021,2026)}),("2026",{"2026"})]:
    r=np.array([x[2] for x in sel(years)])*100
    print(f"{lab} n={len(r)} <-5%:{(r<-5).mean()*100:.1f} -5~0:{((r>=-5)&(r<=0)).mean()*100:.1f} 0~5:{((r>0)&(r<=5)).mean()*100:.1f} >5%:{(r>5).mean()*100:.1f} >9%:{(r>9).mean()*100:.1f}")
    for bi in range(5):
        rb=np.array([x[2] for x in sel(years) if band(x[1])==bi])*100
        if len(rb): print(f"  band{bi} n={len(rb)} <-5:{(rb<-5).mean()*100:.0f}% >5:{(rb>5).mean()*100:.0f}%")
print("\nformal_pass=0 (attribution only; no new filter proposed/tested, no pass claim, no split-half triggered)")
