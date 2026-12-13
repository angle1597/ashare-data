#!/usr/bin/env python3
"""HELPER_TODO 1533: min market-cap / turnover-amount threshold sensitivity.
Local 3y daily file has NO market-cap field (verified from header below) ->
market cap unverified; gradient is on 20d avg amount (amt20, yuan) only.
Cold candidate = item62 definition: elig & r20 pct>0.6 & amt20 pct<=0.2 &
off60 pct<=0.2. Control = all elig equal-weight. Signal T close, entry T+1
close (T+1 executable), exit entry+10 close. No gate / no 8-slot portfolio:
this is a candidate-basket sensitivity, NOT a reproduction of item62 terminal.
Trials: 7 thresholds x 2 pools x 3 costs = 42 cells, all reported, no peak pick.
"""
import os
import numpy as np, pandas as pd

SRC = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(SRC, usecols=["date","code","open","high","low","close","amount","isST"],
                 dtype={"code": str})
print(f"COLUMNS_USED {list(df.columns)} rows={len(df)}")
print("MARKET_CAP_FIELD absent_in_source_header(date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source) -> 市值未核实")
days = sorted(df.date.unique()); codes = sorted(df.code.unique())
di = {d:i for i,d in enumerate(days)}; ci = {c:i for i,c in enumerate(codes)}
T, N = len(days), len(codes)
def mat(col):
    m = np.full((T,N), np.nan); m[df.date.map(di), df.code.map(ci)] = df[col].values; return m
C, H, AMT, ISST = mat("close"), mat("high"), mat("amount"), mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} amount_nan={np.isnan(AMT).sum()} isST_nan={np.isnan(ISST).sum()}")
traded = np.isfinite(C)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt20 = rsum(np.nan_to_num(AMT),20)/20          # missing amount day counts 0 (noted)
amt20[:19] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf = np.where(np.isfinite(H), H, Cf)
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
main = np.array([c[:3] in ("600","601","603","605","000","001","002","003") for c in codes])
elig = (main & traded & (nhist>=120) & (Cf>=3) & (ISST==0) & (bad60==0)
        & np.isfinite(r20) & np.isfinite(off60) & (amt20>0))
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
cold = elig & (pct(r20)>0.6) & (pct(amt20)<=0.2) & (pct(off60)<=0.2)

# forward return entry t+1 close -> exit t+11 close; entry sealed-limit-up proxy excluded
FWD = np.full_like(C,np.nan); BUYABLE = np.zeros_like(C,bool)
for t in range(T-11):
    e, x = t+1, t+11
    ok = traded[e] & traded[x]
    BUYABLE[t] = ok & ~((R[e]>=0.095) & (Cf[e]>=Hf[e]*0.999))
    FWD[t] = np.where(ok, Cf[x]/Cf[e]-1, np.nan)
sig = [t for t in range(T-11) if elig[t].sum()>=300]
print(f"SIGNAL_DAYS {len(sig)} {days[sig[0]]}..{days[sig[-1]]} elig/day med={int(np.median(elig[sig].sum(1)))} "
      f"cold/day med={int(np.median(cold[sig].sum(1)))} mean={cold[sig].sum(1).mean():.2f} zero_cold_days={int((cold[sig].sum(1)==0).sum())}")
print(f"AMT20 cold median_yuan={np.nanmedian(amt20[cold]):.0f} elig median_yuan={np.nanmedian(amt20[elig]):.0f}")

TH = [0, 5e6, 1e7, 2e7, 3e7, 5e7, 1e8]
COSTS = [0.0025, 0.005, 0.01]
wk = pd.PeriodIndex(pd.to_datetime([days[t] for t in sig]), freq="W")
yr = np.array([int(days[t][:4]) for t in sig])
def basket(mask):
    """daily equal-weight gross basket return + count over signal days"""
    m = mask[sig] & BUYABLE[sig] & np.isfinite(FWD[sig])
    cnt = m.sum(1); s = np.where(m, FWD[sig], 0).sum(1)
    return np.where(cnt>0, s/np.maximum(cnt,1), np.nan), cnt
def wkt(v):
    s = pd.Series(v).groupby(wk).mean().dropna()
    return (s.mean()/(s.std(ddof=1)/np.sqrt(len(s))) if len(s)>2 and s.std()>0 else np.nan), len(s)
def terminal(net):
    """non-overlapping 10d-step compounding, all 10 phases; return median/p10/p90 terminal + median-phase maxDD"""
    terms, dds = [], []
    for ph in range(10):
        v = net[ph::10]; v = np.where(np.isfinite(v), v, 0.0)
        if not len(v): continue
        nav = np.cumprod(1+v); terms.append(nav[-1])
        dds.append((nav/np.maximum.accumulate(nav)-1).min())
    if not terms: return np.nan, np.nan, 0, np.nan, np.nan
    return float(np.median(terms)), float(np.median(dds)), len(terms), float(np.percentile(terms,10)), float(np.percentile(terms,90))

res = {}
for pool, base in (("cold", cold), ("eligEW", elig)):
    for th in TH:
        g, cnt = basket(base & (amt20>=th))
        res[(pool,th)] = (g,cnt)
        med_amt = np.nanmedian(amt20[base & (amt20>=th)]) if (base&(amt20>=th)).any() else np.nan
        line = f"{pool} th={th/1e8:.2f}yi cnt/day med={np.median(cnt):.0f} mean={cnt.mean():.2f} zero_days={int((cnt==0).sum())} retained_med_amt20={med_amt/1e8:.3f}yi gross_mean={np.nanmean(g):.4f} gross_med={np.nanmedian(g):.4f}"
        for c in COSTS:
            net = g - c; term, dd, nb, tp10, tp90 = terminal(net); t_, nw = wkt(net)
            line += f" | c{c*100:.2f}% netmean={np.nanmean(net):.4f} term={term:.3f}({tp10:.3f}/{tp90:.3f}) dd={dd:.3f} wkt={t_:.2f}({nw}w)"
        print(line)
print("DIFF cold-eligEW paired by signal day (net 0.5%, same cost both sides):")
for th in TH:
    d = res[("cold",th)][0] - res[("eligEW",th)][0]
    t_, nw = wkt(d)
    print(f" th={th/1e8:.2f}yi diff_mean={np.nanmean(d):.4f} diff_med={np.nanmedian(d):.4f} wkt={t_:.2f}({nw}w) days={np.isfinite(d).sum()}")
print("SEGMENTS net_mean 0.5% / terminal0.5% (non-overlap within segment):")
for pool in ("cold","eligEW"):
    for th in TH:
        g,_ = res[(pool,th)]; net = g-0.005
        parts = []
        for lab, sel in (("2024", yr==2024), ("2025-26", yr>=2025),
                         ("2025", yr==2025), ("2026", yr==2026)):
            v = net[sel]; term,dd,nb,_,_ = terminal(v)
            parts.append(f"{lab} mean={np.nanmean(v):.4f} term={term:.3f} n={np.isfinite(v).sum()}")
        print(f" {pool} th={th/1e8:.2f}yi " + " ; ".join(parts))
print("TRIALS 7 thresholds x 2 pools x 3 costs = 42 cells; segments/years are slices of same paths; no peak selection")
print("NOTE overlapping daily baskets (10d hold) -> daily mean is event-layer; terminal uses 10d-step non-overlap only; weekly t on weekly means of overlapping baskets still autocorrelated, descriptive")
