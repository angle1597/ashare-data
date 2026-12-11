#!/usr/bin/env python3
"""302: W4 by first-board seal strength / seal time - data gap + daily proxies.
Seal fields (first_seal_time/seal_fund) exist in crawl/zt.py schema, but local
zt_pool files only cover 2026-12-09/10 (after sample end 2026-11-30); no history
for 247 W4 signals. So stratify by daily proxies on first-board day t-1:
 amt_ratio=AMT[t-1]/mean AMT prior20(excl t-1)  [turnover/放量 proxy]
 amplitude=(H-L)/C[t-2] at t-1                  [seal-time/open-board proxy]
 low_gap=L[t-1]/C[t-1]-1 (0=sealed all day)     [seal strength proxy]
 open_gap=O[t-1]/C[t-2]-1                       [early-seal proxy]
W4 engine verbatim from helper-299/291. Main board, PIT isST, T+1, 3 costs.
No parameter search; fixed pooled terciles. Trials=1 rule x30 seeds x3 costs
+ 4 proxies x terciles descriptive.
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print("SEAL_GAP local zt_pool files: zt_pool_20261209/20261210 only (sample ends 2026-11-30); "
      "crawl/zt.py schema has first_seal_time/last_seal_time/seal_fund but no 2021-2026 history locally; "
      "push2ex retains ~1 month per zt.py docstring -> seal stratification NOT possible, proxies below")
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
cs = np.cumsum(AMT, 0)
amt20prior = np.full_like(C, np.nan)  # mean of 20 days before t (excl t)
amt20prior[20:] = (cs[19:-1] - np.vstack([np.zeros((1,N)), cs[:-21]])) / 20 if T > 21 else np.nan
# fix indexing: amt20prior[t]=mean AMT[t-20:t]
amt20prior[:] = np.nan
for t in range(20, T): amt20prior[t] = (cs[t-1] - (cs[t-21] if t >= 21 else 0)) / 20
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
COSTS = (0.0025, 0.005, 0.01); CAPITAL = 10000.0
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL//(p*100))*100
    return (sh*p/CAPITAL) if sh > 0 else 0.0
def signals_w4(t0, t1):
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def finish_w4(tl, cost):
    taken = []; free2 = -1
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=int(i), entry=days[en], r=float(C[x,i]/O[en,i]-1),
                          f=float(f), cost=float(cost), yr=int(days[en][:4]))); free2 = x+1
    eq = 1.0
    for tr in taken: eq *= 1+tr["f"]*(tr["r"]-tr["cost"])
    return eq, taken
def run_w4(sig, cost, s_period, e_period, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = s_period
        for en in sorted(sig):
            if en < s_period or en >= e_period or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost); runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
    return runs
def summarize_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); tr = runs[med_i]["trades"]
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg_prod(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] in years]))
                if any(t["yr"] in years for t in r["trades"]) else 1.0 for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)),4),
        terminal_p10=round(float(np.percentile(terms,10)),4),
        terminal_p90=round(float(np.percentile(terms,90)),4),
        n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
        max_drawdown_median_seed=round(float(mdd),4),
        seg_21_23=seg_prod({2021,2022,2023}), seg_24_26=seg_prod({2024,2025,2026}),
        per_year_median={str(y): seg_prod({y}) for y in range(2021,2027)})

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]; sig = signals_w4(t0, t1)
print("SIGNALS_W4", sum(len(v) for v in sig.values()), "days", len(sig), "(299: 247/186)")
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i, 1)
        if x and x > en and np.isfinite(O[en, i]):
            lu = en-1
            ev.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), i=int(i),
                r=float(C[x,i]/O[en,i]-1),
                amt_ratio=float(AMT[lu,i]/amt20prior[lu,i]) if amt20prior[lu,i] > 0 else np.nan,
                amplitude=float((H[lu,i]-L[lu,i])/Cf[lu-1,i]),
                low_gap=float(L[lu,i]/Cf[lu,i]-1),
                open_gap=float(O[lu,i]/Cf[lu-1,i]-1),
                amt_lu=float(AMT[lu,i])))
df = pd.DataFrame(ev); df["net"] = df.r-0.005
print("EVENT_W4", json.dumps(dict(n=len(df), mean=round(float(df.r.mean()),4),
    median=round(float(df.r.median()),4), win=round(float((df.r>0).mean()),3),
    t=round(float(df.r.mean()/(df.r.std(ddof=1)/np.sqrt(len(df)))),2))))
runs_w4 = {}
for c in COSTS:
    runs_w4[c] = run_w4(sig, c, t0, t1)
    print(f"BASE_W4 cost {c}", json.dumps(summarize_w4(runs_w4[c])), "(299 med 5.3617/3.7996/1.9034)", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])),4), "(299: 1.3009)")
pool = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]] for t in range(1,T)}
rr = []
for sd in range(30):
    rng = np.random.default_rng(1000+sd); tl = []; free = t0
    for en in sorted(sig):
        if en < t0 or en >= t1 or en < free: continue
        idx = [i for i in pool.get(en,[]) if np.isfinite(O[en,i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i, 1)
        if x is None or x <= en: continue
        tl.append((en,x,i)); free = x+1
    eq, taken = finish_w4(tl, 0.005); rr.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
print("RANDOM_W4 0.5", json.dumps(summarize_w4(rr)))
def wk_log(trades):
    out = {}
    for t in trades:
        y,m,dd = map(int, t["entry"].split("-")); k = dt.date(y,m,dd).isocalendar()[:2]
        out[k] = out.get(k,0.0)+math.log(max(1e-12,1+t["f"]*(t["r"]-t["cost"])))
    return out
def med_run(runs):
    terms = np.array([r["terminal"] for r in runs]); return runs[int(np.argsort(terms)[len(terms)//2])]
A = wk_log(med_run(runs_w4[0.005])["trades"]); B = wk_log(med_run(rr)["trades"]); E = {}
for t in range(t0,t1):
    y,m,dd = map(int, days[t].split("-")); k = dt.date(y,m,dd).isocalendar()[:2]
    E[k] = E.get(k,0.0)+math.log1p(ew_r[t])
for label, other in [("vs_random",B),("vs_EW",E)]:
    ks = sorted(set(A)&set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"WEEKLY_T_W4 {label}", json.dumps(dict(weeks=len(ks), mean_diff=round(float(diff.mean()),4),
        t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))),2))))
cum = 1.0; parts = {}
for y in range(2021,2027):
    ys = [t for t in range(T) if days[t][:4]==str(y)]; s_y, e_y = ys[0], min(ys[-1]+1,t1)
    parts[y] = summarize_w4(run_w4(signals_w4(s_y,e_y),0.005,s_y,e_y))["terminal_median"]; cum *= parts[y]
print("ROLLING_W4 fixed-param yearly standalone 0.5% medians", json.dumps(parts),
      "cum_product_of_medians", round(cum,4))

def gstat(g):
    if len(g)==0: return dict(n=0)
    net = g.net
    return dict(n=int(len(g)), gross_mean=round(float(g.r.mean()),4),
        net_mean_025=round(float(g.r.mean()-0.0025),4), net_mean_05=round(float(net.mean()),4),
        net_mean_10=round(float(g.r.mean()-0.01),4),
        t_net05=round(float(net.mean()/(net.std(ddof=1)/np.sqrt(len(net)))),2) if len(g)>2 else None,
        median_gross=round(float(g.r.median()),4), win_net05=round(float((net>0).mean()),3))

print("\n== PROXY DISTRIBUTION (first-board day t-1, pooled 247) ==")
for f in ["amt_ratio","amplitude","low_gap","open_gap"]:
    s = df[f].dropna()
    print(f"PROXY {f} n={len(s)} med={s.median():.4f} p25={s.quantile(.25):.4f} p75={s.quantile(.75):.4f} "
          f"min={s.min():.4f} max={s.max():.4f} spearman_vs_net={df[[f,'net']].corr(method='spearman').iloc[0,1]:.3f}")
print(f"PROXY low_gap==0-ish (>-0.001, sealed-all-day proxy) n={int((df.low_gap>-0.001).sum())} "
      f"share={(df.low_gap>-0.001).mean():.3f}")
print("\n== TERCILE STRATIFICATION (pooled cuts; ALL / HIST2021-25 / 2026) ==")
for f in ["amt_ratio","amplitude","low_gap","open_gap"]:
    q1,q2 = df[f].quantile([1/3,2/3])
    print(f"-- {f} cuts {q1:.4f} / {q2:.4f}")
    bins = [("T1_low", df[f]<=q1), ("T2_mid", (df[f]>q1)&(df[f]<=q2)), ("T3_high", df[f]>q2)]
    for lab, m in bins:
        for scope, sm in [("ALL", df.yr>0), ("HIST", df.yr<=2025), ("2026", df.yr==2026)]:
            print(f"TERC {f} {lab} {scope}", json.dumps(gstat(df[m&sm])))
    a,b = df[df[f]<=q1].net, df[df[f]>q2].net
    tt = stats.ttest_ind(b,a,equal_var=False)
    print(f"TERC {f} T3-T1 net diff={b.mean()-a.mean():.4f} welch_t={tt.statistic:.2f} p={tt.pvalue:.3f} "
          f"(same-day correlated, t optimistic)")
# sealed-all-day binary + amplitude near-zero
for lab, m in [("sealed_proxy low_gap>-0.001", df.low_gap>-0.001), ("opened low_gap<=-0.001", df.low_gap<=-0.001),
               ("amp<0.01", df.amplitude<0.01), ("amp>=0.05", df.amplitude>=0.05)]:
    for scope, sm in [("ALL", df.yr>0), ("HIST", df.yr<=2025), ("2026", df.yr==2026)]:
        print(f"BIN {lab} {scope}", json.dumps(gstat(df[m&sm])))
print("TRIALS: no parameter search; 1 fixed rule x30 seeds x3 costs + 4 proxies x fixed pooled terciles + 2 binary splits, descriptive")
print("DONE 302")
