#!/usr/bin/env python3
"""299: W4 2026 failure diagnosis - crowding vs effect decay. No parameter search.
W4 engine verbatim from helper-291 (itself 241 baseline): main board, point-in-time isST,
t-1 limit-up (>=9.5%) & t-2 not, rp60<=0.5, price>=3; t open 0.96-0.97 of prev close buy;
exit en+1 close (limit-down/missing extend). T+1 executable. Costs 0.25/0.5/1%.
Diagnostics: yearly signals vs event net mean; 2026 monthly density vs return;
same-day multi- vs single-signal; feature drift (rp60 / open-band position / turnover);
supply decomposition (pre-open candidate pool vs low-open conversion); density-return
relation in history (monthly corr, high-density months) as crowding falsification test.
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter, defaultdict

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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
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
# turnover: amt = close*volume (panel units); amt20 20d mean; amt_pct within main non-ST >=3 that day
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
cs = np.cumsum(AMT, 0); amt20 = cs.copy(); amt20[20:] = cs[20:]-cs[:-20]; amt20 /= 20
amt_pct = np.full_like(C, np.nan)
elig_amt = traded & main & (~ISST) & (Cf >= 3) & (amt20 > 0)
for t in range(T):
    idx = np.where(elig_amt[t])[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(amt20[t, idx])); amt_pct[t, idx] = (o+0.5)/len(idx)
# main EW benchmark (291 W4口径)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0

COSTS = (0.0025, 0.005, 0.01)
CAPITAL = 10000.0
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
print("SIGNALS_W4", sum(len(v) for v in sig.values()), "days", len(sig), "(291: 247 / 186)")
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i, 1)
        if x and x > en and np.isfinite(O[en, i]):
            ev.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), mon=days[en][:7], i=int(i),
                           r=float(C[x, i]/O[en, i]-1), nday=len(idxs),
                           rp60=float(rp60[en-1, i]), op=float(O[en, i]/Cf[en-1, i]),
                           amt20=float(amt20[en-1, i]), amt_pct=float(amt_pct[en-1, i]),
                           amt_lu=float(AMT[en-1, i]), price=float(Cf[en-1, i]),
                           ew_hold=float(np.prod(1+ew_r[en:x+1])-1)))
ev_r = np.array([e["r"] for e in ev])
print("EVENT_W4", json.dumps(dict(n=len(ev), mean=round(float(ev_r.mean()), 4),
      median=round(float(np.median(ev_r)), 4), win=round(float((ev_r > 0).mean()), 3),
      t=round(float(ev_r.mean()/(ev_r.std(ddof=1)/np.sqrt(len(ev_r)))), 2))))
runs_w4 = {}
for c in COSTS:
    runs_w4[c] = run_w4(sig, c, t0, t1)
    print(f"BASE_W4 cost {c}", json.dumps(summarize_w4(runs_w4[c])),
          "(291 med 5.3617/3.7996/1.9034)", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])), 4), "(291: 1.3009)")
# random control (291 pool口径) + weekly t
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
A = wk_log(med_run(runs_w4[0.005])["trades"]); B = wk_log(med_run(rr_w4)["trades"])
E = {}
for t in range(t0, t1):
    y, m, dd = map(int, days[t].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0)+math.log1p(ew_r[t])
for label, other in [("vs_random", B), ("vs_EW", E)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"WEEKLY_T_W4 {label}", json.dumps(dict(weeks=len(ks),
          mean_diff=round(float(diff.mean()), 4),
          t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))
cum = 1.0; parts = {}
for y in range(2021, 2027):
    ys = [t for t in range(T) if days[t][:4] == str(y)]
    s_y, e_y = ys[0], min(ys[-1]+1, t1)
    sy = summarize_w4(run_w4(signals_w4(s_y, e_y), 0.005, s_y, e_y))
    parts[y] = sy["terminal_median"]; cum *= sy["terminal_median"]
print("ROLLING_W4 fixed-param yearly standalone 0.5% medians", json.dumps(parts),
      "cum_product_of_medians", round(cum, 4))

df = pd.DataFrame(ev); df["net"] = df.r-0.005; df["band"] = (df.op-0.96)/0.01
def gstat(g):
    return dict(n=int(len(g)), gross_mean=round(float(g.r.mean()), 4),
                net_mean_05=round(float(g.net.mean()), 4),
                net_mean_025=round(float(g.r.mean()-0.0025), 4),
                net_mean_10=round(float(g.r.mean()-0.01), 4),
                median_gross=round(float(g.r.median()), 4),
                win_gross=round(float((g.r > 0).mean()), 3),
                win_net05=round(float((g.net > 0).mean()), 3))

# ---- 1. yearly signals vs event net mean + supply decomposition ----
print("\n== YEARLY: signals / density / event mean / supply ==")
for y in range(2021, 2027):
    g = df[df.yr == y]
    ydays = [t for t in range(t0, t1) if days[t][:4] == str(y)]
    pre = sum(len(preopen_cand(t)) for t in ydays if t >= 2)
    lu_prev = sum(int((LU[t-1] & main & ~ISST[t-1] & (Cf[t-1] >= 3)).sum()) for t in ydays if t >= 2)
    sigdays = int(g.en.nunique())
    print(f"YEAR {y}", json.dumps(dict(trading_days=len(ydays), signals=int(len(g)),
          signal_days=sigdays, sig_per_100d=round(len(g)/len(ydays)*100, 2),
          sig_per_sigday=round(len(g)/max(sigdays, 1), 3),
          preopen_pool=int(pre), preopen_per_100d=round(pre/len(ydays)*100, 2),
          conversion=round(len(g)/pre, 4) if pre else None,
          lu_main_prevday_total=int(lu_prev), lu_per_day=round(lu_prev/len(ydays), 2),
          **gstat(g))))
h = df[df.yr <= 2025]; c26 = df[df.yr == 2026]
print("HIST2021-25", json.dumps(gstat(h)), "sig_per_year", round(len(h)/5, 2))
print("Y2026", json.dumps(gstat(c26)))
# correlation yearly (6 pts, descriptive only)
yr_agg = df.groupby("yr").agg(n=("r", "size"), net=("net", "mean"))
print("YEARLY_CORR n_vs_netmean pearson", round(float(yr_agg.n.corr(yr_agg.net)), 3),
      "spearman", round(float(yr_agg.n.corr(yr_agg.net, method="spearman")), 3), "(6 pts, descriptive)")

# ---- 2. monthly density vs return: 2026 + history relation ----
print("\n== MONTHLY 2026 ==")
months_all = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13)
              if not (y == 2026 and m == 12)]
mrows = []
for mon in months_all:
    g = df[df.mon == mon]
    mdays = [t for t in range(t0, t1) if days[t][:7] == mon]
    mrows.append(dict(mon=mon, yr=int(mon[:4]), trading_days=len(mdays), n=int(len(g)),
                      sigdays=int(g.en.nunique()) if len(g) else 0,
                      net_mean=float(g.net.mean()) if len(g) else np.nan,
                      gross_mean=float(g.r.mean()) if len(g) else np.nan))
    if mon >= "2026-01":
        print(f"MON26 {mon}", json.dumps(dict(trading_days=len(mdays), signals=int(len(g)),
              signal_days=int(g.en.nunique()) if len(g) else 0,
              sig_per_100d=round(len(g)/len(mdays)*100, 2),
              **(gstat(g) if len(g) else {}))))
mdf = pd.DataFrame(mrows)
hm = mdf[(mdf.yr <= 2025) & (mdf.n > 0)]
print("HIST_MONTHLY n_signals dist", json.dumps(dict(
      months=int(len(hm)), mean=round(float(hm.n.mean()), 2), median=float(hm.n.median()),
      p90=float(hm.n.quantile(0.9)), max=int(hm.n.max()),
      months_ge10=int((hm.n >= 10).sum()), months_ge15=int((hm.n >= 15).sum()))))
print("HIST_MONTHLY corr signals_vs_netmean pearson", round(float(hm.n.corr(hm.net_mean)), 3),
      "spearman", round(float(hm.n.corr(hm.net_mean, method="spearman")), 3), f"n_months={len(hm)}")
m26 = mdf[mdf.yr == 2026]
print("M26 corr signals_vs_netmean pearson", round(float(m26.n.corr(m26.net_mean)), 3),
      "spearman", round(float(m26.n.corr(m26.net_mean, method="spearman")), 3), "(11 pts)")
for lo, hi, lab in [(1, 2, "1-2"), (3, 5, "3-5"), (6, 9, "6-9"), (10, 999, ">=10")]:
    sel = hm[(hm.n >= lo) & (hm.n <= hi)]
    evs = df[(df.yr <= 2025) & df.mon.isin(sel.mon)]
    print(f"HIST_DENSITY_BIN {lab} months={len(sel)} events={len(evs)}",
          json.dumps(gstat(evs)) if len(evs) else "no events")
# densest historical months individually (crowding falsification: did density kill it before?)
print("HIST_DENSEST_MONTHS top8 by signals:")
for _, row in hm.sort_values("n", ascending=False).head(8).iterrows():
    g = df[df.mon == row.mon]
    print(f"  {row.mon} signals={int(row.n)}", json.dumps(gstat(g)))
# rolling 3-month density vs net (history)
mdf2 = mdf.copy(); mdf2["n3"] = mdf2.n.rolling(3).sum()
mdf2["net3"] = [df[df.mon.isin(mdf2.mon[max(0, i-2):i+1])].net.mean() if mdf2.n3.iloc[i] > 0 else np.nan
                for i in range(len(mdf2))]
hh3 = mdf2[(mdf2.yr <= 2025) & mdf2.net3.notna()]
print("HIST_ROLL3M corr density_vs_netmean pearson", round(float(hh3.n3.corr(hh3.net3)), 3),
      "spearman", round(float(hh3.n3.corr(hh3.net3, method="spearman")), 3), f"n={len(hh3)}")
print("M26_ROLL3M", json.dumps({r.mon: dict(n3=int(r.n3), net3=round(float(r.net3), 4))
      for r in mdf2[mdf2.yr == 2026].itertuples() if np.isfinite(r.net3)}))

# ---- 3. same-day multi vs single ----
print("\n== SAME-DAY multiplicity ==")
for lab, sub in [("ALL", df), ("HIST2021-25", h), ("2026", c26)]:
    for k, g in [("single(1)", sub[sub.nday == 1]), ("multi(>=2)", sub[sub.nday >= 2]),
                 ("exactly2", sub[sub.nday == 2]), (">=3", sub[sub.nday >= 3])]:
        if len(g): print(f"MULT {lab} {k} days={int(g.en.nunique())}", json.dumps(gstat(g)))
    s_, m_ = sub[sub.nday == 1].net, sub[sub.nday >= 2].net
    if len(s_) > 2 and len(m_) > 2:
        tt = stats.ttest_ind(m_, s_, equal_var=False)
        print(f"MULT {lab} multi-minus-single net diff={m_.mean()-s_.mean():.4f} welch_t={tt.statistic:.2f} p={tt.pvalue:.3f} (events same-day correlated, t optimistic)")
# day-level (equal weight per signal day) to avoid same-day overweight
day = df.groupby(["en", "entry", "yr", "nday"], as_index=False).agg(net=("net", "mean"), r=("r", "mean"))
for lab, sub in [("ALL", day), ("HIST2021-25", day[day.yr <= 2025]), ("2026", day[day.yr == 2026])]:
    for k, g in [("single", sub[sub.nday == 1]), ("multi", sub[sub.nday >= 2])]:
        if len(g):
            print(f"DAYLEVEL {lab} {k} days={len(g)} net_mean={g.net.mean():.4f} median={g.net.median():.4f} win={(g.net>0).mean():.3f}")
# 2026 share of signals on multi days vs history
for lab, sub in [("HIST", h), ("2026", c26)]:
    print(f"MULT_SHARE {lab} signals_on_multi_days={int((sub.nday>=2).sum())}/{len(sub)} "
          f"({(sub.nday>=2).mean():.3f}) multi_days={int(sub[sub.nday>=2].en.nunique())}/{int(sub.en.nunique())} "
          f"max_same_day={int(sub.nday.max())}")

# ---- 4. feature drift ----
print("\n== FEATURE DRIFT hist vs 2026 (signal-day t-1 features; band=(op-0.96)/0.01 in [0,1]) ==")
for f in ["rp60", "op", "band", "amt_pct", "price"]:
    a, b = h[f].dropna(), c26[f].dropna()
    ks = stats.ks_2samp(a, b)
    print(f"FEAT {f} hist mean={a.mean():.4f} med={a.median():.4f} p25={a.quantile(.25):.4f} p75={a.quantile(.75):.4f} | "
          f"2026 mean={b.mean():.4f} med={b.median():.4f} p25={b.quantile(.25):.4f} p75={b.quantile(.75):.4f} | "
          f"diff_mean={b.mean()-a.mean():.4f} std_diff={(b.mean()-a.mean())/a.std():.3f} ks={ks.statistic:.3f} ks_p={ks.pvalue:.3f}")
for f in ["amt20", "amt_lu"]:
    a, b = h[f], c26[f]
    print(f"FEAT {f} hist med={a.median():.3e} mean={a.mean():.3e} | 2026 med={b.median():.3e} mean={b.mean():.3e} "
          f"| med_ratio={b.median()/a.median():.3f} (raw panel units, nominal drift not deflated)")
# feature-bucket returns: did 2026 fail only in drifted region?
print("\n== FEATURE BUCKETS net_mean (hist | 2026) ==")
buckets = [("rp60", [(0, 0.2), (0.2, 0.35), (0.35, 0.5001)]),
           ("band", [(0, 1/3), (1/3, 2/3), (2/3, 1.0001)]),
           ("amt_pct", [(0, 1/3), (1/3, 2/3), (2/3, 1.0001)])]
for f, cuts in buckets:
    for lo, hi in cuts:
        ga = h[(h[f] >= lo) & (h[f] < hi)]; gb = c26[(c26[f] >= lo) & (c26[f] < hi)]
        print(f"BUCKET {f} [{lo:.3f},{hi:.3f}) hist n={len(ga)} share={len(ga)/len(h):.3f} net={ga.net.mean():.4f} win={(ga.net>0).mean():.3f} | "
              f"2026 n={len(gb)} share={len(gb)/len(c26):.3f} net={gb.net.mean() if len(gb) else float('nan'):.4f} "
              f"win={(gb.net>0).mean() if len(gb) else float('nan'):.3f}")
# reweight 2026 to hist feature mix (one feature at a time): composition-adjusted net
for f, cuts in buckets:
    adj = 0.0; ok = True
    for lo, hi in cuts:
        ga = h[(h[f] >= lo) & (h[f] < hi)]; gb = c26[(c26[f] >= lo) & (c26[f] < hi)]
        if len(gb) == 0: ok = False; break
        adj += (len(ga)/len(h))*gb.net.mean()
    print(f"REWEIGHT {f} 2026 net at hist mix={adj:.4f} vs actual 2026 net={c26.net.mean():.4f} hist net={h.net.mean():.4f} ok={ok}")

# ---- 5. market regime context on signal holding windows ----
print("\n== REGIME: main EW over holding window (en..exit) ==")
for lab, sub in [("HIST", h), ("2026", c26)]:
    print(f"EW_HOLD {lab} mean={sub.ew_hold.mean():.4f} med={sub.ew_hold.median():.4f} "
          f"excess_net_mean={(sub.net-sub.ew_hold).mean():.4f} excess_win={((sub.net-sub.ew_hold)>0).mean():.3f}")
for y in range(2021, 2027):
    g = df[df.yr == y]
    print(f"EW_HOLD {y} mean={g.ew_hold.mean():.4f} excess_net={(g.net-g.ew_hold).mean():.4f}")
# counterfactual: cap signals - if only single-signal days traded in 2026 / density cap per month (descriptive, not a rule)
print("\n== COUNTERFACTUAL descriptive (not proposed rules) ==")
print("2026 single-days only", json.dumps(gstat(c26[c26.nday == 1])))
print("2026 multi-days only", json.dumps(gstat(c26[c26.nday >= 2])))
print("2026 first-signal-per-day (event mean of day means) net=",
      round(float(day[day.yr == 2026].net.mean()), 4), "days", int((day.yr == 2026).sum()))
print("HIST day-mean net=", round(float(day[day.yr <= 2025].net.mean()), 4),
      "days", int((day.yr <= 2025).sum()))
print("TRIALS: no parameter search; 1 fixed rule x 30 seeds x 3 costs + descriptive crowding diagnostics; buckets fixed thirds")
print("DONE 299")
