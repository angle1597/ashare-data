#!/usr/bin/env python3
"""3096 冷门池v2候选质量分层: 三因子分位强度与前向10日收益单调性 (只检验机制不调参).
paper only. 引擎逐字复用3093信号层与组合引擎, 仅 pct() 改存三因子分位矩阵
Pr20/Pamt/Poff (口径不变).
复现先行 assert: 字典序终值2.3442、入场sh占比0.7152(n=913)、已平仓910.
候选池口径 (预先写死): 主口径=信号日 mask 全候选 (含爆发日候选, 不要求T+1可执行);
 对照一行=剔除爆发日 (信号日候选>20) 候选; 另附一行 T+1可执行子集
 (T+1有成交/复核资格/非封涨停, 含爆发日) 供对照, 均不作选股规则.
前向净收益: T日信号, T+1收盘买, 持10日 (T+11起首个有成交且非封跌停日收盘卖,
 停牌/封跌停顺延), 扣成本0.5%; T+11>窗口末日未到期剔除并计数.
强度: r20强度=Pr20 (越高越强); amt20强度=1-Pamt (越低越冷);
 off60强度=1-Poff (越低回撤越深); 合成=三强度均值.
分档: 各因子/合成在候选内按强度分位分5档 (Q1最弱..Q5最强, 分位边写死于代码,
 以候选池分位数定边); 报每档 n/强度均值/前向净收益均值/中位/胜率, Q5-Q1,
 相邻档均值递增次数; Spearman (候选级) 各因子/合成 vs 前向收益, 及逐年合成.
候选同日相关、持仓期重叠, 不作显著性断言. 试验计数=1, formal_pass=0.
"""
import sys, os, math, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3093 verbatim, pct 改存矩阵) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
Pr20 = pct(r20); Pamt = pct(amt20); Poff = pct(off60)
mask = elig & (Pr20 > 0.6) & (Pamt <= 0.2) & (Poff <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3093 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False, deterministic=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                if deterministic:
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                                  tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")

# ---------- 复现 (assert 不过即停) ----------
eq, trades, log, open_pos = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
entries = [(x[0], x[2]) for x in trades] + [(x[0], x[1]) for x in open_pos]
sh_share = float(np.mean([is_sh[i] for _, i in entries]))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} entries={len(entries)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_sh=0.7152 target_n=913 target_closed=910")
assert abs(term - 2.3442) < 0.00005 and abs(sh_share - 0.7152) < 0.00005 and len(entries) == 913 and len(trades) == 910, "replica failed, stop"
print("REPLICA_OK term=2.3442 sh_share=0.7152 entries=913 closed=910")

# ---------- 3096: 候选池与前向收益 ----------
def fwd_net_sig(t, i):
    """T信号, T+1收盘买, T+11起首个可卖日收盘卖, 扣0.5%; T+11>e 返回 None."""
    ent = t + 1
    if ent + 10 > e: return None
    x = ent + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[ent, i] - 1 - 0.005)

recs = []  # t, i, burst, executable, s_r, s_amt, s_off, comp, fwd
n_immature = 0; n_cand_all = 0
for t in sig:
    ii = np.where(mask[t])[0]
    burst = len(ii) > 20
    for i in ii:
        i = int(i); n_cand_all += 1
        r = fwd_net_sig(t, i)
        if r is None:
            n_immature += 1; continue
        ent = t + 1
        executable = bool(traded[ent, i] and elig[ent, i] and not luS[ent, i])
        sr = float(Pr20[t, i]); sa = 1.0 - float(Pamt[t, i]); so = 1.0 - float(Poff[t, i])
        recs.append(dict(t=t, i=i, yr=int(days[t][:4]), burst=burst, exe=executable,
                         sr=sr, sa=sa, so=so, comp=(sr+sa+so)/3.0, fwd=r))
print(f"CAND_POOL signal_candidates={n_cand_all} matured={len(recs)} immature_excluded={n_immature} "
      f"burst_candidates={sum(x['burst'] for x in recs)} nonburst={sum(not x['burst'] for x in recs)} "
      f"executable_T1={sum(x['exe'] for x in recs)} nonexecutable_T1={sum(not x['exe'] for x in recs)}")

def avg_rank(a):
    a = np.asarray(a, float); order = np.argsort(a, kind='mergesort')
    ranks = np.empty(len(a), float); ranks[order] = np.arange(len(a), dtype=float)
    # 平均并列秩
    sa = a[order]; i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and sa[j+1] == sa[i]: j += 1
        if j > i: ranks[order[i:j+1]] = (i + j) / 2.0
        i = j + 1
    return ranks

def spearman(x, y):
    if len(x) < 3: return float('nan')
    rx, ry = avg_rank(x), avg_rank(y)
    if rx.std() == 0 or ry.std() == 0: return float('nan')
    return float(np.corrcoef(rx, ry)[0, 1])

def stats(a):
    a = np.asarray(a, float)
    return len(a), float(a.mean()), float(np.median(a)), float(np.mean(a > 0))

def quintile_table(sub, key, label):
    """候选内强度分位5档 (分位数定边), Q1最弱..Q5最强."""
    strength = np.array([x[key] for x in sub]); fwd = np.array([x['fwd'] for x in sub])
    edges = np.quantile(strength, [0.2, 0.4, 0.6, 0.8])
    q = np.searchsorted(edges, strength, side='right')  # 0..4
    print(f"QUINTILE {label} edges=" + ",".join(f"{v:.4f}" for v in edges) +
          f" spearman={spearman(strength, fwd):+.4f} n={len(sub)}")
    means = []
    for k in range(5):
        m = q == k
        n_, mean_, med_, win_ = stats(fwd[m])
        means.append(mean_)
        print(f"  Q{k+1} n={n_} strength_mean={strength[m].mean():.4f} strength_min={strength[m].min():.4f} strength_max={strength[m].max():.4f} "
              f"fwd_mean={mean_:+.4f} fwd_med={med_:+.4f} win={win_:.4f}")
    inc = sum(1 for k in range(4) if means[k+1] > means[k])
    print(f"  MONOTONE {label} adjacent_increases={inc}/4 Q5-Q1_mean={means[4]-means[0]:+.4f} "
          f"means_seq=" + ",".join(f"{v:+.4f}" for v in means))
    return means, spearman(strength, fwd)

n_, mean_, med_, win_ = stats([x['fwd'] for x in recs])
print(f"CAND_ALL_FWD n={n_} mean={mean_:+.4f} med={med_:+.4f} win={win_:.4f}")
for key, lab in [('sr', 'r20_strength=Pr20'), ('sa', 'amt20_strength=1-Pamt'),
                 ('so', 'off60_strength=1-Poff'), ('comp', 'composite_mean3')]:
    quintile_table(recs, key, lab)

print("== YEARLY composite Spearman (信号年) ==")
for y in range(2021, 2027):
    sub = [x for x in recs if x['yr'] == y]
    if not sub:
        print(f"YEAR {y} n=0"); continue
    n_, mean_, med_, win_ = stats([x['fwd'] for x in sub])
    print(f"YEAR {y} n={n_} fwd_mean={mean_:+.4f} fwd_med={med_:+.4f} win={win_:.4f} "
          f"comp_spearman={spearman([x['comp'] for x in sub], [x['fwd'] for x in sub]):+.4f} "
          f"sr_spearman={spearman([x['sr'] for x in sub], [x['fwd'] for x in sub]):+.4f} "
          f"sa_spearman={spearman([x['sa'] for x in sub], [x['fwd'] for x in sub]):+.4f} "
          f"so_spearman={spearman([x['so'] for x in sub], [x['fwd'] for x in sub]):+.4f}")

# 对照一行: 剔爆发日; 附一行: T+1可执行子集 (合成强度, 档位在子集内重算)
for lab, sub in [('NONBURST_ONLY', [x for x in recs if not x['burst']]),
                 ('EXECUTABLE_T1_ONLY', [x for x in recs if x['exe']]),
                 ('BURST_ONLY', [x for x in recs if x['burst']])]:
    n_, mean_, med_, win_ = stats([x['fwd'] for x in sub])
    strength = np.array([x['comp'] for x in sub]); fwd = np.array([x['fwd'] for x in sub])
    edges = np.quantile(strength, [0.2, 0.4, 0.6, 0.8])
    q = np.searchsorted(edges, strength, side='right')
    qmeans = [float(fwd[q == k].mean()) if (q == k).any() else float('nan') for k in range(5)]
    inc = sum(1 for k in range(4) if qmeans[k+1] > qmeans[k])
    print(f"CONTROL {lab} n={n_} fwd_mean={mean_:+.4f} fwd_med={med_:+.4f} win={win_:.4f} "
          f"comp_spearman={spearman(strength, fwd):+.4f} "
          f"sr_spearman={spearman([x['sr'] for x in sub], fwd):+.4f} "
          f"sa_spearman={spearman([x['sa'] for x in sub], fwd):+.4f} "
          f"so_spearman={spearman([x['so'] for x in sub], fwd):+.4f} "
          f"comp_Qmeans=" + ",".join(f"{v:+.4f}" for v in qmeans) +
          f" adjacent_increases={inc}/4 Q5-Q1={qmeans[4]-qmeans[0]:+.4f}")

print("NOTE candidates same-day correlated and 10d windows overlap; no significance claim")
print("TRIALS count=1 (本分层机制检验一项; 不调参/不新增过滤/不试新排序)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
