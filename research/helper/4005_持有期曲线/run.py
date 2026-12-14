#!/usr/bin/env python3
"""4005 冷门池持有期曲线: paper only.
冻结引擎=3071变体 (信号层+8槽等权+T+1收盘买+0.5%往返成本+30种子
+信号日候选>20爆发日不进槽); 唯一变量=持有期 Hd in {1,3,5,10,20}
(引擎run()原Hd写死10, 本项参数化; 封跌停/停牌顺延逻辑不变,
到期日exd=入场日+Hd, exd当日收盘卖, 不可卖则顺延至可卖日/窗口末日强平).
先复现Hd=10全期中位2.7307, 复现不了停下 (assert).
两段=2021-2023与2024-2026(至11-30)独立重跑, 与3071 seg口径一致.
只描述曲线形状, 不挑最优持有期改规则, 不报过线, formal_pass=0, 试验计数=5档.
换手定义: 年均交易笔数=种子中位交易笔数/(窗口交易日数/242);
年换手率(单边,组合倍数近似)=年均交易笔数/8 (每笔约占1/8槽位,
忽略槽位资本漂移, 买入单边口径, 卖出同量不重复计).
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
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

# ---------- 冷门引擎信号层 (3071/3061 verbatim) ----------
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
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (3071 verbatim, 唯一参数化 Hd) ----------
def cand_lists(s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue  # 3071爆发日不进槽
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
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
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat, Hd):
    terms, dds, ntr = [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat, Hd)
        terms.append(eq[-1]); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms); ndays = e_-s_+1
    ntr_med = float(np.median(ntr))
    per_year = ntr_med/(ndays/242)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=ntr_med, per_year=per_year, turnover=per_year/8, ndays=ndays)

seeds = list(range(30))
WINDOWS = [('FULL', '2021-01-04', '2026-11-30'),
           ('2021-23', '2021-01-04', '2023-12-31'),
           ('2024-26', '2024-01-01', '2026-11-30')]
win_idx = {}
for lab, a, b in WINDOWS:
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    win_idx[lab] = (ss, ee, cand_lists(ss, ee))
    print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1} entry_days_with_cand={len(win_idx[lab][2])}")

# ---------- 先复现 Hd=10 全期 2.7307 ----------
ss, ee, cand_full = win_idx['FULL']
rep = stats(seeds, 0.005, ss, ee, cand_full, P_coarse, 10)
print(f"REPLICA Hd=10 FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} target=2.7307")
assert abs(rep['med'] - 2.7307) < 0.00005, "Hd=10 replica failed, stop"

# ---------- 五档持有期 x 全期+两段 ----------
for Hd in (1, 3, 5, 10, 20):
    for lab, a, b in WINDOWS:
        ss, ee, cand = win_idx[lab]
        r = rep if (Hd == 10 and lab == 'FULL') else stats(seeds, 0.005, ss, ee, cand, P_coarse, Hd)
        print(f"HD {Hd} {lab} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f} trades_per_year={r['per_year']:.1f} turnover_1way_per_year={r['turnover']:.2f} days={r['ndays']}")

print("TRIALS configs=5 holding-period grid {1,3,5,10,20}; descriptive curve only, no optimum picked, no rule change")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
