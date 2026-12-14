#!/usr/bin/env python3
"""4053 T+1卖出失败情景: 到期日(入场+10交易日)跌停锁死顺延的损失分布.
基线=4050冻结62引擎(3071变体): 到期后首个可交易且非跌停封死(dnS)日收盘卖, 窗末强制.
情景A forced_due: 到期日只要有成交即按收盘强制卖(跌停也卖, 停牌仍顺延)——假设情景, 真实排队未核实.
情景B defer1: 最多顺延1个交易日, exd+1有成交即强制卖(跌停也卖, 停牌仍顺延).
同30种子/同候选/0.5%往返成本全组合重跑(槽位释放时点不同, 后续选股路径随之变, 终值差含路径效应);
另在基线成交笔内做配对: 跌停顺延笔实际卖价 vs 到期日收盘价的额外收益分布.
先复现基线全期终值中位2.7307 assert. formal_pass=0 诊断项, 只诊断不改规则. 试验=3情景格.
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import Counter, defaultdict
import datetime
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---------- 信号层 (4050 verbatim) ----------
main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300:
            continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cn = np.array([int(mask[t].sum()) for t in range(s, e)])
print(f"FUNNEL cand/day median={np.median(cn):.1f} zero_days={int((cn==0).sum())}/{len(cn)} "
      f"burst_days={int((cn>20).sum())}/{len(cn)}")

def cand_lists(s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t - 1].sum()) > 20:
            continue
        ii = np.where(mask[t - 1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(ii):
            out[t] = ii
    return out

# ---------- 组合引擎: 仅出场条件按 mode 变, 其余 4050 verbatim ----------
def run(seed, cost, s_, e_, cands, mode, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1)
    ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_ - s_ + 1); trades = []
    for t in range(s_, e_ + 1):
        for j in range(K):
            i = hold[j]
            if i < 0 or t < exd[j]:
                continue
            if mode == 'base':
                can = (traded[t, i] and not dnS[t, i]) or t == e_
            elif mode == 'forced_due':
                can = traded[t, i] or t == e_
            elif mode == 'defer1':
                can = (traded[t, i] and (not dnS[t, i] or t >= exd[j] + 1)) or t == e_
            else:
                raise ValueError(mode)
            if can:
                r = P[t, i] / P[ent[j], i] - 1
                cap[j] *= (1 + r - cost); hold[j] = -1
                trades.append((ent[j], exd[j], t, int(i), r, r - cost))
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
            if hold[j] >= 0:
                v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t - s_] = v.sum()
    return eq, trades

def weekly_t(trades):
    g = defaultdict(list)
    for ent, _x, _t, _i, _r, rn in trades:
        dt = datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
    wm = np.array([np.mean(v) for v in g.values()])
    return len(wm), float(wm.mean() / (wm.std(ddof=1) / np.sqrt(len(wm))))

def dist(x):
    x = np.asarray(x, float)
    return (f"n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} "
            f"p90={np.percentile(x,90):.4f} min={x.min():.4f} max={x.max():.4f} share_neg={(x<0).mean():.4f}")

seeds = list(range(30)); cost = 0.005
cands = cand_lists(s, e)
res = {}
for mode in ('base', 'forced_due', 'defer1'):
    terms, dds, ntr, all_tr = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s, e, cands, mode)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr
        dds.append(np.min(eq / np.maximum.accumulate(eq) - 1))
    terms = np.array(terms)
    nw, wt = weekly_t(all_tr)
    res[mode] = dict(terms=terms, trades=all_tr)
    print(f"MODE {mode} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} "
          f"trades_med={np.median(ntr):.0f} trades_pool={len(all_tr)} weeks={nw} wk_t={wt:.3f}")
assert abs(np.median(res['base']['terms']) - 2.7307) < 0.00005, "replica failed"
print("REPLICA_OK med=2.7307")
for mode in ('forced_due', 'defer1'):
    diff = res[mode]['terms'] - res['base']['terms']
    ratio = res[mode]['terms'] / res['base']['terms']
    print(f"DIFF {mode}-base med_of_meds={np.median(res[mode]['terms'])-np.median(res['base']['terms']):.4f} "
          f"paired_diff_med={np.median(diff):.4f} paired_diff_p10={np.percentile(diff,10):.4f} "
          f"paired_diff_p90={np.percentile(diff,90):.4f} paired_ratio_med={np.median(ratio):.4f} "
          f"seeds_better={int((diff>0).sum())}/30")

# ---------- 基线成交笔配对诊断 (30种子池化, 种子间重叠仅描述) ----------
tr = res['base']['trades']
# 每种子计数中位
per_seed = []
for sd in seeds:
    _, t_ = run(sd, cost, s, e, cands, 'base')
    dn_due = [x for x in t_ if dnS[x[1], x[3]]]
    susp_due = [x for x in t_ if not traded[x[1], x[3]]]
    per_seed.append((len(t_), len(dn_due), len(susp_due)))
ps = np.array(per_seed, float)
print(f"PER_SEED trades_med={np.median(ps[:,0]):.0f} dn_due_med={np.median(ps[:,1]):.0f} "
      f"dn_due_share_med={np.median(ps[:,1]/ps[:,0]):.4f} susp_due_med={np.median(ps[:,2]):.0f} "
      f"susp_due_share_med={np.median(ps[:,2]/ps[:,0]):.4f}")
delay_all = Counter(min(x[2] - x[1], 5) for x in tr)
print(f"DELAY_ALL pool_n={len(tr)} " +
      " ".join(f"d{k if k<5 else '5+'}={delay_all.get(k,0)}({delay_all.get(k,0)/len(tr):.4f})" for k in range(6)))
dn_tr = [x for x in tr if dnS[x[1], x[3]]]
susp_tr = [x for x in tr if not traded[x[1], x[3]]]
print(f"POOL dn_due={len(dn_tr)} share={len(dn_tr)/len(tr):.4f} susp_due={len(susp_tr)} share={len(susp_tr)/len(tr):.4f}")
print(f"UNIQUE dn_due_events={len(set((x[1],x[3]) for x in dn_tr))} susp_due_events={len(set((x[1],x[3]) for x in susp_tr))} pool_trades={len(tr)}")
delay_dn = Counter(min(x[2] - x[1], 5) for x in dn_tr)
print("DELAY_DN " + " ".join(
    f"d{k if k<5 else '5+'}={delay_dn.get(k,0)}({delay_dn.get(k,0)/max(len(dn_tr),1):.4f})" for k in range(6)))
if dn_tr:
    extra = np.array([P[x[2], x[3]] / P[x[1], x[3]] - 1 for x in dn_tr])          # 顺延额外收益(相对到期价)
    pp = np.array([x[4] - (P[x[1], x[3]] / P[x[0], x[3]] - 1) for x in dn_tr])    # 毛收益差(百分点口径)
    print(f"EXTRA_VS_DUE {dist(extra)}")
    print(f"EXTRA_PP {dist(pp)}")
    dn2 = [x for x in dn_tr if x[2] - x[1] >= 2 and x[1] + 1 <= e]
    if dn2:
        extra1 = np.array([P[x[2], x[3]] / P[x[1] + 1, x[3]] - 1 for x in dn2])
        print(f"EXTRA_VS_DEFER1(delay>=2) {dist(extra1)}")
    # 顺延期间逐日: 到期后第1日收益
    d1 = np.array([P[min(x[1] + 1, e), x[3]] / P[x[1], x[3]] - 1 for x in dn_tr])
    print(f"DAY1_AFTER_DN {dist(d1)}")
    worst = sorted(dn_tr, key=lambda x: P[x[2], x[3]] / P[x[1], x[3]])[:5]
    for x in worst:
        print(f"WORST {syms[x[3]]} ent={days[x[0]]} due={days[x[1]]} exit={days[x[2]]} "
              f"delay={x[2]-x[1]} extra={P[x[2],x[3]]/P[x[1],x[3]]-1:.4f} gross_r={x[4]:.4f}")
    # 按年到期跌停笔数(池化)
    by_year = Counter(days[x[1]][:4] for x in dn_tr)
    tot_year = Counter(days[x[1]][:4] for x in tr)
    print("DN_BY_YEAR " + " ".join(f"{y}={by_year.get(y,0)}/{tot_year[y]}({by_year.get(y,0)/tot_year[y]:.4f})"
                                   for y in sorted(tot_year)))
print("NOTE forced/defer1为假设成交情景, 真实跌停排队成交未核实; dnS为日线近似(跌幅<=-9.5%且收于低位), 非逐笔封单")
print("TRIALS configs=3 exit scenarios, frozen rule, descriptive")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
