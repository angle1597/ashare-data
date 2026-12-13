#!/usr/bin/env python3
"""HELPER 2028: executability of 10d +50% hit episodes (hindsight upper bound).
FIXED ONE CELL, no parameter selection, no pass claim, NOT a strategy:
hit definition itself uses future C[t+10]/C[t]-1>=0.50, unknowable in real time.
Episode = consecutive hit panel-days same stock (2024 definition/eligibility
reused verbatim); t0 = episode first day.
Trade diagnostic: buy t0+1 open, sell t0+10 close (t0+1..t0+10 = 10 trading
days, exit aligned with hit-window end). One-word limit-up on entry day
(O=H=L=C within 0.001 and C/C[t0]-1>=9.5%) = unbuyable, excluded & counted.
Costs roundtrip 0.5/0.7/1.0%: net=(1+gross)*(1-cost)-1.
Controls (same entry/exit/cost/unbuyable rules):
 (a) chase mirror, ex-ante knowable: prior10=C[t]/C[t-10]-1>=0.50 episodes;
 (b) contemporaneous equal-weight: per hit episode, mean C[t0+10]/O[t0+1]-1
     over stocks finite O/C, non-ST & close>=3 at t0 (one-word names included
     in benchmark; noted limitation).
No compounding/portfolio: episodes overlap, per-trade distribution only.
"""
import numpy as np, os, warnings
warnings.filterwarnings('ignore')
from collections import Counter

BASE = os.path.expanduser("~/workspace/18w-work")
c = np.load(f"{BASE}/data/cache_full5_v2.npz")
O, H, L, C = (c[k].astype(float) for k in "OHLC")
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

hit_pairs, chase_pairs, funnel = [], [], Counter()
for t in range(20, T - 10):  # identical eligibility loop to 2024 run.py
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
    elig = (base & ~isST[t] & (C[t] >= 3) & np.isfinite(fut) & np.isfinite(prior20)
            & np.isfinite(mcap20) & (mcap20 > 0) & np.isfinite(turn20) & (turn20 > 0)
            & np.isfinite(vol20) & (cnt >= 10) & (nret >= 15))
    funnel['eligible'] += int(elig.sum())
    prior10 = C[t] / C[t-10] - 1
    for j in np.where(elig & (fut >= 0.50))[0]:
        hit_pairs.append((int(j), t))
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

def trades(eps):
    """Return dict of arrays + counters for buy t0+1 open / sell t0+10 close."""
    gross, gap, yr, cnt = [], [], [], Counter()
    for j, t0, _ in eps:
        e, x = t0 + 1, t0 + 10
        cnt['episodes'] += 1
        if not (np.isfinite(O[e, j]) and O[e, j] > 0 and np.isfinite(C[x, j])):
            cnt['missing_entry_or_exit'] += 1; continue
        one_word = (np.isfinite(H[e, j]) and np.isfinite(L[e, j])
                    and abs(H[e, j] - L[e, j]) <= 0.001
                    and abs(O[e, j] - C[e, j]) <= 0.001)
        lim_gain = C[e, j] / C[t0, j] - 1
        if one_word and lim_gain >= 0.095:
            cnt['one_word_limit_up_unbuyable'] += 1; continue
        if O[e, j] / C[t0, j] - 1 >= 0.095:
            cnt['open_gap>=9.5%_but_traded_assumed_buyable'] += 1
        cnt['filled'] += 1
        gross.append(C[x, j] / O[e, j] - 1)
        gap.append(O[e, j] / C[t0, j] - 1)
        yr.append(int(days[t0][:4]))
    return np.array(gross), np.array(gap), np.array(yr), cnt

def dist(name, gross, yr=None):
    if len(gross) == 0:
        print(f"{name} n=0"); return
    for cost in (0.005, 0.007, 0.010):
        net = (1 + gross) * (1 - cost) - 1
        q = np.quantile(net, [.1, .25, .5, .75, .9])
        print(f"{name} cost={cost*100:.1f}% n={len(net)} mean={net.mean()*100:+.2f}% "
              f"p10/p25/med/p75/p90={q[0]*100:+.2f}/{q[1]*100:+.2f}/{q[2]*100:+.2f}/"
              f"{q[3]*100:+.2f}/{q[4]*100:+.2f}% win={np.mean(net>0)*100:.1f}% "
              f">=50%={np.mean(net>=0.5)*100:.1f}% >=20%={np.mean(net>=0.2)*100:.1f}% "
              f"<=-10%={np.mean(net<=-0.1)*100:.1f}%")
    if yr is not None:
        for lab, m in [("2021-23", (yr >= 2021) & (yr <= 2023)),
                       ("2024-26", (yr >= 2024) & (yr <= 2026)),
                       ("2020_incomplete", yr == 2020)]:
            if m.sum():
                net = (1 + gross[m]) * 0.995 - 1
                print(f"{name} seg={lab} cost=0.5% n={int(m.sum())} "
                      f"mean={net.mean()*100:+.2f}% med={np.median(net)*100:+.2f}% "
                      f"p10={np.quantile(net,.1)*100:+.2f}% win={np.mean(net>0)*100:.1f}% "
                      f">=50%={np.mean(net>=0.5)*100:.1f}%")

hit_eps, chase_eps = episodes(hit_pairs), episodes(chase_pairs)
print(f"signal_days {days[20]}..{days[T-11]} eligible_stock_days={funnel['eligible']}")
print(f"hit_stock_days={len(hit_pairs)} hit_episodes={len(hit_eps)} "
      f"chase_prior10>=50%_stock_days={len(chase_pairs)} chase_episodes={len(chase_eps)}")

g, gap, yr, cnt = trades(hit_eps)
print(f"\nHIT(hindsight) funnel {dict(cnt)}")
print(f"HIT entry_gap O[t0+1]/C[t0]-1 med={np.median(gap)*100:+.2f}% "
      f"p90={np.quantile(gap,.9)*100:+.2f}% share>=5%={np.mean(gap>=0.05)*100:.1f}% "
      f"share<0={np.mean(gap<0)*100:.1f}% (filled only)")
dist("HIT", g, yr)

# contemporaneous equal-weight benchmark over filled hit episodes' windows
bench, excess = [], []
for j, t0, _ in hit_eps:
    e, x = t0 + 1, t0 + 10
    if not (np.isfinite(O[e, j]) and O[e, j] > 0 and np.isfinite(C[x, j])):
        continue
    if (np.isfinite(H[e, j]) and np.isfinite(L[e, j])
            and abs(H[e, j]-L[e, j]) <= 0.001 and abs(O[e, j]-C[e, j]) <= 0.001
            and C[e, j]/C[t0, j]-1 >= 0.095):
        continue
    m = (~isST[t0]) & (C[t0] >= 3) & np.isfinite(O[e]) & (O[e] > 0) & np.isfinite(C[x])
    bw = float(np.mean(C[x][m] / O[e][m] - 1))
    bench.append(bw); excess.append((C[x, j]/O[e, j]-1) - bw)
bench, excess = np.array(bench), np.array(excess)
print(f"\nBENCH equal-weight same-window gross n={len(bench)} mean={bench.mean()*100:+.2f}% "
      f"med={np.median(bench)*100:+.2f}% p10={np.quantile(bench,.1)*100:+.2f}% "
      f"p90={np.quantile(bench,.9)*100:+.2f}%")
print(f"EXCESS hit_gross-bench mean={excess.mean()*100:+.2f}pp med={np.median(excess)*100:+.2f}pp "
      f"p10={np.quantile(excess,.1)*100:+.2f}pp share>0={np.mean(excess>0)*100:.1f}%")

g2, gap2, yr2, cnt2 = trades(chase_eps)
print(f"\nCHASE(ex-ante prior10>=50%) funnel {dict(cnt2)}")
if len(gap2):
    print(f"CHASE entry_gap med={np.median(gap2)*100:+.2f}% p90={np.quantile(gap2,.9)*100:+.2f}% "
          f"share>=5%={np.mean(gap2>=0.05)*100:.1f}% share<0={np.mean(gap2<0)*100:.1f}% (filled only)")
dist("CHASE", g2, yr2)

print("\ntrials=0 fixed one cell; hindsight hit def uses future return, NOT tradable, "
      "no pass claim; overlapping episodes not compounded; open fill at O assumed "
      "except one-word limit-up; slippage beyond cost tiers unverified; "
      "prices adjustment口径 unverified; C[t+10] NaN excluded in 2024 eligibility")
