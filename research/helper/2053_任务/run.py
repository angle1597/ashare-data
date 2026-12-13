#!/usr/bin/env python3
"""HELPER 2053: both-hot right-tail missing, 2024/2025/2026 yearly.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292).
Frozen definitions reused from 2038/2043/2048: mirror episode = prior10>=50%
(C[t0]/C[t0-10]-1>=0.50), consecutive days merged, head t0; features at t0-10
with same 20d window (t0-29..t0-10); both_hot = vol20>=0.0446337 and
turn20>=6.06064 (p75 of kept 3410 t0-10 dist, full-sample post-hoc,
non-tradable: at t0-10 future +50% completion unknown). Right tail =
fwd10=C[t0+10]/C[t0]-1>=+50% close-to-close hypothetical (fill unverified).
This item: 2024/2025/2026 yearly both_hot vs rest tail share/count, gap
arithmetic (expected at rest share, deficit contribution), leave-one-year-out
of 2024-26, to describe single-year vs late-segment regularity. trials=0."""
import numpy as np, os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')

BASE = os.path.expanduser("~/workspace/18w-work")
paths = [f"{BASE}/data/cache_full5_v2.npz", f"{BASE}/bs_aligned_v2.npz",
         f"{BASE}/turn_aligned_v2.npz"]
for p in paths:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"manifest {p} sha256={h.hexdigest()} bytes={os.path.getsize(p)}")

c = np.load(paths[0]); C = c['C'].astype(float)
days = [str(d) for d in c['days']]; syms = c['syms']
b = np.load(paths[1]); isST = b['isST']; amt = b['amt'].astype(float)
t_ = np.load(paths[2]); turn = t_['turn'].astype(float)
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

rows_m10, keep = [], []
for j, t, ln in chase_eps:
    v = feat_at(t - 10, j)
    if v is not None:
        rows_m10.append(v); keep.append((j, t))
K = np.array(rows_m10)
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t in keep])
years = np.array([int(days[t][:4]) for _, t in keep])
vol_thr = float(np.quantile(K[:, 3], .75)); turn_thr = float(np.quantile(K[:, 2], .75))
print(f"HOT thresholds (p75 kept t0-10, full-sample descriptive): vol20>={vol_thr:.6g} turn20>={turn_thr:.6g}")
both = (K[:, 3] >= vol_thr) & (K[:, 2] >= turn_thr)
rest = ~both
tail = fwd >= 0.50
print(f"both_hot n={int(both.sum())} tail={int((both&tail).sum())} share={np.mean(tail[both])*100:.2f}%")
print(f"rest n={int(rest.sum())} tail={int((rest&tail).sum())} share={np.mean(tail[rest])*100:.2f}%")
print(f"all n={len(K)} tail={int(tail.sum())} share={np.mean(tail)*100:.2f}% fwd_finite={int(np.isfinite(fwd).sum())}/{len(fwd)}")

def cell(m):
    n = int(m.sum()); k = int((m & tail).sum())
    return n, k, (k / n if n else np.nan)

def stats_line(nm, m):
    x = fwd[m]; q = np.quantile(x, [.1, .5, .9])
    nets = " ".join(f"net{c*100:g}%_med={np.median(x-c):+.4f},mean={np.mean(x-c):+.4f}"
                    for c in (0.0025, 0.005, 0.01))
    print(f"{nm} n={int(m.sum())} tail={int((m&tail).sum())} share={np.mean(tail[m])*100:.2f}% "
          f"fwd10 mean={x.mean():+.4f} p10/med/p90={q[0]:+.4f}/{q[1]:+.4f}/{q[2]:+.4f} {nets}")

print("\ngroup fwd10 (2024-26 scope, for P2; gross, net=gross-cost flat):")
late = (years >= 2024) & (years <= 2026)
stats_line("2024-26 both_hot", both & late)
stats_line("2024-26 rest", rest & late)
stats_line("2024-26 all", late)
print("group fwd10 (full sample anchors):")
stats_line("all both_hot", both); stats_line("all rest", rest); stats_line("all kept", np.ones(len(K), bool))

print("\nyearly 2024-26 (+2021-23 reference): both vs rest tail, gap arithmetic")
print("(expected_both_tail = both_n * rest_share_same_period; deficit = expected - actual; descriptive arithmetic, no test)")
deficits = {}
for lab, ym in [("2021-23(ref)", (years >= 2021) & (years <= 2023)),
                ("2024", years == 2024), ("2025", years == 2025), ("2026", years == 2026),
                ("2024-26", late)]:
    bn, bk, bs = cell(both & ym); rn, rk, rs = cell(rest & ym); an, ak, as_ = cell(ym)
    exp = bn * rs; deficit = exp - bk
    deficits[lab] = deficit
    ratio = bs / rs if rs > 0 else np.nan
    print(f"{lab}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | "
          f"all n={an} tail={ak} share={as_*100:.2f}% | diff_both-rest={(bs-rs)*100:+.2f}pp ratio={ratio:.3f} | "
          f"both_share_of_eps={bn/an*100:.1f}% both_share_of_tails={bk/ak*100:.1f}% | "
          f"expected_both_tail_at_rest_share={exp:.2f} deficit={deficit:+.2f}")

tot_def = sum(deficits[str(y)] for y in (2024, 2025, 2026))
print(f"\ndeficit decomposition 2024-26 (sum of yearly deficits={tot_def:.2f}; note pooled 2024-26 deficit={deficits['2024-26']:.2f} differs by weighting):")
for y in (2024, 2025, 2026):
    print(f"  {y} deficit={deficits[str(y)]:+.2f} contribution={deficits[str(y)]/tot_def*100:.1f}% of yearly-sum deficit")

print("\nyears both_share < rest_share within 2024-26:")
below = []
for y in (2024, 2025, 2026):
    _, _, bs = cell(both & (years == y)); _, _, rs = cell(rest & (years == y))
    below.append(bs < rs)
    print(f"  {y} both {bs*100:.2f}% vs rest {rs*100:.2f}% below={bs < rs}")
print(f"  count_below={sum(below)}/3")

print("\nleave-one-year-out of 2024-26 (does gap survive removing any single year?):")
for y in (2024, 2025, 2026):
    ym = late & (years != y)
    bn, bk, bs = cell(both & ym); rn, rk, rs = cell(rest & ym)
    print(f"  excl {y}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | "
          f"diff={(bs-rs)*100:+.2f}pp ratio={bs/rs:.3f} expected={bn*rs:.2f} deficit={bn*rs-bk:+.2f}")

print("\neach single year alone vs other two pooled already shown; cumulative 2024, 2024-25, 2024-26:")
for lab, ym in [("2024", years == 2024), ("2024-25", (years >= 2024) & (years <= 2025)), ("2024-26", late)]:
    bn, bk, bs = cell(both & ym); rn, rk, rs = cell(rest & ym)
    print(f"  {lab}: both {bk}/{bn}={bs*100:.2f}% rest {rk}/{rn}={rs*100:.2f}% diff={(bs-rs)*100:+.2f}pp")

print("\nper-year fwd10 median/mean/p90 (context, descriptive):")
for y in (2024, 2025, 2026):
    for nm, m in [("both", both), ("rest", rest)]:
        x = fwd[m & (years == y)]
        print(f"  {y} {nm} n={len(x)} med={np.median(x):+.4f} mean={x.mean():+.4f} p90={np.quantile(x,.9):+.4f} max={x.max():+.4f}")

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_anchor2038", len(K) == 3410))
checks.append(("both542_rest2868_anchor2043", int(both.sum()) == 542 and int(rest.sum()) == 2868))
checks.append(("tail_anchor2048_both10_rest88", int((both&tail).sum()) == 10 and int((rest&tail).sum()) == 88))
checks.append(("late_anchor2048_both3of345_rest55of1642",
               cell(both & late)[:2] == (345, 3) and cell(rest & late)[:2] == (1642, 55)))
checks.append(("yearly_late_sums_to_late",
               sum(cell(both & (years == y))[0] for y in (2024, 2025, 2026)) == 345
               and sum(cell(both & (years == y))[1] for y in (2024, 2025, 2026)) == 3
               and sum(cell(rest & (years == y))[0] for y in (2024, 2025, 2026)) == 1642
               and sum(cell(rest & (years == y))[1] for y in (2024, 2025, 2026)) == 55))
checks.append(("fwd_finite_all", bool(np.isfinite(fwd).all())))
checks.append(("thresholds_anchor2043", abs(vol_thr - 0.0446337) < 1e-6 and abs(turn_thr - 6.06064) < 1e-4))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials=0 (no search/model/rule/threshold scan; fixed frozen definitions from 2043/2048, "
      "descriptive yearly decomposition only, no pass claim per 292)")
print("limits: turn % assumed from 2007 unverified; price adjustment unverified; fwd10 close-to-close "
      "hypothetical, sealed limit-up/suspension fill not simulated unverified; C[t+10] NaN excluded "
      "in eligibility (bias unverified); episodes overlap not independent; 2026 incomplete year "
      "(signals to 2026-11-24); both_hot yearly tail counts are 0-few, shares noisy; "
      "expected/deficit is arithmetic at rest share, not a statistical test")
