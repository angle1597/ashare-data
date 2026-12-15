#!/usr/bin/env python3
"""4097 W4 开盘带格邻域稳健性: [0.95,0.98] 网格 x rp60 阈值, 扣 0.5%.
只诊断不升级不选优, formal_pass=0 (邻域扫描事后).

口径同 4057/4074 W4 冻结中心 (hold=1):
  t 日涨停 (收盘涨幅>=9.8%) 且此前 2 日无涨停, 主板, PIT 非 ST (t 日),
  t 日价>=3, rp60 = (C[t]-60日低)/(60日高-60日低) (含 t 共 60 日),
  t+1 开盘买 (开盘/ C[t] 落入开盘带), t+2 收盘卖 (T+1 可执行, 无同日卖),
  往返成本 0.5% (净收益 = 毛 - 0.005), 单槽篮子复利: 同入场日等权为一篮,
  下一入场日须 > 卖出日 (hold=1 时入场间隔至少 2 个交易日索引).
  区间: t 年份 2021..2026 (数据末 2026-12-08); 两段按入场年
  2021-23 / 2024-26 各重置 1.0, 另报 2026 段.

网格事前写死 (跑前定, 全报, 不选优):
  开盘带下限 lo in {0.950,0.955,0.960,0.965},
  开盘带上限 hi in {0.965,0.970,0.975,0.980}, 要求 hi-lo>=0.005
  -> 15 个带 (含中心带 [0.960,0.970], 边界均含, 同 4074 gap[-4%,-3%]);
  rp60 阈值 in {0.3,0.4,0.5,0.6,0.7} (rp60<=阈值)
  -> 15x5 = 75 格试验. 中心格 = [0.96,0.97] / rp60<=0.5 (对照, 应复现
  4074 中心 hold=1: n=198 term=2.7015).
  每格报: n/篮子/净均值/胜率/终值/回撤/篮子t (全期) + 两段终值与 n
  + 2026 段终值/n/净均值. 全表写 grid.csv, output.txt 逐格打印.

平台/尖峰判定事前写死:
  直接邻居 = 与中心只差一维一步的 6 格 (lo 0.955/0.965, hi 0.965/0.975,
  rp60 0.4/0.6; 其余维同中心). 中心+6 邻居共 7 格.
  平台: 7 格中 >=6 格全期终值>1 且净均值>0, 且 6 邻居终值中位 >=
        中心终值的 0.5 倍 (中心不是孤峰), 且 >=5/7 格两段终值均>1.
  尖峰: 中心终值 > 6 邻居终值中位的 2 倍, 或 7 格中 <=3 格终值>1.
  两者皆非 = 中间/不稳健. 另报全 75 格分布 (终值>1 占比、净均值>0 占比、
  两段均>1 占比、2026 终值>1 占比) 作背景, 不据此挑格.
  注意相邻格样本高度重叠 (带宽/rp 嵌套), 格间非独立, 占比只作描述.
"""
import sys, os, time, pathlib, itertools, math, csv
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time(); W = pathlib.Path.home() / "workspace"
HERE = pathlib.Path(__file__).resolve().parent
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C = d['O'].astype(float), d['C'].astype(float)
isST = bs['isST']
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} sym_example={syms[0]}")
print("GRID lo={0.950,0.955,0.960,0.965} hi={0.965,0.970,0.975,0.980} hi-lo>=0.005 "
      "rp60<={0.3,0.4,0.5,0.6,0.7} cells=75 center=[0.96,0.97]/rp60<=0.5 hold=1 cost=0.005")

# ---- 候选池: 与 4057/4074 完全同口径, 毛收益 hold=1 (t+2 收盘) ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
pool = []  # (t, entry, idx, rp, gap, gross_hold1)
funnel = 0
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    funnel += len(cand)
    if len(cand) == 0: continue
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    gap = O[t+1, cand] / C[t, cand] - 1
    ok = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & (O[t+1, cand] > 0) \
        & np.isfinite(rp) & np.isfinite(gap) & np.isfinite(C[t+2, cand])
    for j in np.where(ok)[0]:
        jj = int(cand[j])
        pool.append((t, t+1, jj, float(rp[j]), float(gap[j]),
                     float(C[t+2, jj] / O[t+1, jj] - 1)))
pool.sort(key=lambda x: (x[1], x[2]))
print(f"POOL limit_cand={funnel} after_ST_price_finite={len(pool)}")

def stats(trs, cost=0.005):
    """单槽篮子复利 hold=1: 同入场日等权, 下一入场>卖出日(=入场+1)."""
    if not trs:
        return dict(n=0, baskets=0, mean=np.nan, win=np.nan, term=1.0, dd=0.0, bt=np.nan, bmean=np.nan)
    nets = np.array([g - cost for _, g in trs])
    by_day = defaultdict(list)
    for et, g in trs: by_day[et].append(g - cost)
    eq = peak = 1.0; dd = 0.0; last_exit = -1; brets = []
    for et in sorted(by_day):
        if et <= last_exit: continue
        r = float(np.mean(by_day[et])); brets.append(r)
        eq *= (1 + r); last_exit = et + 1
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    b = np.array(brets)
    bt = float(b.mean() / (b.std(ddof=1) / math.sqrt(len(b)))) if len(b) > 1 and b.std(ddof=1) > 0 else np.nan
    return dict(n=len(trs), baskets=len(b), mean=float(nets.mean()),
                win=float((nets > 0).mean()), term=eq, dd=dd, bt=bt, bmean=float(b.mean()))

def cell_trades(lo, hi, rpmax, years=None):
    return [(x[1], x[5]) for x in pool
            if x[3] <= rpmax and lo - 1 <= x[4] <= hi - 1
            and (years is None or days[x[1]][:4] in years)]

LOS = (0.950, 0.955, 0.960, 0.965); HIS = (0.965, 0.970, 0.975, 0.980)
RPS = (0.3, 0.4, 0.5, 0.6, 0.7)
rows = []
for lo, hi, rpmax in itertools.product(LOS, HIS, RPS):
    if hi - lo < 0.005 - 1e-12: continue
    s = stats(cell_trades(lo, hi, rpmax))
    s1 = stats(cell_trades(lo, hi, rpmax, ("2021", "2022", "2023")))
    s2 = stats(cell_trades(lo, hi, rpmax, ("2024", "2025", "2026")))
    s26 = stats(cell_trades(lo, hi, rpmax, ("2026",)))
    rows.append(dict(lo=lo, hi=hi, rp=rpmax, s=s, s1=s1, s2=s2, s26=s26))
assert len(rows) == 75, len(rows)
print(f"TRIAL_CELLS {len(rows)} (15 bands x 5 rp60)")

def fmt_cell(tag, r):
    s, s1, s2, s26 = r['s'], r['s1'], r['s2'], r['s26']
    print(f"{tag} band=[{r['lo']:.3f},{r['hi']:.3f}] rp60<={r['rp']:.1f} "
          f"n={s['n']} baskets={s['baskets']} mean%={s['mean']*100:+.3f} win%={s['win']*100:.1f} "
          f"term={s['term']:.4f} dd={s['dd']:.4f} basket_t={s['bt']:+.3f} "
          f"seg21-23 n={s1['n']} term={s1['term']:.4f} seg24-26 n={s2['n']} term={s2['term']:.4f} "
          f"y2026 n={s26['n']} mean%={s26['mean']*100:+.3f} term={s26['term']:.4f}")

center = next(r for r in rows if r['lo'] == 0.960 and r['hi'] == 0.970 and r['rp'] == 0.5)
fmt_cell("CENTER", center)
print(f"CENTER_REPLICA claimed_n=198 claimed_term=2.7015 (4074) "
      f"term_minus_claimed={center['s']['term']-2.7015:+.6f}")

# ---- 全网格逐格 (按 rp60 分块, 带宽序) ----
for rpmax in RPS:
    for r in rows:
        if r['rp'] == rpmax:
            fmt_cell("CELL", r)

# ---- csv ----
with open(HERE / "grid.csv", "w", newline="") as f:
    wcsv = csv.writer(f)
    wcsv.writerow(["lo", "hi", "rp60_max", "n", "baskets", "mean_pct", "win_pct",
                   "term", "dd", "basket_t", "seg2123_n", "seg2123_term",
                   "seg2426_n", "seg2426_term", "y2026_n", "y2026_mean_pct", "y2026_term"])
    for r in rows:
        s, s1, s2, s26 = r['s'], r['s1'], r['s2'], r['s26']
        wcsv.writerow([f"{r['lo']:.3f}", f"{r['hi']:.3f}", f"{r['rp']:.1f}", s['n'], s['baskets'],
                       f"{s['mean']*100:.4f}", f"{s['win']*100:.2f}", f"{s['term']:.6f}",
                       f"{s['dd']:.6f}", f"{s['bt']:.4f}", s1['n'], f"{s1['term']:.6f}",
                       s2['n'], f"{s2['term']:.6f}", s26['n'], f"{s26['mean']*100:.4f}",
                       f"{s26['term']:.6f}"])
print("CSV grid.csv rows=75")

# ---- 分布与平台/尖峰判定 ----
terms = np.array([r['s']['term'] for r in rows])
means = np.array([r['s']['mean'] for r in rows])
both_seg = np.array([(r['s1']['term'] > 1) and (r['s2']['term'] > 1) for r in rows])
t26 = np.array([r['s26']['term'] for r in rows])
print(f"GRID_DIST term_median={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} "
      f"term_p90={np.percentile(terms,90):.4f} term_min={terms.min():.4f} term_max={terms.max():.4f} "
      f"frac_term_gt1={float((terms>1).mean()):.4f} ({int((terms>1).sum())}/75) "
      f"frac_mean_gt0={float((means>0).mean()):.4f} ({int((means>0).sum())}/75) "
      f"frac_both_seg_gt1={float(both_seg.mean()):.4f} ({int(both_seg.sum())}/75) "
      f"frac_2026_term_gt1={float((t26>1).mean()):.4f} ({int((t26>1).sum())}/75) "
      f"center_rank_desc={int((terms>center['s']['term']).sum())+1}/75")
for rpmax in RPS:
    sub = [r for r in rows if r['rp'] == rpmax]
    st = np.array([r['s']['term'] for r in sub])
    print(f"RP_SLICE rp60<={rpmax:.1f} cells=15 term_median={np.median(st):.4f} "
          f"frac_term_gt1={float((st>1).mean()):.4f} ({int((st>1).sum())}/15) "
          f"frac_both_seg_gt1={float(np.mean([(r['s1']['term']>1) and (r['s2']['term']>1) for r in sub])):.4f}")

nb_keys = [(0.955, 0.970, 0.5), (0.965, 0.970, 0.5), (0.960, 0.965, 0.5),
           (0.960, 0.975, 0.5), (0.960, 0.970, 0.4), (0.960, 0.970, 0.6)]
nbs = [next(r for r in rows if (r['lo'], r['hi'], r['rp']) == k) for k in nb_keys]
for r in nbs: fmt_cell("NEIGHBOR", r)
seven = [center] + nbs
nb_terms = np.array([r['s']['term'] for r in nbs])
n_term_gt1 = sum(1 for r in seven if r['s']['term'] > 1)
n_both_pos = sum(1 for r in seven if r['s']['term'] > 1 and r['s']['mean'] > 0)
n_both_seg = sum(1 for r in seven if r['s1']['term'] > 1 and r['s2']['term'] > 1)
ratio = center['s']['term'] / np.median(nb_terms)
print(f"NEIGHBORHOOD seven_term_gt1={n_term_gt1}/7 seven_term_gt1_and_mean_gt0={n_both_pos}/7 "
      f"seven_both_seg_gt1={n_both_seg}/7 neighbor_term_median={np.median(nb_terms):.4f} "
      f"neighbor_term_min={nb_terms.min():.4f} neighbor_term_max={nb_terms.max():.4f} "
      f"center_term={center['s']['term']:.4f} center_over_neighbor_median={ratio:.4f}")
plateau = (n_both_pos >= 6) and (np.median(nb_terms) >= 0.5 * center['s']['term']) and (n_both_seg >= 5)
spike = (center['s']['term'] > 2 * np.median(nb_terms)) or (n_term_gt1 <= 3)
verdict = "PLATFORM" if plateau else ("SPIKE" if spike else "NEITHER")
print(f"VERDICT {verdict} plateau_criteria(term&mean>=6/7:{n_both_pos>=6} "
      f"nb_median>=0.5center:{bool(np.median(nb_terms) >= 0.5*center['s']['term'])} "
      f"both_seg>=5/7:{n_both_seg>=5}) spike_criteria(center>2x_nb_median:{bool(center['s']['term']>2*np.median(nb_terms))} "
      f"term_gt1<=3/7:{n_term_gt1<=3})")

# ---- 中心格逐年 + 成本三列 (13列表头用) ----
ctrs = cell_trades(0.960, 0.970, 0.5)
for y in ("2021", "2022", "2023", "2024", "2025", "2026"):
    s = stats(cell_trades(0.960, 0.970, 0.5, (y,)))
    print(f"CENTER_YEAR_{y} n={s['n']} baskets={s['baskets']} mean%={s['mean']*100:+.3f} "
          f"win%={s['win']*100:.1f} term={s['term']:.4f} dd={s['dd']:.4f} basket_t={s['bt']:+.3f}")
for cost in (0.0025, 0.005, 0.01):
    s = stats(ctrs, cost=cost)
    print(f"CENTER_COST roundtrip={cost*100:.2f}% n={s['n']} baskets={s['baskets']} "
          f"mean%={s['mean']*100:+.3f} term={s['term']:.4f} dd={s['dd']:.4f} basket_t={s['bt']:+.3f}")
print("TRIALS this_item: 75 grid cells (15 bands x 5 rp60) full-period+2seg+2026 each; "
      "post-hoc neighborhood scan, overlapping cells non-independent, no selection/no upgrade")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
