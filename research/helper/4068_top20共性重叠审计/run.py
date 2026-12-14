#!/usr/bin/env python3
"""4068 top20赢家事前共性与62候选重叠审计: 只归因不追涨.
机制假设: 若62冷门候选真捕捉起涨前状态, 近60交易日10日涨幅top20赢家在起涨前
应以高于随机期望的比率进过mask候选; 若重叠率≈随机, 则62与赢家事前状态无关,
top20共性不能反哺62(反之亦然). 本项只测重叠归因, 不产生任何追涨/买入规则.
口径写死:
- 信号日: 数据末60个交易日(数据止2026-12-08), 每日取主板10日涨幅top20.
  top20宇宙: 主板 & t与t-10均成交 & Cf>=3 & PIT isST<0.5 & 近10日无|R|>25%异常日;
  涨幅=Cf[t]/Cf[t-10]-1.
- 起涨前20日: [t-29, t-10]共20个交易日, 末日=t-10即10日涨幅基准日(信息在起涨前已知).
- 重叠: 该票在起涨前20日内任一日 mask=1 / elig=1 / mask且当日候选数<=20(可进槽) /
  基准日t-10当日mask=1. mask/elig为4050冻结62引擎原样.
- 随机期望: 同日top20宇宙中满足同一重叠条件的股票占比, 60日均值; lift=实际率/期望率.
  实例间窗口重叠且同票重复入榜, 二项z仅描述性, 不作显著性结论.
- 另报去重口径: 60日内首次入榜的唯一股票, 以其首次入榜日回看.
先复现62基线0.5%全期终值中位2.7307 assert. formal_pass=0. 试验=1个审计口径(无参数扫描).
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV'); ISST = bs['isST'].astype(float).copy(); T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---------- 冷门引擎信号层 (4050 verbatim) ----------
main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1 + Rc, axis=0)
mask_cnt = mask.sum(axis=1)
nonburst_mask = mask & (mask_cnt[:, None] <= 20)

# ---------- 复现62基线 (4050组合引擎 verbatim, Hd=10) ----------
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
sig = list(range(s, e)); cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} burst_days={int((cn>20).sum())}/{len(sig)}")
def cand_lists(s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(ii): out[t] = ii
    return out
def run(seed, cost, s_, e_, cands, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_ - s_ + 1)
    for t in range(s_, e_ + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                cap[j] *= (1 + P_coarse[t, i] / P_coarse[ent[j], i] - 1 - cost); hold[j] = -1
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t - s_] = v.sum()
    return eq
terms = np.array([run(sd, 0.005, s, e, cand_lists(s, e))[-1] for sd in range(30)])
med = float(np.median(terms))
print(f"REPLICA FULL {days[s]}..{days[e]} cost=0.005 med={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")
assert abs(med - 2.7307) < 0.00005, "replica failed"
print("REPLICA_OK med=2.7307")

# ---------- 4068 重叠审计 ----------
bad10 = rsum(bad, 10)  # bad10[t]=近10日(t-9..t)异常日数
sig_days = list(range(T - 60, T))
print(f"TOP20_WINDOW signal_days={days[sig_days[0]]}..{days[sig_days[-1]]} n_days={len(sig_days)} data_end={days[-1]}")
conds = ['mask_any', 'mask_nonburst_any', 'elig_any', 'mask_base', 'elig_base']
inst = []          # (t, i, gain, dict cond->bool, mask_days, last_mask_gap)
exp_share = {c: [] for c in conds}
univ_sizes, thresh20, gains_all = [], [], []
for t in sig_days:
    univ = main & traded[t] & traded[t-10] & (Cf[t] >= 3) & (ISST[t] < 0.5) & (bad10[t] == 0)
    ii = np.where(univ)[0]
    gain = Cf[t, ii] / Cf[t-10, ii] - 1
    order = np.argsort(-gain); top = ii[order[:20]]; top_gain = gain[order[:20]]
    univ_sizes.append(len(ii)); thresh20.append(top_gain[-1]); gains_all.extend(top_gain.tolist())
    pre = slice(t - 29, t - 9)  # [t-29, t-10] 共20日
    flags = {
        'mask_any': mask[pre].any(axis=0),
        'mask_nonburst_any': nonburst_mask[pre].any(axis=0),
        'elig_any': elig[pre].any(axis=0),
        'mask_base': mask[t-10],
        'elig_base': elig[t-10],
    }
    for c in conds:
        exp_share[c].append(float(flags[c][ii].mean()))
    mask_days_all = mask[pre].sum(axis=0)
    for i, g in zip(top, top_gain):
        md = int(mask_days_all[i])
        gap = -1
        if md:
            last = max(k for k in range(t - 29, t - 9) if mask[k, i])
            gap = (t - 10) - last
        inst.append((t, int(i), float(g), {c: bool(flags[c][i]) for c in conds}, md, gap))
n = len(inst)
print(f"TOP20_INSTANCES n={n} univ/day median={np.median(univ_sizes):.0f} gain10_median={np.median(gains_all):.4f} gain10_mean={np.mean(gains_all):.4f} thresh20_median={np.median(thresh20):.4f}")
for c in conds:
    k = sum(1 for x in inst if x[3][c]); rate = k / n
    exp = float(np.mean(exp_share[c])); lift = rate / exp if exp > 0 else float('nan')
    z = (rate - exp) / np.sqrt(exp * (1 - exp) / n) if 0 < exp < 1 else float('nan')
    print(f"OVERLAP {c} k={k}/{n} rate={rate:.4f} expected={exp:.4f} expected_k={exp*n:.1f} lift={lift:.3f} z_descriptive={z:.2f}")
mds = np.array([x[4] for x in inst])
print(f"MASK_DAYS_IN_PRE20 mean={mds.mean():.3f} median={np.median(mds):.0f} share_ge2={np.mean(mds>=2):.4f} share_ge5={np.mean(mds>=5):.4f} max={mds.max()}")
gains = np.array([x[2] for x in inst]); hit = np.array([x[3]['mask_any'] for x in inst])
if hit.any() and (~hit).any():
    print(f"GAIN_SPLIT mask_any_median_gain={np.median(gains[hit]):.4f} n={int(hit.sum())} no_mask_median_gain={np.median(gains[~hit]):.4f} n={int((~hit).sum())}")
gaps = np.array([x[5] for x in inst if x[5] >= 0])
if len(gaps):
    print(f"LAST_MASK_GAP_TO_BASE median={np.median(gaps):.0f} mean={gaps.mean():.2f} share_gap0={np.mean(gaps==0):.4f} n={len(gaps)}")
# 去重: 首次入榜唯一股票
seen, uniq = set(), []
for x in inst:
    if x[1] not in seen:
        seen.add(x[1]); uniq.append(x)
print(f"UNIQUE_FIRST_APPEARANCE n={len(uniq)} repeats_per_stock={n/len(uniq):.2f}")
day_pos = {t: j for j, t in enumerate(sig_days)}
for c in conds:
    k = sum(1 for x in uniq if x[3][c]); rate = k / len(uniq)
    exp = float(np.mean([exp_share[c][day_pos[x[0]]] for x in uniq]))
    print(f"OVERLAP_UNIQUE {c} k={k}/{len(uniq)} rate={rate:.4f} expected={exp:.4f} lift={rate/exp if exp>0 else float('nan'):.3f}")
# 抽查样例: 重叠实例按涨幅前10
hits_sorted = sorted([x for x in inst if x[3]['mask_any']], key=lambda x: -x[2])[:10]
for t, i, g, fl, md, gap in hits_sorted:
    print(f"EXAMPLE {syms[i]} signal={days[t]} base={days[t-10]} gain10={g:.4f} mask_days_pre20={md} last_gap={gap} nonburst={int(fl['mask_nonburst_any'])}")
print("TRIALS configs=1 audit口径, 无参数扫描, 不产生追涨规则")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
