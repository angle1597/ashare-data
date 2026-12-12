#!/usr/bin/env python3
"""926: W4 yearly/monthly return distribution, worst consecutive losing
months, longest drawdown duration. Paper only, 0 new rules, 0 params searched.

W4 definition + portfolio bookkeeping verbatim 924 (=911/906 signal build,
script 44 run_single two-pass): entry day t: t-1 limit-up (R>=0.095),
t-2 not limit-up, main-board, valid[t-1], point-in-time non-ST[t-1],
Cf[t-1]>=3, rp60[t-1]<=0.5, open band O[t]/Cf[t-1] in [0.96,0.97].
Entry window 2021-01-04..2026-11-27 (t in [s+1,e), e=index of 2026-11-30),
2026 incomplete. Single stock full position, 30 seeds random pick among
same-day signals, capital busy until exit+1, buy open t, sell close t+1
(deferred while suspended/sealed limit-down), 100-share lot fraction f on
10000 capital, per-trade factor = 1+f*(r-cost), baseline cost=0.005.
Anchor: baseline terminal median 3.7996 (asserted).

Attribution / definitions (this item):
- Yearly/monthly factor per seed = product of trade factors whose ENTRY
  date falls in that year/calendar month; return = factor-1. Months span
  2021-01..2026-11 inclusive (71 months). A month with no taken trade has
  factor 1.0 / return 0; months with no SIGNAL at all are flagged
  no_signal and also return 0 (cash). Cross-seed median/p10/p90 reported;
  product of medians need not equal median terminal.
- Consecutive losing months: per seed, runs of calendar months with
  return<0 (a 0-return cash month BREAKS a run, stated); longest run,
  and worst cumulative return over any run / over fixed 3/6/12-month
  windows. Also computed on the cross-seed median monthly series.
- Drawdown duration, TRADING-DAY basis: equity is trade-to-trade stepwise
  (cash between trades, intra-trade path not counted, consistent with
  924 maxDD). Equity updates only at exit close; a peak is dated at the
  exit date attaining it (initial peak 1.0 dated 2021-01-04). An
  underwater episode runs from a peak until the first later exit with
  equity>=peak (recovery); if never recovered by window end it is
  censored at 2026-11-30 and flagged. Duration = panel trading-day index
  difference (recovery_idx - peak_idx); peak-to-trough likewise.
  Per seed: maxDD depth with its peak/trough/recovery dates, longest
  underwater episode; cross-seed median/p10/p90/max.
- Cost tiers 0.25%/0.5%/1% reuse same taken trades (factor recomputed).
- Weekly t / EW control verbatim 924 (event-level, ISO week of entry).
Trials: 0 strategy parameters searched; descriptive distribution only."""
import os, hashlib
from collections import defaultdict
from datetime import date
import numpy as np, pandas as pd

W = os.environ.get("W4_DATA_DIR", os.path.expanduser("~/workspace/18w-work"))
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
didx = {x: i for i, x in enumerate(days)}
s = didx["2021-01-04"]; e = didx["2026-11-30"]
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)

stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0)
sig = {}
for t in range(max(2, s), e):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = [int(i) for i in keep]
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
assert [stages[k] for k in stages] == [80600, 61470, 58272, 13001, 247]
total = sum(len(v) for v in sig.values())
print(f"ANCHOR signals={total} signal_days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
print(f"WINDOW entry {days[min(sig)]}..{days[max(sig)]} window_days={e-s} (2026 incomplete)")

CAPITAL = 10000.0
def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0

seed_trades = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s
    for en in sorted(sig):
        if en < free or en >= e: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_next_close(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x + 1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1), f=float(f),
                          yr=int(days[en][:4]), ym=days[en][:7]))
        free2 = x + 1
    seed_trades.append(taken)
print(f"TRADES per_seed median={np.median([len(t) for t in seed_trades]):.0f} "
      f"min={min(len(t) for t in seed_trades)} max={max(len(t) for t in seed_trades)} orig_median=150")
assert np.median([len(t) for t in seed_trades]) == 150

ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i)
        if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
            ev.append((en, float(C[x, i]/O[en, i]-1)))
print(f"EVENT n={len(ev)} mean_gross={np.mean([r for _, r in ev]):.4f} orig=0.0126")

# EW control + weekly t verbatim 924
ew_daily = {}
for t in range(s+1, e+1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    ew_daily[t] = float(np.mean(R[t, m])) if m.sum() else 0.0
ew_term = float(np.prod([1+ew_daily[t] for t in range(s+1, e+1)]))
def wk(t):
    ic = date.fromisoformat(days[t]).isocalendar(); return (ic[0], ic[1])
ew_week = {}
for t, r in ew_daily.items():
    k = wk(t); ew_week[k] = (1+ew_week[k])*(1+r)-1 if k in ew_week else r
ew_seg = {nm: float(np.prod([1+ew_daily[t] for t in ew_daily if int(days[t][:4]) in yrs]))
          for nm, yrs in (("2021-23",(2021,2022,2023)), ("2024-26",(2024,2025,2026)))}
print(f"EW terminal={ew_term:.4f} seg2021-23={ew_seg['2021-23']:.4f} seg2024-26={ew_seg['2024-26']:.4f} "
      f"(daily EW main valid nonST price>=3, no cost, {days[s+1]}..{days[e]})")
wk_ret = defaultdict(list)
for en, r in ev: wk_ret[wk(en)].append(r-0.005)
wmeans = np.array([np.mean(v) for v in wk_ret.values()])
t_wk = float(np.mean(wmeans)/(np.std(wmeans, ddof=1)/np.sqrt(len(wmeans))))
diffs = np.array([np.mean(v)-ew_week[k] for k, v in wk_ret.items() if k in ew_week])
t_diff = float(np.mean(diffs)/(np.std(diffs, ddof=1)/np.sqrt(len(diffs))))
print(f"WEEKLY t={t_wk:.3f} n_weeks={len(wmeans)} diff_vs_EW_t={t_diff:.3f} n_diff_weeks={len(diffs)} (event-level, cost 0.5%)")

def fac(tr, cost): return 1 + tr['f']*(tr['r']-cost)

# ---- cost tiers / terminal / segments / maxDD (924-consistent) ----
for cost in (0.0025, 0.005, 0.01):
    terms, dds = [], []; seg = defaultdict(list)
    for taken in seed_trades:
        eq = peak = 1.0; dd = 0.0; sf = defaultdict(lambda: 1.0)
        for tr in taken:
            g = fac(tr, cost); eq *= g; peak = max(peak, eq); dd = min(dd, eq/peak-1)
            sf["2021-23" if tr['yr'] <= 2023 else "2024-26"] *= g
        terms.append(eq); dds.append(dd)
        for k in ("2021-23","2024-26"): seg[k].append(sf[k])
    terms = np.array(terms)
    print(f"COST {cost:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} maxDD_med={np.median(dds):.4f} maxDD_worst={np.min(dds):.4f} "
          f"seg2021-23={np.median(seg['2021-23']):.4f} seg2024-26={np.median(seg['2024-26']):.4f}")
    if cost == 0.005:
        assert abs(np.median(terms)-3.7996) <= 0.002 and abs(np.percentile(terms,10)-2.8857) <= 0.002
        assert abs(np.median(seg['2021-23'])-2.6825) <= 0.002 and abs(np.median(seg['2024-26'])-1.3892) <= 0.002
        print("ANCHOR GATE PASSED baseline 0.5% med=3.7996 identical to 924/script44")

COST = 0.005
# ---- yearly distribution ----
sig_year = defaultdict(int)
for en, idxs in sig.items(): sig_year[int(days[en][:4])] += len(idxs)
print("YEARLY (entry-year attribution, cost 0.5%, factor=product of trade factors)")
for y in range(2021, 2027):
    facs, cnts = [], []
    for taken in seed_trades:
        g = 1.0; c = 0
        for tr in taken:
            if tr['yr'] == y: g *= fac(tr, COST); c += 1
        facs.append(g); cnts.append(c)
    facs = np.array(facs)
    print(f"YEAR {y}{' *incomplete' if y==2026 else ''} signals={sig_year[y]} taken_med={np.median(cnts):.0f} "
          f"factor_med={np.median(facs):.4f} p10={np.percentile(facs,10):.4f} p90={np.percentile(facs,90):.4f} "
          f"ret_med={np.median(facs)-1:+.4f} seeds_positive={np.mean(facs>1):.3f} "
          f"min={facs.min():.4f} max={facs.max():.4f}")

# ---- monthly distribution: 2021-01..2026-11 ----
months = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13)
          if (y, m) <= (2026, 11)]
assert len(months) == 71
sig_month = defaultdict(int)
for en, idxs in sig.items(): sig_month[days[en][:7]] += len(idxs)
# per-seed monthly returns matrix [seed, month]
M = np.zeros((30, len(months))); CNT = np.zeros((30, len(months)), dtype=int)
midx = {m: j for j, m in enumerate(months)}
for sd, taken in enumerate(seed_trades):
    mf = defaultdict(lambda: 1.0)
    for tr in taken:
        mf[tr['ym']] *= fac(tr, COST); CNT[sd, midx[tr['ym']]] += 1
    for m, g in mf.items(): M[sd, midx[m]] = g-1
med_m = np.median(M, axis=0)
no_sig = [m for m in months if sig_month[m] == 0]
print(f"MONTHS n={len(months)} 2021-01..2026-11 no_signal_months={len(no_sig)} {no_sig} "
      f"(return recorded 0, cash) signal_months={len(months)-len(no_sig)}")
print("MONTHLY_TABLE ym signals taken_med ret_med ret_p10 ret_p90 seeds_pos_share note")
for j, m in enumerate(months):
    note = "no_signal_ret0" if sig_month[m] == 0 else ("no_taken_med_ret0" if np.median(CNT[:, j]) == 0 else "")
    print(f"MONTH {m} signals={sig_month[m]} taken_med={np.median(CNT[:,j]):.0f} "
          f"ret_med={med_m[j]:+.4f} ret_p10={np.percentile(M[:,j],10):+.4f} ret_p90={np.percentile(M[:,j],90):+.4f} "
          f"seeds_pos={np.mean(M[:,j]>0):.3f} {note}")
# distribution summary on median series + pooled per-seed (active months only noted)
act = np.array([sig_month[m] > 0 for m in months])
for nm, arr in (("median_series_all71", med_m), ("median_series_signal_months", med_m[act])):
    print(f"MONTH_DIST {nm} n={len(arr)} pos={int((arr>0).sum())} neg={int((arr<0).sum())} zero={int((arr==0).sum())} "
          f"mean={arr.mean():+.4f} median={np.median(arr):+.4f} sd={arr.std(ddof=1):.4f} "
          f"p10={np.percentile(arr,10):+.4f} p90={np.percentile(arr,90):+.4f} "
          f"best={months[int(np.argmax(med_m))]}:{arr.max():+.4f} worst={months[int(np.argmin(med_m))]}:{arr.min():+.4f}")
pool = M[:, act].ravel()
print(f"MONTH_DIST pooled_seed_signal_months n={len(pool)} pos_share={np.mean(pool>0):.3f} "
      f"neg_share={np.mean(pool<0):.3f} zero_share={np.mean(pool==0):.3f} mean={pool.mean():+.4f} "
      f"median={np.median(pool):+.4f} p10={np.percentile(pool,10):+.4f} p90={np.percentile(pool,90):+.4f}")

# ---- consecutive losing months ----
def losing_runs(rets):
    """runs of ret<0; zero breaks. Returns list (start_idx, length, cum_ret)."""
    runs = []; j = 0
    while j < len(rets):
        if rets[j] < 0:
            k = j
            while k < len(rets) and rets[k] < 0: k += 1
            runs.append((j, k-j, float(np.prod(1+rets[j:k])-1))); j = k
        else: j += 1
    return runs
seed_longest, seed_worst_run = [], []
for sd in range(30):
    runs = losing_runs(M[sd])
    seed_longest.append(max((l for _, l, _ in runs), default=0))
    seed_worst_run.append(min((c for _, _, c in runs), default=0.0))
seed_longest = np.array(seed_longest); seed_worst_run = np.array(seed_worst_run)
runs_med = losing_runs(med_m)
print(f"LOSING_RUNS per_seed longest_months med={np.median(seed_longest):.0f} p90={np.percentile(seed_longest,90):.0f} "
      f"max={seed_longest.max()} min={seed_longest.min()} dist={ {int(v): int((seed_longest==v).sum()) for v in sorted(set(seed_longest))} }")
print(f"LOSING_RUNS per_seed worst_run_cumret med={np.median(seed_worst_run):+.4f} "
      f"p10={np.percentile(seed_worst_run,10):+.4f} worst={seed_worst_run.min():+.4f}")
print(f"LOSING_RUNS median_series n_runs={len(runs_med)} longest={max((l for _,l,_ in runs_med), default=0)} "
      f"worst_cum={min((c for _,_,c in runs_med), default=0):+.4f}")
for j, l, c in sorted(runs_med, key=lambda x: x[2]):
    print(f"  MED_RUN {months[j]}..{months[j+l-1]} len={l} cum_ret={c:+.4f}")
# worst seed detail (longest, tie -> worst cum)
cand = [sd for sd in range(30) if seed_longest[sd] == seed_longest.max()]
wsd = min(cand, key=lambda sd: seed_worst_run[sd])
for j, l, c in sorted(losing_runs(M[wsd]), key=lambda x: (-x[1], x[2])):
    print(f"  WORST_SEED_RUN seed={wsd} {months[j]}..{months[j+l-1]} len={l} cum_ret={c:+.4f}")
# fixed-window worst (median series + per-seed median of worst)
for k in (3, 6, 12):
    wmed = min((float(np.prod(1+med_m[j:j+k])-1), months[j]) for j in range(len(months)-k+1))
    wseed = [min(float(np.prod(1+M[sd, j:j+k])-1) for j in range(len(months)-k+1)) for sd in range(30)]
    print(f"WORST_WINDOW {k}m median_series={wmed[0]:+.4f} from {wmed[1]} "
          f"per_seed_worst med={np.median(wseed):+.4f} worst_seed={np.min(wseed):+.4f}")

# ---- drawdown duration (trading days, trade-to-trade equity) ----
def dd_episodes(taken):
    """points: (idx, equity) initial + each exit. Episodes peak->recovery/end."""
    pts = [(s, 1.0)]; eq = 1.0
    for tr in taken:
        eq *= fac(tr, COST); pts.append((tr['ex'], eq))
    eps = []; peak_i, peak_v = pts[0]; trough_i, trough_v = pts[0]
    for idx, v in pts[1:]:
        if v >= peak_v:
            if trough_v < peak_v:
                eps.append(dict(peak_i=peak_i, peak_v=peak_v, trough_i=trough_i,
                                trough_v=trough_v, rec_i=idx, censored=False))
            peak_i, peak_v = idx, v; trough_i, trough_v = idx, v
        elif v < trough_v:
            trough_i, trough_v = idx, v
    if trough_v < peak_v:
        eps.append(dict(peak_i=peak_i, peak_v=peak_v, trough_i=trough_i,
                        trough_v=trough_v, rec_i=e, censored=True))
    for ep in eps:
        ep['depth'] = ep['trough_v']/ep['peak_v']-1
        ep['dur_peak_rec_td'] = ep['rec_i']-ep['peak_i']
        ep['dur_peak_trough_td'] = ep['trough_i']-ep['peak_i']
        ep['dur_trough_rec_td'] = ep['rec_i']-ep['trough_i']
    return eps

all_long, all_maxdd, all_maxdd_dur, n_eps, n_cens = [], [], [], [], []
seed_detail = []
for sd, taken in enumerate(seed_trades):
    eps = dd_episodes(taken)
    longest = max(eps, key=lambda x: x['dur_peak_rec_td'])
    deepest = min(eps, key=lambda x: x['depth'])
    all_long.append(longest['dur_peak_rec_td']); all_maxdd.append(deepest['depth'])
    all_maxdd_dur.append(deepest['dur_peak_rec_td']); n_eps.append(len(eps))
    n_cens.append(sum(ep['censored'] for ep in eps))
    seed_detail.append((sd, longest, deepest))
for nm, arr in (("longest_underwater_td", all_long), ("maxDD_depth", all_maxdd),
                ("maxDD_episode_dur_td", all_maxdd_dur), ("n_episodes", n_eps)):
    a = np.array(arr, dtype=float)
    print(f"DD {nm} med={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} "
          f"min={a.min():.4f} max={a.max():.4f}")
print(f"DD censored_episodes_total={sum(n_cens)} seeds_with_censored={sum(1 for c in n_cens if c>0)}/30 "
      f"(unrecovered at 2026-11-30, duration to window end)")
# median-seed detail: seed whose longest duration is median (closest, tie lowest seed)
med_long = np.median(all_long)
msd = min(range(30), key=lambda sd: (abs(all_long[sd]-med_long), sd))
for label, sd in (("MEDIAN_LONGEST_SEED", msd),
                  ("WORST_LONGEST_SEED", int(np.argmax(all_long))),
                  ("DEEPEST_SEED", int(np.argmin(all_maxdd)))):
    _, longest, deepest = seed_detail[sd]
    for kind, ep in (("longest", longest), ("deepest", deepest)):
        print(f"DD_DETAIL {label} seed={sd} {kind} depth={ep['depth']:+.4f} "
              f"peak={days[ep['peak_i']]}({ep['peak_v']:.4f}) trough={days[ep['trough_i']]}({ep['trough_v']:.4f}) "
              f"recovery={'CENSORED@'+days[ep['rec_i']] if ep['censored'] else days[ep['rec_i']]} "
              f"dur_peak_rec_td={ep['dur_peak_rec_td']} peak_trough_td={ep['dur_peak_trough_td']} "
              f"trough_rec_td={ep['dur_trough_rec_td']}")
# calendar-day equivalents for the median-longest seed (context only)
_, longest, _ = seed_detail[msd]
cal = (date.fromisoformat(days[longest['rec_i']]) - date.fromisoformat(days[longest['peak_i']])).days
print(f"DD_DETAIL median_longest calendar_days_peak_rec={cal} (context; headline is trading days)")
print("DONE trials=0 params searched, descriptive only, paper only")
