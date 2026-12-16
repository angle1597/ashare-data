#!/usr/bin/env python3
"""5202 62池随机对照: 同规模同条件随机抽股1000次, 62终值分位/p值.

冻结口径(3071/5017/5193/5194爆发日版): 主板含退市, PIT逐日isST剔除, 上市>=120日,
价>=3, 近60日无|单日收益|>25%; 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2
+相对60日高回撤分位<=0.2; T信号/T+1收盘买(复核资格/有成交/非封涨停)/8槽等权/
持10日收盘卖/封跌停停牌顺延/信号日候选>20爆发日不进槽/无大盘门; 成本0.25/0.5/1%.

随机对照(主口径, 预注册于本脚本): 与62相同的入场日集合(非爆发日且62候选非空的
T+1日)、8槽、持10日、顺延规则、三档成本; 唯一差别=入场时从当日elig池
(同62资格过滤: 主板/非ST/上市>=120/价>=3/近60日无|>25%|/因子有限/成交额>0,
且当日有成交非封涨停)均匀随机抽股填满全部空槽(不看62三因子), 不重复持有.
1000次模拟(单流种子5202000, 向量化逐日推进, 每行一次完整组合).
敏感性(同1000次, 种子5202001): 当日新开仓数上限=min(空槽数, 当日62候选数),
其余同主口径, 检验62候选稀缺造成的填充差.
62观测值=30种子(0-29)终值中位(冻结headline, 5194复现2.7307@0.5%断言),
另报30个单种子终值各自在随机分布中的分位, 及随机终值bootstrap
median-of-30(10000次重抽, 种子5202002)分布对62中位的p, 修正中位vs单次的方差错配.
p=(1+#(随机>=观测))/(1000+1); 分位=#(随机<观测)/1000.
依赖本地缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS = np.array([0.0025, 0.005, 0.01])
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cands = [None]*T; burst = 0; sigdays = 0
for t in range(s, e):
    sigdays += 1
    if int(mask[t-1].sum()) > 20: burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
entry_days = [t for t in range(s, e) if cands[t] is not None]
cand_counts = np.array([len(cands[t]) for t in entry_days])
print(f"funnel burst_days={burst}/{sigdays} entry_days={len(entry_days)} "
      f"cand_per_entry_day med={np.median(cand_counts):.0f} mean={cand_counts.mean():.2f} "
      f"max={cand_counts.max()} elig_pool_med={np.median([int((elig[t]&~luS[t]).sum()) for t in entry_days]):.0f}")

# ---- 62本体: 原引擎30种子(与5194逐字同选股逻辑) ----
def run62(nsim=30):
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8; eq = np.zeros((e-s+1, 3)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk - 1).min(0); ntr[k] = ntl; curves.append(eq)
    return fin, mdd, ntr, np.array(curves)

fin62, mdd62, ntr62, curves62 = run62()
med62 = np.median(fin62, 0)
print(f"62 trades_med={np.median(ntr62):.0f} fin_med 0.25/0.5/1%="
      f"{med62[0]:.4f}/{med62[1]:.4f}/{med62[2]:.4f} "
      f"p10={np.percentile(fin62[:,1],10):.4f} p90={np.percentile(fin62[:,1],90):.4f} "
      f"mdd_med@0.5%={np.median(mdd62[:,1]):.4f}")
print(f"REPLICA 62 med@0.5%={med62[1]:.4f} target3071/5017/5194=2.7307 diff={med62[1]-2.7307:+.6f}")
assert abs(med62[1] - 2.7307) < 5e-4, "replica fail, stop"

# ---- 随机对照: 1000次向量化 ----
pool = {}
for t in entry_days:
    pool[t] = np.where(elig[t] & ~luS[t])[0].astype(np.int64)

def run_random(nsim=1000, seed=5202000, capped=False):
    rng = np.random.default_rng(seed)
    hold = np.full((nsim, 8), -1, dtype=np.int64)
    ent = np.zeros((nsim, 8), dtype=np.int64); exd = np.zeros((nsim, 8), dtype=np.int64)
    cap = np.full((nsim, 8, 3), 1/8); ntr = np.zeros(nsim, dtype=np.int64)
    curve = np.zeros((nsim, e-s+1, 3))
    for t in range(s, e+1):
        hc = np.clip(hold, 0, N-1)
        can_exit = traded[t, hc] & ~dnS[t, hc]
        exit_m = (hold >= 0) & (t >= exd) & (can_exit | (t == e))
        if exit_m.any():
            r = P[t, hc]/P[ent, hc] - 1
            cap[exit_m] *= (1 + r[exit_m][:, None] - COSTS[None, :])
            ntr += exit_m.sum(1); hold[exit_m] = -1
        if t < e and cands[t] is not None:
            free = hold < 0
            if capped:  # 当日新开仓<=当日62候选数: 只填前cap个空槽(槽序任意,槽对称)
                rank = np.cumsum(free, 1)
                free = free & (rank <= len(cands[t]))
            if free.any():
                pl = pool[t]
                pick = pl[rng.integers(0, len(pl), size=(nsim, 8))]
                for _ in range(50):  # 去重: 与持有/同日已选冲突者重抽
                    occ = np.where(free, pick, hold)  # 非free位=持有股(-1或股号)
                    conflict = free & ((pick[:, :, None] == occ[:, None, :]) &
                                       ~np.eye(8, dtype=bool)[None]).any(2)
                    # 上式含与自身外同日pick冲突; free位之间重复亦被捕获
                    if not conflict.any(): break
                    pick[conflict] = pl[rng.integers(0, len(pl), size=int(conflict.sum()))]
                else:
                    raise RuntimeError("dedup resample not converged")
                hold[free] = pick[free]; ent[free] = t; exd[free] = t + 10
        hc = np.clip(hold, 0, N-1)
        v = cap.copy(); held = hold >= 0
        v[held] *= (P[t, hc]/P[ent, hc])[held][:, None]
        curve[:, t-s, :] = v.sum(1)
    fin = curve[:, -1, :]
    pk = np.maximum.accumulate(curve, 1); mdd = (curve/pk - 1).min(1)
    return fin, mdd, ntr, curve

def weekly_t(cur):
    dd = days[s:e+1]; lr = np.diff(np.log(cur)); br = mret[s+1:e+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    ex = a - b
    return len(ex), ex.mean(), ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))

def seg_year(curve):
    # 连续NAV分段/年比率(非重启口径), 取1000次中位; curve:(nsim,len,3)用0.5%列
    c = curve[:, :, 1]; dd = days[s:e+1]
    def ratio(a, b):  # a日收盘->b日收盘
        ia = max(i for i, x in enumerate(dd) if x <= a); ib = max(i for i, x in enumerate(dd) if x <= b)
        return float(np.median(c[:, ib]/c[:, ia]))
    seg1 = ratio(dd[0], "2023-12-29"); seg2 = ratio("2023-12-29", "2026-11-30")
    yrs = []
    prev = dd[0]
    for y in range(2021, 2027):
        end = min(f"{y}-12-31", "2026-11-30")
        yrs.append(ratio(prev, end)); prev = end
    return seg1, seg2, yrs

for tag, seed, capped in [("RAND main fill-all-free", 5202000, False),
                          ("RAND capped-by-candcount", 5202001, True)]:
    fin, mdd, ntr, curve = run_random(1000, seed, capped)
    print(f"[{tag}] n=1000 trades_med={np.median(ntr):.0f} p10={np.percentile(ntr,10):.0f} p90={np.percentile(ntr,90):.0f}")
    for ci, lab in enumerate(["0.25%", "0.5%", "1%"]):
        f = fin[:, ci]; obs = med62[ci]
        ge = int((f >= obs).sum()); pctile = float((f < obs).mean())
        p = (1 + ge)/1001
        print(f"  cost{lab} rand fin mean={f.mean():.4f} med={np.median(f):.4f} "
              f"p1={np.percentile(f,1):.4f} p5={np.percentile(f,5):.4f} p10={np.percentile(f,10):.4f} "
              f"p25={np.percentile(f,25):.4f} p75={np.percentile(f,75):.4f} p90={np.percentile(f,90):.4f} "
              f"p95={np.percentile(f,95):.4f} p99={np.percentile(f,99):.4f} max={f.max():.4f} "
              f"frac>=1={float((f>=1).mean()):.4f} frac>=1.44={float((f>=1.44).mean()):.4f}")
        print(f"  cost{lab} 62med={obs:.4f} percentile={pctile:.4f} ge_count={ge}/1000 p={(p):.6f}")
    f = fin[:, 1]
    print(f"  mdd@0.5% med={np.median(mdd[:,1]):.4f} p10={np.percentile(mdd[:,1],10):.4f} p90={np.percentile(mdd[:,1],90):.4f}")
    seg1, seg2, yrs = seg_year(curve)
    print(f"  seg_continuous_med@0.5% 2021-23={seg1:.4f} 2024-26={seg2:.4f} "
          f"years=" + "/".join(f"{y:.4f}" for y in yrs))
    nw, wm, wt = weekly_t(np.median(curve[:, :, 1], 0))
    print(f"  weekly median-curve vs mainEQW n={nw} excess_mean={wm:.6f} t={wt:.4f}")
    if not capped:
        # 62单种子分位 + bootstrap median-of-30
        pcts = np.array([(f < x).mean() for x in fin62[:, 1]])
        print(f"  62 single-seed percentiles vs rand@0.5%: med={np.median(pcts):.4f} "
              f"min={pcts.min():.4f} max={pcts.max():.4f} frac_seeds_p<0.05={float((pcts>0.95).mean()):.4f}")
        brng = np.random.default_rng(5202002)
        boot = np.median(f[brng.integers(0, 1000, size=(10000, 30))], 1)
        ge = int((boot >= med62[1]).sum())
        print(f"  bootstrap median-of-30 rand@0.5%: med={np.median(boot):.4f} "
              f"p95={np.percentile(boot,95):.4f} p99={np.percentile(boot,99):.4f} max={boot.max():.4f} "
              f"ge_count={ge}/10000 p={(1+ge)/10001:.6f}")

nw, wm, wt = weekly_t(np.median(curves62[:, :, 1], 0))
print(f"62 weekly median-curve vs mainEQW n={nw} excess_mean={wm:.6f} t={wt:.4f}")
seg1, seg2, yrs = seg_year(curves62)
print(f"62 seg_continuous_med@0.5% 2021-23={seg1:.4f} 2024-26={seg2:.4f} years=" +
      "/".join(f"{y:.4f}" for y in yrs))
print("trials: 本项随机主口径1000次+敏感性1000次+bootstrap10000重抽(非策略试验)+62复现30种子; "
      "无参数搜索; 累计历史试验数未核实(数千量级), p未做多重检验校正")
print("formal_pass=0 (随机对照审计;未跑五线+奇偶分半判定,不产生/不升级过线候选)")
