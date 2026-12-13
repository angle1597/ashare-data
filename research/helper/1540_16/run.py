#!/usr/bin/env python3
"""1540: limit-up next-day open buy: fill rate and returns. Event study, no param scan.
Data: local 3y main-board daily bars (unadjusted). Limit price = round_half_up(prev_close*1.10,2);
prev_close in file = prior close (not official preclose; ex-div distortion noted)."""
import numpy as np, pandas as pd
from collections import defaultdict

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
EPS = 1e-9
rng_master = 20261213

df = pd.read_csv(PATH, usecols=["date","code","open","high","low","close","volume","prev_close","isST"],
                 dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
dates = np.sort(df["date"].unique()); codes = np.sort(df["code"].unique())
D, N = len(dates), len(codes)
print(f"panel dates {pd.Timestamp(dates[0]).date()}..{pd.Timestamp(dates[-1]).date()} D={D} codes_with_rows={N} rows={len(df)}")

def mat(col):
    return df.pivot(index="date", columns="code", values=col).reindex(index=dates, columns=codes).to_numpy(float)
O,H,L,C,V,PC,ST = (mat(c) for c in ["open","high","low","close","volume","prev_close","isST"])
years = pd.DatetimeIndex(dates).year.to_numpy()

def rhu(x):  # round half up to 2dp, positive prices
    return np.floor(x*100 + 0.5) / 100.0

# ---- funnel / signal on day i (T) ----
has = np.isfinite(C) & (C > 0)
print(f"funnel0 stock-days with row: {has.sum()}")
elig_T = has & (C >= 3) & (ST == 0) & np.isfinite(PC) & (PC > 0)
print(f"funnel1 T eligible (close>=3, isST==0 that day, prev_close>0): {elig_T.sum()}")
limT = rhu(PC * 1.10)
gain = np.where(elig_T, C/PC - 1, np.nan)
sig = elig_T & (C >= limT - EPS) & (gain >= 0.095)
print(f"funnel2 T close at limit-up (close>=rhu(prev_close*1.10) & gain>=9.5%): {sig.sum()}")
print(f"  diag: of signals close==high: {(sig & (np.abs(C-H)<0.005)).sum()} ({(sig&(np.abs(C-H)<0.005)).sum()/sig.sum():.2%}); "
      f"T one-word (O=H=L=C): {(sig & (np.abs(O-C)<0.005) & (np.abs(H-L)<0.005)).sum()}")
si, sj = np.where(sig)
keep = si + 1 < D
print(f"funnel3 signals with a next panel day: {keep.sum()} (dropped at panel end {len(si)-keep.sum()})")
si, sj = si[keep], sj[keep]; ei = si + 1  # entry index T+1

has_e = np.isfinite(O[ei, sj]) & (O[ei, sj] > 0)
print(f"funnel4 T+1 row exists (not suspended/no row): {has_e.sum()} ({has_e.mean():.2%} of signals)")
st_e_ok = ST[ei, sj] == 0
print(f"funnel5 T+1 isST==0 known: {st_e_ok.sum()}; isST missing/other: {(~st_e_ok).sum()} "
      f"(missing={np.isnan(ST[ei,sj]).sum()}, ST=1={(ST[ei,sj]==1).sum()})")
base = has_e & st_e_ok
print(f"funnel6 base for fill classification (row + non-ST T+1): {base.sum()}")

lim_e = rhu(C[si, sj] * 1.10)          # T+1 limit-up price (preclose approx = close_T)
o_e, h_e, l_e, c_e = O[ei,sj], H[ei,sj], L[ei,sj], C[ei,sj]
oneword_T = (np.abs(O[si,sj]-C[si,sj])<0.005) & (np.abs(H[si,sj]-L[si,sj])<0.005)
cls = np.full(len(si), "X", dtype=object)
cls[base & (o_e < lim_e - 0.005)] = "A_fillable_open_below_limit"
cls[base & (np.abs(o_e-lim_e)<0.005) & (l_e < lim_e - 0.005)] = "B_open_at_limit_intraday_opened"
cls[base & (np.abs(o_e-lim_e)<0.005) & (l_e >= lim_e - 0.005)] = "C_oneword_sealed"
cls[base & (o_e > lim_e + 0.005)] = "D_open_above_limit_data_anomaly"
for k in ["A_fillable_open_below_limit","B_open_at_limit_intraday_opened","C_oneword_sealed","D_open_above_limit_data_anomaly"]:
    n = (cls==k).sum(); print(f"class {k}: {n} ({n/base.sum():.2%} of base, {n/len(si):.2%} of all signals)")
fill = cls == "A_fillable_open_below_limit"
print(f"FILL RATE A/base={fill.sum()/base.sum():.4%}  A/all_signals={fill.sum()/len(si):.4%}")
gap = o_e[base]/C[si,sj][base] - 1
print(f"T+1 open gap vs close_T (base): mean {gap.mean():.4%} median {np.median(gap):.4%} "
      f"p10 {np.quantile(gap,.1):.4%} p90 {np.quantile(gap,.9):.4%} share gap<0 {(gap<0).mean():.2%} share gap>=9.5% {(gap>=0.095).mean():.2%}")

print("\n-- fill rate by T year --")
for y in sorted(set(years[si])):
    m = years[si]==y
    print(f"{y}: signals={m.sum()} base={base[m].sum()} A={fill[m].sum()} B={(cls[m]=='B_open_at_limit_intraday_opened').sum()} "
          f"C={(cls[m]=='C_oneword_sealed').sum()} fill/base={fill[m].sum()/max(base[m].sum(),1):.2%} fill/all={fill[m].sum()/m.sum():.2%}")
print("\n-- fill rate by T one-word vs not --")
for lab, m in [("T_oneword", oneword_T), ("T_not_oneword", ~oneword_T)]:
    print(f"{lab}: signals={m.sum()} base={base[m].sum()} A={fill[m].sum()} B={(cls[m]=='B_open_at_limit_intraday_opened').sum()} "
          f"C={(cls[m]=='C_oneword_sealed').sum()} fill/base={fill[m].sum()/max(base[m].sum(),1):.2%}")

# ---- returns for fillable A ----
# exit offsets from entry day e: 0=same close (DIAG, T+1 not executable), 1=T+2 close (exec hold-1),
# 4=T+5 close (5th day incl buy day), 5=T+6 close (exec hold-5 full days after buy)
OFFS = [0,1,4,5]
LAB = {0:"exit_T+1close_DIAG_not_executable",1:"exit_T+2close_EXEC_hold1",4:"exit_T+5close_EXEC",5:"exit_T+6close_EXEC_hold5"}
fi = np.where(fill)[0]
def exit_ret(e, j, off):
    """(gross_ret, exit_idx, deferred_days) or (nan,-1,-1); defer past suspension/sealed limit-down up to +10d (off>=1)."""
    for k in range(0, 11 if off>=1 else 1):
        x = e + off + k
        if x >= D: return np.nan, -1, -1
        cx = C[x, j]
        if not (np.isfinite(cx) and cx > 0): continue
        if off >= 1 and x >= 1 and np.isfinite(C[x-1,j]):
            ld = rhu(C[x-1,j]*0.90)
            if cx <= ld + 0.005 and np.isfinite(L[x,j]) and L[x,j] >= cx - 0.005:
                continue  # sealed limit-down, cannot sell
        return cx / O[e, j] - 1, x, k
    return np.nan, -1, -1

rets, exits, defs = {}, {}, {}
for off in OFFS:
    r = np.full(len(fi), np.nan); ex = np.full(len(fi), -1); dfd = np.full(len(fi), -1)
    for t, idx in enumerate(fi):
        r[t], ex[t], dfd[t] = exit_ret(ei[idx], sj[idx], off)
    rets[off], exits[off], defs[off] = r, ex, dfd
    ok = np.isfinite(r)
    print(f"\n{LAB[off]}: usable {ok.sum()}/{len(fi)} censored {(~ok).sum()} deferred>0 {(defs[off][ok]>0).sum()}")

def stats(r):
    r = r[np.isfinite(r)]
    return (f"n={len(r)} mean={r.mean():.4%} median={np.median(r):.4%} win={(r>0).mean():.2%} "
            f"p10={np.quantile(r,.1):.4%} p90={np.quantile(r,.9):.4%} sd={r.std(ddof=1):.4%}")
for off in OFFS:
    print(f"\n[{LAB[off]}] gross: {stats(rets[off])}")
    for cost in [0.0025, 0.005, 0.01]:
        net = (1+rets[off])*(1-cost)-1
        print(f"  cost {cost:.2%}: {stats(net)}")

# ---- equal-weight benchmark + random control, matched entry dates ----
# pool on entry day e: close_{e-1}>=3, isST_e==0, open_e>0 and open_e<limit_e (fillable), exit close exists (nominal)
pool = np.zeros((D,N), bool)
pool[1:] = (C[:-1]>=3) & (ST[1:]==0) & np.isfinite(O[1:]) & (O[1:]>0) & (O[1:] < rhu(C[:-1]*1.10)-0.005)
bench = {}   # off -> per-trade matched EW mean return (nominal exit, gross)
for off in OFFS:
    b = np.full(len(fi), np.nan)
    by_date = defaultdict(list)
    for t, idx in enumerate(fi): by_date[ei[idx]].append(t)
    for e, ts in by_date.items():
        x = e + off
        if x >= D: continue
        m = pool[e] & np.isfinite(C[x]) & (C[x]>0)
        if m.sum() < 50: continue
        b[ts] = np.mean(C[x][m]/O[e][m]-1)
    bench[off] = b
    ok = np.isfinite(rets[off]) & np.isfinite(b)
    print(f"\nEW benchmark matched [{LAB[off]}]: n={ok.sum()} bench_mean={np.nanmean(b[ok]):.4%} "
          f"trade_gross_mean={np.nanmean(rets[off][ok]):.4%} excess_mean={np.nanmean(rets[off][ok]-b[ok]):.4%} "
          f"excess_median={np.nanmedian(rets[off][ok]-b[ok]):.4%}")
# EW index terminal (daily EW close-to-close, eligible pool prev day) for context
ew_daily = []
for i in range(1, D):
    m = (C[i-1]>=3) & (ST[i]==0) & np.isfinite(C[i]) & np.isfinite(C[i-1]) & (C[i-1]>0)
    if m.sum()>=50: ew_daily.append(np.mean(C[i][m]/C[i-1][m]-1))
ew_daily = np.array(ew_daily); eq = np.cumprod(1+ew_daily)
print(f"EW daily index (close-close, gross): terminal={eq[-1]:.4f} mdd={np.min(eq/np.maximum.accumulate(eq)-1):.2%} days={len(ew_daily)}")

print("\n-- random control: same entry dates/count, random fillable pool stock, 30 seeds (gross mean per seed) --")
for off in [1,5]:
    by_date = defaultdict(int)
    for idx in fi: by_date[ei[idx]] += 1
    seed_means = []
    for s in range(30):
        rng = np.random.default_rng(rng_master + s); vals = []
        for e, cnt in by_date.items():
            x = e + off
            if x >= D: continue
            m = np.where(pool[e] & np.isfinite(C[x]) & (C[x]>0))[0]
            if len(m) < cnt: continue
            pick = rng.choice(m, size=cnt, replace=False)
            vals.extend(C[x][pick]/O[e][pick]-1)
        seed_means.append(np.mean(vals))
    seed_means = np.array(seed_means)
    print(f"[{LAB[off]}] random mean-of-trades: seed median={np.median(seed_means):.4%} p10={np.quantile(seed_means,.1):.4%} "
          f"p90={np.quantile(seed_means,.9):.4%} vs actual gross mean={np.nanmean(rets[off]):.4%}")

# ---- yearly / segments, net 0.5%, primary exec horizons ----
entry_year = years[ei[fi]]
for off in [1,5]:
    net = (1+rets[off])*0.995-1
    print(f"\n[{LAB[off]}] net0.5% by entry year:")
    for y in sorted(set(entry_year)):
        m = entry_year==y; print(f"  {y}: {stats(net[m])}")
    for lab, m in [("seg_2023-12-12..2025-12-31", entry_year<=2025), ("seg_2026", entry_year==2026)]:
        print(f"  {lab}: {stats(net[m])}")
    print("  note: 2021-23 segment unavailable in 3y data (only 2023-12-12..), unverified")

# ---- weekly t (net 0.5% excess vs matched EW; also raw) ----
for off in [1,5]:
    net = (1+rets[off])*0.995-1
    wk = pd.DatetimeIndex(dates[ei[fi]]).strftime("%G-%V")
    d = pd.DataFrame({"wk": wk, "net": net, "exc": net-bench[off]}).dropna()
    for col in ["net","exc"]:
        w = d.groupby("wk")[col].mean()
        t = w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))
        print(f"weekly [{LAB[off]}] {col}: weeks={len(w)} weekly_mean={w.mean():.4%} t={t:.3f}")

# ---- sequential single-position compounding (secondary; random pick among same-day A, skip overlaps) ----
for off in [1,5]:
    ok = np.isfinite(rets[off]) & (exits[off]>=0)
    order = np.argsort(ei[fi])
    terms, mdds, ntr = [], [], []
    for s in range(30):
        rng = np.random.default_rng(rng_master+1000+s)
        by_date = defaultdict(list)
        for t in np.where(ok)[0]: by_date[ei[fi][t]].append(t)
        equity, curve, last_exit, cnt = 1.0, [1.0], -1, 0
        for e in sorted(by_date):
            if e <= last_exit: continue
            t = by_date[e][rng.integers(len(by_date[e]))]
            equity *= (1+rets[off][t])*0.995; curve.append(equity)
            last_exit = exits[off][t]; cnt += 1
        curve = np.array(curve)
        terms.append(equity); mdds.append(np.min(curve/np.maximum.accumulate(curve)-1)); ntr.append(cnt)
    terms, mdds = np.array(terms), np.array(mdds)
    print(f"sequential 1-position [{LAB[off]}] net0.5% 30 seeds: trades median={np.median(ntr):.0f} "
          f"terminal median={np.median(terms):.4f} p10={np.quantile(terms,.1):.4f} p90={np.quantile(terms,.9):.4f} "
          f"mdd(trade-curve) median={np.median(mdds):.2%}")

print("\ntrial count: 1 rule x 4 exit offsets x 3 costs = 12 cells + EW + random(30 seeds x2) + sequential(30 seeds x2); no parameter scan.")
print("caveats: unadjusted prices; prev_close=prior close not official preclose (ex-div days may misclassify limit); "
      "open<limit assumed fillable at open print (queue/partial fill unverified); B class excluded from returns.")
