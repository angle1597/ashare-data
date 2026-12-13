#!/usr/bin/env python3
"""HELPER 2024: pre-event feature distribution, 10d +50% hits vs all.
Descriptive only: no model, no parameter selection, no buy rule, no pass claim.
Universe (signal day t): main-board v2 panel, point-in-time non-ST, close>=3.
Event: C[t+10]/C[t]-1 >= 0.50 (panel trading-day index; C[t+10] must be finite).
Features use t and earlier only:
  mcap_proxy = median_{t-19..t} amt/(turn/100)  (2007口径, approx, unverified)
  turn20     = mean_{t-19..t} turn (%)
  prior20    = C[t]/C[t-20]-1
  vol20      = std of daily returns C[i]/C[i-1]-1, i=t-19..t (ddof=1)
Require >=10 finite amt/turn days in window and finite C[t-20..t] endpoints.
All = every eligible stock-day (hits included). Overlap: consecutive hit
panel-days for same stock merged into one episode for dedup counts.
"""
import numpy as np, os, warnings
warnings.filterwarnings('ignore')
from collections import Counter, defaultdict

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

rows = []          # (t, j, hit, mcap, turn20, prior20, vol20)
funnel = Counter()
for t in range(20, T - 10):
    lo = t - 19
    tw, mw = turn[lo:t+1], mcap_daily[lo:t+1]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw), axis=0)
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan), axis=0)
        mcap20 = np.nanmedian(mw, axis=0)
        vol20 = np.nanstd(R[lo:t+1], axis=0, ddof=1)
    nret = np.sum(np.isfinite(R[lo:t+1]), axis=0)
    prior20 = C[t] / C[t-20] - 1
    fut = C[t+10] / C[t] - 1
    base = np.isfinite(C[t])
    funnel['finite_close'] += int(base.sum())
    funnel['nonST'] += int((base & ~isST[t]).sum())
    funnel['price>=3'] += int((base & ~isST[t] & (C[t] >= 3)).sum())
    elig = (base & ~isST[t] & (C[t] >= 3) & np.isfinite(fut) & np.isfinite(prior20)
            & np.isfinite(mcap20) & (mcap20 > 0) & np.isfinite(turn20) & (turn20 > 0)
            & np.isfinite(vol20) & (cnt >= 10) & (nret >= 15))
    funnel['eligible'] += int(elig.sum())
    idx = np.where(elig)[0]
    hit = fut[idx] >= 0.50
    for k, j in enumerate(idx):
        rows.append((t, int(j), bool(hit[k]), mcap20[j], turn20[j], prior20[j], vol20[j]))

print(f"signal_days {days[20]}..{days[T-11]} funnel(stock-days) {dict(funnel)}")
arr_t = np.array([r[0] for r in rows]); arr_j = np.array([r[1] for r in rows])
hit = np.array([r[2] for r in rows])
feats = {
    'mcap_proxy_yi': np.array([r[3] for r in rows]) / 1e8,
    'turn20_pct': np.array([r[4] for r in rows]),
    'prior20_ret': np.array([r[5] for r in rows]),
    'vol20_std': np.array([r[6] for r in rows]),
}
n_all, n_hit = len(rows), int(hit.sum())
print(f"eligible_stock_days={n_all} hit_stock_days={n_hit} hit_rate={n_hit/n_all*100:.4f}%")

# dedup episodes: consecutive panel t for same stock
hit_pairs = sorted(zip(arr_j[hit].tolist(), arr_t[hit].tolist()))
episodes = []  # (stock, start_t, length)
for j, t in hit_pairs:
    if episodes and episodes[-1][0] == j and episodes[-1][1] + episodes[-1][2] == t:
        episodes[-1] = (j, episodes[-1][1], episodes[-1][2] + 1)
    else:
        episodes.append((j, t, 1))
lens = np.array([e[2] for e in episodes])
print(f"episodes_dedup={len(episodes)} unique_hit_stocks={len(set(arr_j[hit]))} "
      f"episode_len median={np.median(lens):.1f} p90={np.quantile(lens,.9):.1f} max={lens.max()} "
      f"len1_share={np.mean(lens==1)*100:.1f}%")

years = sorted(set(days[t][:4] for t in arr_t))
print("\nyear eligible hit_stockdays hit_rate% episodes_starting")
ep_year = Counter(days[e[1]][:4] for e in episodes)
for y in years:
    m = np.array([days[t][:4] == y for t in arr_t])
    print(f"{y} {int(m.sum())} {int(hit[m].sum())} {hit[m].mean()*100:.4f} {ep_year.get(y,0)}")

def ks(a, b_):
    a, b_ = np.sort(a), np.sort(b_)
    grid = np.concatenate([a, b_])
    ca = np.searchsorted(a, grid, side='right') / len(a)
    cb = np.searchsorted(b_, grid, side='right') / len(b_)
    return float(np.max(np.abs(ca - cb)))

# first-day-of-episode rows for overlap sensitivity (descriptive)
first_keys = set((e[1], e[0]) for e in episodes)
is_first = np.array([(int(t), int(j)) in first_keys for t, j in zip(arr_t, arr_j)])

transform = {'mcap_proxy_yi': np.log10, 'turn20_pct': np.log10,
             'prior20_ret': lambda x: x, 'vol20_std': lambda x: x}
print("\nfeature | hit p10/median/p90 | all p10/median/p90 | nonhit_median | ep1st_median | std_diff(hit-all,transf) | KS(hit,all)")
for name, v in feats.items():
    q = lambda x: np.quantile(x, [.1, .5, .9])
    hq, aq = q(v[hit]), q(v)
    tv = transform[name](v)
    pooled = np.sqrt((tv[hit].var(ddof=1) + tv.var(ddof=1)) / 2)
    sd = (tv[hit].mean() - tv.mean()) / pooled
    print(f"{name} | {hq[0]:.4g}/{hq[1]:.4g}/{hq[2]:.4g} | {aq[0]:.4g}/{aq[1]:.4g}/{aq[2]:.4g} | "
          f"{np.median(v[~hit]):.4g} | {np.median(v[is_first]):.4g} | {sd:+.3f} | {ks(v[hit], v):.3f}")

print("\ntrials=0 (no model/parameter selection); descriptive only; no buy rule; no pass claim")
print("limits: mcap proxy approx unverified; turn unit % assumed from 2007口径 unverified; "
      "prices unadjusted口径 unverified; C[t+10] NaN (suspension/delist) excluded, not carried; "
      "hit stock-days overlap heavily, episodes are the dedup count")
