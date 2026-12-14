#!/usr/bin/env python3
"""3106 剔爆发候选强度残余负相关单因子逐年 (只检验机制不调参).
3101的r20/off60残余负相关逐年稳定性与amt20反号年份.
paper only. 引擎/口径逐字复用3096 (粗复权、三因子门、爆发日>20、T+1买持10日扣0.5%、
窗口2021-01-04~2026-11-30、数据~/workspace/18w-work/两npz).
复现assert (3096 output四位小数): 全候选n=8420合成Spearman=-0.1080、剔爆发日-0.0430、
爆发日候选前向均值=-0.0403; 另保留3096字典序引擎复现assert.
分析写死全报: (1)逐年候选数/爆发日候选数及占比/爆发与非爆发前向均值(及差/全池均值);
(2)剔爆发日后逐年合成及三单因子Spearman (附同年全池合成与爆发日单独合成作对照);
(3)全池vs剔爆发差分解: 构成算术 w=爆发占比, 全池均值=(1-w)*非爆发均值+w*爆发均值,
拖累=w*(爆发均值-非爆发均值); 强度均值爆发vs非爆发; 合成及三单因子Spearman
全池/剔爆发/爆发单独及全池-剔爆发差 (Spearman非线性不可加总, 差仅作描述性对照,
不作可加分解断言). 不调参不新增过滤. 候选同日相关、10日窗口重叠, 不作显著性断言.
试验=1, formal_pass=0.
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

# ---------- 3101: 复现assert (3096 output四位小数) ----------
def sp(sub, key):
    return spearman([x[key] for x in sub], [x['fwd'] for x in sub])

nonburst = [x for x in recs if not x['burst']]
burst = [x for x in recs if x['burst']]
comp_all = sp(recs, 'comp'); comp_nb = sp(nonburst, 'comp')
burst_mean = float(np.mean([x['fwd'] for x in burst]))
print(f"REPLICA3101 n_all={len(recs)} comp_spearman_all={comp_all:+.4f} target=-0.1080 "
      f"comp_spearman_nonburst={comp_nb:+.4f} target=-0.0430 "
      f"burst_fwd_mean={burst_mean:+.4f} target=-0.0403 n_burst={len(burst)} n_nonburst={len(nonburst)}")
assert len(recs) == 8420
assert abs(comp_all - (-0.1080)) < 0.00005, "comp spearman replica failed"
assert abs(comp_nb - (-0.0430)) < 0.00005, "nonburst spearman replica failed"
assert abs(burst_mean - (-0.0403)) < 0.00005, "burst mean replica failed"
print("REPLICA3101_OK n=8420 comp=-0.1080 nonburst_comp=-0.0430 burst_fwd_mean=-0.0403")


# ---------- 3106 分析 (写死全报) ----------
KEYS = [('comp','composite'), ('sr','r20'), ('sa','amt20'), ('so','off60')]
years = list(range(2021, 2027))
print("== YEARLY_NONBURST 剔爆发逐年三单因子+合成Spearman+n ==")
yr_nb = {}; yr_all = {}; yr_n = {}
for y in years:
    sub = [x for x in recs if x['yr'] == y]
    nb = [x for x in sub if not x['burst']]
    yr_n[y] = (len(nb), len(sub))
    yr_nb[y] = {k: sp(nb, k) for k, _ in KEYS}
    yr_all[y] = {k: sp(sub, k) for k, _ in KEYS}
    print(f"YEARNB {y} n_nonburst={len(nb)} n_all={len(sub)} comp={yr_nb[y]['comp']:+.4f} "
          f"r20={yr_nb[y]['sr']:+.4f} amt20={yr_nb[y]['sa']:+.4f} off60={yr_nb[y]['so']:+.4f}")
print("== POOLED_NONBURST pooled剔爆发三单因子+合成 (附全池对照) ==")
for k, lab in KEYS:
    print(f"POOLED {lab} nonburst={sp(nonburst,k):+.4f} all={sp(recs,k):+.4f} n_nonburst={len(nonburst)} n_all={len(recs)}")
print("== SIGN_CONSISTENCY 每因子逐年符号计数/一致性/值域/中位 (剔爆发) ==")
for k, lab in KEYS:
    vals = [yr_nb[y][k] for y in years]
    neg = [y for y, v in zip(years, vals) if v < 0]
    pos = [y for y, v in zip(years, vals) if v > 0]
    zero = [y for y, v in zip(years, vals) if v == 0]
    print(f"SIGN {lab} neg_years={len(neg)} pos_years={len(pos)} zero_years={len(zero)} "
          f"neg_list={neg} pos_list={pos} min={min(vals):+.4f} max={max(vals):+.4f} "
          f"range_width={max(vals)-min(vals):.4f} median={float(np.median(vals)):+.4f} mean={float(np.mean(vals)):+.4f}")
print("== AMT20_FLIP amt20反号年份: 剔爆发 vs 全池同年对照 ==")
for y in years:
    a_nb, a_all = yr_nb[y]['sa'], yr_all[y]['sa']
    flip = (a_nb > 0) != (a_all > 0)
    print(f"AMT20_YEAR {y} nonburst={a_nb:+.4f} all_pool={a_all:+.4f} diff_nonburst_minus_all={a_nb-a_all:+.4f} "
          f"sign_flip={'YES' if flip else 'NO'} n_nonburst={yr_n[y][0]} n_all={yr_n[y][1]}")
pa_nb, pa_all = sp(nonburst, 'sa'), sp(recs, 'sa')
print(f"AMT20_POOLED nonburst={pa_nb:+.4f} all_pool={pa_all:+.4f} diff={pa_nb-pa_all:+.4f} "
      f"sign_flip={'YES' if (pa_nb>0)!=(pa_all>0) else 'NO'}")
print("== R20_OFF60_EXTREMES r20/off60残余负相关最强/最弱年 (剔爆发逐年) ==")
for k, lab in [('sr','r20'), ('so','off60')]:
    vals = {y: yr_nb[y][k] for y in years}
    y_min = min(vals, key=vals.get); y_max = max(vals, key=vals.get)
    print(f"EXTREME {lab} strongest_neg_year={y_min} value={vals[y_min]:+.4f} "
          f"weakest_year={y_max} value={vals[y_max]:+.4f} pooled_nonburst={sp(nonburst,k):+.4f}")
print("== LEAVE_ONE_YEAR_OUT 留一年剔除后pooled剔爆发Spearman全报 (每因子6格) ==")
for k, lab in KEYS:
    base = sp(nonburst, k)
    for y in years:
        sub = [x for x in nonburst if x['yr'] != y]
        v = sp(sub, k)
        print(f"LOYO {lab} drop_{y} n={len(sub)} spearman={v:+.4f} diff_vs_pooled={v-base:+.4f} pooled={base:+.4f}")
print("NOTE candidates same-day correlated and 10d windows overlap; no significance claim")
print("NOTE 不调参不新增过滤; 逐年/留一年均为描述性稳定性对照")
print("TRIALS count=1 (本机制检验一项; 不调参/不新增过滤)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
