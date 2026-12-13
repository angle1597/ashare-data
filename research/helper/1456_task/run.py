#!/usr/bin/env python3
"""1456 cold-Q1 vs panic-Q3 UNRECOVERED-drawdown census registration (vs 1441/1451).

Only the two cells named in the task, both PIT250 quintiles as in 1431/1436/1441:
  imp = V/(turn/100) on mask=main&traded&finite AMT&finite turn>0&V>0 (1421)
  cap2_pit[t] = Cf[t] * median(imp[t-250..t-1]), min 60 finite (1431, PIT)
Quintiles: signal day t-1, universe that day = main & traded & PIT non-ST &
Cf>=3 & finite cap2_pit>0, rank quintile Q1..Q5.
Cells: cold 8slot hold10 (t close) restricted to Q1 (30 seeds);
panic 3slot hold10 (next close) restricted to Q3 (deterministic).
Window 2021-01-04..2026-12-11 (2026 partial), costs 0.25/0.5/1%.
Yearly funnel/trade/curve + max-DD episode lines as in 1451 (checked vs
1441/1451). NEW in 1456: census of ALL drawdown episodes @0.5% cost.
An episode starts at a running peak (last day touching the peak), trough =
lowest equity after it, recovery = first later day equity >= peak value;
within a segment every episode but the last recovers by construction, so
an unrecovered (censored) episode is at most 1 per seed per segment.
Scopes: full period (censor = sample end 2026-12-11) and each calendar
year (segment incl. prior trading day as start, peak reset at segment
start as in 1451 yr_mdd; censor = year-end, eventual recovery after
year-end also searched to sample end). Registered: episode totals,
recovered/unrecovered counts, seed share with an unrecovered episode,
and for unrecovered episodes the distance-from-peak composition at the
censor date (depth below peak, trough depth, rebound from trough, days
since peak/trough, fixed descriptive buckets depth <=5/10/15/>15% and
age <=20/60/120/>120 trading days -- bins declared here, not searched).
Also: yearly/full MAX-DD episode not-recovered-same-year / by-sample-end
seed shares (1451口径, cross-checked). Durations in trading days.
Cold: 30 seeds, median/p10/p90 + seed counts; panic: 1 deterministic
curve. No depth threshold for episode inclusion, no new parameter. These two cells were singled out AFTER
1441 showed 6/6 positive yearly net means: post-hoc selection, descriptive
registration only, no upgrade, no formal pass. External float shares
UNVERIFIED. Paper only, no orders. Offline local npz only."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, panic_picks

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
print(f"ITEM1456 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} yr2026_partial_to=2026-12-11")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in YEARS))

# ---- PIT250 measure + quintiles (1431/1436/1441 verbatim) ----
mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap2_pit = p.Cf * pd.DataFrame(imp).rolling(250, min_periods=60).median().shift(1).values
print(f"MEAS1456 cap2_pit_finite_signal_window={int(np.isfinite(cap2_pit[a:b]).sum())} of {(b-a)*p.N} external_float_shares=UNVERIFIED")
Q = np.full((p.T, p.N), -1, dtype=np.int8)
for t in range(p.T):
    el = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & np.isfinite(cap2_pit[t]) & (cap2_pit[t] > 0)
    idx = np.where(el)[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(cap2_pit[t, idx], kind="stable"), kind="stable")
    Q[t, idx] = np.minimum((o * 5) // len(idx), 4)
print(f"QUINT1456 pit250 coverage_signal_days={int((Q[a:b]>=0).any(1).sum())}/{b-a} "
      f"names_per_day_med={np.median((Q[a:b]>=0).sum(1)):.0f} "
      + " ".join(f"Q{q+1}_name_days={int((Q[a:b]==q).sum())}" for q in range(5)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

def yr_mdd(eq, y):
    idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
    seg = eq[max(idx[0]-1, 0):idx[-1]+1]
    return mdd(seg)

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
    print(f"CURVE1456 {tag} cost={cost:.3%} nseeds={len(eqs)} ntr_med={ntr_med:.0f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in YEARS)
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

# ---- two frozen legs restricted to their quintile (1441 runners verbatim) ----
def run_cold_q(cost, seed, q):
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

def run_panic_q(cost, q):
    K = 3; capv = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; capv[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in panic_picks(p, t-1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0} and Q[t-1, i] == q]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = capv.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = capv[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

CELLS = [("cold_pit250_Q1", 0, range(30)), ("panic_pit250_Q3", 2, [0])]

# ---- funnel by signal-date year (1441 definitions) ----
panic_days = [t for t in range(a, b) if p.nDN[t] >= 50]
panic_pool_q3 = [(t, i) for t in panic_days for i in panic_picks(p, t)[:30] if Q[t, i] == 2]
funnel = {tag: {y: 0 for y in YEARS} for tag, _, _ in CELLS}
cold_tot = {y: 0 for y in YEARS}; panic_tot = {y: 0 for y in YEARS}; panic_noq = {y: 0 for y in YEARS}
for t in range(a, b):
    y = sig_yrs[t]
    if y not in YEARS: continue
    row = Q[t][p.maskA[t]]
    funnel["cold_pit250_Q1"][y] += int((row == 0).sum()); cold_tot[y] += int(len(row))
for t in panic_days:
    y = sig_yrs[t]
    for i in panic_picks(p, t)[:30]:
        panic_tot[y] += 1
        if Q[t, i] < 0: panic_noq[y] += 1
        if Q[t, i] == 2: funnel["panic_pit250_Q3"][y] += 1
panic_days_yr = {y: sum(1 for t in panic_days if sig_yrs[t] == y) for y in YEARS}
for y in YEARS:
    print(f"FUNNEL_YR1456 yr{y} cold_Q1={funnel['cold_pit250_Q1'][y]} cold_total={cold_tot[y]} "
          f"cold_Q1_share={funnel['cold_pit250_Q1'][y]/cold_tot[y]:.4f} "
          f"panic_Q3={funnel['panic_pit250_Q3'][y]} panic_pool_total={panic_tot[y]} panic_no_quintile={panic_noq[y]} "
          f"panic_Q3_share_classified={funnel['panic_pit250_Q3'][y]/(panic_tot[y]-panic_noq[y]):.4f} panic_days={panic_days_yr[y]}")

# ---- 1441 expected values for the two cells ----
EXP = {
 "cold_pit250_Q1": dict(funnel=[516, 1000, 843, 2199, 994, 652], term={0.0025: 2.5595, 0.005: 2.0990, 0.01: 1.4164},
   p10=1.8674, p90=2.4620, mdd05=-0.1781, seg=(1.1870, 1.7493),
   yrcurve=[1.0106, 1.1094, 1.0680, 1.1394, 1.2897, 1.2072],
   yr_n=[2484, 3418, 2807, 2610, 4403, 2414], yr_mu=[0.0041, 0.0066, 0.0054, 0.0181, 0.0211, 0.0111],
   net_mean=0.0119, weekly_n=166, weekly_t=2.01, curve_t=1.54, vsEW_t=1.16),
 "panic_pit250_Q3": dict(funnel=[68, 91, 14, 85, 63, 185], term={0.0025: 2.6778, 0.005: 2.4272, 0.01: 1.9928},
   p10=2.4272, p90=2.4272, mdd05=-0.3071, seg=(1.3175, 1.8423),
   yrcurve=[1.0336, 1.1861, 1.0747, 1.1883, 1.2237, 1.2670],
   yr_n=[18, 21, 6, 27, 12, 36], yr_mu=[0.0074, 0.0356, 0.0026, 0.0297, 0.0534, 0.0150],
   net_mean=0.0240, weekly_n=40, weekly_t=1.62, curve_t=1.14, vsEW_t=0.96),
}

EQ05 = {}
for tag, q, seeds in CELLS:
    exp = EXP[tag]
    fn = [funnel[tag][y] for y in YEARS]
    print(f"CHECK1441 {tag} funnel_yearly={fn} exp1441={exp['funnel']} match={int(fn == exp['funnel'])} funnel_total={sum(fn)}")
    pooled05 = None; eqs05 = None
    for cost in (0.0025, 0.005, 0.01):
        eqs, ntrs, pooled = [], [], []
        for sd in seeds:
            eq, tr = run_cold_q(cost, sd, q) if tag.startswith("cold") else run_panic_q(cost, q)
            eqs.append(eq); ntrs.append(len(tr)); pooled += tr
        tm = summarize(tag, eqs, cost, float(np.median(ntrs)))
        print(f"CHECK1441 {tag} cost={cost:.3%} term={tm:.4f} exp1441={exp['term'][cost]:.4f} diff={tm-exp['term'][cost]:+.4f}")
        if cost == 0.005:
            pooled05, eqs05 = pooled, np.array(eqs); EQ05[tag] = eqs05
            r = np.array([t[3] for t in pooled]) - cost
            wk = pd.DataFrame([(p.days[t[0]], t[3]-cost) for t in pooled], columns=['d', 'x'])
            wk['week'] = pd.to_datetime(wk.d).dt.strftime("%G-W%V")
            nw, muw, tw = tstat(wk.groupby('week').x.mean().values)
            print(f"EVENT1456 {tag} cost=0.500% n_seedpooled={len(pooled)} distinct_entry_stockdays={len({(t[0],t[2]) for t in pooled})} "
                  f"net_mean={r.mean():.4f} net_median={np.median(r):.4f} winrate={(r>0).mean():.4f} weekly_n={nw} weekly_t={tw:.2f} "
                  f"exp1441_net_mean={exp['net_mean']:.4f} exp1441_weekly_n={exp['weekly_n']} exp1441_weekly_t={exp['weekly_t']:.2f}")
    # yearly composition @0.5%: trades, curve return, within-year drawdown
    rets = eqs05[:, 1:] / eqs05[:, :-1] - 1
    yr_mu, yr_n, yr_curve, yr_dd = [], [], [], []
    for y in YEARS:
        sub = [t for t in pooled05 if sig_yrs[t[0]] == y]
        r = np.array([t[3] - 0.005 for t in sub])
        curve_y = float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs05))]))
        dds = np.array([yr_mdd(eqs05[k], y) for k in range(len(eqs05))])
        yr_n.append(len(sub)); yr_mu.append(float(r.mean())); yr_curve.append(curve_y)
        yr_dd.append(float(np.median(dds)))
        print(f"YEAR1456 {tag} yr{y} funnel={funnel[tag][y]} n_pooled={len(sub)} distinct={len({(t[0],t[2]) for t in sub})} "
              f"share_of_cell={len(sub)/len(pooled05):.4f} net_mean={r.mean():.4f} net_median={np.median(r):.4f} "
              f"winrate={(r>0).mean():.4f} curve_yr_med={curve_y:.4f} yr_mdd_med={np.median(dds):.4f} "
              f"yr_mdd_p10={np.quantile(dds,0.1):.4f} yr_mdd_p90={np.quantile(dds,0.9):.4f} "
              f"exp1441_n={exp['yr_n'][y-2021]} exp1441_mu={exp['yr_mu'][y-2021]:.4f} exp1441_curve={exp['yrcurve'][y-2021]:.4f}")
    # full-period MDD peak/trough composition per seed
    peak_yrs, trough_yrs, mdds = [], [], []
    for k in range(len(eqs05)):
        eq = eqs05[k]; peak = np.maximum.accumulate(eq); dd = eq/peak - 1
        ti = int(np.argmin(dd)); pi = int(np.argmax(eq[:ti+1]))
        peak_yrs.append(int(dates[pi][:4])); trough_yrs.append(int(dates[ti][:4])); mdds.append(float(dd[ti]))
    med_eq = np.median(eqs05, axis=0); peak = np.maximum.accumulate(med_eq); dd = med_eq/peak - 1
    ti = int(np.argmin(dd)); pi = int(np.argmax(med_eq[:ti+1]))
    print(f"MDD1456 {tag} cost=0.500% mdd_med={np.median(mdds):.4f} exp1441={exp['mdd05']:.4f} "
          f"median_curve_mdd={dd[ti]:.4f} median_curve_peak={dates[pi]} median_curve_trough={dates[ti]} "
          + " ".join(f"peak_yr{y}_seeds={peak_yrs.count(y)}" for y in YEARS) + " "
          + " ".join(f"trough_yr{y}_seeds={trough_yrs.count(y)}" for y in YEARS))
    # stability descriptors (descriptive only; 6 yearly points, 2026 partial)
    mu = np.array(yr_mu); shares = np.array(yr_n, float)/sum(yr_n); hhi = float((shares**2).sum())
    print(f"STAB1456 {tag} pos_netmean_years={int((mu>0).sum())}/6 pos_curve_years={int((np.array(yr_curve)>1).sum())}/6 "
          f"yr_mu_min={mu.min():.4f} yr_mu_max={mu.max():.4f} yr_mu_range={mu.max()-mu.min():.4f} yr_mu_std={mu.std(ddof=1):.4f} "
          f"yr_mu_mean_of_years={mu.mean():.4f} worst_mu_yr={YEARS[int(np.argmin(mu))]} best_mu_yr={YEARS[int(np.argmax(mu))]} "
          f"yr_curve_min={min(yr_curve):.4f} yr_curve_max={max(yr_curve):.4f} "
          f"count_max_share={shares.max():.4f} count_max_yr={YEARS[int(np.argmax(shares))]} count_hhi={hhi:.4f} eff_years={1/hhi:.4f} "
          f"yr_mdd_worst_med={min(yr_dd):.4f} yr_mdd_worst_yr={YEARS[int(np.argmin(yr_dd))]} yr_mdd_best_med={max(yr_dd):.4f} "
          f"seg21-23_exp1441={exp['seg'][0]:.4f} seg24-26_exp1441={exp['seg'][1]:.4f} "
          f"curve_t_exp1441={exp['curve_t']:.2f} vsEW_t_exp1441={exp['vsEW_t']:.2f} p10_exp1441={exp['p10']:.4f} p90_exp1441={exp['p90']:.4f}")


# ---- 1451 drawdown timing @0.5%: full + yearly max-DD episodes ----
def episode(eq, lo=0, hi=None):
    hi = len(eq)-1 if hi is None else hi
    seg = eq[lo:hi+1]; peak_run = np.maximum.accumulate(seg); dd = seg/peak_run - 1
    ti = lo + int(np.argmin(dd)); pi = lo + int(np.argmax(eq[lo:ti+1]))
    rec = next((k for k in range(ti+1, len(eq)) if eq[k] >= eq[pi]), None)
    return dict(peak=pi, trough=ti, rec=rec, depth=float(eq[ti]/eq[pi]-1),
                decline=ti-pi, recovery=(rec-ti if rec is not None else None),
                total=(rec-pi if rec is not None else None),
                trough_to_end=len(eq)-1-ti, peak_to_end=len(eq)-1-pi)

def q3(v):
    v = np.array([x for x in v if x is not None], float)
    if len(v) == 0: return "NA/NA/NA"
    return f"{np.median(v):.4f}/{np.quantile(v,0.1):.4f}/{np.quantile(v,0.9):.4f}" if abs(np.median(v))<2 else f"{np.median(v):.1f}/{np.quantile(v,0.1):.1f}/{np.quantile(v,0.9):.1f}"

for tag, q, seeds in CELLS:
    eqs = EQ05[tag]
    # full-period episode per seed + median curve
    eps = [episode(eqs[k]) for k in range(len(eqs))]
    med_eq = np.median(eqs, axis=0); me = episode(med_eq)
    nrec = sum(e['rec'] is not None for e in eps)
    print(f"DD1456 {tag} scope=full cost=0.500% nseeds={len(eqs)} depth_med_p10_p90={q3([e['depth'] for e in eps])} "
          f"decline_days_med_p10_p90={q3([e['decline'] for e in eps])} recovery_days_med_p10_p90={q3([e['recovery'] for e in eps])} "
          f"total_days_med_p10_p90={q3([e['total'] for e in eps])} "
          f"decline_share_med_p10_p90={q3([e['decline']/e['total'] for e in eps if e['total']])} "
          f"recovered_seeds={nrec}/{len(eqs)} "
          + " ".join(f"peak_yr{y}={sum(int(dates[e['peak']][:4])==y for e in eps)}" for y in YEARS) + " "
          + " ".join(f"trough_yr{y}={sum(int(dates[e['trough']][:4])==y for e in eps)}" for y in YEARS) + " "
          + " ".join(f"rec_yr{y}={sum(e['rec'] is not None and int(dates[e['rec']][:4])==y for e in eps)}" for y in YEARS))
    print(f"DD1456 {tag} scope=full_median_curve depth={me['depth']:.4f} peak={dates[me['peak']]} trough={dates[me['trough']]} "
          f"recovery={dates[me['rec']] if me['rec'] is not None else 'UNRECOVERED'} decline_days={me['decline']} "
          f"recovery_days={me['recovery']} total_days={me['total']} trough_to_end_days={me['trough_to_end']}")
    # yearly within-year max-DD episodes; recovery searched to sample end
    for y in YEARS:
        idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
        lo, hi = max(idx[0]-1, 0), idx[-1]
        eps = [episode(eqs[k], lo, hi) for k in range(len(eqs))]
        me = episode(med_eq, lo, hi)
        nrec = sum(e['rec'] is not None for e in eps)
        nrec_same = sum(e['rec'] is not None and int(dates[e['rec']][:4]) == y for e in eps)
        print(f"DDYR1456 {tag} yr{y} depth_med_p10_p90={q3([e['depth'] for e in eps])} "
              f"decline_days_med_p10_p90={q3([e['decline'] for e in eps])} recovery_days_med_p10_p90={q3([e['recovery'] for e in eps])} "
              f"total_days_med_p10_p90={q3([e['total'] for e in eps])} recovered_seeds={nrec}/{len(eqs)} recovered_same_year_seeds={nrec_same}/{len(eqs)} "
              f"medcurve_depth={me['depth']:.4f} medcurve_peak={dates[me['peak']]} medcurve_trough={dates[me['trough']]} "
              f"medcurve_recovery={dates[me['rec']] if me['rec'] is not None else 'UNRECOVERED'} "
              f"medcurve_decline_days={me['decline']} medcurve_recovery_days={me['recovery']} medcurve_total_days={me['total']}")
    # end-of-sample underwater state (median curve + per seed)
    end_dd = [float(eqs[k][-1]/eqs[k].max()-1) for k in range(len(eqs))]
    last_peak = [len(eqs[k])-1-int(np.argmax(eqs[k][::-1])) for k in range(len(eqs))]
    print(f"DDEND1456 {tag} date={dates[-1]} end_dd_from_full_peak_med_p10_p90={q3(end_dd)} "
          f"days_since_full_peak_med_p10_p90={q3([len(eqs[0])-1-x for x in last_peak])} "
          f"medcurve_end_dd={med_eq[-1]/med_eq.max()-1:.4f} medcurve_full_peak={dates[int(np.argmax(med_eq))]}")

# ---- 1456 census of ALL drawdown episodes @0.5%: unrecovered share + distance-from-peak composition ----
def all_episodes(eq, lo, hi):
    eps = []; peak = lo; trough = lo; in_dd = False
    for k in range(lo+1, hi+1):
        if not in_dd:
            if eq[k] >= eq[peak]: peak = k; trough = k
            else: in_dd = True; trough = k
        else:
            if eq[k] < eq[trough]: trough = k
            if eq[k] >= eq[peak]:
                eps.append(dict(peak=peak, trough=trough, rec=k, censor=None,
                                depth_trough=float(eq[trough]/eq[peak]-1),
                                decline=trough-peak, recovery=k-trough, total=k-peak))
                peak = k; trough = k; in_dd = False
    if in_dd:
        eps.append(dict(peak=peak, trough=trough, rec=None, censor=hi,
                        depth_trough=float(eq[trough]/eq[peak]-1),
                        depth_censor=float(eq[hi]/eq[peak]-1),
                        rebound=float(eq[hi]/eq[trough]-1),
                        decline=trough-peak, age_peak=hi-peak, age_trough=hi-trough))
    return eps

def underwater_share(eq, lo, hi):
    seg = eq[lo:hi+1]
    return float((seg < np.maximum.accumulate(seg)).mean())

def bk_depth(unrec):
    d = [-e['depth_censor'] for e in unrec]
    return (sum(x <= 0.05 for x in d), sum(0.05 < x <= 0.10 for x in d),
            sum(0.10 < x <= 0.15 for x in d), sum(x > 0.15 for x in d))

def bk_age(unrec):
    a = [e['age_peak'] for e in unrec]
    return (sum(x <= 20 for x in a), sum(20 < x <= 60 for x in a),
            sum(60 < x <= 120 for x in a), sum(x > 120 for x in a))

def unrec_line(tag, scope, unrec, nseeds):
    if not unrec:
        print(f"UNREC1456 {tag} scope={scope} unrec_seeds=0/{nseeds} unrec_seed_share=0.0000 composition=NA_no_unrecovered_episode")
        return
    bd, ba = bk_depth(unrec), bk_age(unrec)
    print(f"UNREC1456 {tag} scope={scope} unrec_seeds={len(unrec)}/{nseeds} unrec_seed_share={len(unrec)/nseeds:.4f} "
          f"depth_censor_med_p10_p90={q3([e['depth_censor'] for e in unrec])} "
          f"depth_trough_med_p10_p90={q3([e['depth_trough'] for e in unrec])} "
          f"rebound_from_trough_med_p10_p90={q3([e['rebound'] for e in unrec])} "
          f"age_since_peak_days_med_p10_p90={q3([e['age_peak'] for e in unrec])} "
          f"age_since_trough_days_med_p10_p90={q3([e['age_trough'] for e in unrec])} "
          f"decline_days_med_p10_p90={q3([e['decline'] for e in unrec])} "
          f"depth_bk_le5_5to10_10to15_gt15={bd[0]}/{bd[1]}/{bd[2]}/{bd[3]} "
          f"age_bk_le20_21to60_61to120_gt120={ba[0]}/{ba[1]}/{ba[2]}/{ba[3]} "
          + " ".join(f"peak_yr{y}={sum(int(dates[e['peak']][:4])==y for e in unrec)}" for y in YEARS))

# 1451 expected max-DD recovery counts, for cross-check (recovered_same_year, recovered_by_end)
EXP1451_MAXDD = {"cold_pit250_Q1": ([15, 30, 2, 30, 24, 24], [30, 30, 30, 30, 30, 24], 30),
                 "panic_pit250_Q3": ([1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1], 1)}

for tag, q, seeds in CELLS:
    eqs = EQ05[tag]; nseeds = len(eqs)
    # full-period census
    per_seed = [all_episodes(eqs[k], 0, len(dates)-1) for k in range(nseeds)]
    tot = [len(e) for e in per_seed]
    unrec = [e for eps in per_seed for e in eps if e['rec'] is None]
    rec_totals = [e['total'] for eps in per_seed for e in eps if e['rec'] is not None]
    longest_rec = [max([e['total'] for e in eps if e['rec'] is not None], default=0) for eps in per_seed]
    print(f"CENSUS1456 {tag} scope=full cost=0.500% nseeds={nseeds} episodes_pooled={sum(tot)} "
          f"episodes_per_seed_med_p10_p90={q3(tot)} recovered_pooled={sum(tot)-len(unrec)} unrecovered_pooled={len(unrec)} "
          f"unrec_episode_share_pooled={len(unrec)/sum(tot):.4f} "
          f"underwater_day_share_med_p10_p90={q3([underwater_share(eqs[k], 0, len(dates)-1) for k in range(nseeds)])} "
          f"recovered_total_days_pooled_med_p10_p90={q3(rec_totals)} longest_recovered_per_seed_med_p10_p90={q3(longest_rec)}")
    unrec_line(tag, "full_at_sample_end_2026-12-11", unrec, nseeds)
    # yearly census (censor at year-end; eventual recovery searched to sample end)
    exp_same, exp_byend, exp_full = EXP1451_MAXDD[tag]
    for yi, y in enumerate(YEARS):
        idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
        lo, hi = max(idx[0]-1, 0), idx[-1]
        per_seed = [all_episodes(eqs[k], lo, hi) for k in range(nseeds)]
        tot = [len(e) for e in per_seed]
        unrec = [(k, e) for k, eps in enumerate(per_seed) for e in eps if e['rec'] is None]
        ev_rec, still_open, lag_after_ye, total_eventual = 0, 0, [], []
        for k, e in unrec:
            r = next((j for j in range(hi+1, len(dates)) if eqs[k][j] >= eqs[k][e['peak']]), None)
            if r is None: still_open += 1
            else: ev_rec += 1; lag_after_ye.append(r-hi); total_eventual.append(r-e['peak'])
        print(f"CENSUS1456 {tag} scope=yr{y} censor={dates[hi]} episodes_pooled={sum(tot)} "
              f"episodes_per_seed_med_p10_p90={q3(tot)} recovered_within_segment_pooled={sum(tot)-len(unrec)} "
              f"unrecovered_at_yearend_pooled={len(unrec)} unrec_episode_share_pooled={len(unrec)/sum(tot) if sum(tot) else 0:.4f} "
              f"underwater_day_share_med_p10_p90={q3([underwater_share(eqs[k], lo, hi) for k in range(nseeds)])} "
              f"unrec_eventually_recovered={ev_rec} unrec_still_open_at_sample_end={still_open} "
              f"lag_yearend_to_recovery_days_med_p10_p90={q3(lag_after_ye)} eventual_total_days_med_p10_p90={q3(total_eventual)}")
        unrec_line(tag, f"yr{y}_at_yearend", [e for _, e in unrec], nseeds)
        # yearly MAX-DD episode (1451口径): not recovered same year / by sample end
        meps = [episode(eqs[k], lo, hi) for k in range(nseeds)]
        rec_same = sum(e['rec'] is not None and int(dates[e['rec']][:4]) == y for e in meps)
        rec_byend = sum(e['rec'] is not None for e in meps)
        print(f"MAXDD1456 {tag} yr{y} maxdd_not_recovered_same_year_seeds={nseeds-rec_same}/{nseeds} "
              f"share={(nseeds-rec_same)/nseeds:.4f} maxdd_not_recovered_by_sample_end_seeds={nseeds-rec_byend}/{nseeds} "
              f"share={(nseeds-rec_byend)/nseeds:.4f} exp1451_recovered_same_year={exp_same[yi]} exp1451_recovered_by_end={exp_byend[yi]} "
              f"match1451={int(rec_same == exp_same[yi] and rec_byend == exp_byend[yi])}")
    feps = [episode(eqs[k]) for k in range(nseeds)]
    rec_full = sum(e['rec'] is not None for e in feps)
    print(f"MAXDD1456 {tag} scope=full maxdd_not_recovered_by_sample_end_seeds={nseeds-rec_full}/{nseeds} "
          f"share={(nseeds-rec_full)/nseeds:.4f} exp1451_recovered={exp_full} match1451={int(rec_full == exp_full)}")

print("TRIALS1456 trials=1_registration; 2_cells_named_by_task_after_1441/1446/1451(post-hoc, selection bias not corrected); 0 parameters searched/selected; no episode-inclusion depth threshold; depth/age buckets fixed descriptive bins declared in docstring, not searched; N=250/min60 from 1431/1436/1441 not swept")
print("NOTE1456 funnel_by_signal_year, trades_by_entry_year cold seed-pooled(not independent) panic deterministic; yr2026 partial to 2026-12-11; "
      "amt/turn NaN 2026-12-09..11, isST placeholder unverified; external float shares UNVERIFIED; "
      "episode=peak(last touch)->trough->first day equity>=peak, at most 1 unrecovered per seed per segment by construction; "
      "yearly segment incl prior day with peak reset at segment start (cross-year drawdown begun earlier is truncated, as 1451); "
      "year-end unrecovered is censoring, not permanent loss; eventual recovery searched to 2026-12-11; durations trading days; registration only, neither cell upgraded, no formal pass; paper only, no orders")
print("DONE1456")
