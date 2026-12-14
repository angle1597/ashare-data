#!/usr/bin/env python3
"""4074 W4 hold=2 事后邻域红队: 只红队不升级, formal_pass=0.

对象: 4057 邻域中事后被注意到的 hold=2 格 (gap[-4%,-3%], rp60<=0.5,
t日涨停>=9.8%且前2日无涨停, PIT非ST, 价>=3, t+1开盘买, t+3收盘卖,
扣0.5%往返, 单槽篮子复利, 终值3.7165). in-sample 事后峰值, 即使分半过
也不报过线候选、不改冻结参数 (中心 hold=1).

方法写死 (不选优):
1) 复算 hold=2 与中心 hold=1, 对照 4057 的 3.7165/2.7015.
2) 多重校正: (a) 篮子净收益均值 t (单槽实际执行篮子) 单侧正态近似 p,
   Bonferroni 分别乘 81 (邻域格数) 与 15000 (既有试验数下限背景), 封顶1;
   并报两档 Bonferroni 0.05 对应的 t 门槛 (正态分位).
   (b) 符号翻转安慰剂 B=2000, seed=4074: 对候选池每笔交易毛收益随机翻号
   (同一笔在所有格/所有 hold 同号, 保留格间相关与篮子结构), 扣0.5%成本,
   重算 81 格终值; 报安慰剂 hold=2 格终值>=3.7165 的比例、安慰剂 81 格
   最大值>=3.7165 的比例、最大值分布分位. 这是对"邻域里挑峰值"的直接校正.
3) 代码末位奇偶分半: hold=2 交易按代码末位数字奇/偶分, 每半独立单槽复利,
   报 n/篮子/终值/净均值/胜率/回撤/篮子t; 只作红队判定, 不升级.
4) 两段 (入场年 2021-23 / 2024-26) 与逐年 (各年重置1.0); 成本敏感:
   往返成本 0.25/0.5/0.75/1.0/1.5% (含滑点等价), 全期单槽终值.
试验计数: 本项新跑 81 格安慰剂 x2000 + 分半2 + 两段/逐年/成本为同一格
切分敏感 (非选优); 背景试验下限 N>=15000 沿用任务口径, 未逐项核实.
T+1可执行: t+1开盘买、t+3收盘卖 (hold=2), 无同日卖出.
"""
import sys, os, time, pathlib, itertools, math
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C = d['O'].astype(float), d['C'].astype(float)
isST = bs['isST']
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} sym_example={syms[0]}")
print("TARGET gap[-0.04,-0.03] rp60<=0.5 hold=2 cost=0.005 claimed_term=3.7165 (4057)")

# ---- 候选池: 与4057完全同口径 ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
pool = []  # (t, entry, idx, rp, gap, {hold: gross})
funnel = 0
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    funnel += len(cand)
    if len(cand) == 0: continue
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    gap = O[t+1, cand] / C[t, cand] - 1
    ok = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & (O[t+1, cand] > 0) & np.isfinite(rp) & np.isfinite(gap)
    for j in np.where(ok)[0]:
        jj = int(cand[j]); gross = {}
        for h in (1, 2, 3):
            ex = t + 1 + h
            if ex < len(days) and np.isfinite(C[ex, jj]):
                gross[h] = C[ex, jj] / O[t+1, jj] - 1
        if 1 in gross:
            pool.append((t, t+1, jj, float(rp[j]), float(gap[j]), gross))
pool.sort(key=lambda x: (x[1], x[2]))
print(f"POOL limit_cand={funnel} after_ST_price_finite={len(pool)}")

def trades(glo, ghi, rpmax, hold, filt=None):
    return [(x[1], x[2], x[5][hold]) for x in pool
            if x[3] <= rpmax and glo <= x[4] <= ghi and hold in x[5]
            and (filt is None or filt(x))]

def stats(trs, hold, cost=0.005):
    """单槽篮子复利 (同4057 cell): 同入场日等权, 下一入场>卖出日."""
    if not trs:
        return dict(n=0, baskets=0, mean=np.nan, win=np.nan, term=1.0, dd=0.0, bt=np.nan, bmean=np.nan)
    nets = np.array([g - cost for _, _, g in trs])
    by_day = defaultdict(list)
    for et, _, g in trs: by_day[et].append(g - cost)
    eq = peak = 1.0; dd = 0.0; last_exit = -1; brets = []
    for et in sorted(by_day):
        if et <= last_exit: continue
        r = float(np.mean(by_day[et])); brets.append(r)
        eq *= (1 + r); last_exit = et + hold
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    b = np.array(brets)
    bt = float(b.mean() / (b.std(ddof=1) / math.sqrt(len(b)))) if len(b) > 1 and b.std(ddof=1) > 0 else np.nan
    return dict(n=len(trs), baskets=len(b), mean=float(nets.mean()),
                win=float((nets > 0).mean()), term=eq, dd=dd, bt=bt, bmean=float(b.mean()))

def fmt(tag, s, extra=""):
    print(f"{tag} n={s['n']} baskets={s['baskets']} mean%={s['mean']*100:+.3f} "
          f"win%={s['win']*100:.1f} term={s['term']:.4f} dd={s['dd']:.4f} "
          f"basket_mean%={s['bmean']*100:+.3f} basket_t={s['bt']:+.3f}{extra}")

# ---- 1) 复算 ----
cen = stats(trades(-0.04, -0.03, 0.5, 1), 1)
h2trs = trades(-0.04, -0.03, 0.5, 2)
h2 = stats(h2trs, 2)
fmt("REPLICA_CENTER_HOLD1", cen, " claimed=2.7015")
fmt("REPLICA_HOLD2", h2, " claimed=3.7165")
print(f"REPLICA_DIFF hold2_term_minus_claimed={h2['term']-3.7165:+.6f} "
      f"center_term_minus_claimed={cen['term']-2.7015:+.6f}")

# ---- 2a) Bonferroni on basket t ----
def norm_sf(z): return 0.5 * math.erfc(z / math.sqrt(2))
def norm_ppf(p):  # Acklam
    a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285984469534e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00]
    b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01]
    c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00]
    dd=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00]
    plow=0.02425
    if p<plow:
        q=math.sqrt(-2*math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((dd[0]*q+dd[1])*q+dd[2])*q+dd[3])*q+1)
    if p<=1-plow:
        q=p-0.5; r=q*q; return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    q=math.sqrt(-2*math.log(1-p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((dd[0]*q+dd[1])*q+dd[2])*q+dd[3])*q+1)
p_raw = norm_sf(h2['bt'])
for N in (81, 15000):
    print(f"BONFERRONI N={N} basket_t={h2['bt']:+.3f} p_raw_1sided={p_raw:.6g} "
          f"p_bonf={min(1.0, p_raw*N):.6g} t_thresh_alpha0.05={norm_ppf(1-0.05/N):.3f}")

# ---- 2b) 81格 + 符号翻转安慰剂 (篮子结构预计算, 向量化) ----
cells = list(itertools.product((-0.045,-0.04,-0.035), (-0.035,-0.03,-0.025), (0.4,0.5,0.6), (1,2,3)))
target_i = cells.index((-0.04,-0.03,0.5,2))
pool_pos = {id(x): i for i, x in enumerate(pool)}
# 每格执行篮子: list of list of (pool_i, gross)
cell_baskets = []
obs_terms = []
for glo, ghi, rpmax, hold in cells:
    by_day = defaultdict(list)
    for x in pool:
        if x[3] <= rpmax and glo <= x[4] <= ghi and hold in x[5]:
            by_day[x[1]].append((pool_pos[id(x)], x[5][hold]))
    baskets = []; last_exit = -1
    for et in sorted(by_day):
        if et <= last_exit: continue
        baskets.append(by_day[et]); last_exit = et + hold
    cell_baskets.append(baskets)
    obs_terms.append(stats(trades(glo, ghi, rpmax, hold), hold)['term'])
obs_terms = np.array(obs_terms)
print(f"GRID81 obs_max={obs_terms.max():.4f} obs_hold2={obs_terms[target_i]:.4f} "
      f"hold2_rank_desc={int((obs_terms>obs_terms[target_i]).sum())+1}/81 "
      f"cells_ge_hold2={int((obs_terms>=obs_terms[target_i]-1e-12).sum())} "
      f"median={np.median(obs_terms):.4f}")
# 扁平化: membership -> basket -> cell
mem_pi, mem_g, basket_bounds, cell_bounds = [], [], [0], [0]
for baskets in cell_baskets:
    for bk in baskets:
        for pi, g in bk:
            mem_pi.append(pi); mem_g.append(g)
        basket_bounds.append(len(mem_pi))
    cell_bounds.append(len(basket_bounds) - 1)
mem_pi = np.array(mem_pi); mem_g = np.array(mem_g)
basket_bounds = np.array(basket_bounds); cell_bounds = np.array(cell_bounds)
basket_sizes = np.diff(basket_bounds)
print(f"PLACEBO_STRUCT memberships={len(mem_pi)} baskets_total={len(basket_sizes)}")
rng = np.random.default_rng(4074); B = 2000
placebo_max = np.empty(B); placebo_h2 = np.empty(B)
for b in range(B):
    signs = rng.choice(np.array([-1.0, 1.0]), size=len(pool))
    flipped = signs[mem_pi] * mem_g
    basket_mean = np.add.reduceat(flipped, basket_bounds[:-1]) / basket_sizes
    log_term = np.add.reduceat(np.log1p(basket_mean - 0.005), cell_bounds[:-1])
    terms = np.exp(log_term)
    terms[cell_bounds[1:] == cell_bounds[:-1]] = 1.0  # 空格
    placebo_max[b] = terms.max(); placebo_h2[b] = terms[target_i]
obs = obs_terms[target_i]
print(f"PLACEBO B={B} seed=4074 sign_flip_gross_same_trade_all_cells cost=0.005")
print(f"PLACEBO_HOLD2_CELL frac_ge_obs={float((placebo_h2>=obs).mean()):.4f} "
      f"p50={np.percentile(placebo_h2,50):.4f} p95={np.percentile(placebo_h2,95):.4f} p99={np.percentile(placebo_h2,99):.4f}")
print(f"PLACEBO_GRID_MAX frac_ge_obs_hold2={float((placebo_max>=obs).mean()):.4f} "
      f"frac_ge_obs_gridmax={float((placebo_max>=obs_terms.max()).mean()):.4f} "
      f"max_p50={np.percentile(placebo_max,50):.4f} max_p90={np.percentile(placebo_max,90):.4f} "
      f"max_p95={np.percentile(placebo_max,95):.4f} max_p99={np.percentile(placebo_max,99):.4f}")

# ---- 3) 代码末位奇偶分半 ----
for name, parity in (("ODD", 1), ("EVEN", 0)):
    trs = trades(-0.04, -0.03, 0.5, 2,
                 filt=lambda x, p=parity: int(syms[x[2]][-1]) % 2 == p)
    s = stats(trs, 2)
    fmt(f"SPLIT_{name}", s)
    print(f"SPLIT_{name}_VERDICT term_gt1={s['term']>1} mean_gt0={s['mean']>0} "
          f"basket_t={s['bt']:+.3f} (红队判定, 不升级)")

# ---- 4) 两段 / 逐年 / 成本敏感 ----
for name, yrs in (("2021-23", ("2021","2022","2023")), ("2024-26", ("2024","2025","2026"))):
    trs = [x for x in h2trs if days[x[0]][:4] in yrs]
    fmt(f"SEGMENT_{name}", stats(trs, 2))
for y in ("2021","2022","2023","2024","2025","2026"):
    trs = [x for x in h2trs if days[x[0]][:4] == y]
    if trs: fmt(f"YEAR_{y}", stats(trs, 2))
    else: print(f"YEAR_{y} n=0")
for cost in (0.0025, 0.005, 0.0075, 0.01, 0.015):
    s = stats(h2trs, 2, cost=cost)
    print(f"COST roundtrip={cost*100:.2f}% n={s['n']} baskets={s['baskets']} "
          f"mean%={s['mean']*100:+.3f} term={s['term']:.4f} dd={s['dd']:.4f} basket_t={s['bt']:+.3f}")
print("TRIALS this_item: 81-cell placebo x2000 + split2 + segments/years/costs (same cell, no selection); "
      "background N>=15000 per task (未逐项核实); post-hoc in-sample, no upgrade")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
