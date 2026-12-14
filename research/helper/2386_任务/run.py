#!/usr/bin/env python3
"""2386 行业中性检验（代理组版）。

行业数据核查结论（本地）: 未找到 PIT 申万一级分类。本地仅有
ashare-data/research/data/cache_bk_members.pkl —— 静态快照的新浪板块成员
(见 18w-work/24_ta30_crowding.py 注释: ~2026 crawl, 48 Sina boards,
旧宇宙覆盖 2077/3223=64.4%), 非申万、非 PIT、覆盖不全, 本项不采用、
不冒充申万。申万一级中性化 = 未核实/不可做。
代理组(标注为代理, 非行业): 主=代码前缀 8 组
(600/601/603/605/000/001/002/003, 即交易所+代码段); 敏感性=交易所 2 组(sh/sz)。

方法: 逐笔超额 = 逐笔毛收益 - 同组同期均值。同组同期均值 = 同一入场日 en
开盘入场、同一出场日 ex 收盘出场, 组内全部可成交主板股(main, en-1 非ST,
traded[en], O>0, 开盘涨幅<9.5%, Cf[en-1]>=3)买入持有收益的等权均值
(收益口径与各策略自身一致: 冷门池用截尾累乘价 P 比, W4 用 C[ex]/O[en]-1;
基准组均值用同一公式逐股计算后等权平均, 含本股本身, 组规模大影响可忽略)。
中性化终值: 冷门池 8 槽引擎同 2374 canonical, 仅把每笔 cap 因子
(1+r-cost) 换成 (1+(r-bench)-cost), 日盯市同理用 ratio-bench_factor+1;
W4 单只引擎同 2380, 因子 (1+f*(r-cost)) 换成 (1+f*(r-bench-cost))。
成本三档 0.25/0.5/1% 往返。周 t: 日净值按 ISO 周末取样周收益 vs 0 配对 t
(冷门池各种子中位; W4 各种子中位)。区间 2021-01-04..2026-11-30。
冷门池口径 = helper2374/run.py canonical; W4 定义 = helper2380/run.py 原格
(带[0.96,0.97], rp60<=0.5, en 开盘买 en+1 收盘卖顺延, 1万100股整手两遍式)。
无参数搜索。试验数: 2 策略 x 2 代理分组 x 30 种子, 3 档成本并行。
不称过线候选。
"""
import hashlib, json, os, datetime
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(f"INPUT {f} sha256={h} bytes={os.path.getsize(f)}", flush=True)
    assert h == exp
print("INDUSTRY_DATA PIT申万一级=未找到(未核实/不可做) 本地静态新浪板块快照cache_bk_members.pkl非申万非PIT覆盖不全->不采用; 代理组=前缀8组(主)+交易所2组(敏感性), 均非行业")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape; yrs = np.array([int(x[:4]) for x in days])
PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
main = np.array([s[-6:][:3] in PREFIX for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")
print("TRIALS strategies=2 proxy_groupings=2 seeds=30 costs=3_parallel param_search=0")

# 代理组
pref = np.array([PREFIX.index(s[-6:][:3]) for s in syms])
exch = np.array([0 if s.startswith("sh") else 1 for s in syms])
GROUPS = {"prefix8": (pref, list(PREFIX)), "exchange2": (exch, ["sh", "sz"])}
for gn, (g, names) in GROUPS.items():
    print(f"GROUP {gn} sizes=" + ",".join(f"{names[k]}:{int((g==k).sum())}" for k in range(len(names))))

with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
# 基准可成交宇宙(en 日): main & en-1非ST & traded & O>0 & 开盘涨幅<9.5% & Cf[en-1]>=3
bench_ok = np.zeros((T, N), bool)
bench_ok[1:] = (main & ~ISST[:-1] & traded[1:] & np.isfinite(O[1:]) & (O[1:] > 0)
                & np.isfinite(open_gap[1:]) & (open_gap[1:] < 0.095) & (Cf[:-1] >= 3))

_bench_cache = {}
def bench_factor(en, ex, garr, ng, mode):
    """组均值买入持有因子向量(ng,): en开盘->ex收盘。mode='P'冷门口径/'C' W4口径。"""
    key = (en, ex, id(garr), mode)
    if key in _bench_cache: return _bench_cache[key]
    if mode == "P":
        ent = P[en-1]*O[en]/Cf[en-1]
        ratio = P[ex]/ent
    else:
        ratio = C[ex]/O[en]
    ok = bench_ok[en] & np.isfinite(ratio) & (ratio > 0)
    if mode == "C":
        ok &= np.isfinite(C[ex])
    sums = np.bincount(garr[ok], weights=ratio[ok], minlength=ng)
    cnts = np.bincount(garr[ok], minlength=ng).astype(float)
    fac = np.where(cnts > 0, sums/np.where(cnts > 0, cnts, 1), np.nan)
    _bench_cache[key] = (fac, cnts)
    return fac, cnts

def weekly_t(curve):
    """日净值(s0..e0) ISO周末取样, 周收益 vs0 t。"""
    groups = {}
    for k in range(len(curve)):
        dt = datetime.date.fromisoformat(days[s0+k]); groups.setdefault((days[s0+k][:4], dt.isocalendar()[1]), []).append(k)  # 同2374: 日历年+ISO周
    rw = np.array([curve[idx[-1]]/(curve[idx[0]-1] if idx[0] > 0 else 1.0)-1
                   for idx in groups.values()])  # 同2374 weekly_from口径
    if len(rw) < 3 or rw.std(ddof=1) == 0: return len(rw), float("nan"), float(np.mean(rw))
    return len(rw), float(rw.mean()/(rw.std(ddof=1)/np.sqrt(len(rw)))), float(rw.mean())

def curve_stats(curves):
    """curves: (nseed, ndays, ncost) -> per cost med/p10/p90/mdd_med + 0.5%周t中位"""
    out = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        out[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                              p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)))
    ts = [weekly_t(curves[k, :, 1])[1] for k in range(len(curves))]
    out["wk_t_vs0_med"] = float(np.median(ts)); out["nweeks"] = weekly_t(curves[0, :, 1])[0]
    # 两段/逐年 0.5%
    cur = curves[:, :, 1]; dts = days[s0:e0+1]
    def seg(y0, y1):
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    out["segs"] = [seg(2021, 2023), seg(2024, 2026)]
    out["yrs"] = [seg(y, y) for y in range(2021, 2027)]
    return out

# ================= 冷门池 (2374 canonical) =================
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) & (pct_within(off60, elig) <= 0.2)
m_eq = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
eqw = np.cumprod(1+mret[s0:e0+1])
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & tradable_entry[t])[0]
    if len(idx): cands[t] = idx
print(f"COLD funnel elig_stockdays={int(sum(elig[s].sum() for s in range(s0-1,e0-1)))} "
      f"cand_stockdays={int(sum(mask[s].sum() for s in range(s0-1,e0-1)))} gate_days={int(sum(above[s] for s in range(s0-1,e0-1)))}")

def run_cold(garr=None, ng=0):
    """garr=None 原始; 否则代理组中性化。返回 curves, trades_seed0[(en,ex,i,r,bench)]"""
    curves = []; trades0 = []; ntrs = []
    for k in range(30):
        cap = np.full((8, 3), 1/8); hold = [-1]*8; ent = [0]*8; ent_adj = [0.0]*8; exd = [0]*8
        eq = np.zeros((e0-s0+1, 3)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+10
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    b = 0.0
                    if garr is not None:
                        fac, _ = bench_factor(ent[j], t, garr, ng, "P"); b = fac[garr[i]]-1
                    cap[j] *= (1+(r-b)-np.array(COSTS)); ntr += 1
                    if k == 0: trades0.append((ent[j], t, i, float(r), float(b)))
                    hold[j] = -1
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0:
                    ratio = P[t, hold[j]]/ent_adj[j]
                    if garr is not None:
                        fac, _ = bench_factor(ent[j], t, garr, ng, "P")
                        ratio = ratio - fac[garr[hold[j]]] + 1
                    v[j] = cap[j]*ratio
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), trades0, ntrs

# ================= W4 (2380 原格) =================
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
w4sig = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[en, cand]/Cf[t, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): w4sig[en] = keep
print(f"W4 signals={sum(len(v) for v in w4sig.values())} signal_days={len(w4sig)}")

def run_w4(garr=None, ng=0):
    curves = []; ntrs = []; trades_all = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s0
        for en in sorted(w4sig):
            if en < free: continue
            idx = w4sig[en][np.isfinite(O[en, w4sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken = []; free2 = s0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            r = C[x, i]/O[en, i]-1
            b = 0.0
            if garr is not None:
                fac, _ = bench_factor(en, x, garr, ng, "C"); b = fac[garr[i]]-1
            taken.append(dict(en=en, ex=x, i=i, f=f, r=float(r), b=float(b)))
            free2 = x+1
        # 日曲线三档成本
        eq = np.ones((e0-s0+1, 3)); cap = np.ones(3); ti = 0; cur = None
        taken_s = sorted(taken, key=lambda z: z["en"])
        for tt in range(s0, e0+1):
            while ti < len(taken_s) and taken_s[ti]["en"] == tt:
                cur = (taken_s[ti], cap.copy()); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]:
                    ratio = Cf[tt, z["i"]]/O[z["en"], z["i"]]
                    if garr is not None:
                        fac, _ = bench_factor(z["en"], tt, garr, ng, "C")
                        ratio = ratio - fac[garr[z["i"]]] + 1
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*ratio)
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*((z["r"]-z["b"])-np.array(COSTS))); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq); ntrs.append(len(taken))
        if sd == 0: trades_all = taken
    return np.array(curves), trades_all, ntrs

def trade_stats(trades, garr, names):
    """trades: list (en,ex,i,r,b) b已按garr算。逐笔超额统计+按组拆解。"""
    r = np.array([x[3] for x in trades]); b = np.array([x[4] for x in trades]); ex = r-b
    def tstat(v): return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v)))) if len(v) > 2 and v.std(ddof=1) > 0 else float("nan")
    out = dict(n=len(trades), mean_r=float(r.mean()), med_r=float(np.median(r)),
               mean_bench=float(b.mean()), mean_excess=float(ex.mean()), med_excess=float(np.median(ex)),
               t_excess=tstat(ex), t_r=tstat(r), win_excess=float(np.mean(ex > 0)),
               mean_excess_net005=float((ex-0.005).mean()), t_excess_net005=tstat(ex-0.005),
               by_group={})
    for gi, nm in enumerate(names):
        sel = [x for x in trades if garr[x[2]] == gi]
        if not sel: continue
        rr = np.array([x[3] for x in sel]); bb = np.array([x[4] for x in sel])
        out["by_group"][nm] = dict(n=len(sel), share=len(sel)/len(trades),
                                   mean_r=float(rr.mean()), mean_bench=float(bb.mean()),
                                   mean_excess=float((rr-bb).mean()))
    return out

RESULTS = {"industry_data": "PIT申万一级未找到(未核实/不可做); 本地静态新浪板块快照非申万非PIT覆盖不全未采用; 代理=前缀8组+交易所2组(非行业)",
           "panel": dict(T=T, N=N, first=days[0], last=days[-1], nav=f"{days[s0]}..{days[e0]}"),
           "eqw_terminal": float(eqw[-1]), "strategies": {}}

for strat_name, runner, mode in (("cold2374", run_cold, "P"), ("w4", run_w4, "C")):
    print(f"\n===== {strat_name} =====")
    res = {}
    curves, trades0, ntrs = runner()
    st = curve_stats(curves); res["original"] = st; res["ntrades_med"] = float(np.median(ntrs))
    print(f"{strat_name} ORIGINAL ntrades_med={np.median(ntrs):.0f} " +
          " ".join(f"cost{c} med={st[str(c)]['med']:.4f} p10={st[str(c)]['p10']:.4f} p90={st[str(c)]['p90']:.4f} mdd={st[str(c)]['mdd_med']:.4f}" for c in COSTS) +
          f" wk_t_vs0_med={st['wk_t_vs0_med']:.3f} nweeks={st['nweeks']} segs={st['segs'][0]:.4f}/{st['segs'][1]:.4f} yrs=" +
          "/".join(f"{y:.4f}" for y in st["yrs"]))
    for gn, (garr, names) in GROUPS.items():
        curves_n, trades_n, ntrs_n = runner(garr, len(names))
        stn = curve_stats(curves_n)
        # 逐笔: 冷门用seed0笔, W4用seed0笔; 另W4事件层全部信号
        if strat_name == "cold2374":
            tl = trades_n
        else:
            tl = [(z["en"], z["ex"], z["i"], z["r"], z["b"]) for z in trades_n]
        ts = trade_stats(tl, garr, names)
        res[gn] = dict(curve=stn, trades_seed0=ts)
        print(f"{strat_name} NEUTRAL[{gn}] " +
              " ".join(f"cost{c} med={stn[str(c)]['med']:.4f} p10={stn[str(c)]['p10']:.4f} p90={stn[str(c)]['p90']:.4f} mdd={stn[str(c)]['mdd_med']:.4f}" for c in COSTS) +
              f" wk_t_vs0_med={stn['wk_t_vs0_med']:.3f} segs={stn['segs'][0]:.4f}/{stn['segs'][1]:.4f} yrs=" +
              "/".join(f"{y:.4f}" for y in stn["yrs"]))
        print(f"{strat_name} TRADES_SEED0[{gn}] n={ts['n']} mean_r={ts['mean_r']:.4f} med_r={ts['med_r']:.4f} "
              f"mean_bench={ts['mean_bench']:.4f} mean_excess={ts['mean_excess']:.4f} med_excess={ts['med_excess']:.4f} "
              f"t_excess={ts['t_excess']:.3f} t_r={ts['t_r']:.3f} win_excess={ts['win_excess']:.3f} "
              f"mean_excess_net005={ts['mean_excess_net005']:.4f} t_excess_net005={ts['t_excess_net005']:.3f}")
        for nm, gv in ts["by_group"].items():
            print(f"  GROUP {strat_name} {gn} {nm} n={gv['n']} share={gv['share']:.3f} mean_r={gv['mean_r']:.4f} "
                  f"mean_bench={gv['mean_bench']:.4f} mean_excess={gv['mean_excess']:.4f}")
    RESULTS["strategies"][strat_name] = res

# W4 事件层全部信号逐笔(前缀8组)
ev = []
for en, idx in sorted(w4sig.items()):
    for i in idx:
        x = exit_defer(en, int(i), en+1)
        if x is None or x <= en: continue
        fac, cnts = bench_factor(en, x, pref, 8, "C")
        ev.append((en, x, int(i), float(C[x, i]/O[en, i]-1), float(fac[pref[i]]-1)))
ts_ev = trade_stats(ev, pref, list(PREFIX))
RESULTS["w4_event_prefix8"] = ts_ev
print(f"\nW4 EVENT[prefix8] n={ts_ev['n']} mean_r={ts_ev['mean_r']:.4f} mean_bench={ts_ev['mean_bench']:.4f} "
      f"mean_excess={ts_ev['mean_excess']:.4f} med_excess={ts_ev['med_excess']:.4f} t_excess={ts_ev['t_excess']:.3f} "
      f"win_excess={ts_ev['win_excess']:.3f} mean_excess_net005={ts_ev['mean_excess_net005']:.4f} t_excess_net005={ts_ev['t_excess_net005']:.3f}")
for nm, gv in ts_ev["by_group"].items():
    print(f"  GROUP w4_event prefix8 {nm} n={gv['n']} share={gv['share']:.3f} mean_r={gv['mean_r']:.4f} "
          f"mean_bench={gv['mean_bench']:.4f} mean_excess={gv['mean_excess']:.4f}")
# 冷门候选层(全部候选信号, 门开+可成交, 持有10日)逐笔
cand_ev = []
for t in range(s0, e0):
    if cands[t] is None: continue
    x = min(t+10, e0)
    fac, _ = bench_factor(t, x, pref, 8, "P")
    for i in cands[t]:
        ent_adj = P[t-1, i]*O[t, i]/Cf[t-1, i]
        cand_ev.append((t, x, int(i), float(P[x, i]/ent_adj-1), float(fac[pref[i]]-1)))
ts_cand = trade_stats(cand_ev, pref, list(PREFIX))
RESULTS["cold_candidate_prefix8"] = ts_cand
print(f"COLD CANDIDATE[prefix8] n={ts_cand['n']} mean_r={ts_cand['mean_r']:.4f} mean_bench={ts_cand['mean_bench']:.4f} "
      f"mean_excess={ts_cand['mean_excess']:.4f} med_excess={ts_cand['med_excess']:.4f} t_excess={ts_cand['t_excess']:.3f} "
      f"win_excess={ts_cand['win_excess']:.3f} mean_excess_net005={ts_cand['mean_excess_net005']:.4f}")
for nm, gv in ts_cand["by_group"].items():
    print(f"  GROUP cold_cand prefix8 {nm} n={gv['n']} share={gv['share']:.3f} mean_r={gv['mean_r']:.4f} "
          f"mean_bench={gv['mean_bench']:.4f} mean_excess={gv['mean_excess']:.4f}")
print(f"EQW terminal={eqw[-1]:.4f}")
print("NOTE 代理组非行业; 申万一级中性化未核实/不可做; 不称过线候选; 纸面回测不动真钱")
json.dump(RESULTS, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=2)
print(f"WROTE {HERE}/results.json")
