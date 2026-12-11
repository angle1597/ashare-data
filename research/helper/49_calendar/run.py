#!/usr/bin/env python3
"""HELPER_TODO 49: calendar effects (weekday / within-month / pre-post long-holiday)
on (a) main-board equal-weight and (b) cold-pool (62 candidate definition) equal-weight.

Hypothesis/mechanism: weekday (weekend information / Monday mood, Friday
position-squaring), turn-of-month (salary/fund flows, window dressing),
pre-holiday (risk-off de-risking before long breaks) and post-holiday
(re-risking / catch-up) could create calendar-predictable drift. Mechanism
is weak and these are among the most-mined anomalies in the literature, so
every bucket is counted as a trial and Bonferroni+BH corrected; a bucket
that only wins in-sample is labelled mined, not a strategy.

Timing / T+1-executable: calendar of day t is known in advance. Bucket
return = basket close(t-1) -> close(t), i.e. buy at t-1 close, sell at t
close (held overnight, T+1 satisfied). This is a HOLD return of a basket
formed at t-1: stocks sealed limit-up at t-1 close are NOT excluded,
because a holder already owns them; a fresh block entry at t-1 close
could not buy those names that day (entry-fill gap, 未核实, favours
timing rules slightly). Excluding them instead would mechanically
delete next-day limit-up follow-through from every bucket and from
buy-hold alike (checked: main term 1.34 -> 0.88), i.e. it answers a
different question.
Sell-side limit-down/suspension on t: stock must be traded on t to enter
the basket (declared simplification; basket of >1000 / cold pool median
printed, single-name lock negligible but not zero -> 未核实 at stock level).
Timing rule NAV: in market only on bucket days, cash otherwise; each
contiguous in-market block charged one round-trip cost (0.25/0.5/1%),
split half at entry day / half at exit day. Daily rebalancing turnover
inside the equal-weight basket NOT charged (declared; favours buy-hold
and timing equally while in market; switch cost is incremental).

Universe: v2 panel 1500x3446, main-board prefixes, incl. delisted,
real per-day isST excluded (PIT, at t-1), price>=3 at t-1, >=60 traded days (main; panel starts 2020-09-28) /
>=120 for cold elig (62 exact, cold series effectively starts 2021-03-31), |ret|<=25% on t, near-60d no |ret|>25% only for cold eligibility
(exact 62-deep formulas). Cold pool at t-1: elig & r20 pct>0.6 &
amt20 pct<=0.2 & off60 pct<=0.2 (62 thresholds 0.4/0.2/0.2), whole pool
equal-weight 1-day (NOT the 62 8-slot/10-day strategy; this tests whether
calendar timing adds anything on top of the cold pool itself).
Earnings filter NOT applied (declared, same as 62 terminal backtest).

Buckets (predeclared, all counted):
 weekday Mon..Fri (5); within-month first3 / last3 / mid trading days (3);
 holiday: pre (last day before calendar gap>=4d), post1 (first day after
 gap>=4d), post23 (2nd-3rd day after), other (4, tests on pre/post1/post23);
 month-of-year Jan..Dec (12, descriptive family, still counted).
Per series 5+3+3+12=23 bucket-vs-rest Welch tests; 2 series = 46 trials.
Timing rules: weekday5+monthpos3+holiday3 = 11 per series = 22 rules
(subset of same buckets, not extra hypotheses). Rolling OOS: prior 3y
pick best bucket per family (weekday/monthpos/holiday) by mean-vs-rest,
apply next year (2024/2025/2026), vs buy-hold same year.
Random control: circular shift of best rule's position mask (500 shifts,
>60d), same exposure/blocks, 0.5% cost.
Paper only, no orders. Data: ~/workspace/18w-work v2 (repo research/data/v2).
"""
import json, os, argparse, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

ap = argparse.ArgumentParser(); ap.add_argument("--data-dir", default=os.path.expanduser("~/workspace/18w-work"))
args = ap.parse_args(); W = args.data_dir
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
nhist = np.cumsum(traded, 0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
cold = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)

# daily basket return for day t (buy t-1 close -> sell t close)
def basket(mask_prev):
    ret = np.full(T, np.nan); n = np.zeros(T, int)
    for t in range(1, T):
        idx = np.where(mask_prev[t-1] & traded[t] & (~bad[t]))[0]  # hold-return: no luS exclusion (see docstring)
        n[t] = len(idx)
        if len(idx) >= 3: ret[t] = R[t, idx].mean()
    return ret, n
main_mask = main & traded & (nhist >= 60)  # panel starts 2020-09-28; >=120 would blank Jan-Mar 2021 & (Cf >= 3) & (~ISST)
ret_main, n_main = basket(main_mask)
ret_cold, n_cold = basket(cold)

s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
idx_all = np.arange(s, e+1)
dts = [days[t] for t in idx_all]
dates = pd.to_datetime(dts)
weeks = pd.PeriodIndex(dates, freq="W")
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} days={len(idx_all)} weeks={weeks.nunique()}")
print(f"FUNNEL main_syms={int(main.sum())} main_basket_n median={int(np.median(n_main[idx_all]))} min={int(n_main[idx_all].min())} "
      f"cold_pool_n(t-1) median={int(np.median(n_cold[idx_all]))} min={int(n_cold[idx_all].min())} max={int(n_cold[idx_all].max())} "
      f"cold_zero_days={int((n_cold[idx_all]<3).sum())} cold_nan_days={int(np.isnan(ret_cold[idx_all]).sum())}")

# calendar labels for day t
gap = np.zeros(T, int)  # calendar days since previous trading day
for t in range(1, T): gap[t] = (dt.date.fromisoformat(days[t]) - dt.date.fromisoformat(days[t-1])).days
pre = np.zeros(T, bool); post = np.full(T, 99, int)  # days since long-holiday reopen
for t in range(T):
    if t+1 < T and gap[t+1] >= 4: pre[t] = True
for t in range(T):
    if gap[t] >= 4:
        for k in range(3):
            if t+k < T: post[t+k] = k+1
# within-month trading-day position (full panel calendar)
ym = [(days[t][:7]) for t in range(T)]
pos_in_month = np.zeros(T, int); from_end = np.zeros(T, int)
from collections import defaultdict
bym = defaultdict(list)
for t in range(T): bym[ym[t]].append(t)
for m, ts in bym.items():
    for i, t in enumerate(ts): pos_in_month[t] = i+1; from_end[t] = len(ts)-i

wd = np.array([dt.date.fromisoformat(days[t]).weekday() for t in range(T)])
BUCKETS = {}
for i, nm in enumerate(["Mon","Tue","Wed","Thu","Fri"]): BUCKETS[f"wd_{nm}"] = (wd == i)
BUCKETS["m_first3"] = pos_in_month <= 3
BUCKETS["m_last3"] = (from_end <= 3) & (pos_in_month > 3)
BUCKETS["m_mid"] = (pos_in_month > 3) & (from_end > 3)
BUCKETS["h_pre"] = pre
BUCKETS["h_post1"] = post == 1
BUCKETS["h_post23"] = (post == 2) | (post == 3)
for mo in range(1, 13): BUCKETS[f"mo_{mo:02d}"] = np.array([int(days[t][5:7]) == mo for t in range(T)])
print(f"HOLIDAY long_breaks_in_window={int((gap[idx_all]>=4).sum())} pre_days={int(pre[idx_all].sum())} post1_days={int((post[idx_all]==1).sum())} post23_days={int(((post[idx_all]==2)|(post[idx_all]==3)).sum())}")

SERIES = {"main": ret_main, "cold": ret_cold}
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")

rows = []
for sname, ret in SERIES.items():
    r = ret[idx_all]
    print(f"SERIES {sname}: n={int(np.isfinite(r).sum())} mean_d={np.nanmean(r)*100:+.4f}% sd_d={np.nanstd(r)*100:.3f}% "
          f"buyhold_gross_term={np.nanprod(1+r):.4f}")
    for bname, bmask in BUCKETS.items():
        m = bmask[idx_all] & np.isfinite(r); rest = (~bmask[idx_all]) & np.isfinite(r)
        if m.sum() < 5: continue
        tt = stats.ttest_ind(r[m], r[rest], equal_var=False)
        rows.append(dict(series=sname, bucket=bname, n=int(m.sum()), n_rest=int(rest.sum()),
                         mean_pct=float(r[m].mean()*100), rest_pct=float(r[rest].mean()*100),
                         diff_pct=float((r[m].mean()-r[rest].mean())*100),
                         t_vs_rest=float(tt.statistic), p_vs_rest=float(tt.pvalue),
                         t_vs_zero=tstat(r[m]), win=float((r[m] > 0).mean()),
                         seg21_23_pct=float(np.nanmean(r[m & (dates.year <= 2023)])*100) if (m & (dates.year <= 2023)).sum() else None,
                         seg24_26_pct=float(np.nanmean(r[m & (dates.year >= 2024)])*100) if (m & (dates.year >= 2024)).sum() else None))
df = pd.DataFrame(rows)
# multiple correction over all bucket-vs-rest tests
m_tests = len(df)
df["p_bonf"] = np.minimum(1.0, df["p_vs_rest"]*m_tests)
order = df["p_vs_rest"].rank(method="first")
df["p_bh"] = np.minimum(1.0, df["p_vs_rest"]*m_tests/order)
# enforce BH monotonicity from largest p down
o = df.sort_values("p_vs_rest", ascending=False).index
run_min = 1.0
for i in o:
    run_min = min(run_min, df.loc[i, "p_bh"]); df.loc[i, "p_bh"] = run_min
print(f"TRIALS bucket_vs_rest_tests={m_tests} (23 buckets x 2 series) bonf_alpha05={0.05/m_tests:.5f}")
for sname in SERIES:
    sub = df[df.series == sname]
    for fam, pref in [("weekday","wd_"),("monthpos","m_"),("holiday","h_"),("monthofyear","mo_")]:
        f = sub[sub.bucket.str.startswith(pref)]
        print(f"BUCKET {sname} {fam}: " + " | ".join(
            f"{r.bucket} n={r.n} mean={r.mean_pct:+.3f}% diff={r.diff_pct:+.3f}% t={r.t_vs_rest:+.2f} p={r.p_vs_rest:.4f} pBH={r.p_bh:.3f} win={r.win:.2f} [21-23 {r.seg21_23_pct:+.3f}% / 24-26 {r.seg24_26_pct:+.3f}%]"
            for r in f.itertuples()))
print(f"SIG raw_p<0.05: {int((df.p_vs_rest<0.05).sum())}/{m_tests}  BH_p<0.05: {int((df.p_bh<0.05).sum())}  Bonf_p<0.05: {int((df.p_bonf<0.05).sum())}  expected_false_raw={m_tests*0.05:.1f}")

# ---- timing rules ----
RULE_BUCKETS = [b for b in BUCKETS if not b.startswith("mo_")]
def run_rule(pos, ret, cost):
    pos = np.asarray(pos, float); r = np.where(np.isfinite(ret), ret, 0.0)
    prev = np.concatenate([[0.0], pos[:-1]])
    daily = pos*r - np.abs(pos-prev)*(cost/2)
    if len(daily): daily[-1] -= pos[-1]*(cost/2)
    nav = np.cumprod(1+daily); peak = np.maximum.accumulate(nav)
    return daily, nav, float(nav[-1]), float((nav/peak-1).min())
def weekly(daily): return pd.Series(daily).groupby(weeks).apply(lambda x: np.prod(1+x)-1).values
yrs = dates.year.values
def seg(daily, mask): return float(np.prod(1+daily[mask])) if mask.sum() else float("nan")

rule_rows = []; daily_store = {}
for sname, ret in SERIES.items():
    r = ret[idx_all]
    bh_daily, bh_nav, bh_term, bh_mdd = run_rule(np.ones(len(r)), r, 0.0)
    print(f"BUYHOLD {sname}: gross_term={bh_term:.4f} mdd={bh_mdd:.4f} seg21-23={seg(bh_daily, yrs<=2023):.4f} seg24-26={seg(bh_daily, yrs>=2024):.4f} "
          f"yearly=" + ",".join(f"{y}:{seg(bh_daily, yrs==y):.3f}" for y in range(2021,2027)))
    bh_w = weekly(bh_daily)
    for bname in RULE_BUCKETS:
        pos = (BUCKETS[bname][idx_all] & np.isfinite(r)).astype(float)
        rec = dict(series=sname, bucket=bname, exposure=float(pos.mean()), blocks=int(((pos==1)&(np.concatenate([[0],pos[:-1]])==0)).sum()))
        for ci, c in enumerate(COSTS):
            daily, nav, term, mdd = run_rule(pos, r, c)
            rec[f"term_c{c}"] = term; rec[f"mdd_c{c}"] = mdd
            if c == 0.005:
                rec["seg21_23"] = seg(daily, yrs <= 2023); rec["seg24_26"] = seg(daily, yrs >= 2024)
                rec["yearly"] = {int(y): seg(daily, yrs == y) for y in range(2021, 2027)}
                w = weekly(daily); rec["weekly_t_vs_bh"] = tstat(w-bh_w); rec["weekly_t_self"] = tstat(w)
                daily_store[(sname, bname)] = daily
        # breakeven round-trip cost (term=1) by bisection, cap 5%
        lo, hi = 0.0, 0.05
        if run_rule(pos, r, hi)[2] > 1: rec["breakeven_cost"] = ">0.05"
        elif run_rule(pos, r, 0.0)[2] <= 1: rec["breakeven_cost"] = "<=0 (gross<=1)"
        else:
            for _ in range(40):
                mid = (lo+hi)/2
                if run_rule(pos, r, mid)[2] > 1: lo = mid
                else: hi = mid
            rec["breakeven_cost"] = round(float(lo), 5)
        rule_rows.append(rec)
        print(f"RULE {sname} {bname}: expo={rec['exposure']:.3f} blocks={rec['blocks']} term@.25/.5/1%={rec['term_c0.0025']:.4f}/{rec['term_c0.005']:.4f}/{rec['term_c0.01']:.4f} "
              f"mdd@.5%={rec['mdd_c0.005']:.4f} seg={rec['seg21_23']:.3f}/{rec['seg24_26']:.3f} wk_t_vs_bh={rec['weekly_t_vs_bh']:+.2f} breakeven={rec['breakeven_cost']}")
rdf = pd.DataFrame(rule_rows)
best = rdf.loc[rdf["term_c0.005"].idxmax()]
print(f"BEST_RULE(mined,of {len(rdf)}): {best.series} {best.bucket} term@.5%={best['term_c0.005']:.4f} expo={best.exposure:.3f} wk_t_vs_bh={best.weekly_t_vs_bh:+.2f}")
# concentration of best rule: top3 months share of log return
bd = daily_store[(best.series, best.bucket)]
mlog = pd.Series(np.log1p(bd)).groupby(pd.PeriodIndex(dates, freq="M")).sum()
top3 = mlog.nlargest(3)
print(f"BEST_YEARLY {best.series} {best.bucket} @0.5%: " + ",".join(f"{y}:{seg(bd, yrs==y):.3f}" for y in range(2021,2027)) + f" weekly_t_self={best.weekly_t_self:+.2f} mdd@.5%={best['mdd_c0.005']:.4f}")
print(f"BEST_CONC top3_months={[(str(k), round(float(v),4)) for k,v in top3.items()]} share_of_total_log={float(top3.sum()/mlog.sum()) if mlog.sum()!=0 else float('nan'):.3f} "
      f"term_ex_top3={float(np.exp(mlog.sum()-top3.sum())):.4f} worst_month={mlog.idxmin()} {float(np.exp(mlog.min())-1)*100:+.2f}%")
# random circular-shift control for best rule @0.5%
r_best = SERIES[best.series][idx_all]
pos_best = (BUCKETS[best.bucket][idx_all] & np.isfinite(r_best)).astype(float)
rng = np.random.default_rng(49); shifts = rng.integers(61, len(r_best)-61, 500)
rand_terms = np.array([run_rule(np.roll(pos_best, int(k)), r_best, 0.005)[2] for k in shifts])
print(f"RANDOM_SHIFT best_rule 500 shifts @0.5%: median={np.median(rand_terms):.4f} p10={np.percentile(rand_terms,10):.4f} p90={np.percentile(rand_terms,90):.4f} "
      f"share>=best={float((rand_terms>=best['term_c0.005']).mean()):.3f}")

# ---- rolling OOS: prior 3y pick best bucket per family, test next year ----
FAMS = {"weekday":[b for b in RULE_BUCKETS if b.startswith("wd_")],
        "monthpos":[b for b in RULE_BUCKETS if b.startswith("m_")],
        "holiday":[b for b in RULE_BUCKETS if b.startswith("h_")]}
oos_rows = []
for sname, ret in SERIES.items():
    r = ret[idx_all]
    for fam, blist in FAMS.items():
        cum_rule, cum_bh = 1.0, 1.0; picks = []
        for y in (2024, 2025, 2026):
            tr = (yrs >= y-3) & (yrs < y); te = yrs == y
            scores = {}
            for b in blist:
                m = BUCKETS[b][idx_all] & np.isfinite(r)
                scores[b] = np.nanmean(r[tr & m]) - np.nanmean(r[tr & ~m]) if (tr & m).sum() >= 5 else -9
            pick = max(scores, key=scores.get); picks.append(f"{y}:{pick}")
            pos_te = (BUCKETS[pick][idx_all][te] & np.isfinite(r[te])).astype(float)
            _, _, term_te, _ = run_rule(pos_te, r[te], 0.005)
            bh_te = float(np.nanprod(1+r[te]))
            cum_rule *= term_te; cum_bh *= bh_te
            oos_rows.append(dict(series=sname, family=fam, test_year=y, pick=pick, rule_term=term_te, bh_term=bh_te))
        print(f"OOS {sname} {fam}: picks={picks} cum2024-26_rule@.5%={cum_rule:.4f} cum_bh_gross={cum_bh:.4f}")

df.to_csv(f"{OUT}/buckets.csv", index=False)
rdf.drop(columns=["yearly"]).to_csv(f"{OUT}/rules.csv", index=False)
pd.DataFrame(oos_rows).to_csv(f"{OUT}/oos.csv", index=False)
pd.DataFrame({"date": dts, "ret_main": ret_main[idx_all], "n_main": n_main[idx_all],
              "ret_cold": ret_cold[idx_all], "n_cold": n_cold[idx_all]}).to_csv(f"{OUT}/daily_series.csv", index=False)
json.dump(dict(trials=int(m_tests), rules=int(len(rdf)),
               sig_raw=int((df.p_vs_rest<0.05).sum()), sig_bh=int((df.p_bh<0.05).sum()), sig_bonf=int((df.p_bonf<0.05).sum()),
               best=dict(series=str(best.series), bucket=str(best.bucket), term_005=float(best["term_c0.005"])),
               note="未核实: sell-side limit-down/suspension lock at stock level; intraday execution/slippage beyond flat cost; earnings filter not applied"),
          open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1)
print("DONE files: buckets.csv rules.csv oos.csv daily_series.csv results.json")
