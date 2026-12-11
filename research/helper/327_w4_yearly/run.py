#!/usr/bin/env python3
"""327: W4 open band split by year - yearly returns & candidate counts, is decay persistent?
Engine verbatim from helper-299/291: main board, point-in-time isST, t-1 limit-up (>=9.5%)
& t-2 not, rp60<=0.5, price>=3; t open 0.96-0.97 of prev close buy; exit en+1 close
(limit-down/missing extend). T+1 executable. Costs 0.25/0.5/1%. No parameter search:
adjacent open bands and band-thirds are fixed descriptive partitions, not candidate rules.
Manifest: panel cache_full5_v2.npz sha256 d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605
          bs_aligned_v2.npz sha256 9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf
Trials: 1 fixed rule x 30 seeds x 3 costs + fixed descriptive splits (7 adjacent bands, thirds).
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
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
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
def preopen_cand(t):
    return np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
def signals_w4(t0, t1):
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = preopen_cand(t)
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def finish_w4(tl, cost):
    taken = []; free2 = -1
    for tr in tl:
        en, x, i = tr
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=int(i), entry=days[en],
                          r=float(C[x, i]/O[en, i]-1), f=float(f), cost=float(cost),
                          yr=int(days[en][:4])))
        free2 = x+1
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
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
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
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                max_drawdown_median_seed=round(float(mdd), 4),
                seg_21_23=seg_prod({2021, 2022, 2023}), seg_24_26=seg_prod({2024, 2025, 2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021, 2027)})

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]
sig = signals_w4(t0, t1)
print("SIGNALS_W4", sum(len(v) for v in sig.values()), "days", len(sig), "(299: 247 / 186)")

# all preopen candidates with open ratio + event return (for band partitions)
ev_all = []
for t in range(max(t0, 2), t1):
    cand = preopen_cand(t)
    for i in cand:
        if not np.isfinite(O[t, i]): continue
        x = exit_day(t, int(i), 1)
        if x and x > t:
            ev_all.append(dict(en=t, entry=days[t], yr=int(days[t][:4]), mon=days[t][:7],
                               q=f"{days[t][:4]}Q{(int(days[t][5:7])-1)//3+1}", i=int(i),
                               op=float(O[t, i]/Cf[t-1, i]),
                               r=float(C[x, i]/O[t, i]-1),
                               ew_hold=float(np.prod(1+ew_r[t:x+1])-1)))
alldf = pd.DataFrame(ev_all); alldf["net"] = alldf.r - 0.005
df = alldf[(alldf.op >= 0.96) & (alldf.op <= 0.97)].copy()
df["band"] = (df.op - 0.96) / 0.01
print("PREOPEN_EVENTS executable", len(alldf), "W4_EVENTS", len(df))
ev_r = df.r.to_numpy()
print("EVENT_W4", json.dumps(dict(n=len(df), mean=round(float(ev_r.mean()), 4),
      median=round(float(np.median(ev_r)), 4), win=round(float((ev_r > 0).mean()), 3),
      t=round(float(ev_r.mean()/(ev_r.std(ddof=1)/np.sqrt(len(ev_r)))), 2))))

runs_w4 = {}
for c in COSTS:
    runs_w4[c] = run_w4(sig, c, t0, t1)
    print(f"BASE_W4 cost {c}", json.dumps(summarize_w4(runs_w4[c])), "(299 med 5.3617/3.7996/1.9034)", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])), 4), "(299: 1.3009)")
# random control + weekly t (299口径, for P2 completeness)
pool = {}
for t in range(1, T):
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
def random_w4(cost=0.005):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(1000+sd); tl = []; free = t0
        for en in sorted(sig):
            if en < t0 or en >= t1 or en < free: continue
            idx = [i for i in pool.get(en, []) if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
    return runs
rr_w4 = random_w4()
print("RANDOM_W4 0.5", json.dumps(summarize_w4(rr_w4)))
def wk_log(trades):
    out = {}
    for t in trades:
        y, m, dd = map(int, t["entry"].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0)+math.log(max(1e-12, 1+t["f"]*(t["r"]-t["cost"])))
    return out
def med_run(runs):
    terms = np.array([r["terminal"] for r in runs])
    return runs[int(np.argsort(terms)[len(terms)//2])]
A = wk_log(med_run(runs_w4[0.005])["trades"]); B = wk_log(med_run(rr_w4)["trades"]); E = {}
for t in range(t0, t1):
    y, m, dd = map(int, days[t].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0)+math.log1p(ew_r[t])
for label, other in [("vs_random", B), ("vs_EW", E)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"WEEKLY_T_W4 {label}", json.dumps(dict(weeks=len(ks),
          mean_diff=round(float(diff.mean()), 4),
          t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))

def gstat(g):
    if len(g) == 0: return dict(n=0)
    return dict(n=int(len(g)), gross_mean=round(float(g.r.mean()), 4),
                net_mean_05=round(float(g.net.mean()), 4),
                net_mean_025=round(float(g.r.mean()-0.0025), 4),
                net_mean_10=round(float(g.r.mean()-0.01), 4),
                median_gross=round(float(g.r.median()), 4),
                win_gross=round(float((g.r > 0).mean()), 3),
                win_net05=round(float((g.net > 0).mean()), 3),
                ew_hold_mean=round(float(g.ew_hold.mean()), 4),
                excess_net=round(float((g.net-g.ew_hold).mean()), 4))

# ---- 1. yearly funnel + standalone portfolio factor (3 costs) + event stats ----
print("\n== YEARLY FUNNEL / STANDALONE / EVENT ==")
cum = 1.0; parts = {}
for y in range(2021, 2027):
    ys = [t for t in range(T) if days[t][:4] == str(y)]
    s_y, e_y = ys[0], min(ys[-1]+1, t1)
    ydays = [t for t in range(t0, t1) if days[t][:4] == str(y)]
    pre = sum(len(preopen_cand(t)) for t in ydays if t >= 2)
    g = df[df.yr == y]; ga = alldf[alldf.yr == y]
    standalone = {}
    for c in COSTS:
        sy = summarize_w4(run_w4(signals_w4(s_y, e_y), c, s_y, e_y))
        standalone[str(c)] = dict(median=sy["terminal_median"], p10=sy["terminal_p10"],
                                  p90=sy["terminal_p90"], trades_med=sy["n_trades_median"],
                                  mdd_medseed=sy["max_drawdown_median_seed"])
    parts[y] = standalone["0.005"]["median"]; cum *= parts[y]
    ew_year = round(float(np.prod(1+ew_r[s_y:e_y])), 4)
    print(f"YEAR {y}", json.dumps(dict(
        trading_days=len(ydays), preopen_pool=int(pre),
        preopen_per_100d=round(pre/len(ydays)*100, 2),
        preopen_executable_events=int(len(ga)),
        signals=int(len(g)), signal_days=int(g.en.nunique()),
        sig_per_100d=round(len(g)/len(ydays)*100, 2),
        conversion=round(len(g)/pre, 4) if pre else None,
        share_of_preopen_exec=round(len(g)/len(ga), 4) if len(ga) else None,
        standalone=standalone, ew_year_nocost=ew_year, **gstat(g))))
print("ROLLING_W4 yearly standalone 0.5% medians", json.dumps(parts),
      "cum_product_of_medians", round(cum, 4), "(299 cum 4.1176)")

# ---- 2. adjacent open bands by year (fixed partition, descriptive) ----
print("\n== ADJACENT BANDS x YEAR (net_mean_05 / n) ==")
bands = [("<0.94", -9, 0.94, False), ("0.94-0.95", 0.94, 0.95, False),
         ("0.95-0.96", 0.95, 0.96, False), ("0.96-0.97 W4", 0.96, 0.97, True),
         ("0.97-0.98", 0.97, 0.98, False), ("0.98-0.99", 0.98, 0.99, False),
         ("0.99-1.01", 0.99, 1.01, False), (">1.01", 1.01, 9, False)]
def band_sel(lo, hi, incl_hi):
    if incl_hi: return alldf[(alldf.op >= lo) & (alldf.op <= hi)]
    if lo == 0.97: return alldf[(alldf.op > lo) & (alldf.op < hi)]  # avoid double-count 0.97
    return alldf[(alldf.op >= lo) & (alldf.op < hi)]
for lab, lo, hi, incl in bands:
    sel = band_sel(lo, hi, incl)
    row = {}
    for y in range(2021, 2027):
        g = sel[sel.yr == y]
        row[str(y)] = dict(n=int(len(g)), net=round(float(g.net.mean()), 4) if len(g) else None,
                           win_net=round(float((g.net > 0).mean()), 3) if len(g) else None)
    hist = sel[sel.yr <= 2023]; late = sel[sel.yr >= 2024]; y26 = sel[sel.yr == 2026]
    print(f"BAND {lab}", json.dumps(dict(by_year=row,
          all=gstat(sel), y21_23=gstat(hist), y24_26=gstat(late), y2026=gstat(y26))))

# ---- 3. within-W4 band thirds by year ----
print("\n== W4 BAND THIRDS x YEAR ==")
for lab, lo, hi in [("low[0.960,0.9633)", 0, 1/3), ("mid[0.9633,0.9667)", 1/3, 2/3),
                    ("high[0.9667,0.970]", 2/3, 1.0001)]:
    sel = df[(df.band >= lo) & (df.band < hi)]
    row = {}
    for y in range(2021, 2027):
        g = sel[sel.yr == y]
        row[str(y)] = dict(n=int(len(g)), net=round(float(g.net.mean()), 4) if len(g) else None)
    print(f"THIRD {lab}", json.dumps(dict(by_year=row, all=gstat(sel),
          y21_23=gstat(sel[sel.yr <= 2023]), y24_26=gstat(sel[sel.yr >= 2024]),
          y2026=gstat(sel[sel.yr == 2026]))))

# ---- 4. decay persistence tests ----
print("\n== DECAY TESTS ==")
yr_agg = df.groupby("yr").agg(n=("r", "size"), net=("net", "mean"), excess=("ew_hold", "mean"))
yr_agg["excess"] = yr_agg.net - yr_agg.excess
print("YEARLY_AGG", json.dumps({str(int(k)): dict(n=int(v.n), net=round(float(v.net), 4),
      excess=round(float(v.excess), 4)) for k, v in yr_agg.iterrows()}))
for col in ["net", "excess"]:
    print(f"TREND year_vs_{col} pearson={yr_agg.index.to_series().corr(yr_agg[col]):.3f} "
          f"spearman={yr_agg.index.to_series().corr(yr_agg[col], method='spearman'):.3f} (6 pts descriptive)")
# event-level OLS net ~ calendar year (same-day correlated, t optimistic)
x = df.yr.to_numpy(float); yv = df.net.to_numpy(float)
sl = stats.linregress(x, yv)
print(f"EVENT_OLS net~year slope_per_year={sl.slope:.4f} r={sl.rvalue:.3f} p={sl.pvalue:.4f} n={len(df)} (t optimistic)")
xe = (df.net-df.ew_hold).to_numpy(float); sl2 = stats.linregress(x, xe)
print(f"EVENT_OLS excess~year slope_per_year={sl2.slope:.4f} r={sl2.rvalue:.3f} p={sl2.pvalue:.4f}")
for lab, a, b in [("21-23 vs 24-26", df[df.yr <= 2023], df[df.yr >= 2024]),
                  ("21-25 vs 2026", df[df.yr <= 2025], df[df.yr == 2026]),
                  ("21-23 vs 2026", df[df.yr <= 2023], df[df.yr == 2026])]:
    tt = stats.ttest_ind(b.net, a.net, equal_var=False)
    print(f"SPLIT {lab} early", json.dumps(gstat(a)), "late", json.dumps(gstat(b)),
          f"diff_net={b.net.mean()-a.net.mean():.4f} welch_t={tt.statistic:.2f} p={tt.pvalue:.3f}")
# halves / quarters recent
for lab, g in [("2026H1", df[(df.yr == 2026) & (df.mon <= "2026-06")]),
               ("2026H2(7-11)", df[(df.yr == 2026) & (df.mon >= "2026-07")]),
               ("2025H2", df[(df.yr == 2025) & (df.mon >= "2025-07")]),
               ("2024-25", df[df.yr.isin([2024, 2025])])]:
    print(f"HALF {lab}", json.dumps(gstat(g)), "signal_days", int(g.en.nunique()))
print("QUARTERS 2024-2026:")
for q in sorted(df[df.yr >= 2024].q.unique()):
    g = df[df.q == q]
    print(f"  {q}", json.dumps(gstat(g)), "signal_days", int(g.en.nunique()))
# rolling 12-month event net ending each Dec / Nov-2026
print("ROLL12M event net (entry in window):")
for end in ["2021-12", "2022-12", "2023-12", "2024-12", "2025-12", "2026-11"]:
    ey, em = int(end[:4]), int(end[5:7])
    start = f"{ey-1}-{em+1:02d}" if em < 12 else f"{ey}-01"
    g = df[(df.mon >= start) & (df.mon <= end)]
    print(f"  {start}..{end}", json.dumps(gstat(g)))
# candidate supply trend
sup = []
for y in range(2021, 2027):
    ydays = [t for t in range(t0, t1) if days[t][:4] == str(y)]
    pre = sum(len(preopen_cand(t)) for t in ydays if t >= 2)
    sup.append((y, pre/len(ydays)*100, len(df[df.yr == y])/len(ydays)*100,
                len(df[df.yr == y])/pre if pre else 0))
print("SUPPLY_TREND (year, preopen/100d, sig/100d, conversion)",
      json.dumps([(a, round(b, 2), round(c, 2), round(dv, 4)) for a, b, c, dv in sup]))
print("TRIALS: no parameter search; 1 fixed rule x 30 seeds x 3 costs + fixed descriptive "
      "partitions (8 adjacent bands, W4 thirds, halves/quarters); adjacent bands are diagnostics, not candidate rules")
print("DONE 327")
