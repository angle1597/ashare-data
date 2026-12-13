#!/usr/bin/env python3
"""HELPER 2048: composition of missing right tail in both-hot mirror episodes.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292).
Frozen definitions reused from 2038/2043: mirror episode = prior10>=50%,
consecutive days merged, head t0; features at t0-10 (window t0-29..t0-10),
both_hot = vol20 & turn20 >= p75 of kept t0-10 dist (post-hoc, non-tradable).
Right tail = fwd10=C[t0+10]/C[t0]-1 >= 0.50 (close-to-close hypothetical).
This item: yearly right-tail count/share in both_hot vs rest; head features
at t0 and t0-10 for right-tail vs non-right-tail (overall and by group).
Features (same 20d definitions): mcap20/amt20 (1e8), turn20 (% assumed,
unverified), vol20, prior20; plus at t0: prior10 gain and close price."""
import numpy as np, os, warnings
from collections import Counter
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

rows_m10, rows_t0, keep, seglen = [], [], [], []
for j, t, ln in chase_eps:
    v = feat_at(t - 10, j)
    if v is not None:
        rows_m10.append(v); keep.append((j, t)); seglen.append(ln)
        v0 = feat_at(t, j)
        rows_t0.append(v0 if v0 is not None else np.full(5, np.nan))
K = np.array(rows_m10); K0 = np.array(rows_t0); seglen = np.array(seglen)
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")
print(f"t0 feature finite={int(np.isfinite(K0).all(axis=1).sum())}/{len(K)}")
turn_m10, vol_m10 = K[:, 2], K[:, 3]
for nm, x in [("turn20_m10", turn_m10), ("vol20_m10", vol_m10)]:
    q = np.quantile(x, [.1, .25, .5, .75, .9])
    print(f"{nm} p10/p25/med/p75/p90 = {q[0]:.4g}/{q[1]:.4g}/{q[2]:.4g}/{q[3]:.4g}/{q[4]:.4g}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t in keep])
prior10_t0 = np.array([C[t, j] / C[t-10, j] - 1 for j, t in keep])
price_t0 = np.array([C[t, j] for j, t in keep])
years = np.array([int(days[t][:4]) for _, t in keep])
print(f"fwd10 finite={int(np.isfinite(fwd).sum())}/{len(fwd)}")

vol_thr = float(np.quantile(vol_m10, .75)); turn_thr = float(np.quantile(turn_m10, .75))
print(f"HOT thresholds (p75 of kept chase t0-10 dist, full-sample, descriptive): "
      f"vol20>={vol_thr:.6g} turn20>={turn_thr:.6g}")
both = (vol_m10 >= vol_thr) & (turn_m10 >= turn_thr)
rest = ~both
tail = fwd >= 0.50
print(f"both_hot n={int(both.sum())} tail={int((both&tail).sum())} share={np.mean(tail[both])*100:.2f}%")
print(f"rest n={int(rest.sum())} tail={int((rest&tail).sum())} share={np.mean(tail[rest])*100:.2f}%")
print(f"all n={len(K)} tail={int(tail.sum())} share={np.mean(tail)*100:.2f}%")

# group fwd distribution for P2 (same as 2043, for fixed table)
def stats_line(nm, m):
    x = fwd[m]; q = np.quantile(x, [.1, .25, .5, .75, .9])
    nets = " ".join(f"net{c*100:g}%_med={np.median(x-c):+.4f},mean={np.mean(x-c):+.4f}"
                    for c in (0.0025, 0.005, 0.01))
    print(f"{nm} n={int(m.sum())} fwd10 mean={x.mean():+.4f} "
          f"p10/p25/med/p75/p90={q[0]:+.4f}/{q[1]:+.4f}/{q[2]:+.4f}/{q[3]:+.4f}/{q[4]:+.4f} "
          f"win>0={np.mean(x>0)*100:.1f}% ge+50%={np.mean(x>=0.5)*100:.2f}% {nets}")
print("\ngroup fwd10 distribution (gross; net=gross-cost flat):")
stats_line("all_kept", np.ones(len(K), bool))
stats_line("both_hot", both); stats_line("rest_not_both", rest)
stats_line("tail_ge50", tail); stats_line("non_tail", ~tail)

print("\nyearly right-tail (fwd10>=+50%) count/share: both_hot vs rest vs all")
for y in range(2020, 2027):
    ym = years == y
    if ym.sum() == 0: continue
    def cell(m):
        n = int(m.sum()); k = int((m & tail).sum())
        return f"n={n} tail={k} share={k/n*100:.2f}%" if n else "n=0"
    print(f"{y} both_hot {cell(both&ym)} | rest {cell(rest&ym)} | all {cell(ym)}")

print("\nsegments right-tail:")
for lab, ym in [("2021-23", (years >= 2021) & (years <= 2023)),
                ("2024-26", (years >= 2024) & (years <= 2026))]:
    def cell(m):
        n = int(m.sum()); k = int((m & tail).sum())
        return f"n={n} tail={k} share={k/n*100:.2f}%" if n else "n=0"
    print(f"{lab} both_hot {cell(both&ym)} | rest {cell(rest&ym)} | all {cell(ym)}")

# composition: where do tail episodes sit?
print(f"\ntail composition: of {int(tail.sum())} tail episodes, both_hot={int((both&tail).sum())} "
      f"({np.mean(both[tail])*100:.1f}%) vs both_hot share of all episodes {np.mean(both)*100:.1f}%; "
      f"rest={int((rest&tail).sum())} ({np.mean(rest[tail])*100:.1f}%)")
# expected under equal share (descriptive arithmetic only)
exp_both = both.sum() * tail.mean()
print(f"expected both_hot tail under overall share {tail.mean()*100:.2f}%: {exp_both:.1f} vs actual {int((both&tail).sum())}")

# head features: tail vs non-tail, overall / both / rest
feat_names = ["mcap20_1e8", "amt20_1e8", "turn20", "vol20", "prior20"]
def feat_block(label, scope):
    print(f"\nhead features {label}: tail n={int((scope&tail).sum())} vs non-tail n={int((scope&~tail).sum())} "
          f"(median tail/non-tail, std-diff of means)")
    for when, Mat in [("t0-10", K), ("t0", K0)]:
        for i, fn in enumerate(feat_names):
            a = Mat[scope & tail, i]; bb = Mat[scope & ~tail, i]
            a = a[np.isfinite(a)]; bb = bb[np.isfinite(bb)]
            sd = np.sqrt((a.var(ddof=1) + bb.var(ddof=1)) / 2) if len(a) > 1 else np.nan
            d = (a.mean() - bb.mean()) / sd if sd and np.isfinite(sd) else np.nan
            print(f"  {when} {fn}: med {np.median(a):.4g}/{np.median(bb):.4g} "
                  f"mean {a.mean():.4g}/{bb.mean():.4g} std_diff={d:+.3f} (n_finite {len(a)}/{len(bb)})")
    for fn, arr in [("prior10_t0", prior10_t0), ("price_t0", price_t0), ("seglen_days", seglen.astype(float))]:
        a = arr[scope & tail]; bb = arr[scope & ~tail]
        sd = np.sqrt((a.var(ddof=1) + bb.var(ddof=1)) / 2) if len(a) > 1 else np.nan
        d = (a.mean() - bb.mean()) / sd if sd else np.nan
        print(f"  t0 {fn}: med {np.median(a):.4g}/{np.median(bb):.4g} "
              f"mean {a.mean():.4g}/{bb.mean():.4g} std_diff={d:+.3f}")
    # fwd magnitude within tail/non-tail for context
    for nm, m in [("tail", scope & tail), ("non_tail", scope & ~tail)]:
        x = fwd[m]
        if len(x):
            print(f"  fwd10 {nm}: med={np.median(x):+.4f} mean={x.mean():+.4f} max={x.max():+.4f}")

feat_block("ALL kept", np.ones(len(K), bool))
feat_block("both_hot only", both)
feat_block("rest only", rest)

# yearly tail feature medians too sparse? print tail counts already; add tail fwd med by group-year where k>=3
print("\ntail fwd10 median by year x group (only k>=1 shown):")
for y in range(2020, 2027):
    ym = years == y
    out = []
    for nm, m in [("both_hot", both), ("rest", rest)]:
        x = fwd[m & ym & tail]
        out.append(f"{nm} k={len(x)} med={np.median(x):+.4f}" if len(x) else f"{nm} k=0")
    print(f"{y} " + " | ".join(out))

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_anchor2038", len(K) == 3410))
checks.append(("both542_rest2868_anchor2043", int(both.sum()) == 542 and int(rest.sum()) == 2868))
checks.append(("tail_shares_anchor2043",
               abs(np.mean(tail[both]) - 0.0185) < 0.0005 and abs(np.mean(tail[rest]) - 0.0307) < 0.0005))
checks.append(("tail_partition", int((both&tail).sum() + (rest&tail).sum()) == int(tail.sum())))
checks.append(("yearly_sums_to_total",
               sum(int(((years == y) & tail).sum()) for y in range(2020, 2027)) == int(tail.sum())
               and sum(int((years == y).sum()) for y in range(2020, 2027)) == len(K)))
checks.append(("fwd_finite_all", bool(np.isfinite(fwd).all())))
checks.append(("t0_feat_finite_reported", bool(np.isfinite(K0).all(axis=1).sum() > 0)))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials2048=1 descriptive decomposition (yearly tail share both vs rest + head-feature "
      "tail vs non-tail), fixed p75/+50% definitions from 2043, no threshold scan, no model, "
      "no rule, no pass claim (292); grouping post-hoc non-tradable; tail counts small, yearly shares noisy")
print("limits: turn % assumed from 2007口径 unverified; price adjustment口径 unverified; "
      "fwd10 close-to-close hypothetical, sealed limit-up/suspension fill not simulated unverified; "
      "C[t+10] NaN excluded in eligibility (bias unverified); episodes overlap, not independent; "
      "2020/2026 incomplete years; both_hot tail total is small so yearly cells are 0-few")
