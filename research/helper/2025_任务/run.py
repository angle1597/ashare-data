#!/usr/bin/env python3
"""2025 W4 signal surge source decomposition (descriptive only, no param scan).
Frozen W4 primary口径 from 2020 run.py: entry t in 2021-01-04..2026-11-30;
LU[t-1]>=9.5%, no LU[t-2]/LU[t-3], rp60[t-1]<=0.5, main & PIT non-ST &
valid & Cf>=3 at t-1; band O[t]/Cf[t-1] in [0.96,0.97].
Chain per entry-month (t month; signal is t-1):
  band/day = (LU/day) * (elig/LU) * (cand/elig) * (band/cand)
  cand/day = (LU/day) * (elig/LU) * (cand/elig)
where elig = LU & noLU(t-2,t-3) & main/valid/nonST/Cf>=3 (residual factor),
cand = elig & rp60<=0.5, band = cand & low-open band (no-open stays in cand denom).
Three named factors: LU/day, rp_share=cand/elig, band_hit=band/cand;
residual factor elig/LU reported so log decomposition closes exactly.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
"""
import os, hashlib, math, time
from collections import defaultdict
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive decomposition, frozen 2020口径, no scan/no selection")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
s,e=di["2021-01-04"],di["2026-11-30"]
print(f"ENTRY_WINDOW {days[s]}..{days[e]} trading_days={e-s+1} month_key=entry_month(t)")

# aggregate counts: key -> [tdays, lu, elig, cand, band, no_open_in_cand]
agg=defaultdict(lambda: np.zeros(6,dtype=np.int64))
for t in range(s,e+1):
    lu=LU[t-1]
    elig=lu&~LU[t-2]&~LU[t-3]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
    cand=elig&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
    ratio=np.where(np.isfinite(O[t])&(O[t]>0), O[t]/Cf[t-1], np.nan)
    band=cand&np.isfinite(ratio)&(ratio>=0.96)&(ratio<=0.97)
    no_open=cand&~np.isfinite(ratio)
    vals=np.array([1,int(lu.sum()),int(elig.sum()),int(cand.sum()),int(band.sum()),int(no_open.sum())])
    keys=[days[t][:7], days[t][:4], "ALL",
          "2021-25" if int(days[t][:4])<=2025 else "2026pool"]
    if days[t].startswith("2026"):
        keys.append("2026-01_05" if int(days[t][5:7])<=5 else "2026-06_11")
    for key in keys:
        agg[key]+=vals

def rates(a):
    td,lu,el,ca,ba,no=a
    return dict(td=int(td),lu=int(lu),elig=int(el),cand=int(ca),band=int(ba),no_open=int(no),
        lu_day=lu/td, surv=el/lu if lu else np.nan, rp=ca/el if el else np.nan,
        hit=ba/ca if ca else np.nan, cand100=ca/td*100, band100=ba/td*100,
        elig_day=el/td)
def show(key,label=None):
    r=rates(agg[key])
    print(f"AGG {label or key} tdays={r['td']} lu={r['lu']} elig={r['elig']} cand={r['cand']} band={r['band']} no_open={r['no_open']} "
          f"lu_per_day={r['lu_day']:.4f} elig_per_day={r['elig_day']:.4f} surv_elig_lu={r['surv']:.4f} rp_share={r['rp']:.4f} "
          f"band_hit={r['hit']:.4f} cand_per100d={r['cand100']:.1f} band_per100d={r['band100']:.2f}")
    return r
print("\n== TOTALS / RECONCILE 2020 (lu=80990 cand=13088 band=241) ==")
r_all=show("ALL"); assert (r_all['lu'],r_all['cand'],r_all['band'])==(80990,13088,241), "reconcile fail"
print("RECONCILE_2020 OK")
print("\n== YEARLY ==")
yr={y:show(str(y)) for y in range(2021,2027)}
print("\n== POOLED ==")
base=show("2021-25"); y26=show("2026pool","2026")

def decomp(a,b,la,lb):
    """b vs a log decomposition for cand/day and band/day."""
    for target,factors in (("cand_per_day",[("lu_per_day","lu_day"),("residual_surv","surv"),("rp_share","rp")]),
                           ("band_per_day",[("lu_per_day","lu_day"),("residual_surv","surv"),("rp_share","rp"),("band_hit","hit")])):
        va=np.prod([a[k] for _,k in factors]); vb=np.prod([b[k] for _,k in factors])
        tot=math.log(vb/va); parts=[(name,b[k]/a[k],math.log(b[k]/a[k])) for name,k in factors]
        resid=tot-sum(p[2] for p in parts)
        print(f"DECOMP {lb}_vs_{la} {target} ratio={vb/va:.4f} log_total={tot:+.4f} "+" ".join(
            f"{n}_ratio={r:.4f} {n}_log={lg:+.4f} {n}_share={(lg/tot*100 if tot!=0 else float('nan')):+.1f}%" for n,r,lg in parts)+
            f" log_residual={resid:+.2e}")
    # counterfactual band/100d: one factor at b, rest at a
    base100=a['band100']
    for name,k in (("lu_per_day","lu_day"),("residual_surv","surv"),("rp_share","rp"),("band_hit","hit")):
        print(f"COUNTERFACT {lb}_vs_{la} only_{name}_at_{lb} band_per100d={base100*b[k]/a[k]:.2f} (base={base100:.2f} actual_{lb}={b['band100']:.2f})")
    print(f"COUNTERFACT {lb}_vs_{la} only_cand_side(lu*surv*rp)_at_{lb} band_per100d={base100*(b['cand100']/a['cand100']):.2f}")

print("\n== DECOMP pooled ==")
decomp(base,y26,"2021-25","2026")
decomp(yr[2025],y26,"2025","2026")
for y in range(2021,2025):
    decomp(yr[y],y26,str(y),"2026")

print("\n== MONTHLY (entry month) ==")
months=sorted(k for k in agg if len(k)==7 and k[4]=="-" and k[5:].isdigit() and 1<=int(k[5:])<=12)
for k in months: show(k)
print("\n== MONTHLY 2026 vs 2021-25 baseline decomp (band/day log shares; n/a if band=0) ==")
for k in months:
    if not k.startswith("2026"): continue
    r=rates(agg[k])
    if r['band']==0 or r['cand']==0:
        print(f"MDECOMP {k} band={r['band']} cand={r['cand']} log_decomp=n/a_zero_band lu_ratio={r['lu_day']/base['lu_day']:.4f} surv_ratio={r['surv']/base['surv']:.4f} rp_ratio={r['rp']/base['rp']:.4f} hit_ratio={(r['hit']/base['hit'] if r['cand'] else float('nan')):.4f}")
    else:
        decomp(base,r,"2021-25",k)
print("\n== MONTHLY SUMMARY STATS ==")
for lab,keys in (("2021-25_months",[k for k in months if k<"2026"]),("2026_months",[k for k in months if k>="2026"])):
    rs=[rates(agg[k]) for k in keys]
    for f in ("lu_day","surv","rp","hit","cand100","band100"):
        v=np.array([r[f] for r in rs],float)
        print(f"MSTAT {lab} {f} n_months={len(v)} med={np.nanmedian(v):.4f} min={np.nanmin(v):.4f} max={np.nanmax(v):.4f}")
    print(f"MSTAT {lab} band_total={sum(r['band'] for r in rs)} cand_total={sum(r['cand'] for r in rs)} zero_band_months={sum(r['band']==0 for r in rs)}")
# 2026 monthly concentration
r26m=[(k,rates(agg[k])) for k in months if k>="2026"]
tot_band=sum(r['band'] for _,r in r26m); tot_cand=sum(r['cand'] for _,r in r26m)
for k,r in sorted(r26m,key=lambda x:-x[1]['band']):
    print(f"CONC2026 {k} band={r['band']} share_band={r['band']/tot_band*100:.1f}% cand={r['cand']} share_cand={r['cand']/tot_cand*100:.1f}%")
print("\n== 2026 SUBPERIODS / CONCENTRATION ==")
sub1=show("2026-01_05"); sub2=show("2026-06_11")
decomp(base,sub1,"2021-25","2026-01_05"); decomp(base,sub2,"2021-25","2026-06_11")
top3=sorted(r26m,key=lambda x:-x[1]['band'])[:3]
print(f"CONC2026 top3_months={','.join(k for k,_ in top3)} band={sum(r['band'] for _,r in top3)}/{tot_band} share={sum(r['band'] for _,r in top3)/tot_band*100:.1f}% cand={sum(r['cand'] for _,r in top3)}/{tot_cand} share={sum(r['cand'] for _,r in top3)/tot_cand*100:.1f}%")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; month=entry t (signal t-1 may be prior month-end); 2026 partial to 2026-11-30 entry, Dec not included; no returns/pass claim; paper only.")
