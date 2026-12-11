#!/usr/bin/env python3
"""301 W4 auction fillability. No new crawling.
Signals reproduced with helper-299 engine verbatim logic (main board, PIT isST,
t-1 LU>=9.5% & t-2 not, rp60<=0.5, price>=3, t open/prevclose in [0.96,0.97]).
Minute proxy: helper-119 minute_extract.csv (HF vessel888 1min, 09:30 first bar;
NO 09:25 call-auction snapshot/order-book in any local source -> auction fill
itself UNVERIFIED). Fillable proxy (pre-declared):
 price_ok: vwap1_ratio = op*(vwap1/open) <= 0.97 (first-min VWAP not chased
           above band top; below 0.96 counts fillable, cheaper)
 strict_in_band: 0.96<=vwap1_ratio<=0.97 (descriptive)
 vol_ok(order): turn1 >= 10*order (participation <=10% of first-minute turnover)
 combined(order)=covered & price_ok & vol_ok. Uncovered = unverified, bounds given.
"""
import os, glob, json
import numpy as np, pandas as pd
W=os.path.expanduser("~/workspace")
# inventory
hf=glob.glob(f"{W}/expert-lane-B/hfdata/**/*.parquet",recursive=True)
print(f"INVENTORY expert-lane-B/hfdata parquet_files={len(hf)}")
pilot=f"{W}/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet"
print(f"INVENTORY helper-03 pilot exists={os.path.exists(pilot)} bytes={os.path.getsize(pilot) if os.path.exists(pilot) else 0} (73 stocks daily-agg, no minute bars, per its report)")
for p in [f"{W}/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv",
          f"{W}/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/signals_event.csv"]:
    print(f"INVENTORY {p.split('hidden_files/')[1]} exists={os.path.exists(p)} bytes={os.path.getsize(p)}")
auc=[p for base in ["helper-03-hf-intraday","expert-lane-B/hfdata","goals/goal-4/hidden_files/helper-119"]
     for p in glob.glob(f"{W}/{base}/**/*",recursive=True)
     if any(k in os.path.basename(p).lower() for k in ("auction","0925"))]
print(f"INVENTORY auction_snapshot_files={len(auc)} (HF bars start 09:30, 241/day per helper-03; 09:25 snapshot UNVERIFIED/absent)")
# reproduce signals (299 logic)
d=np.load(f"{W}/18w-work/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/18w-work/bs_aligned_v2.npz",allow_pickle=True)
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
didx={x:i for i,x in enumerate(days)}; t0,t1=didx["2021-01-04"],didx["2026-11-30"]
sig=[]
for t in range(max(t0,2),t1):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]
        for i,o in zip(cand,op):
            if 0.96<=o<=0.97: sig.append(dict(sym=syms[i],entry_date=days[t],op=float(o),yr=int(days[t][:4])))
s=pd.DataFrame(sig); print(f"SIGNALS reproduced={len(s)} days={s.entry_date.nunique()} syms={s.sym.nunique()} (299/119: 247/186/231)")
print("SIGNALS_BY_YEAR",s.groupby('yr').size().to_dict())
# minute proxy join
m=pd.read_csv(f"{W}/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv")
ev=pd.read_csv(f"{W}/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/signals_event.csv")
j=s.merge(m,left_on=["sym","entry_date"],right_on=["sym","date"],how="left",indicator=True)
j["covered"]=j._merge=="both"
# cross-check vs signals_event covered flag
chk=j.merge(ev[["sym","entry_date","covered"]],on=["sym","entry_date"],suffixes=("","_ev"))
print(f"COVERAGE covered={int(j.covered.sum())}/{len(j)}={j.covered.mean():.4f} uncovered={int((~j.covered).sum())} match_signals_event={bool((chk.covered==chk.covered_ev.astype(bool)).all())}")
print("COVERAGE_BY_YEAR",{int(y):f"{int(g.covered.sum())}/{len(g)}" for y,g in j.groupby('yr')})
unc=j[~j.covered]; print(f"UNCOVERED date_range={unc.entry_date.min()}..{unc.entry_date.max()} all_after_2026-08-07={bool((unc.entry_date>'2026-08-07').all())}")
c=j[j.covered].copy()
c["vwap1_ratio"]=c.op*(c.vwap1/c.min_open)  # min_open is raw open; vwap1 raw
# note: signals_event vwap1 is rescaled to adj open; minute_extract raw. ratio uses raw/raw.
c["price_ok"]=c.vwap1_ratio<=0.97
c["strict_in_band"]=(c.vwap1_ratio>=0.96)&(c.vwap1_ratio<=0.97)
c["below_band"]=c.vwap1_ratio<0.96
def stats(x): x=np.asarray(x,float); return dict(n=len(x),mean=round(float(x.mean()),6),median=round(float(np.median(x)),6),
    p10=round(float(np.percentile(x,10)),6),p90=round(float(np.percentile(x,90)),6),min=round(float(x.min()),6))
print("OP_RATIO covered",json.dumps(stats(c.op)))
print("VWAP1_RATIO covered",json.dumps(stats(c.vwap1_ratio)))
print(f"PRICE price_ok(<=0.97)={int(c.price_ok.sum())}/{len(c)}={c.price_ok.mean():.4f} strict_in_band={int(c.strict_in_band.sum())} below_0.96={int(c.below_band.sum())} above_0.97={int((~c.price_ok).sum())}")
print("TURN1_yuan covered",json.dumps(stats(c.turn1)))
print("VOL1_shares covered",json.dumps(stats(c.vol1)))
for order in (10000,100000,500000,2000000):
    vol_ok=c.turn1>=10*order; comb=c.price_ok&vol_ok
    part=order/c.turn1
    print(f"FILL order={order} vol_ok(turn1>=10x)={int(vol_ok.sum())}/{len(c)}={vol_ok.mean():.4f} "
          f"combined_covered={int(comb.sum())}/{len(c)}={comb.mean():.4f} "
          f"verified_share_of_247={comb.sum()/len(j):.4f} upper_bound_if_all_uncovered_fill={(comb.sum()+len(unc))/len(j):.4f} "
          f"participation_med={np.median(part):.6f} participation_p90={np.percentile(part,90):.6f}")
for y,g in c.groupby('yr'):
    print(f"YEAR {y} covered={len(g)} price_ok={g.price_ok.mean():.4f} turn1_med={g.turn1.median():.0f} vwap1_ratio_med={g.vwap1_ratio.median():.6f}")
print("GAP 09:25 auction price/volume/order-queue: absent locally -> UNVERIFIED; first-minute bar may or may not include auction volume in HF source: UNVERIFIED")
print("TRIALS 1 fixed rule, no parameter search; proxy thresholds pre-declared in docstring")
print("DONE 301")
