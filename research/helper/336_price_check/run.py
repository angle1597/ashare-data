#!/usr/bin/env python3
"""HELPER_TODO 336: random 100 stocks, adjusted-close cross-source check.

Local sources only (no network):
  A = cache_full5.npz  C matrix  (rough forward-adjusted close, 主力回测源)
  B = bs_aligned.npz   close_bs  (daily_bs.parquet / baostock UNadjusted close,
                                  aligned onto same days x syms grid by 03_align_bs.py)
External second source (e.g. Sina/Eastmoney adjusted close): NOT available
locally for 100 stocks -> marked 未核实 in report; only 1 sina json exists
(hist_002197_*, unadjusted, 1 stock) which cannot validate adjusted prices.

Because A is adjusted and B is not, raw price levels differ by the cumulative
adjustment factor by construction. Valid checks:
  1) ratio r_t = A_t / B_t should be piecewise-constant per stock, stepping
     only on ex-dividend/split days. Count ratio-change days & step sizes.
  2) daily returns: retA vs retB differ only on ex-div days (retA includes
     dividend reinvestment effect, retB shows the mechanical drop).
     Report |retA-retB| > 0.1% / > 1% rates = 差异率.
  3) coverage mismatch: days where one source has a price and other doesn't.
Seed fixed = 336 for reproducibility.
"""
import numpy as np

DATA = "/home/hatch/workspace/18w-work/data"
WORK = "/home/hatch/workspace/18w-work"
SEED, N_SAMPLE = 336, 100

d = np.load(f"{DATA}/cache_full5.npz", allow_pickle=False)
C = d["C"].astype(float); days = [str(x) for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(f"{WORK}/bs_aligned.npz", allow_pickle=False)
BS = b["close_bs"].astype(float)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
print(f"grid T={T} N={N} {days[0]}..{days[-1]}")

rng = np.random.default_rng(SEED)
idx = np.sort(rng.choice(N, size=N_SAMPLE, replace=False))
print(f"seed={SEED} sampled={N_SAMPLE} syms={','.join(syms[i] for i in idx[:10])},...")

rows = []
tot = dict(overlap=0, onlyA=0, onlyB=0, ret_pairs=0, d01=0, d1=0, ratio_steps=0)
all_absdiff = []
for j in idx:
    a, bb = C[:, j], BS[:, j]
    fa, fb = np.isfinite(a) & (a > 0), np.isfinite(bb) & (bb > 0)
    both = fa & fb
    n_both, n_a, n_b = int(both.sum()), int((fa & ~fb).sum()), int((fb & ~fa).sum())
    ratio = np.where(both, a / np.where(bb == 0, np.nan, bb), np.nan)
    r = ratio[both]
    # ratio steps: consecutive overlapping days where ratio moves >0.05%
    steps = int((np.abs(np.diff(r) / r[:-1]) > 5e-4).sum()) if len(r) > 1 else 0
    # returns on consecutive grid days, both sources present both days
    ok = both[1:] & both[:-1]
    ra = a[1:][ok] / a[:-1][ok] - 1
    rb = bb[1:][ok] / bb[:-1][ok] - 1
    ad = np.abs(ra - rb)
    all_absdiff.append(ad)
    d01, d1 = int((ad > 0.001).sum()), int((ad > 0.01).sum())
    rows.append(dict(sym=syms[j], n=n_both, onlyA=n_a, onlyB=n_b,
                     ratio_med=float(np.median(r)) if len(r) else np.nan,
                     ratio_last=float(r[-1]) if len(r) else np.nan,
                     steps=steps, pairs=int(ok.sum()), d01=d01, d1=d1,
                     maxad=float(ad.max()) if len(ad) else np.nan))
    tot["overlap"] += n_both; tot["onlyA"] += n_a; tot["onlyB"] += n_b
    tot["ret_pairs"] += int(ok.sum()); tot["d01"] += d01; tot["d1"] += d1
    tot["ratio_steps"] += steps

ad_all = np.concatenate(all_absdiff)
print("\n== aggregate (100 stocks) ==")
print(f"overlap stock-days      : {tot['overlap']}")
print(f"only cache (A) days     : {tot['onlyA']}  ({tot['onlyA']/max(tot['overlap']+tot['onlyA'],1):.4%})")
print(f"only daily_bs (B) days  : {tot['onlyB']}  ({tot['onlyB']/max(tot['overlap']+tot['onlyB'],1):.4%})")
print(f"return pairs compared   : {tot['ret_pairs']}")
print(f"|retA-retB|>0.1% 差异率 : {tot['d01']}  ({tot['d01']/tot['ret_pairs']:.4%})")
print(f"|retA-retB|>1%   差异率 : {tot['d1']}  ({tot['d1']/tot['ret_pairs']:.4%})")
print(f"|retA-retB| median={np.median(ad_all):.2e} p99={np.quantile(ad_all,0.99):.4%} max={ad_all.max():.4%}")
print(f"ratio-step days total   : {tot['ratio_steps']}  (per stock mean {tot['ratio_steps']/N_SAMPLE:.1f}, ~ex-div/split events)")
print(f"stocks with any >1% return diff: {sum(1 for x in rows if x['d1']>0)}/100")
print(f"stocks ratio_last==1.0±0.001 (never adjusted / recent IPO): "
      f"{sum(1 for x in rows if abs(x['ratio_last']-1)<0.001)}/100")
print(f"ratio_med range: {min(x['ratio_med'] for x in rows):.4f} .. {max(x['ratio_med'] for x in rows):.4f}")

# ratio==1 share + step inventory (diagnose adjustment caliber)
eq = tot_r = 0; step_list = []
for j in idx:
    a, bb = C[:, j], BS[:, j]
    both = np.isfinite(a) & np.isfinite(bb) & (a > 0) & (bb > 0)
    r = a[both] / bb[both]; ii = np.where(both)[0]
    eq += int((np.abs(r - 1) < 1e-3).sum()); tot_r += len(r)
    for s in np.where(np.abs(np.diff(r) / r[:-1]) > 5e-4)[0]:
        step_list.append((days[ii[s + 1]], syms[j], float(r[s]), float(r[s + 1])))
print(f"ratio==1 (A==B raw) share: {eq}/{tot_r} = {eq/tot_r:.2%}")
print(f"empty stocks (no overlap): {[x['sym'] for x in rows if x['n']==0]}")
print("step inventory (date,sym,ratio_before,ratio_after):")
for dt, sy, r0, r1 in sorted(step_list):
    print(f"  {dt},{sy},{r0:.4f},{r1:.4f}")

print("\n== worst 10 by max |retA-retB| ==")
print(f"{'sym':<10}{'n':>6}{'onlyA':>6}{'onlyB':>6}{'ratio_med':>10}{'steps':>6}{'>0.1%':>7}{'>1%':>5}{'maxdiff':>9}")
for x in sorted(rows, key=lambda z: -z["maxad"])[:10]:
    print(f"{x['sym']:<10}{x['n']:>6}{x['onlyA']:>6}{x['onlyB']:>6}{x['ratio_med']:>10.4f}"
          f"{x['steps']:>6}{x['d01']:>7}{x['d1']:>5}{x['maxad']:>9.2%}")

print("\n== full 100 (sym,n,onlyA,onlyB,ratio_med,ratio_last,steps,pairs,d>0.1%,d>1%,maxdiff) ==")
for x in rows:
    print(f"{x['sym']},{x['n']},{x['onlyA']},{x['onlyB']},{x['ratio_med']:.4f},{x['ratio_last']:.4f},"
          f"{x['steps']},{x['pairs']},{x['d01']},{x['d1']},{x['maxad']:.4%}")
