#!/usr/bin/env python3
"""3098 字典序2026组内落后入场股特征归因 (只归因不改选股): paper only.
引擎与同日可选池口径逐字复用3093 (粗复权, 候选三因子门, 爆发日=信号日候选>20不进槽,
字典序, 8槽持10日成本0.5%, 同日可选池=入场日可用候选剔已持仓剔未到期, 假想前向净收益).
唯一改动: pct分位矩阵改存 (pr20/pamt20/poff60), 口径不变, mask由三矩阵构成.
复现assert: 字典序终值2.3442, 2026组内lag_within sum=-1.3375 (n=127), 全期sum=-1.6222.
分析 (写死全报): 2026已平仓入场笔逐笔特征 vs 同日可选池及同日同交易所池;
 特征时点: 入场价Cf与入场日AMT取入场日t; amt20/r20分位/amt20分位/off60分位取信号日t-1
 (即过门所依据的值, 池内股同口径); 交易所=is_sh; 竞争ratio=ncl/nfree (同日同值, 差恒0).
 报入场均值/中位, 池均值(逐笔池均值再平均), 差值; 同所池同.
 按lag_within分三组 (<0/=0/>0, =0为abs<1e-12) 报特征差; 2021-2025同口径对照.
 只归因, 相关不作显著性断言. 试验计数=1, formal_pass=0.
"""
import sys, os, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3093 verbatim, pct矩阵改存) ----------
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
pr20 = pct(r20); pamt20 = pct(amt20); poff60 = pct(off60)   # 改存, 口径不变
mask = elig & (pr20 > 0.6) & (pamt20 <= 0.2) & (poff60 <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3093 verbatim) ----------
def cand_lists(s_, e_, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(cost, s_, e_, cands, Pmat):
    K, Hd = 8, 10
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
                pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                              tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j])) for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
eq, trades, log, open_pos = run(0.005, s, e, cand_v, P_coarse)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} target_term=2.3442")
assert abs(term - 2.3442) < 0.00005, "3093 replica failed, stop"

# ---------- 同日可选池与逐笔落后 (3093 verbatim) ----------
pick_set = {(t, i) for (t, ncand, ncl, nfree, npick, picks, held) in log for i in picks}
log_by_t = {t: (ncl, nfree, picks, set(held)) for (t, ncand, ncl, nfree, npick, picks, held) in log}
def fwd_net(t, i):
    if t + 10 > e: return None
    x = t + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[t, i] - 1 - 0.005)

pool_by_day = {}
for t, ii in cand_v.items():
    held = log_by_t.get(t, (0, 0, (), set()))[3]
    lst = []
    for i in ii:
        i = int(i)
        if (t, i) not in pick_set and i in held: continue
        r = fwd_net(t, i)
        if r is None: continue
        lst.append((i, r, (t, i) in pick_set))
    if lst: pool_by_day[t] = lst

# ---------- 特征 ----------
FEATS = ['price_Cf', 'amt20_sig', 'AMT_entry', 'log10_amt20_sig', 'log10_AMT_entry',
         'r20_pct_sig', 'amt20_pct_sig', 'off60_pct_sig', 'is_sh', 'ratio']
def feat(t, i, ratio):
    a20 = float(amt20[t-1, i]); amt = float(AMT[t, i])
    return dict(price_Cf=float(Cf[t, i]), amt20_sig=a20, AMT_entry=amt,
                log10_amt20_sig=float(np.log10(a20)) if a20 > 0 else float('nan'),
                log10_AMT_entry=float(np.log10(amt)) if amt > 0 else float('nan'),
                r20_pct_sig=float(pr20[t-1, i]), amt20_pct_sig=float(pamt20[t-1, i]),
                off60_pct_sig=float(poff60[t-1, i]), is_sh=float(is_sh[i]), ratio=float(ratio))

recs = []
for (ent_t, exit_t, i, r_gross, r_net, cap_ent) in trades:
    lst = pool_by_day[ent_t]
    same = [(j, r) for j, r, _ in lst if is_sh[j] == is_sh[i]]
    assert abs(fwd_net(ent_t, i) - r_net) < 1e-12
    ncl, nfree, picks, held = log_by_t[ent_t]
    ratio = ncl / nfree
    f_ent = feat(ent_t, i, ratio)
    f_pool = [feat(ent_t, j, ratio) for j, _, _ in lst]
    f_same = [feat(ent_t, j, ratio) for j, _ in same]
    rec = dict(t=ent_t, i=i, yr=int(days[ent_t][:4]), r=r_net,
               lag_within=r_net - float(np.mean([r for _, r in same])),
               lag_total=r_net - float(np.mean([r for _, r, _ in lst])),
               pool_n=len(lst), same_n=len(same), ratio=ratio)
    for k in FEATS:
        rec[k] = f_ent[k]
        rec[k+'_pool'] = float(np.nanmean([x[k] for x in f_pool]))
        rec[k+'_poolmed'] = float(np.nanmedian([x[k] for x in f_pool]))
        rec[k+'_same'] = float(np.nanmean([x[k] for x in f_same]))
    recs.append(rec)
assert len(recs) == 910
r26 = [x for x in recs if x['yr'] == 2026]
rprev = [x for x in recs if x['yr'] <= 2025]
sum26 = sum(x['lag_within'] for x in r26); sumall = sum(x['lag_within'] for x in recs)
print(f"REPLICA3093 closed={len(recs)} n2026={len(r26)} lag_within_sum2026={sum26:+.4f} mean2026={sum26/len(r26):+.4f} "
      f"lag_within_sum_all={sumall:+.4f} share2026={sum26/sumall:.4f} target_sum2026=-1.3375 target_sum_all=-1.6222 target_share=0.8245")
assert len(r26) == 127 and abs(sum26 - (-1.3375)) < 0.00005 and abs(sumall - (-1.6222)) < 0.00005
print("REPLICA_OK term + 2026/all lag_within sums")

def summ(sub, label):
    print(f"== {label} n={len(sub)} lag_within_mean={np.mean([x['lag_within'] for x in sub]):+.4f} "
          f"lag_within_sum={sum(x['lag_within'] for x in sub):+.4f} lag_total_mean={np.mean([x['lag_total'] for x in sub]):+.4f} "
          f"r_mean={np.mean([x['r'] for x in sub]):+.4f} pool_n_mean={np.mean([x['pool_n'] for x in sub]):.4f} same_n_mean={np.mean([x['same_n'] for x in sub]):.4f} ==")
    for k in FEATS:
        ent = np.array([x[k] for x in sub]); pool = np.array([x[k+'_pool'] for x in sub])
        poolmed = np.array([x[k+'_poolmed'] for x in sub]); same = np.array([x[k+'_same'] for x in sub])
        # amt类原始值用科学计数, 其余四位小数
        if k in ('amt20_sig', 'AMT_entry'):
            print(f"FEAT {label} {k} entry_mean={np.nanmean(ent):.4e} entry_med={np.nanmedian(ent):.4e} "
                  f"pool_mean={np.nanmean(pool):.4e} pool_med_of_meds={np.nanmean(poolmed):.4e} diff={np.nanmean(ent)-np.nanmean(pool):+.4e} "
                  f"entry_over_pool={np.nanmean(ent)/np.nanmean(pool):.4f} same_pool_mean={np.nanmean(same):.4e} diff_within={np.nanmean(ent)-np.nanmean(same):+.4e} "
                  f"entry_over_same={np.nanmean(ent)/np.nanmean(same):.4f}")
        else:
            print(f"FEAT {label} {k} entry_mean={np.nanmean(ent):.4f} entry_med={np.nanmedian(ent):.4f} "
                  f"pool_mean={np.nanmean(pool):.4f} pool_med_of_meds={np.nanmean(poolmed):.4f} diff={np.nanmean(ent)-np.nanmean(pool):+.4f} "
                  f"same_pool_mean={np.nanmean(same):.4f} diff_within={np.nanmean(ent)-np.nanmean(same):+.4f}")

summ(r26, "Y2026")
summ(rprev, "Y2021_2025")

# 差值对照一行式: 2026 diff vs 2021-2025 diff (池口径与同所口径)
print("== DIFF_CONTRAST diff2026 vs diff2021_2025 (entry-pool / entry-samepool) ==")
for k in FEATS:
    def df(sub, suf): return float(np.nanmean([x[k] for x in sub]) - np.nanmean([x[k+suf] for x in sub]))
    if k in ('amt20_sig', 'AMT_entry'):
        print(f"CONTRAST {k} diff_pool_2026={df(r26,'_pool'):+.4e} diff_pool_prev={df(rprev,'_pool'):+.4e} "
              f"diff_same_2026={df(r26,'_same'):+.4e} diff_same_prev={df(rprev,'_same'):+.4e}")
    else:
        print(f"CONTRAST {k} diff_pool_2026={df(r26,'_pool'):+.4f} diff_pool_prev={df(rprev,'_pool'):+.4f} "
              f"diff_same_2026={df(r26,'_same'):+.4f} diff_same_prev={df(rprev,'_same'):+.4f}")

# ---------- 按 lag_within 三组 ----------
for sub_all, lab in [(r26, "Y2026"), (rprev, "Y2021_2025")]:
    groups = [("lag_neg", [x for x in sub_all if x['lag_within'] < -1e-12]),
              ("lag_zero", [x for x in sub_all if abs(x['lag_within']) <= 1e-12]),
              ("lag_pos", [x for x in sub_all if x['lag_within'] > 1e-12])]
    for gname, sub in groups:
        if not sub:
            print(f"LAGGRP {lab} {gname} n=0"); continue
        print(f"LAGGRP {lab} {gname} n={len(sub)} share={len(sub)/len(sub_all):.4f} "
              f"lag_within_mean={np.mean([x['lag_within'] for x in sub]):+.4f} lag_within_sum={sum(x['lag_within'] for x in sub):+.4f} "
              f"r_mean={np.mean([x['r'] for x in sub]):+.4f} pool_n_mean={np.mean([x['pool_n'] for x in sub]):.4f} same_n_mean={np.mean([x['same_n'] for x in sub]):.4f}")
        for k in FEATS:
            ent = float(np.nanmean([x[k] for x in sub])); pool = float(np.nanmean([x[k+'_pool'] for x in sub]))
            same = float(np.nanmean([x[k+'_same'] for x in sub])); entmed = float(np.nanmedian([x[k] for x in sub]))
            if k in ('amt20_sig', 'AMT_entry'):
                print(f"LAGFEAT {lab} {gname} {k} entry_mean={ent:.4e} entry_med={entmed:.4e} pool_mean={pool:.4e} diff={ent-pool:+.4e} same_pool_mean={same:.4e} diff_within={ent-same:+.4e}")
            else:
                print(f"LAGFEAT {lab} {gname} {k} entry_mean={ent:.4f} entry_med={entmed:.4f} pool_mean={pool:.4f} diff={ent-pool:+.4f} same_pool_mean={same:.4f} diff_within={ent-same:+.4f}")

# 结构性注: ratio与is_sh同所差恒0; lag_zero组同所池多为仅自身
print(f"STRUCT ratio_diff_max_abs={max(abs(x['ratio']-x['ratio_pool']) for x in recs):.6f} "
      f"is_sh_diff_within_max_abs={max(abs(x['is_sh']-x['is_sh_same']) for x in recs):.6f} "
      f"lag_zero_2026_same_n1={sum(1 for x in r26 if abs(x['lag_within'])<=1e-12 and x['same_n']==1)}/{sum(1 for x in r26 if abs(x['lag_within'])<=1e-12)}")
print("TRIALS count=1 (本特征归因一项; 不改选股/不调参/不试新排序)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
