#!/usr/bin/env python3
"""4004 冷门池参数邻域热力 (单参数±一档, 其余冻结): paper only, formal_pass=0.
冻结引擎逐字复用 ref3071: 主板前缀, 上市>=120日, PIT逐日isST剔除,
近60日无|单日收益|>25%, T日信号 T+1收盘买(复核资格/有成交/非封涨停),
8槽等权, 持10日收盘卖, 封跌停/停牌顺延, 往返成本0.5%, 30种子,
候选数>20爆发日不进槽 (按该配置自身mask计数判定).
基线参数: 价>=3.0, r20分位>0.60, amt20分位<=0.20, off60分位<=0.20.
先复现基线变体中位2.7307, 复现不了停下 (assert).

现实约束: 缓存无市值、无财报字段, 市值带/财报阈值无法直接测, 用可测代理并标注:
- 价格下限 2.5/3.0/3.5 元 (直接测; 改档时elig与分位母集同步重算)
- amt20分位上限 0.15/0.20/0.25 (成交额带代理市值带, 非市值)
- r20分位下限 0.55/0.60/0.65 与 off60分位上限 0.15/0.20/0.25
  (替代财报阈值做邻域扰动, 财报本身未核实)
单参数±一档, 其余冻结. 配置数=1基线+4参数x2邻档=9格, 试验计数=9.
只判平台化与否, 不挑最优、不扫阈值、不报过线, formal_pass=0.
平台化预注册判据: 8个邻档中位全>1, 且 min邻档中位/基线中位>=0.5,
且 基线中位/max邻档中位<=2 (无单点尖峰). 三条全满足才判平台化.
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
# 现实约束核查: 缓存字段清单 (无市值/财报字段的证据)
print(f"CACHE_FIELDS cache_full5_v2={sorted(d.files)} bs_aligned_v2={sorted(bs.files)}")
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 信号层基础量 (ref3071 verbatim) ----------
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
P_coarse = np.cumprod(1+Rc, axis=0)

def make_elig(price_floor):
    return main & traded & (nhist >= 120) & (Cf >= price_floor) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

# ---------- 组合引擎 (ref3071 verbatim, mask/elig参数化) ----------
def cand_lists(mask, elig):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue  # 爆发日不进槽, 按本配置mask计数
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, cands, Pmat):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost))
        if t < e and t in cands:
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
        eq[t-s] = v.sum()
    return eq, trades

def stats(cands, cost=0.005):
    terms, dds, ntr = [], [], []
    for sd in range(30):
        eq, tr = run(sd, cost, cands, P_coarse)
        terms.append(eq[-1]); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)))

# ---------- 配置表: 基线 + 单参数±一档 ----------
BASE = dict(price=3.0, amt=0.20, r20=0.60, off=0.20)
CONFIGS = [
    ("base",        "基线",            dict(BASE)),
    ("price_2.5",   "价格下限2.5元",   dict(BASE, price=2.5)),
    ("price_3.5",   "价格下限3.5元",   dict(BASE, price=3.5)),
    ("amt_0.15",    "amt20分位上限0.15", dict(BASE, amt=0.15)),
    ("amt_0.25",    "amt20分位上限0.25", dict(BASE, amt=0.25)),
    ("r20_0.55",    "r20分位下限0.55",  dict(BASE, r20=0.55)),
    ("r20_0.65",    "r20分位下限0.65",  dict(BASE, r20=0.65)),
    ("off_0.15",    "off60分位上限0.15", dict(BASE, off=0.15)),
    ("off_0.25",    "off60分位上限0.25", dict(BASE, off=0.25)),
]

# 分位按价格档缓存 (价格档决定elig母集; 其余参数只改阈值)
pct_cache = {}
def get_mask_elig(p):
    if p['price'] not in pct_cache:
        elig = make_elig(p['price'])
        pct_cache[p['price']] = (elig, pct(r20, elig), pct(amt20, elig), pct(off60, elig))
    elig, pr, pa, po = pct_cache[p['price']]
    mask = elig & (pr > p['r20']) & (pa <= p['amt']) & (po <= p['off'])
    return mask, elig

results = {}
for key, label, p in CONFIGS:
    mask, elig = get_mask_elig(p)
    cn = np.array([int(mask[t].sum()) for t in range(s, e)])
    burst = int((cn > 20).sum())
    st = stats(cand_lists(mask, elig))
    results[key] = st
    print(f"CELL {key} {label} price={p['price']} amt<={p['amt']} r20>{p['r20']} off<={p['off']} "
          f"cand_day_med={np.median(cn):.1f} cand_day_mean={cn.mean():.2f} zero_days={int((cn==0).sum())}/{len(cn)} "
          f"burst_days={burst} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} "
          f"dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f}")
    if key == "base":
        print(f"BASELINE_REPLICA med={st['med']:.4f} target=2.7307")
        assert abs(st['med'] - 2.7307) < 0.00005, "baseline variant replica failed, stop"

# ---------- 热力表 (相对基线) ----------
base_med = results['base']['med']
print("HEAT param | low_med low_p10 low_dd | base_med base_p10 base_dd | high_med high_p10 high_dd")
for param, low, high in [("price_floor", "price_2.5", "price_3.5"),
                         ("amt20_pct_max(proxy_mktcap)", "amt_0.15", "amt_0.25"),
                         ("r20_pct_min(proxy_financial)", "r20_0.55", "r20_0.65"),
                         ("off60_pct_max(proxy_financial)", "off_0.15", "off_0.25")]:
    lo, ba, hi = results[low], results['base'], results[high]
    print(f"HEAT {param} | {lo['med']:.4f} {lo['p10']:.4f} {lo['dd']:.4f} | "
          f"{ba['med']:.4f} {ba['p10']:.4f} {ba['dd']:.4f} | {hi['med']:.4f} {hi['p10']:.4f} {hi['dd']:.4f} | "
          f"low/base={lo['med']/base_med:.4f} high/base={hi['med']/base_med:.4f}")

neigh = [results[k]['med'] for k, _, _ in CONFIGS if k != 'base']
print(f"NEIGHBOR n={len(neigh)} min_med={min(neigh):.4f} max_med={max(neigh):.4f} "
      f"min/base={min(neigh)/base_med:.4f} base/max={base_med/max(neigh):.4f} "
      f"max/min={max(neigh)/min(neigh):.4f} all_above_1={int(all(x > 1 for x in neigh))}")
platform = int(all(x > 1 for x in neigh) and min(neigh)/base_med >= 0.5 and base_med/max(neigh) <= 2)
print(f"PLATFORM criteria(all_neigh>1, min/base>=0.5, base/max<=2) platform={platform}")
print("TRIALS configs=9 (1 base + 4 params x 2 neighbor levels, single-param moves only); no optimum picking, no threshold scan")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
