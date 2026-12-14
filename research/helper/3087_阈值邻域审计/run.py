#!/usr/bin/env python3
"""3087 爆发日阈值邻域敏感性审计 (只审计不扫阈值选优): paper only.
信号层/引擎逐字复用3081 (其引擎复用3071: 粗复权, 8槽等权持10日, 成本0.5%,
T+1收盘买/持10日收盘卖/封跌停停牌顺延, 爆发日=信号日候选数>阈值不进槽).
先复现: 窗口2021-01-04..2026-11-30, 信号日1430, 阈值>20爆发日42日,
30种子随机选股终值中位2.7307 (assert, 不过停下).
审计内容: 候选数恰=18,19,20,21,22,23各档日数与日期清单 (21-23与18-20分开列),
逐年分布; 阈值取>18/>19/>20/>21/>22/>23时跳过日数变化 (纯计数判定翻转审计).
附带敏感性全报: 各阈值30种子终值中位/p10/p90/回撤中位/交易中位 (同3071引擎),
6档全部报出, 明确不选优、不推荐改阈值; 试验计数=6档阈值 (邻域审计全报,
非选优扫描), 多重比较警告: 6档同一样本、高度相关, 任一档"更好"都不可作
改阈值依据. formal_pass=0 (本项为审计, 不做五线判定, 不产生过线候选).
"""
import sys, os, math, datetime, time, hashlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
for p in ["18w-work/data/cache_full5_v2.npz", "18w-work/bs_aligned_v2.npz"]:
    print(f"INPUT {p} sha256={hashlib.sha256((W/p).read_bytes()).hexdigest()}")
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3081 verbatim) ----------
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
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))  # 信号日 s..e-1, 入场 s+1..e, 与3081一致
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())} cand_p90={np.percentile(cn,90):.1f} cand_p99={np.percentile(cn,99):.1f}")
burst20 = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS thr>20 n={len(burst20)}/{len(sig)} share={len(burst20)/len(sig):.4f} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst20))} skipped_entry_days_in_window={sum(1 for t in burst20 if s < t+1 < e)}")
assert len(sig) == 1430 and len(burst20) == 42, "3081 signal-layer replica failed, stop"
print("REPLICA_OK sig_days=1430 burst_gt20=42")

# ---------- 组合引擎 (3081 verbatim, 阈值参数化一格) ----------
def cand_lists(s_, e_, thr):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > thr: continue  # 爆发日不进槽, thr为审计变量
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr = [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), terms=terms)

# ---------- 审计一: 候选数恰=18..23 各档日数/清单/逐年 ----------
years = list(range(2021, 2027))
print("EXACT_COUNT_TABLE cand_count days share_of_sig cand_sum_on_days")
exact = {}
for k in range(18, 24):
    tt = [t for t in sig if int(mask[t].sum()) == k]
    exact[k] = tt
    print(f"EXACT k={k} days={len(tt)} share={len(tt)/len(sig):.4f} cand_sum={k*len(tt)}")
for k in range(18, 24):
    by = {y: sum(1 for t in exact[k] if days[t][:4] == str(y)) for y in years}
    print(f"EXACT_YEAR k={k} " + " ".join(f"{y}={by[y]}" for y in years))
print("DATE_LIST_21_23 (现行>20爆发日中的邻域下沿三档, 分档列)")
for k in (21, 22, 23):
    print(f"DATES k={k} n={len(exact[k])}: " + ",".join(days[t] for t in exact[k]))
print("DATE_LIST_18_20 (现行>20不跳过、阈值下调才会翻转跳过的三档, 分档列)")
for k in (18, 19, 20):
    print(f"DATES k={k} n={len(exact[k])}: " + ",".join(days[t] for t in exact[k]))
# 邻域外对照计数 (审计完整性: >23 与 <=17)
gt23 = [t for t in sig if int(mask[t].sum()) > 23]
le17 = [t for t in sig if int(mask[t].sum()) <= 17]
print(f"OUTSIDE_NEIGHBORHOOD gt23_days={len(gt23)} le17_days={len(le17)} check_sum={len(gt23)+len(le17)+sum(len(exact[k]) for k in exact)} sig_days={len(sig)}")
by = {y: sum(1 for t in gt23 if days[t][:4] == str(y)) for y in years}
print("GT23_YEAR " + " ".join(f"{y}={by[y]}" for y in years))
print(f"GT23_CAND cand_sum={int(sum(int(mask[t].sum()) for t in gt23))} cand_max={int(cn.max())}")

# ---------- 审计二: 阈值>18..>23 跳过日数翻转 (纯计数) ----------
print("THRESHOLD_FLIP_TABLE thr skip_sig_days skip_share skip_entry_days_in_window delta_vs_gt20 flip_in_days flip_out_days")
skip = {thr: set(t for t in sig if int(mask[t].sum()) > thr) for thr in range(18, 24)}
for thr in range(18, 24):
    tt = sorted(skip[thr])
    entry_skip = sum(1 for t in tt if s < t+1 < e)
    flip_in = len(skip[thr] - skip[20]) if thr < 20 else 0    # 相对>20新增跳过
    flip_out = len(skip[20] - skip[thr]) if thr > 20 else 0   # 相对>20不再跳过
    print(f"THR gt{thr} skip_sig_days={len(tt)} share={len(tt)/len(sig):.4f} skip_entry_days={entry_skip} delta_vs_gt20={len(tt)-42:+d} flip_in_vs_gt20={flip_in} flip_out_vs_gt20={flip_out}")
for thr in range(18, 24):
    by = {y: sum(1 for t in skip[thr] if days[t][:4] == str(y)) for y in years}
    print(f"THR_YEAR gt{thr} " + " ".join(f"{y}={by[y]}" for y in years))
# 相邻阈值单步翻转 = 恰等于低档候选数的日数 (恒等式自检)
for thr in range(18, 23):
    step = len(skip[thr]) - len(skip[thr+1])
    print(f"STEP_FLIP gt{thr}->gt{thr+1} days_released={step} exact_k{thr+1}_days={len(exact[thr+1])}")
    assert step == len(exact[thr+1])

# ---------- 审计三: 各阈值终值敏感性全报 (30种子, 同3071引擎, 不选优) ----------
seeds = list(range(30))
print("SENSITIVITY_TABLE thr skip_sig_days term_med term_p10 term_p90 dd_med trades_med (30 seeds, cost=0.005, audit only, no selection)")
sens = {}
for thr in range(18, 24):
    st = stats(seeds, 0.005, s, e, cand_lists(s, e, thr), P_coarse)
    sens[thr] = st
    print(f"SENS thr=gt{thr} skip={len(skip[thr])} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} med_minus_gt20={st['med']-2.7307:+.4f}")
assert abs(sens[20]['med'] - 2.7307) < 0.00005, "3071 variant replica failed, stop"
print("REPLICA_OK thr_gt20 med=2.7307")
meds = [sens[thr]['med'] for thr in range(18, 24)]
print(f"SENS_RANGE med_min={min(meds):.4f} med_max={max(meds):.4f} med_spread={max(meds)-min(meds):.4f} gt20_med={sens[20]['med']:.4f} gt20_rank_desc={1+sum(1 for m in meds if m > sens[20]['med'])}/6 (rank仅描述, 不选优)")
print("TRIALS thresholds_audited=6 (gt18..gt23, all reported, none selected); multiple-comparison warning: same sample, highly correlated configs, best-of-6 is upward-biased and must not justify changing the threshold")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
