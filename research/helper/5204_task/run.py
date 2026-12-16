#!/usr/bin/env python3
"""5204 62池等权 vs 市值加权 vs 流动性加权 (扣0.5%为主, 附0.25/1%三列).

冻结3071/5017/5194口径: 主板含退市, PIT逐日isST剔除, 上市>=120日, 价>=3,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6 + 20日均成交额分位<=0.2
+ 相对60日高回撤分位<=0.2; T信号/T+1收盘买/8槽/持10日收盘卖/封跌停停牌顺延/
信号日候选>20爆发日不进槽/无大盘门/30种子0-29. 原62 D+门2.535x已作废不用.
锚点=原槽位等权(每槽独立复利)须复现2.7307@0.5%.

加权隔离设计(同种子同选股同时点, 只变分配):
  入场日把空槽现金池 pool 按当日新入场批次权重再分配;
  投入额=pool*len(pick)/len(free) (候选不足时余现金留空槽, 敞口与锚点同口径).
  pooled_equal: 批次内等权; mcap_proxy: 权重∝信号日流通市值代理;
  liquidity: 权重∝信号日20日均成交额 amt20. 均不设权重上限(设上限=新增参数).
市值: 本地无PIT股本/市值字段(未核实), 代理=bs成交额amt*100/换手率turn(%),
  即 amt/(turn/100) 近似流通市值; turn定义/股本口径未核实, 只作代理标注.
  代理缺失时用同批次有限值中位填充并计数.
成本: 每笔往返 cap*=(1+r-cost), cost in {0.25%,0.5%,1%}.
依赖 ~/workspace/18w-work/ cache_full5_v2.npz + bs_aligned_v2.npz + turn_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
tu = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
assert list(tu["days"]) == days and list(tu["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
TURN = tu["turn"].astype(float); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
print("mcap PIT field: none local (unverified); proxy=amt_bs*100/turn_pct approx float mcap")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
# 流通市值代理(未核实): amt(元) / (turn%/100)
MCAP = np.where((AMT_BS > 0) & (TURN > 0), AMT_BS*100.0/np.where(TURN > 0, TURN, np.nan), np.nan)
COSTS = [0.0025, 0.005, 0.01]
VARIANTS = ["slot_equal_anchor", "pooled_equal", "mcap_proxy", "liquidity"]
NC = len(VARIANTS)*len(COSTS)  # col = vi*3+ci

def batch_weights(kind, t, pick, stats):
    k = len(pick)
    if kind == "pooled_equal":
        return np.full(k, 1.0/k)
    if kind == "mcap_proxy":
        w = MCAP[t-1, pick].astype(float).copy()
        miss = ~np.isfinite(w) | (w <= 0)
        stats["mcap_miss"] += int(miss.sum()); stats["picks"] += k
        if miss.any():
            fin = w[~miss]
            w[miss] = np.median(fin) if len(fin) else 1.0
    else:  # liquidity
        w = amt20[t-1, pick].astype(float).copy()
        w = np.where(np.isfinite(w) & (w > 0), w, np.nanmedian(w) if np.isfinite(w).any() else 1.0)
    w = w/w.sum()
    if k >= 2:
        stats[kind+"_maxw"].append(float(w.max()))
        stats[kind+"_effn"].append(float(1.0/np.sum(w*w)))
    return w

def run(start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    fin = np.zeros((nsim, NC)); mdd = np.zeros((nsim, NC)); ntr = np.zeros(nsim); curves = []
    stats = dict(mcap_miss=0, picks=0, mcap_proxy_maxw=[], mcap_proxy_effn=[],
                 liquidity_maxw=[], liquidity_effn=[], batch_k=[])
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.tile(np.full((8, 1), 1/8), (1, NC)); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, NC)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.tile(np.array(COSTS), len(VARIANTS)))
                    hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    if pick:
                        if k == 0: stats["batch_k"].append(len(pick))
                        for vi, kind in enumerate(VARIANTS):
                            if vi == 0: continue  # 锚点: 槽位现金不动
                            cols = [vi*3+ci for ci in range(3)]
                            w = batch_weights(kind, t, pick, stats)
                            for col in cols:
                                pool = cap[free, col].sum()
                                invested = pool*len(pick)/len(free)
                                for slot, wk in zip(free, w): cap[slot, col] = invested*wk
                                rest = free[len(pick):]
                                if rest:
                                    for slot in rest: cap[slot, col] = (pool-invested)/len(rest)
                        for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                curves=np.array(curves) if curve else None, stats=stats)

def col(vi, ci): return vi*3+ci
def show(tag, o):
    print(f"[{tag}] burst_days={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f}")
    for vi, kind in enumerate(VARIANTS):
        cells = []
        for ci, c in enumerate(COSTS):
            f = o['fin'][:, col(vi, ci)]
            cells.append(f"cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} "
                         f"p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,col(vi,ci)]):.4f}")
        print(f"  {kind}: " + " | ".join(cells))

o = run(curve=True); show("FULL 2021-01-04..2026-11-30", o)
anchor = float(np.median(o['fin'][:, col(0, 1)]))
print(f"REPLICA slot_equal_anchor@0.5% med={anchor:.4f} target3071/5017/5194=2.7307 diff={anchor-2.7307:+.6f}")
assert abs(anchor-2.7307) < 5e-4, "replica fail, stop"
st = o['stats']
# stats 跨30种子累计(batch_k 仅种子0); 权重分布为全部批次
bk = np.array(st['batch_k'])
print(f"BATCH seed0 n_batches={len(bk)} k_med={np.median(bk):.0f} k>=2_share={np.mean(bk>=2):.4f} k_dist=" +
      ",".join(f"{k}:{int((bk==k).sum())}" for k in sorted(set(bk.tolist()))))
print(f"MCAP_PROXY miss={st['mcap_miss']}/{st['picks']} picks_all_seeds miss_share={st['mcap_miss']/max(st['picks'],1):.4f} (filled batch median)")
for kind in ("mcap_proxy", "liquidity"):
    mx = np.array(st[kind+"_maxw"]); en = np.array(st[kind+"_effn"])
    print(f"WEIGHT {kind} batches_k>=2={len(mx)} maxw_med={np.median(mx):.4f} maxw_p90={np.percentile(mx,90):.4f} "
          f"effN_med={np.median(en):.4f} effN_p10={np.percentile(en,10):.4f}")
for vi in (2, 3):
    dlt = o['fin'][:, col(vi, 1)] - o['fin'][:, col(1, 1)]
    ratio = o['fin'][:, col(vi, 1)]/o['fin'][:, col(1, 1)]
    print(f"PAIRED {VARIANTS[vi]}-pooled_equal @0.5% delta_med={np.median(dlt):+.4f} "
          f"ratio_med={np.median(ratio):.4f} seeds_above={int((dlt>0).sum())}/30 "
          f"mdd_delta_med={np.median(o['mdd'][:,col(vi,1)]-o['mdd'][:,col(1,1)]):+.4f}")
for tag, kw in [("SEG 2021-23", dict(end="2023-12-29")), ("SEG 2024-26", dict(start="2024-01-02"))]:
    show(tag, run(**kw))
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[YEAR {y}] @0.5% " + " ".join(
        f"{VARIANTS[vi]} med={np.median(oo['fin'][:,col(vi,1)]):.4f} mdd_med={np.median(oo['mdd'][:,col(vi,1)]):.4f}"
        for vi in range(4)))
# 主板等权对照终值(同窗, 无成本) + 周t(各变体0.5%中位曲线 vs 主板等权)
eqw_term = float(np.prod(1+mret[o['s']+1:o['e']+1]))
print(f"CONTROL mainboard_EQW terminal(no cost)={eqw_term:.4f}")
for vi, kind in enumerate(VARIANTS):
    cur = np.median(o['curves'][:, :, col(vi, 1)], axis=0); dd = days[o['s']:o['e']+1]
    lr = np.diff(np.log(cur)); br = mret[o['s']+1:o['e']+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
        wk[key][0] += lr[i]; wk[key][1] += br[i]
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    ex = a-b; tstat = ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
    print(f"WEEKLY {kind}@0.5% n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve)")
print("formal_pass=0 (加权审计;未对加权变体做五线+代码末位奇偶分半,不挑最优,不报过线;市值代理未核实)")
