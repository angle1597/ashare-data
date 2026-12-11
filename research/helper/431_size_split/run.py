#!/usr/bin/env python3
"""431: W4 split by float-cap-proxy tercile and by entry-price tercile.

W4 engine verbatim item 359/380 (anchor): t-1 limit-up (>=9.5%), t-2 not LU,
rp60<=0.5, main board, PIT non-ST at t-1, prev close>=3, entry t open with
open/prevclose in [0.96,0.97], exit close en+1 (defer missing/limit-down),
single stock 10000 yuan, 100-share lot, sequential (free=exit+1), pick
uniformly among that day's candidates; entry t<2026-11-30. Anchor check:
baseline integers seed=359001, 10000 draws, must reproduce 359/380 median
3.6649 @0.5%. Cell arms: candidate list per entry day filtered to the cell;
a day with no candidate in the cell is skipped (free unchanged). All arms
share one uniform stream per entry day (common random numbers, seed=431001).

SPLITS FROZEN BEFORE RUNNING (6 primary cells):
 CAP_T1/T2/T3: true float cap UNVERIFIED; proxy fcap~=amt/(turn/100) on
  signal day t-1 (351/373/380 method). PIT percentile cap_pct within
  signal-day universe (main & valid & PIT non-ST & close>=3 & cap_ok);
  terciles cap_pct<=1/3, (1/3,2/3], >2/3. No future quantiles.
 PRICE_T1/T2/T3: entry price = open O[t]; PIT cross-sectional percentile
  price_pct within entry-day universe (main & finite open>0 & valid[t-1]
  & PIT non-ST[t-1] & prev close>=3); terciles <=1/3,(1/3,2/3],>2/3.
  Open prices are known at the 09:25 auction / entry instant, NOT pre-open;
  labelled as such. Sensitivity (event layer only, exploratory, labelled
  separately): expanding-window price tercile from strictly prior W4
  signal entry prices (>=30 prior signals else unassigned), and
  full-sample descriptive price tercile (in-sample thresholds, NOT
  tradable). Cross cap x price 3x3 event layer descriptive only.
Primary family = 6 cell event net(0.5%) mean tests, Bonferroni alpha
0.05/6. Arms x 3 costs, segments, yearly, pairwise, cross cells counted
as exploratory trials in output. Universe main board incl delisted,
PIT isST daily, T+1 executable. Costs 0.25/0.5/1% round-trip.
npz loaded allow_pickle=False; no .pkl read. Paper only, no orders."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/turn_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} "
          f"bytes={os.path.getsize(f)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
tu = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
assert list(tu["days"]) == days and list(tu["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
TURN = tu["turn"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003")
                 for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (t<2026-11-30 as 359) days={e0-s0+1} "
      f"isST_stockdays_main_window={int((ISST[s0:e0] & main).sum())}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
ew_r[0] = 0.0

# cap proxy + PIT percentile on signal day (380 verbatim)
cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
with np.errstate(invalid="ignore", divide="ignore"):
    FCAP = np.where(cap_ok, AMT_BS/(TURN/100.0), np.nan)
cap_univ = main & valid & ~ISST & (Cf >= 3) & cap_ok
cap_pct = np.full_like(C, np.nan)
for t in range(T):
    idx = np.where(cap_univ[t])[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(np.log(FCAP[t, idx])))
    cap_pct[t, idx] = (o + 0.5)/len(idx)
print("CAP_PROXY true_float_cap=UNVERIFIED formula=amt/(turn/100) signal_day=t-1 "
      "pct_universe=main&valid&PITnonST&close>=3&cap_ok (PIT, no future quantiles)")

# entry-price PIT cross-sectional percentile on entry day t (open known at entry)
price_pct = np.full_like(C, np.nan)
for t in range(1, T):
    univ = main & np.isfinite(O[t]) & (O[t] > 0) & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    idx = np.where(univ)[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(np.log(O[t, idx])))
    price_pct[t, idx] = (o + 0.5)/len(idx)
print("PRICE entry_price=open[t] pct_universe=main&finite_open>0&valid[t-1]&PITnonST[t-1]"
      "&prevclose>=3 (PIT at entry instant/auction, NOT pre-open)")

# W4 signals + funnel
sig = {}; stage = dict(lu_fresh=0, elig=0, rp60=0, band=0)
for t in range(2, T):
    if t < s0 or t >= e0: continue
    a = LU[t-1] & ~LU[t-2]
    stage["lu_fresh"] += int((a & main).sum())
    b = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stage["elig"] += int(b.sum())
    cand = np.where(b & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    stage["rp60"] += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        stage["band"] += len(keep)
        if len(keep): sig[t] = keep.astype(int)
all_days = sorted(sig)
nsig = sum(len(v) for v in sig.values())
print(f"FUNNEL main_LU_fresh={stage['lu_fresh']} after_PITnonST_valid_ge3={stage['elig']} "
      f"after_rp60le0.5={stage['rp60']} after_lowopen_band[0.96,0.97]={stage['band']} "
      f"entry_days={len(sig)} cand_per_day_mean={nsig/len(sig):.3f}")

def terc(p):
    if not np.isfinite(p): return 0
    return 1 if p <= 1/3 else (2 if p <= 2/3 else 3)

sig_sym = np.concatenate([sig[t] for t in all_days])
sig_day = np.concatenate([np.full(len(sig[t]), t) for t in all_days])
cap_p = cap_pct[sig_day-1, sig_sym]; price_p = price_pct[sig_day, sig_sym]
entry_px = O[sig_day, sig_sym]
print(f"COVERAGE W4_signals={nsig} cap_pct_finite={int(np.isfinite(cap_p).sum())} "
      f"price_pct_finite={int(np.isfinite(price_p).sum())}")
print(f"CAP_PCT signals p10={np.nanpercentile(cap_p,10):.4f} med={np.nanmedian(cap_p):.4f} "
      f"p90={np.nanpercentile(cap_p,90):.4f} fcap_proxy_med={np.nanmedian(FCAP[sig_day-1,sig_sym]):.3g}")
print(f"PRICE_PCT signals p10={np.nanpercentile(price_p,10):.4f} med={np.nanmedian(price_p):.4f} "
      f"p90={np.nanpercentile(price_p,90):.4f} entry_px p10={np.percentile(entry_px,10):.2f} "
      f"med={np.median(entry_px):.2f} p90={np.percentile(entry_px,90):.2f}")
m = np.isfinite(cap_p) & np.isfinite(price_p)
print(f"CORR cap_pct_vs_price_pct pearson={np.corrcoef(cap_p[m],price_p[m])[0,1]:.4f} "
      f"spearman={stats.spearmanr(cap_p[m],price_p[m]).statistic:.4f} n={int(m.sum())}")

def prep(cand_by_day):
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en+1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) |
                             (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any(): break
            x = np.where(bad, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T-1)
        r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0)
        p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0),
                      (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out

def filt(fn):
    out = {}
    for t in all_days:
        idx = sig[t]
        keep = np.array([fn(t, i) for i in idx], dtype=bool)
        if keep.any(): out[t] = idx[keep]
    return out

ARMS = [("BASE", sig)] + \
    [(f"CAP_T{k}", filt(lambda t, i, k=k: terc(cap_pct[t-1, i]) == k)) for k in (1, 2, 3)] + \
    [(f"PRICE_T{k}", filt(lambda t, i, k=k: terc(price_pct[t, i]) == k)) for k in (1, 2, 3)]
CELLS = [n for n, _ in ARMS[1:]]
for name, cand in ARMS:
    n = sum(len(v) for v in cand.values())
    print(f"ARM_CAND {name}: signals={n} share_of_W4={n/nsig:.4f} entry_days={len(cand)}/{len(all_days)}")
print(f"TRIALS primary_family=6 cell event net05 mean tests Bonferroni_alpha={0.05/6:.5f}; "
      f"arms={len(ARMS)}xcosts=3={len(ARMS)*3} cells + segments(6x2) + yearly + pairwise(6) "
      f"+ cross9 + expanding/fullsample price sensitivities = exploratory; "
      f"W4 rule itself full-sample chosen, cross-helper search not corrected")

wk_key = {}
for t in range(s0, e0+1):
    y, mo, dd = map(int, days[t].split("-"))
    wk_key[t] = date(y, mo, dd).isocalendar()[:2]
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0+1):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1+ew_r[s0:e0+1]))
ew_eq = np.cumprod(1+ew_r[s0:e0+1])
print(f"BENCH main-board EW (359 def) terminal={ew_term:.4f} "
      f"mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")

PREP = {name: prep(cand) for name, cand in ARMS}
CAND = {name: cand for name, cand in ARMS}

def simulate(name, entry_days, seed=431001, want_weekly=False, want_yearly=False,
             anchor_integers=False):
    rng = np.random.default_rng(seed); n = NSIM
    free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if want_weekly else None
    yr_log = np.zeros((n, 6)) if want_yearly else None
    for en in all_days:
        u = rng.random(n) if not anchor_integers else None
        if en not in entry_days or en not in CAND[name]:
            continue
        idx = CAND[name][en]
        x, r, f, ok = PREP[name][en]
        j = rng.integers(len(idx), size=n) if anchor_integers else \
            np.minimum((u*len(idx)).astype(int), len(idx)-1)
        active = (en >= free) & ok[j]
        if not active.any(): continue
        free = np.where(active, x[j]+1, free)
        rec = active & (f[j] > 0)
        if rec.any():
            fac = 1 + f[j][:, None]*(r[j][:, None]-COSTS[None, :])
            fac = np.where(rec[:, None], fac, 1.0)
            logterm += np.log(fac); eq *= fac
            peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
            ntr += rec
            if want_weekly: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yearly: yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, wk=wk,
                yr=np.exp(yr_log) if want_yearly else None)

anch = simulate("BASE", set(all_days), seed=359001, anchor_integers=True)
print(f"ANCHOR359 baseline integers seed=359001 nsim={NSIM} ntr_med={np.median(anch['ntr']):.0f} " +
      " ".join(f"fin{CLAB[ci]}med={np.median(anch['term'][:,ci]):.4f}" for ci in range(3)) +
      f" MDDmed05={np.median(anch['mdd'][:,1]):.4f} (359/380 cited: 5.1714/3.6649/1.8365, MDD05=-0.3309, ntr=150)")

res = {}
for name, cand in ARMS:
    res[name] = simulate(name, set(all_days), want_weekly=True, want_yearly=True)
    o = res[name]
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} "
          f"ntr_p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        v = o["term"][:, ci]
        print(f"ARM {name} cost={CLAB[ci]} FIN med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.4f} "
              f"share>2={np.mean(v>2):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f} "
              f"MDDp10={np.percentile(o['mdd'][:,ci],10):.4f}")
    if name != "BASE":
        b = res["BASE"]["term"][:, 1]; v = o["term"][:, 1]
        print(f"PAIRED {name} vs BASE cost=0.5%: med_ratio={np.median(v)/np.median(b):.4f} "
              f"paired_ratio_med={np.median(v/b):.4f} share_sims_above={np.mean(v>b):.4f} "
              f"ntr_med_diff={np.median(o['ntr'])-np.median(res['BASE']['ntr']):.0f}")

for lab, yset in (("2021-23", {2021, 2022, 2023}), ("2024-26", {2024, 2025, 2026})):
    edays = {t for t in all_days if yrs[t] in yset}
    for name, _ in ARMS:
        o = simulate(name, edays, seed=431101 if lab == "2021-23" else 431201)
        print(f"SEGMENT {lab} {name} entry_days_arm={len([t for t in edays if t in CAND[name]])} "
              f"ntr_med={np.median(o['ntr']):.0f} " +
              " ".join(f"fin{CLAB[ci]}med={np.median(o['term'][:,ci]):.4f}" for ci in range(3)) +
              f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")

for yi, y in enumerate(range(2021, 2027)):
    print(f"YEARLY {y} cost=0.5% " + " ".join(
        f"{name}={np.median(res[name]['yr'][:,yi]):.4f}" for name, _ in ARMS))

for name, _ in ARMS:
    diff = res[name]["wk"] - ew_wk[None, :]
    ts = diff.mean(1)/(diff.std(1, ddof=1)/math.sqrt(len(weeks)))
    med_i = int(np.argsort(res[name]["term"][:, 1])[NSIM//2])
    t_med, p_med = stats.ttest_1samp(diff[med_i], 0)
    print(f"WEEKLY {name} vs EW cost=0.5% weeks={len(weeks)} per-draw t med={np.median(ts):.2f} "
          f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} share_t>1.96={np.mean(ts>1.96):.4f} "
          f"median_terminal_draw t={t_med:.2f} p={p_med:.4f}")
for name in CELLS:
    diff = res[name]["wk"] - res["BASE"]["wk"]
    sd = diff.std(1, ddof=1); sd[sd == 0] = np.nan
    ts = diff.mean(1)/(sd/math.sqrt(len(weeks)))
    print(f"WEEKLY_PAIRED {name} minus BASE cost=0.5%: mean_diff_med={np.median(diff.mean(1)):.5f} "
          f"per-draw t med={np.nanmedian(ts):.2f} p10={np.nanpercentile(ts,10):.2f} "
          f"p90={np.nanpercentile(ts,90):.2f} share_t>1.96={np.nanmean(ts>1.96):.4f} "
          f"share_t<-1.96={np.nanmean(ts<-1.96):.4f}")

# event layer
ev_rows = []
for t in all_days:
    x, r, f, ok = PREP["BASE"][t]
    for k, i in enumerate(sig[t]):
        if ok[k]:
            ev_rows.append(dict(date=days[t], year=yrs[t], sym=syms[i], r=float(r[k]),
                                net05=float(r[k]-0.005), exit=days[x[k]],
                                cap_pct=float(cap_pct[t-1, i]), price_pct=float(price_pct[t, i]),
                                cap_t=terc(cap_pct[t-1, i]), price_t=terc(price_pct[t, i]),
                                fcap=float(FCAP[t-1, i]), px=float(O[t, i]),
                                gap=float(O[t, i]/Cf[t-1, i]-1), rp60=float(rp60[t-1, i]),
                                hold=int(x[k]-t)))
ev = pd.DataFrame(ev_rows)
# expanding-window price tercile: strictly prior entry days' W4 signal prices
exp_t = []
prior = []
by_day_px = {t: [float(O[t, i]) for i in sig[t]] for t in all_days}
row_day = ev.date.tolist()
prior_by_date = {}
acc = []
for t in all_days:
    prior_by_date[days[t]] = list(acc)
    acc.extend(by_day_px[t])
for r in ev.itertuples():
    pr = np.array(prior_by_date[r.date])
    if len(pr) < 30:
        exp_t.append(0)
    else:
        p = (np.sum(pr < r.px) + 0.5*np.sum(pr == r.px))/len(pr)
        exp_t.append(terc(p))
ev["price_exp_t"] = exp_t
q1, q2 = np.quantile(ev.px, [1/3, 2/3])
ev["price_fs_t"] = np.where(ev.px <= q1, 1, np.where(ev.px <= q2, 2, 3))
print(f"PRICE_SENSITIVITY expanding: prior_W4_signals_strictly_prior_days min30 assigned="
      f"{int((ev.price_exp_t>0).sum())}/{len(ev)}; fullsample_descriptive thresholds "
      f"q33={q1:.2f} q67={q2:.2f} (in-sample, NOT tradable)")

def evstat(lab, g):
    if len(g) == 0:
        print(f"EVENT {lab}: n=0"); return
    tstat, pval = (stats.ttest_1samp(g.net05, 0) if len(g) > 1 else (np.nan, np.nan))
    print(f"EVENT {lab}: n={len(g)} share={len(g)/len(ev):.4f} days={g.date.nunique()} "
          f"mean={g.r.mean():.4f} net05_mean={g.net05.mean():.4f} med={g.r.median():.4f} "
          f"win={np.mean(g.r>0):.3f} t_net05={tstat:.2f} p_net05={pval:.4f} "
          f"px_med={g.px.median():.2f} fcap_proxy_med={g.fcap.median():.3g} "
          f"cap_pct_med={g.cap_pct.median():.4f} price_pct_med={g.price_pct.median():.4f}")
    for lab2, m in (("2021-23", g.year <= 2023), ("2024-26", g.year >= 2024)):
        gg = g[m]
        if len(gg) > 1:
            tt, pp = stats.ttest_1samp(gg.net05, 0)
            print(f"EVENT_SEG {lab} {lab2}: n={len(gg)} mean={gg.r.mean():.4f} "
                  f"net05_mean={gg.net05.mean():.4f} med={gg.r.median():.4f} "
                  f"win={np.mean(gg.r>0):.3f} t_net05={tt:.2f} p_net05={pp:.4f}")
        else:
            print(f"EVENT_SEG {lab} {lab2}: n={len(gg)}")
    print(f"EVENT_YEAR {lab}: " + " ".join(
        f"{y}:n{int((g.year==y).sum())}/net{ g[g.year==y].net05.mean():.4f}"
        if (g.year == y).any() else f"{y}:n0" for y in range(2021, 2027)))

print(f"EVENT ALL n={len(ev)} mean={ev.r.mean():.4f} median={ev.r.median():.4f} "
      f"win={np.mean(ev.r>0):.3f} net05_mean={ev.net05.mean():.4f}")
evstat("BASE", ev)
for k in (1, 2, 3):
    evstat(f"CAP_T{k}", ev[ev.cap_t == k])
for k in (1, 2, 3):
    evstat(f"PRICE_T{k}", ev[ev.price_t == k])
for k in (1, 2, 3):
    evstat(f"PRICE_EXP_T{k}", ev[ev.price_exp_t == k])
for k in (1, 2, 3):
    evstat(f"PRICE_FS_T{k}", ev[ev.price_fs_t == k])

for fam, col in (("CAP", "cap_t"), ("PRICE", "price_t")):
    gs = [ev[ev[col] == k].net05 for k in (1, 2, 3)]
    fa = stats.f_oneway(*gs); kw = stats.kruskal(*gs)
    print(f"GROUPTEST {fam} net05 ANOVA F={fa.statistic:.3f} p={fa.pvalue:.4f} "
          f"Kruskal H={kw.statistic:.3f} p={kw.pvalue:.4f}")
    for a, b in ((1, 2), (1, 3), (2, 3)):
        w = stats.ttest_ind(gs[a-1], gs[b-1], equal_var=False)
        print(f"PAIRWISE {fam} T{a}-T{b} net05_diff={gs[a-1].mean()-gs[b-1].mean():.4f} "
              f"Welch t={w.statistic:.2f} p={w.pvalue:.4f} (exploratory, 6 pairwise Bonf alpha={0.05/6:.5f})")
    # monotonic trend: spearman pct vs net05
    pct = ev.cap_pct if fam == "CAP" else ev.price_pct
    sp = stats.spearmanr(pct, ev.net05)
    print(f"TREND {fam} spearman(pct,net05)={sp.statistic:.4f} p={sp.pvalue:.4f}")

print("CROSS cap_t x price_t event net05 (descriptive, thin):")
for a in (1, 2, 3):
    cells = []
    for b in (1, 2, 3):
        g = ev[(ev.cap_t == a) & (ev.price_t == b)]
        cells.append(f"CAP_T{a}xPRICE_T{b}:n={len(g)}/net05={g.net05.mean():.4f}" if len(g)
                     else f"CAP_T{a}xPRICE_T{b}:n=0")
    print("CROSS " + " ".join(cells))

for lab, g in (("BEST10", ev.nlargest(10, "net05")), ("WORST10", ev.nsmallest(10, "net05"))):
    print(lab + " (event layer, net05):")
    for r in g.itertuples():
        print(f" {lab} {r.date} {r.sym} cap_t={r.cap_t} price_t={r.price_t} "
              f"cap_pct={r.cap_pct:.3f} price_pct={r.price_pct:.3f} px={r.px:.2f} "
              f"fcap_proxy={r.fcap:.3g} gap={r.gap:.4f} rp60={r.rp60:.3f} hold={r.hold} "
              f"r={r.r:.4f} net05={r.net05:.4f} exit={r.exit}")
    print(f" {lab}_COMPOSITION cap_t counts={g.cap_t.value_counts().sort_index().to_dict()} "
          f"price_t counts={g.price_t.value_counts().sort_index().to_dict()}")

print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE true float cap UNVERIFIED (amt/turn proxy, PIT percentile); price tercile = entry-open "
      "cross-sectional PIT percentile known at entry instant not pre-open; expanding/full-sample "
      "price splits labelled separately (full-sample descriptive only); single-cell arms do fewer "
      "trades so terminal < BASE does not by itself imply worse per-trade quality; W4 rule "
      "full-sample chosen, no true rolling OOS; auction fill/slippage UNVERIFIED. Paper only.")
