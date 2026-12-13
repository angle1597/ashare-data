#!/usr/bin/env python3
"""HELPER 2043: post-episode 10d net return of 'hot' mirror (chase) episodes.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292).
Frozen definitions reused from 2024/2028/2033/2038:
 eligibility (signal day t): main-board v2 panel, point-in-time non-ST, close>=3,
   future10 finite, prior20 finite, feature-finite (cnt>=10, nret>=15);
 chase (mirror) = C[t]/C[t-10]-1 >= 0.50; episode = consecutive panel-days same
   stock merged, first day t0; features at t0-10 with same 20d definitions
   (window t0-29..t0-10): turn20=mean turn (% assumed, unverified),
   vol20=std daily ret ddof=1. Kept episodes = t0-10 feature-finite (2038: 3410).
'HOT' descriptive grouping (post-hoc, NOT tradable, NOT a rule): vol20(t0-10)
 and/or turn20(t0-10) >= p75 of the kept chase t0-10 distribution itself
 (existing-distribution quantile from 2038 population; full-sample quantile,
 fixed quartile, no scan). At t0-10 one cannot know the stock will complete
 +50% by t0, so membership uses future information by construction.
Post return: fwd10 = C[t0+10]/C[t0]-1 (close-to-close, hypothetical; sealed
 limit-up fill / suspension not simulated, unverified); net = fwd10 - cost
 (flat, costs 0.25/0.5/1%)."""
import numpy as np, os, warnings
from collections import Counter, defaultdict
from datetime import date
warnings.filterwarnings('ignore')

BASE = os.path.expanduser("~/workspace/18w-work")
c = np.load(f"{BASE}/data/cache_full5_v2.npz"); C = c['C'].astype(float)
days = [str(d) for d in c['days']]; syms = c['syms']
b = np.load(f"{BASE}/bs_aligned_v2.npz"); isST = b['isST']; amt = b['amt'].astype(float)
t_ = np.load(f"{BASE}/turn_aligned_v2.npz"); turn = t_['turn'].astype(float)
assert (b['days'] == c['days']).all() and (t_['days'] == c['days']).all()
assert (b['syms'] == syms).all() and (t_['syms'] == syms).all()
T, N = C.shape
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

with np.errstate(invalid='ignore', divide='ignore'):
    mcap_daily = np.where((turn > 0) & np.isfinite(amt), amt / (turn / 100.0), np.nan)
    R = np.full_like(C, np.nan); R[1:] = C[1:] / C[:-1] - 1

chase_pairs, funnel = [], Counter()
for t in range(20, T - 10):
    lo = t - 19
    tw, mw, aw = turn[lo:t+1], mcap_daily[lo:t+1], amt[lo:t+1]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw), axis=0)
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan), axis=0)
        mcap20 = np.nanmedian(mw, axis=0)
        amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan), axis=0)
        vol20 = np.nanstd(R[lo:t+1], axis=0, ddof=1)
    nret = np.sum(np.isfinite(R[lo:t+1]), axis=0)
    prior20 = C[t] / C[t-20] - 1
    fut = C[t+10] / C[t] - 1
    prior10 = C[t] / C[t-10] - 1
    base = np.isfinite(C[t])
    funnel['finite_close'] += int(base.sum())
    funnel['nonST'] += int((base & ~isST[t]).sum())
    funnel['price>=3'] += int((base & ~isST[t] & (C[t] >= 3)).sum())
    elig = (base & ~isST[t] & (C[t] >= 3) & np.isfinite(fut) & np.isfinite(prior20)
            & np.isfinite(mcap20) & (mcap20 > 0) & np.isfinite(turn20) & (turn20 > 0)
            & np.isfinite(vol20) & np.isfinite(amt20) & (amt20 > 0)
            & (cnt >= 10) & (nret >= 15))
    funnel['eligible'] += int(elig.sum())
    for j in np.where(elig & np.isfinite(prior10) & (prior10 >= 0.50))[0]:
        chase_pairs.append((int(j), t))

def episodes(pairs):
    eps = []
    for j, t in sorted(pairs):
        if eps and eps[-1][0] == j and eps[-1][1] + eps[-1][2] == t:
            eps[-1] = (j, eps[-1][1], eps[-1][2] + 1)
        else:
            eps.append((j, t, 1))
    return eps

chase_eps = episodes(chase_pairs)
print(f"signal_days {days[20]}..{days[T-11]} funnel(stock-days) {dict(funnel)}")
print(f"chase_stock_days={len(chase_pairs)} chase_episodes={len(chase_eps)}")
yr = Counter(days[e[1]][:4] for e in chase_eps)
print("chase episodes_by_year " + " ".join(f"{y}={yr[y]}" for y in sorted(yr)))

def feat_at(t, j):
    lo = t - 19
    if lo < 0: return None
    tw, mw, aw = turn[lo:t+1, j], mcap_daily[lo:t+1, j], amt[lo:t+1, j]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw)); nret = np.sum(np.isfinite(R[lo:t+1, j]))
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan))
        mcap20 = np.nanmedian(mw); amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan))
        vol20 = np.nanstd(R[lo:t+1, j], ddof=1)
    prior20 = C[t, j] / C[t-20, j] - 1 if t >= 20 else np.nan
    v = np.array([mcap20/1e8, amt20/1e8, turn20, vol20, prior20])
    if not (np.isfinite(v).all() and v[0] > 0 and v[1] > 0 and v[2] > 0 and cnt >= 10 and nret >= 15):
        return None
    return v

rows, keep = [], []
for j, t, _ in chase_eps:
    v = feat_at(t - 10, j)
    if v is not None:
        rows.append(v); keep.append((j, t))
K = np.array(rows)  # cols: mcap, amt, turn20, vol20, prior20 at t0-10
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")
turn_m10, vol_m10 = K[:, 2], K[:, 3]
for nm, x in [("turn20_m10", turn_m10), ("vol20_m10", vol_m10)]:
    q = np.quantile(x, [.1, .25, .5, .75, .9])
    print(f"{nm} p10/p25/med/p75/p90 = {q[0]:.4g}/{q[1]:.4g}/{q[2]:.4g}/{q[3]:.4g}/{q[4]:.4g}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t in keep])
years = np.array([int(days[t][:4]) for _, t in keep])
print(f"fwd10 finite={int(np.isfinite(fwd).sum())}/{len(fwd)}")

# fixed-quartile descriptive grouping (post-hoc, not a rule)
vol_thr = float(np.quantile(vol_m10, .75)); turn_thr = float(np.quantile(turn_m10, .75))
print(f"HOT thresholds (p75 of kept chase t0-10 dist, full-sample, descriptive): "
      f"vol20>={vol_thr:.6g} turn20>={turn_thr:.6g}")
groups = {
    "both_hot": (vol_m10 >= vol_thr) & (turn_m10 >= turn_thr),
    "vol_hot": vol_m10 >= vol_thr,
    "turn_hot": turn_m10 >= turn_thr,
    "neither_hot": (vol_m10 < vol_thr) & (turn_m10 < turn_thr),
}
groups["rest_not_both"] = ~groups["both_hot"]
groups["rest_not_vol"] = ~groups["vol_hot"]
groups["rest_not_turn"] = ~groups["turn_hot"]
groups["all_kept"] = np.ones(len(K), bool)

def ks(a, b_):
    a, b_ = np.sort(a), np.sort(b_)
    grid = np.concatenate([a, b_])
    return float(np.max(np.abs(np.searchsorted(a, grid, 'right')/len(a)
                               - np.searchsorted(b_, grid, 'right')/len(b_))))

def stats_line(nm, m):
    x = fwd[m]; q = np.quantile(x, [.1, .25, .5, .75, .9])
    nets = " ".join(f"net{c*100:g}%_med={np.median(x-c):+.4f},mean={np.mean(x-c):+.4f}"
                    for c in (0.0025, 0.005, 0.01))
    print(f"{nm} n={int(m.sum())} share={m.mean()*100:.1f}% vol_med={np.median(vol_m10[m]):.4g} "
          f"turn_med={np.median(turn_m10[m]):.4g} fwd10 mean={x.mean():+.4f} "
          f"p10/p25/med/p75/p90={q[0]:+.4f}/{q[1]:+.4f}/{q[2]:+.4f}/{q[3]:+.4f}/{q[4]:+.4f} "
          f"win>0={np.mean(x>0)*100:.1f}% ge+50%={np.mean(x>=0.5)*100:.2f}% le-20%={np.mean(x<=-0.2)*100:.1f}% {nets}")

print("\ngroup fwd10 distribution (gross; net=gross-cost flat):")
for nm in ["all_kept", "both_hot", "rest_not_both", "vol_hot", "rest_not_vol",
           "turn_hot", "rest_not_turn", "neither_hot"]:
    stats_line(nm, groups[nm])

print("\nhot vs rest differences (descriptive; episodes overlap, naive t inflated):")
for hot, rest in [("both_hot", "rest_not_both"), ("vol_hot", "rest_not_vol"),
                  ("turn_hot", "rest_not_turn")]:
    a, b_ = fwd[groups[hot]], fwd[groups[rest]]
    se = np.sqrt(a.var(ddof=1)/len(a) + b_.var(ddof=1)/len(b_))
    print(f"{hot} minus {rest}: mean_diff={a.mean()-b_.mean():+.4f} med_diff={np.median(a)-np.median(b_):+.4f} "
          f"KS_fwd={ks(a,b_):.3f} welch_t_naive={(a.mean()-b_.mean())/se:+.2f}")

# weekly aggregation by t0 ISO week: paired weeks both groups present
def wk(t):
    d = date.fromisoformat(days[t]); iso = d.isocalendar(); return (iso[0], iso[1])
weeks = [wk(t) for _, t in keep]
print("\nweekly (t0 ISO week) paired mean fwd10 diff, weeks with both groups:")
for hot, rest in [("both_hot", "rest_not_both"), ("vol_hot", "rest_not_vol"),
                  ("turn_hot", "rest_not_turn")]:
    dh, dr = defaultdict(list), defaultdict(list)
    for i, w in enumerate(weeks):
        (dh if groups[hot][i] else dr)[w].append(fwd[i])
    common = sorted(set(dh) & set(dr))
    diffs = np.array([np.mean(dh[w]) - np.mean(dr[w]) for w in common])
    tstat = diffs.mean() / (diffs.std(ddof=1) / np.sqrt(len(diffs))) if len(diffs) > 1 else np.nan
    print(f"{hot} vs {rest}: paired_weeks={len(common)} weekly_mean_diff={diffs.mean():+.4f} "
          f"weekly_med_diff={np.median(diffs):+.4f} weekly_t={tstat:+.2f} "
          f"share_weeks_hot_better={np.mean(diffs>0)*100:.1f}%")

print("\nsegments (fwd10 median/mean, net0.5% median):")
for lab, ym in [("2021-23", (years >= 2021) & (years <= 2023)),
                ("2024-26", (years >= 2024) & (years <= 2026))]:
    for nm in ["both_hot", "rest_not_both", "vol_hot", "rest_not_vol", "turn_hot", "rest_not_turn"]:
        m = groups[nm] & ym; x = fwd[m]
        print(f"{lab} {nm} n={int(m.sum())} med={np.median(x):+.4f} mean={x.mean():+.4f} "
              f"net0.5_med={np.median(x-0.005):+.4f} win>0={np.mean(x>0)*100:.1f}%")

print("\nyearly hot vs rest (fwd10 median/mean):")
for y in range(2020, 2027):
    ym = years == y
    if ym.sum() == 0: continue
    out = []
    for nm in ["both_hot", "rest_not_both", "vol_hot", "rest_not_vol", "turn_hot", "rest_not_turn"]:
        m = groups[nm] & ym; x = fwd[m]
        out.append(f"{nm} n={int(m.sum())} med={np.median(x):+.4f} mean={x.mean():+.4f}" if len(x) else f"{nm} n=0")
    print(f"{y} " + " | ".join(out))

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_anchor2038", len(K) == 3410))
checks.append(("vol_turn_med_anchor2038",
               abs(np.median(vol_m10) - 0.03265) < 5e-5 and abs(np.median(turn_m10) - 3.22) < 5e-3))
checks.append(("fwd_finite_all", bool(np.isfinite(fwd).all())))
checks.append(("partition_both_rest", int(groups['both_hot'].sum() + groups['rest_not_both'].sum()) == len(K)))
checks.append(("hot_shares_quartile", abs(groups['vol_hot'].mean() - 0.25) < 0.01
               and abs(groups['turn_hot'].mean() - 0.25) < 0.01))
checks.append(("net_shift_identity",
               abs(np.median(fwd - 0.005) - (np.median(fwd) - 0.005)) < 1e-12))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials2043=3 descriptive comparisons (both/vol/turn hot vs rest), fixed p75 quartile, "
      "no threshold scan, no model, no rule, no pass claim (292); grouping is post-hoc and "
      "non-tradable (membership needs future +50% completion; p75 is full-sample)")
print("limits: turn % assumed from 2007口径 unverified; prices adjustment口径 unverified; "
      "fwd10 close-to-close hypothetical, sealed limit-up/suspension fill not simulated unverified; "
      "C[t+10] NaN excluded in eligibility (bias unverified); episodes overlap across stocks/time, "
      "not independent, naive t inflated; 2020/2026 incomplete years")
