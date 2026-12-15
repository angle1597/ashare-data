#!/usr/bin/env python3
"""4222 冷门池R1随机对照1000次: paper only.
策略=62冷门爆发日变体(3071/3077冻结口径,终值中位2.7307,30种子0-29):
主板前缀,上市>=120日,价>=3,PIT isST剔除,近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T日信号,T+1收盘买(复核资格/有成交/非封涨停),8槽等权,持10日收盘卖,
封跌停/停牌顺延,成本0.5%往返;爆发日(信号日候选数>20)不进槽.
窗口2021-01-04..2026-11-30. 先复现2.7307,不过停下(assert).
随机对照(主口径,同日同候选数同槽位): 每个策略入场日t,从当日合格可买池
elig[t]&traded[t]&~luS[t]无放回随机抽与策略候选数相同只数组成随机池,
再走同一8槽引擎(空槽数/持仓排除/持10日/顺延/0.5%成本全同),1000次,
池抽样种子10000-10999,引擎种子20000-20999.
副口径(3076既有随机口径,仅对照可比): 入场日同上,候选池=当日全部合格
可买池,引擎随机选股,1000次,引擎种子30000-30999.
两口径全报不挑;只测随机分位,不改规格不设门,formal_pass=0.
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

# ---------- 冷门引擎信号层 (3077/3061 verbatim) ----------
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
P = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst = [t for t in sig if int(mask[t].sum()) > 20]
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)}")
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# 策略候选(爆发日跳过) 与 当日合格可买池
strat_cands = {}; elig_pool = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:  # 爆发日信号不进槽(入场日t跳过)
        continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
        elig_pool[t] = np.where(elig[t] & traded[t] & ~luS[t])[0]
entry_days = sorted(strat_cands)
print(f"ENTRY entry_days={len(entry_days)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))} "
      f"cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f} "
      f"elig_pool/entryday median={np.median([len(v) for v in elig_pool.values()]):.0f} "
      f"min_elig_pool={min(len(v) for v in elig_pool.values())}")

# ---------- 组合引擎 (3077 verbatim, 只留终值/笔数) ----------
def run(seed, cands):
    rng = np.random.default_rng(seed); K, Hd, cost = 8, 10, 0.005
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ntr = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1; ntr += 1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
    v = cap.copy()
    for j in range(K):
        if hold[j] >= 0: v[j] = cap[j]*P[e, hold[j]]/P[ent[j], hold[j]]
    return float(v.sum()), ntr

# ---------- 策略复现 (30种子) ----------
strat_terms, strat_ntr = [], []
for sd in range(30):
    f, n = run(sd, strat_cands); strat_terms.append(f); strat_ntr.append(n)
strat_terms = np.array(strat_terms); strat_med = float(np.median(strat_terms))
print(f"STRAT_REPLICA med={strat_med:.4f} p10={np.percentile(strat_terms,10):.4f} p90={np.percentile(strat_terms,90):.4f} "
      f"min={strat_terms.min():.4f} max={strat_terms.max():.4f} trades_med={np.median(strat_ntr):.0f} target=2.7307")
assert abs(strat_med - 2.7307) < 0.0001, "3071 variant replica failed, stop"

def summarize(label, terms, ntrs):
    terms = np.array(terms)
    below = int((terms < strat_med).sum()); equal = int((terms == strat_med).sum())
    pctile = (below + 0.5*equal)/len(terms)*100
    qs = {q: float(np.percentile(terms, q)) for q in (1,5,10,25,50,75,90,95,99)}
    print(f"{label} n={len(terms)} mean={terms.mean():.4f} sd={terms.std(ddof=1):.4f} "
          + " ".join(f"p{q}={qs[q]:.4f}" for q in qs)
          + f" min={terms.min():.4f} max={terms.max():.4f} trades_med={np.median(ntrs):.0f}")
    print(f"{label}_PCTILE strat_med={strat_med:.4f} below={below}/{len(terms)} equal={equal} "
          f"percentile={pctile:.2f} exceed={len(terms)-below-equal} "
          f"share_gt1={float((terms>1).mean()):.4f} share_gt2={float((terms>2).mean()):.4f} "
          f"share_ge_strat={float((terms>=strat_med).mean()):.4f}")
    # 策略30个终值各自在随机分布中的分位
    sp = np.array([(terms < x).mean()*100 for x in strat_terms])
    print(f"{label}_STRAT30_PCTILE median={np.median(sp):.2f} min={sp.min():.2f} max={sp.max():.2f} "
          f"p10={np.percentile(sp,10):.2f} p90={np.percentile(sp,90):.2f}")
    return terms

# ---------- 主口径: 同日同候选数随机池 x1000 ----------
terms1, ntrs1 = [], []
for i in range(1000):
    rng_pool = np.random.default_rng(10000+i)
    cands = {t: rng_pool.choice(elig_pool[t], len(strat_cands[t]), replace=False) for t in entry_days}
    f, n = run(20000+i, cands); terms1.append(f); ntrs1.append(n)
summarize("RAND_SAMECOUNT", terms1, ntrs1)

# ---------- 副口径: 全合格池随机选股 x1000 (3076口径) ----------
terms2, ntrs2 = [], []
for i in range(1000):
    f, n = run(30000+i, elig_pool); terms2.append(f); ntrs2.append(n)
summarize("RAND_FULLPOOL", terms2, ntrs2)

print("TRIALS random_nulls=2 calibers x1000, both reported, no selection; no threshold scan, no new candidate")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
