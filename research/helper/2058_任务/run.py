#!/usr/bin/env python3
"""HELPER 2058: composition of 2025 both-hot zero-tail episodes.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292), trials=0.
Frozen definitions from 2038/2043/2048/2053: mirror episode prior10>=50%, merged,
head t0; features t0-10 (20d window t0-29..t0-10) and t0; both_hot vol20>=0.0446337
and turn20>=6.06064 (p75 kept 3410, full-sample post-hoc, non-tradable); tail
fwd10=C[t0+10]/C[t0]-1>=+50% close-to-close hypothetical (fill unverified).
This item: head-feature composition of 2025 both-hot 104 episodes (0 tail) vs
2024/2026 both-hot tail 3 episodes, listed individually with percentile ranks
within the 104. Context medians: 2025 rest, 2024+2026 both-hot all."""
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
    print(f"MANIFEST {p} sha256={h.hexdigest()} bytes={os.path.getsize(p)}")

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
        rows_m10.append(v); keep.append((j, t, ln))
K = np.array(rows_m10)
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t, ln in keep])
years = np.array([int(days[t][:4]) for _, t, _ in keep])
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

y25b = both & (years == 2025)
y25r = rest & (years == 2025)
b2426 = both & ((years == 2024) | (years == 2026))
tail3 = b2426 & tail
late = (years >= 2024) & (years <= 2026)

print("\ngroup fwd10 (for P2; gross, net=gross-cost flat):")
stats_line("2025 both_hot", y25b)
stats_line("2025 rest", y25r)
stats_line("2024+2026 both_hot tail3", tail3)
stats_line("2024+2026 both_hot all", b2426)
stats_line("2024-26 both_hot", both & late)
stats_line("2024-26 rest", rest & late)

print("\nyearly anchors (2053 reproduction):")
for y in (2024, 2025, 2026):
    bn, bk, bs = cell(both & (years == y)); rn, rk, rs = cell(rest & (years == y))
    print(f"{y}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
bn, bk, bs = cell(both & late); rn, rk, rs = cell(rest & late)
print(f"2024-26: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}%")

# head features: t0-10 (K) and t0 (K0), plus price/prior10/episode length/path
K0rows, k0_ok = [], 0
for j, t, ln in keep:
    v = feat_at(t, j)
    K0rows.append(v if v is not None else np.full(5, np.nan))
    k0_ok += v is not None
K0 = np.array(K0rows)
price = np.array([C[t, j] for j, t, ln in keep])
prior10 = np.array([C[t, j] / C[t-10, j] - 1 for j, t, ln in keep])
eplen = np.array([ln for j, t, ln in keep], dtype=float)
path_max = np.array([np.nanmax(C[t+1:t+11, j]) / C[t, j] - 1 for j, t, ln in keep])
path_min = np.array([np.nanmin(C[t+1:t+11, j]) / C[t, j] - 1 for j, t, ln in keep])
print(f"\nt0 features finite={k0_ok}/{len(keep)}")

FEAT = [
    ("t0-10 mcap20_yi", K[:, 0], "{:.4g}"),
    ("t0-10 amt20_yi", K[:, 1], "{:.4g}"),
    ("t0-10 turn20", K[:, 2], "{:.4g}"),
    ("t0-10 vol20", K[:, 3], "{:.4g}"),
    ("t0-10 prior20", K[:, 4], "{:+.4f}"),
    ("t0 mcap20_yi", K0[:, 0], "{:.4g}"),
    ("t0 amt20_yi", K0[:, 1], "{:.4g}"),
    ("t0 turn20", K0[:, 2], "{:.4g}"),
    ("t0 vol20", K0[:, 3], "{:.4g}"),
    ("t0 prior20", K0[:, 4], "{:+.4f}"),
    ("t0 prior10", prior10, "{:+.4f}"),
    ("t0 close_price", price, "{:.4g}"),
    ("fwd10", fwd, "{:+.4f}"),
    ("path_max_close_1_10d", path_max, "{:+.4f}"),
    ("path_min_close_1_10d", path_min, "{:+.4f}"),
]

print("\nhead-feature distribution: 2025 both_hot 104 (p10/p25/med/p75/p90, mean) vs 2024+2026 both tail3 (min/med/max, mean)")
print("(eplen excluded here: future info, listed separately; percentile ranks of tail3 within 104 below)")
for nm, x, fmt in FEAT:
    a = x[y25b]; b = x[tail3]
    q = np.quantile(a, [.1, .25, .5, .75, .9])
    print(f"{nm}: 2025both104 p10={fmt.format(q[0])} p25={fmt.format(q[1])} med={fmt.format(q[2])} "
          f"p75={fmt.format(q[3])} p90={fmt.format(q[4])} mean={fmt.format(a.mean())} | "
          f"tail3 min={fmt.format(b.min())} med={fmt.format(np.median(b))} max={fmt.format(b.max())} mean={fmt.format(b.mean())}")

print("\ncontext medians (same features): 2025both104 / 2025rest534 / 2024+2026both241 / tail3")
for nm, x, fmt in FEAT:
    print(f"{nm}: med2025both={fmt.format(np.median(x[y25b]))} med2025rest={fmt.format(np.median(x[y25r]))} "
          f"med2024+2026both={fmt.format(np.median(x[b2426]))} medtail3={fmt.format(np.median(x[tail3]))}")

print("\nexcess over frozen both-hot thresholds (ratio to p75 thr), 2025both104 quantiles vs tail3 values:")
for nm, x, thr in [("turn20/thr", K[:, 2], turn_thr), ("vol20/thr", K[:, 3], vol_thr)]:
    a = x[y25b] / thr; b = x[tail3] / thr
    q = np.quantile(a, [.1, .25, .5, .75, .9])
    print(f"{nm}: 2025both104 p10={q[0]:.3f} p25={q[1]:.3f} med={q[2]:.3f} p75={q[3]:.3f} p90={q[4]:.3f} max={a.max():.3f} | "
          f"tail3 values=" + ",".join(f"{v:.3f}" for v in sorted(b)))

idx25 = np.where(y25b)[0]; idx3 = np.where(tail3)[0]
print("\n2025 both_hot 104 composition:")
months = Counter(days[keep[i][1]][:7] for i in idx25)
print("by_month " + " ".join(f"{m}={months.get(f'2025-{m:02d}',0)}" for m in range(1, 13)))
sym25 = [str(syms[keep[i][0]]) for i in idx25]
sc = Counter(sym25)
print(f"unique_symbols={len(sc)}/104 repeat_symbol_episodes={sum(v for v in sc.values() if v>1)} "
      f"max_episodes_per_symbol={max(sc.values())} symbols_with_>=2={sum(1 for v in sc.values() if v>=2)}")
print("episodes_per_symbol_dist " + " ".join(f"{k}x:{v}" for k, v in sorted(Counter(sc.values()).items())))
el = eplen[y25b]
print(f"eplen(future info) med={np.median(el):.0f} mean={el.mean():.2f} p90={np.quantile(el,.9):.0f} max={el.max():.0f} "
      f"dist " + " ".join(f"{int(k)}d:{v}" for k, v in sorted(Counter(el.astype(int)).items())))
x = fwd[y25b]
for thr in (0.0, 0.20, 0.30, 0.40, 0.50):
    print(f"fwd10>={thr:+.0%}: {int((x>=thr).sum())}/104={np.mean(x>=thr)*100:.2f}%")
print(f"fwd10<0: {int((x<0).sum())}/104={np.mean(x<0)*100:.2f}% max={x.max():+.4f} min={x.min():+.4f}")
pm = path_max[y25b]
for thr in (0.30, 0.50):
    print(f"path_max_close>={thr:+.0%} within t0+1..t0+10: {int((pm>=thr).sum())}/104={np.mean(pm>=thr)*100:.2f}% max_path={pm.max():+.4f}")

def ep_line(i, tag):
    j, t, ln = keep[i]
    ranks = []
    for nm, arr, fmt in FEAT[:12]:
        ranks.append(f"{nm.split()[-1]}_pctile_in104={np.mean(arr[y25b] < arr[i])*100:.0f}")
    print(f"{tag} sym={syms[j]} t0={days[t]} eplen={ln} fwd10={fwd[i]:+.4f} path_max={path_max[i]:+.4f} path_min={path_min[i]:+.4f} "
          f"price={price[i]:.4g} prior10={prior10[i]:+.4f} prior20_t0={K0[i,4]:+.4f} prior20_m10={K[i,4]:+.4f} "
          f"mcap_m10_yi={K[i,0]:.4g} amt_m10_yi={K[i,1]:.4g} turn_m10={K[i,2]:.4g} vol_m10={K[i,3]:.4g} "
          f"mcap_t0_yi={K0[i,0]:.4g} amt_t0_yi={K0[i,1]:.4g} turn_t0={K0[i,2]:.4g} vol_t0={K0[i,3]:.4g} | " + " ".join(ranks))

print("\n2024+2026 both_hot tail 3 episodes individually (percentile = share of 2025both104 below value):")
for i in idx3:
    ep_line(i, "TAIL3")
print("\n2025 both_hot top5 by fwd10 (nearest to tail, still <+50%):")
for i in idx25[np.argsort(-fwd[idx25])[:5]]:
    ep_line(i, "TOP2025")

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_both542_rest2868", len(K) == 3410 and int(both.sum()) == 542 and int(rest.sum()) == 2868))
checks.append(("thresholds_anchor2043", abs(vol_thr - 0.0446337) < 1e-6 and abs(turn_thr - 6.06064) < 1e-4))
checks.append(("2025_both_0of104_vs_rest_19of534_2053",
               cell(y25b)[:2] == (104, 0) and cell(y25r)[:2] == (534, 19)
               and abs(cell(y25r)[2]*100 - 3.56) < 0.005))
checks.append(("2024_both_tail2_2026_both_tail1_sum3_2053",
               cell(both & (years == 2024))[:2] == (98, 2) and cell(both & (years == 2026))[:2] == (143, 1)
               and int(tail3.sum()) == 3))
checks.append(("late_both_3of345_rest_55of1642_2053",
               cell(both & late)[:2] == (345, 3) and cell(rest & late)[:2] == (1642, 55)))
checks.append(("2025both_max_fwd_below_tail", bool(fwd[y25b].max() < 0.50) and bool((fwd[tail3] >= 0.50).all())))
checks.append(("months_sum_104", sum(months.values()) == 104))
checks.append(("fwd_t0feat_finite", bool(np.isfinite(fwd).all()) and k0_ok == len(keep)))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials=0 (no search/model/rule/threshold scan; frozen definitions from 2043/2048/2053, "
      "descriptive composition only, no pass claim per 292)")
print("limits: turn % assumed from 2007 unverified; price adjustment unverified; fwd10/path close-to-close "
      "hypothetical, sealed limit-up/suspension fill not simulated unverified; C[t+10] NaN excluded in "
      "eligibility (bias unverified); episodes overlap not independent; tail3 is n=3, any contrast is "
      "anecdotal; eplen is future info; both_hot post-hoc full-sample p75, non-tradable")
