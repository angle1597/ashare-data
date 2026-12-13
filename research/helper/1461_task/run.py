#!/usr/bin/env python3
"""1461 cold-Q1 year-end unrecovered segment AGE vs post-year-end WAIT registration.

Reuse 1456 verbatim: cold 8slot hold10 (t close) restricted to PIT250 Q1,
30 seeds 0..29, window 2021-01-04..2026-12-11, costs 0.25/0.5/1% for P2;
unrecovered-segment analysis @0.5% only. Yearly segment incl. prior trading
day as start, peak reset at segment start (1451/1456); episode = peak (last
touch) -> trough -> first day equity>=peak; year-end unrecovered = censored
at year-end, eventual recovery searched to sample end 2026-12-11.
NEW in 1461 (2021-2025 year-ends only, 2026 excluded as sample-end censor):
per seed age_peak = year-end - peak (trading days, new/old), lag = recovery
- year-end (wait after year-end), total = age+lag, age_share = age/total.
Composition: med/p10/p90/min/max/mean, sorted age & lag lists, fixed buckets
<=20/21-60/61-120/>120 for both age and lag (1456 age bins reused for lag,
declared here, not searched), 4x4 joint age-bucket x lag-bucket counts,
Pearson/Spearman age-vs-lag corr (NA if zero variance), recovery-date
min/med/max; pooled 2021-25 (150 seed-years, seeds/years not independent)
and pooled lag/total by age bucket. No new parameter, no threshold search.
Cold Q1 singled out post-hoc after 1441/1451/1456: descriptive registration
only, no upgrade, no formal pass. External float shares UNVERIFIED.
Paper only, no orders. Offline local npz only."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log

ext = os.path.expanduser("~/workspace/helper942")
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
turn = np.load(f"{ext}/turn_aligned_v3_ext.npz")["turn"].astype(float)
assert turn.shape == p.C.shape
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
sig_yrs = np.array([int(d[:4]) for d in p.days])
YEARS = list(range(2021, 2027))
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:] / ew[:-1] - 1
print(f"ITEM1461 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} yr2026_partial_to=2026-12-11")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in YEARS))

mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap2_pit = p.Cf * pd.DataFrame(imp).rolling(250, min_periods=60).median().shift(1).values
print(f"MEAS1461 cap2_pit_finite_signal_window={int(np.isfinite(cap2_pit[a:b]).sum())} of {(b-a)*p.N} external_float_shares=UNVERIFIED")
Q = np.full((p.T, p.N), -1, dtype=np.int8)
for t in range(p.T):
    el = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & np.isfinite(cap2_pit[t]) & (cap2_pit[t] > 0)
    idx = np.where(el)[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(cap2_pit[t, idx], kind="stable"), kind="stable")
    Q[t, idx] = np.minimum((o * 5) // len(idx), 4)
print(f"QUINT1461 pit250 coverage_signal_days={int((Q[a:b]>=0).any(1).sum())}/{b-a} "
      f"names_per_day_med={np.median((Q[a:b]>=0).sum(1)):.0f} "
      + " ".join(f"Q{q+1}_name_days={int((Q[a:b]==q).sum())}" for q in range(5)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

def yr_mdd(eq, y):
    idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
    return mdd(eq[max(idx[0]-1, 0):idx[-1]+1])

def summarize(tag, eqs, cost, ntr_med):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, _, _ = stats([mdd(e) for e in eqs])
    seg = [float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in YEARS]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = [float(np.prod(1 + r[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)]
    print(f"CURVE1461 {tag} cost={cost:.3%} nseeds={len(eqs)} ntr_med={ntr_med:.0f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in YEARS)
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

def run_cold_q(cost, seed, q=0):
    rng = np.random.default_rng(seed); K = 8
    capv = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; capv[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.maskA[t-1] & (Q[t-1] == q)
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = capv.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = capv[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

funnel = {y: 0 for y in YEARS}; cold_tot = {y: 0 for y in YEARS}
for t in range(a, b):
    y = sig_yrs[t]
    if y not in YEARS: continue
    row = Q[t][p.maskA[t]]
    funnel[y] += int((row == 0).sum()); cold_tot[y] += int(len(row))
for y in YEARS:
    print(f"FUNNEL_YR1461 yr{y} cold_Q1={funnel[y]} cold_total={cold_tot[y]} cold_Q1_share={funnel[y]/cold_tot[y]:.4f}")

EXP = dict(funnel=[516, 1000, 843, 2199, 994, 652], term={0.0025: 2.5595, 0.005: 2.0990, 0.01: 1.4164},
  p10=1.8674, p90=2.4620, mdd05=-0.1781, seg=(1.1870, 1.7493),
  yrcurve=[1.0106, 1.1094, 1.0680, 1.1394, 1.2897, 1.2072],
  yr_n=[2484, 3418, 2807, 2610, 4403, 2414], yr_mu=[0.0041, 0.0066, 0.0054, 0.0181, 0.0211, 0.0111],
  net_mean=0.0119, weekly_n=166, weekly_t=2.01)
# 1456 year-end medians for cross-check: age, lag, eventual total, depth_censor
EXP1456_YE = {2021: (66.5, 126.5, 217.5, -0.0325), 2022: (12.0, 15.0, 27.0, -0.0709),
              2023: (203.0, 181.5, 384.5, -0.0794), 2024: (13.0, 38.0, 51.0, -0.0589),
              2025: (34.0, 4.0, 38.0, -0.0523)}

tag = "cold_pit250_Q1"
fn = [funnel[y] for y in YEARS]
print(f"CHECK1456 {tag} funnel_yearly={fn} exp1456={EXP['funnel']} match={int(fn == EXP['funnel'])} funnel_total={sum(fn)}")
pooled05 = None; eqs05 = None
for cost in (0.0025, 0.005, 0.01):
    eqs, ntrs, pooled = [], [], []
    for sd in range(30):
        eq, tr = run_cold_q(cost, sd)
        eqs.append(eq); ntrs.append(len(tr)); pooled += tr
    tm = summarize(tag, eqs, cost, float(np.median(ntrs)))
    print(f"CHECK1456 {tag} cost={cost:.3%} term={tm:.4f} exp1456={EXP['term'][cost]:.4f} diff={tm-EXP['term'][cost]:+.4f}")
    if cost == 0.005:
        pooled05, eqs05 = pooled, np.array(eqs)
        r = np.array([t[3] for t in pooled]) - cost
        wk = pd.DataFrame([(p.days[t[0]], t[3]-cost) for t in pooled], columns=['d', 'x'])
        wk['week'] = pd.to_datetime(wk.d).dt.strftime("%G-W%V")
        nw, muw, tw = tstat(wk.groupby('week').x.mean().values)
        print(f"EVENT1461 {tag} cost=0.500% n_seedpooled={len(pooled)} distinct_entry_stockdays={len({(t[0],t[2]) for t in pooled})} "
              f"net_mean={r.mean():.4f} net_median={np.median(r):.4f} winrate={(r>0).mean():.4f} weekly_n={nw} weekly_t={tw:.2f} "
              f"exp1456_net_mean={EXP['net_mean']:.4f} exp1456_weekly_n={EXP['weekly_n']} exp1456_weekly_t={EXP['weekly_t']:.2f}")

rets = eqs05[:, 1:] / eqs05[:, :-1] - 1
for y in YEARS:
    sub = [t for t in pooled05 if sig_yrs[t[0]] == y]
    r = np.array([t[3] - 0.005 for t in sub])
    curve_y = float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs05))]))
    dds = np.array([yr_mdd(eqs05[k], y) for k in range(len(eqs05))])
    print(f"YEAR1461 {tag} yr{y} funnel={funnel[y]} n_pooled={len(sub)} distinct={len({(t[0],t[2]) for t in sub})} "
          f"share_of_cell={len(sub)/len(pooled05):.4f} net_mean={r.mean():.4f} net_median={np.median(r):.4f} "
          f"winrate={(r>0).mean():.4f} curve_yr_med={curve_y:.4f} yr_mdd_med={np.median(dds):.4f} "
          f"exp1456_n={EXP['yr_n'][y-2021]} exp1456_mu={EXP['yr_mu'][y-2021]:.4f} exp1456_curve={EXP['yrcurve'][y-2021]:.4f}")

# ---- 1461 core: year-end unrecovered segment age vs post-year-end wait, 2021-25 ----
def all_episodes(eq, lo, hi):
    eps = []; peak = lo; trough = lo; in_dd = False
    for k in range(lo+1, hi+1):
        if not in_dd:
            if eq[k] >= eq[peak]: peak = k; trough = k
            else: in_dd = True; trough = k
        else:
            if eq[k] < eq[trough]: trough = k
            if eq[k] >= eq[peak]:
                eps.append(dict(peak=peak, trough=trough, rec=k)); peak = k; trough = k; in_dd = False
    if in_dd:
        eps.append(dict(peak=peak, trough=trough, rec=None))
    return eps

def dist(v):
    v = np.asarray(v, float)
    return (f"med={np.median(v):.1f} p10={np.quantile(v,0.1):.1f} p90={np.quantile(v,0.9):.1f} "
            f"min={v.min():.1f} max={v.max():.1f} mean={v.mean():.1f}")

def dist4(v):
    v = np.asarray(v, float)
    return f"med={np.median(v):.4f} p10={np.quantile(v,0.1):.4f} p90={np.quantile(v,0.9):.4f} min={v.min():.4f} max={v.max():.4f}"

def bk(v):
    v = list(v)
    return (sum(x <= 20 for x in v), sum(20 < x <= 60 for x in v),
            sum(60 < x <= 120 for x in v), sum(x > 120 for x in v))

def bkidx(x):
    return 0 if x <= 20 else 1 if x <= 60 else 2 if x <= 120 else 3

def corr(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.std() == 0 or y.std() == 0: return "NA", "NA"
    pear = np.corrcoef(x, y)[0, 1]
    spear = pd.Series(x).rank().corr(pd.Series(y).rank())
    return f"{pear:.4f}", f"{spear:.4f}"

rows_all = []
for y in range(2021, 2026):
    idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
    lo, hi = max(idx[0]-1, 0), idx[-1]
    rows = []
    for k in range(30):
        eps = all_episodes(eqs05[k], lo, hi)
        unrec = [e for e in eps if e['rec'] is None]
        assert len(unrec) <= 1
        if not unrec: continue
        e = unrec[0]
        rec = next((j for j in range(hi+1, len(dates)) if eqs05[k][j] >= eqs05[k][e['peak']]), None)
        age = hi - e['peak']
        lag = (rec - hi) if rec is not None else None
        rows.append(dict(seed=k, yr=y, peak=e['peak'], trough=e['trough'], rec=rec,
                         age=age, lag=lag, total=(age+lag if lag is not None else None),
                         age_share=(age/(age+lag) if lag is not None else None),
                         depth_censor=float(eqs05[k][hi]/eqs05[k][e['peak']]-1),
                         age_trough=hi-e['trough']))
    rows_all += rows
    ages = [r['age'] for r in rows]; lags = [r['lag'] for r in rows if r['lag'] is not None]
    tots = [r['total'] for r in rows if r['total'] is not None]
    shares = [r['age_share'] for r in rows if r['age_share'] is not None]
    deps = [r['depth_censor'] for r in rows]
    pear, spear = corr(ages, [r['lag'] for r in rows])
    joint = [[0]*4 for _ in range(4)]
    for r in rows: joint[bkidx(r['age'])][bkidx(r['lag'])] += 1
    recs = sorted(r['rec'] for r in rows if r['rec'] is not None)
    ea, el, et, ed = EXP1456_YE[y]
    match = int(abs(np.median(ages)-ea) < 1e-9 and abs(np.median(lags)-el) < 1e-9
                and abs(np.median(tots)-et) < 1e-9 and abs(round(float(np.median(deps)),4)-ed) < 1e-9)
    print(f"YE1461 {tag} yr{y} yearend={dates[hi]} unrec_seeds={len(rows)}/30 recovered_after={len(lags)} still_open_at_sample_end={len(rows)-len(lags)} "
          f"age_days {dist(ages)} | lag_days {dist(lags)} | total_days {dist(tots)} | age_share {dist4(shares)} | depth_censor {dist4(deps)} "
          f"age_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(ages)))} lag_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(lags)))} "
          f"total_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(tots)))} "
          f"corr_age_lag_pearson={pear} spearman={spear} "
          f"rec_date_min={dates[recs[0]]} rec_date_med={dates[recs[len(recs)//2]] if len(recs)%2 else dates[recs[len(recs)//2-1]]+'/'+dates[recs[len(recs)//2]]} rec_date_max={dates[recs[-1]]} "
          f"exp1456_age_med={ea:.1f} exp1456_lag_med={el:.1f} exp1456_total_med={et:.1f} exp1456_depth_med={ed:.4f} match1456={match}")
    print(f"YEJOINT1461 yr{y} joint_age_rows_le20_21to60_61to120_gt120_x_lag_cols_le20_21to60_61to120_gt120="
          + ";".join("/".join(map(str, joint[i])) for i in range(4))
          + f" ages_sorted={sorted(ages)} lags_sorted={sorted(lags)}")

# pooled 2021-25 + by age bucket
ages = [r['age'] for r in rows_all]; lags = [r['lag'] for r in rows_all]
tots = [r['total'] for r in rows_all]; shares = [r['age_share'] for r in rows_all]
pear, spear = corr(ages, lags)
joint = [[0]*4 for _ in range(4)]
for r in rows_all: joint[bkidx(r['age'])][bkidx(r['lag'])] += 1
print(f"YEPOOL1461 {tag} yrs2021-25 n_seed_years={len(rows_all)} recovered_after={len(lags)} still_open_at_sample_end=0 "
      f"age_days {dist(ages)} | lag_days {dist(lags)} | total_days {dist(tots)} | age_share {dist4(shares)} "
      f"age_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(ages)))} lag_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(lags)))} "
      f"total_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk(tots)))} "
      f"corr_age_lag_pearson={pear} spearman={spear} note=seed_years_not_independent")
print("YEPOOLJOINT1461 joint_age_rows_le20_21to60_61to120_gt120_x_lag_cols_le20_21to60_61to120_gt120="
      + ";".join("/".join(map(str, joint[i])) for i in range(4)))
labels = ["le20", "21to60", "61to120", "gt120"]
for i, lab in enumerate(labels):
    sub = [r for r in rows_all if bkidx(r['age']) == i]
    if not sub:
        print(f"YEAGEBK1461 age_bk={lab} n=0"); continue
    print(f"YEAGEBK1461 age_bk={lab} n={len(sub)} share={len(sub)/len(rows_all):.4f} "
          f"yrs={'/'.join(f'{y}:{sum(r['yr']==y for r in sub)}' for y in range(2021,2026))} "
          f"age_days {dist([r['age'] for r in sub])} | lag_days {dist([r['lag'] for r in sub])} | "
          f"total_days {dist([r['total'] for r in sub])} | age_share {dist4([r['age_share'] for r in sub])} "
          f"lag_bk_le20_21to60_61to120_gt120={'/'.join(map(str,bk([r['lag'] for r in sub])))}")
for i, lab in enumerate(labels):
    sub = [r for r in rows_all if bkidx(r['lag']) == i]
    if not sub:
        print(f"YELAGBK1461 lag_bk={lab} n=0"); continue
    print(f"YELAGBK1461 lag_bk={lab} n={len(sub)} share={len(sub)/len(rows_all):.4f} "
          f"yrs={'/'.join(f'{y}:{sum(r['yr']==y for r in sub)}' for y in range(2021,2026))} "
          f"lag_days {dist([r['lag'] for r in sub])} | age_days {dist([r['age'] for r in sub])} | "
          f"total_days {dist([r['total'] for r in sub])}")

print("TRIALS1461 trials=1_registration; 1_cell_named_by_task_after_1441/1451/1456(post-hoc, selection bias not corrected); 0 parameters searched/selected; age/lag buckets <=20/21-60/61-120/>120 fixed descriptive bins declared in docstring, not searched; N=250/min60 from 1431/1436/1441/1456 not swept")
print("NOTE1461 funnel_by_signal_year, trades_by_entry_year cold seed-pooled(not independent); yr2026 partial to 2026-12-11 and excluded from year-end age/lag census (sample-end censor); "
      "amt/turn NaN 2026-12-09..11, isST placeholder unverified; external float shares UNVERIFIED; "
      "yearly segment incl prior day with peak reset at segment start (cross-year drawdown begun earlier is truncated, as 1451/1456); "
      "year-end unrecovered is censoring, not permanent loss; 2021-25 all recovered after year-end, none still open at sample end; durations trading days; registration only, no upgrade, no formal pass; paper only, no orders")
print("DONE1461")
