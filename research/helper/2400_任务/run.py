#!/usr/bin/env python3
"""2400 冷门候选成本/滑点分半压力（预注册口径，不扫参、不升级结论）。
复用2394冷门62八槽引擎与sha断言: 代码末位奇/偶子宇宙重跑, elig限半宇宙,
r20/amt_raw/off60分位在半宇宙elig内重算, 大盘门above[s]用全主板等权(原定义),
信号s收盘->t=s+1开盘入场(T+1), 8槽各1/8持10日t+10收盘卖(跌停封死/停牌顺延,
期末强制), 候选先过滤次日开盘可成交再rng((seed,t))抽, 30种子, 截尾累乘价P。
滑点定义(预先写死): 仅买入滑点, 无卖出滑点。买入价上浮s: 有效入场价=开盘价*(1+s),
即ent_adj*= (1+s); 卖出仍按收盘P。叠加方式: 每笔因子=(P_exit/ent_adj)/(1+s)-cost
= (1+r_gross)/(1+s)-cost, 其中cost为往返成本比例(原2394口径cap*=(1+r-cost)的
直接推广); s=0时逐数退化为2394。期末未平仓盯市同样除以(1+s)、不扣cost(同2394)。
预固定网格(不扫参): cost in {0.25%,0.5%,1%} x slip in {0,0.3%,0.6%} 共9格/半,
9格并行记账(选股/入场/离场日历与cost/slip无关, 同一种子同一交易集)。
锚: 先复现2394两半0.5%成本slip=0终值中位 奇1.8033/偶2.2007, 不过assert停报。
平衡点(二分, 非阈值扫描选参): 每半求 (a)成本平衡c*(slip=0) (b)买入滑点平衡
s*(cost=0.5%固定) 使30种子终值中位=1 与 =各半等权终值 两口径; 共同平衡=两半较小者。
二分用交易因子分解(每种子每槽毛因子g=P_exit/ent_adj连乘), 先断言与9格直接记账
逐种子终值一致(max diff<1e-9)再二分50次; 括号cost[0,3%]/slip[0,5%]预固定,
断言括号两端异号且括号内每笔因子>0(单调递减)。
结论边界: 2394已称候选但周t vs等权不显著(奇0.715/偶0.811), 本项只报压力边界,
不得升级过线候选; 1%成本或滑点下破等权须明说。
数据 cache_full5_v2 + bs_aligned_v2 (sha256断言同2394), 净值2021-01-04..2026-11-30,
主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST (point-in-time)。
试验数: 2半x2mask(策略+随机)x30种子x9格并行 + 二分8根x52次中位求值; 参数搜索=0。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])  # 1=奇 0=偶
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
SLIPS = (0.0, 0.003, 0.006)
SCEN = [(c, s) for c in COSTS for s in SLIPS]  # 9格预固定
UNIV = [("odd", 1), ("even", 0)]
ANCHOR = {"odd": 1.8033, "even": 2.2007}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("SLIP_DEF buy_only entry_price*=(1+slip) no_sell_slip factor=g/(1+slip)-cost "
    "open_mark/(1+slip)_no_cost slip0=2394_exact")
log("GRID cost=0.25/0.5/1% x slip=0/0.3/0.6% 9cells_per_half pre_fixed")
log("TRIALS 2halvesx2maskx30seedsx9cells_parallel bisection=8rootsx52median_evals "
    "param_search=0 threshold_scan_for_selection=0")
log("NOTE 只报压力边界 不升级过线候选 2394周t_vsEQW奇0.715/偶0.811不显著")

def pmask(par):
    return parity == par

def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr, ec = eqw_curve(par)
    ext = np.concatenate([[1.0], ec])
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()), years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years=" +
        " ".join(f"{y}={ey[y]:.4f}" for y in ey))

# ---------- 冷门池 (2394原样) ----------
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
elig_base = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

COST_V = np.array([c for c, s in SCEN]); SLIP_V = np.array([s for c, s in SCEN])
def run_cold(cands_, K=8, Hd=10, nsim=30):
    """2394引擎 + 9格(cost,slip)并行记账 + 记录每槽毛因子g(二分用)。"""
    nc = len(SCEN); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        slot_g = [[] for _ in range(K)]
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    g = P[t, i]/ent_adj[j]  # 毛因子 1+r_gross
                    cap[j] *= (g/(1+SLIP_V) - COST_V); ntr += 1; hold[j] = -1
                    slot_g[j].append(g)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/ent_adj[j])/(1+SLIP_V)
            eq[t-s0] = v.sum(0)
        open_g = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else None
                  for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, slot_g=[np.array(x) for x in slot_g],
                            open_g=open_g,
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

def terminal_from_factors(stats_l, cost, slip):
    """因子分解终值(各种子): mean槽[ prod(g/(1+slip)-cost) * (open_g/(1+slip)或1) ]"""
    out = []
    for st in stats_l:
        tot = 0.0
        for j in range(8):
            fac = st["slot_g"][j]/(1+slip) - cost
            v = float(np.prod(fac)) if len(fac) else 1.0
            if st["open_g"][j] is not None:
                v *= st["open_g"][j]/(1+slip)
            tot += v/8
        out.append(tot)
    return np.array(out)

def bisect_root(stats_l, target, var, fixed):
    """var='cost'(slip=fixed) 或 'slip'(cost=fixed); 求中位=target。括号预固定。"""
    lo, hi = 0.0, (0.03 if var == "cost" else 0.05)
    def med(x):
        c, s = (x, fixed) if var == "cost" else (fixed, x)
        return float(np.median(terminal_from_factors(stats_l, c, s)))
    # 括号内每笔因子>0 -> 单调递减
    gmin = min(float(st["slot_g"][j].min()) for st in stats_l for j in range(8)
               if len(st["slot_g"][j]))
    c_hi, s_hi = (hi, fixed) if var == "cost" else (fixed, hi)
    assert gmin/(1+s_hi) - c_hi > 0, f"factor<=0 in bracket gmin={gmin}"
    flo, fhi = med(lo)-target, med(hi)-target
    assert flo > 0 > fhi, f"bracket no sign change var={var} target={target} flo={flo} fhi={fhi}"
    for _ in range(50):
        mid = 0.5*(lo+hi)
        if med(mid) > target: lo = mid
        else: hi = mid
    root = 0.5*(lo+hi)
    return root, med(root), gmin

# ---------- 统计 ----------
dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs_out

results = dict(task="2400 冷门候选成本/滑点分半压力 (预固定3x3网格+二分平衡, 不升级结论)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1],
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               scen=[list(x) for x in SCEN], nweeks=len(GROUPS),
               slip_def="buy_only entry*(1+slip), no sell slip, factor=g/(1+slip)-cost",
               trials="2halves x2mask x30seeds x9cells parallel; bisection 8roots x52 median evals; no param search",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）", halves={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
anchor_med = {}

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    log(f"FUNNEL COLD62 {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
        f"rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves, st = run_cold(cands_by_entry(mask))
    rcurves, rst = run_cold(cands_by_entry(elig))
    log(f"SELECTED COLD62 {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"open_slots_range={min(x['n_open'] for x in st)}..{max(x['n_open'] for x in st)}")
    # 因子分解 vs 直接记账 逐种子断言
    maxdiff = 0.0
    for si, (c, s) in enumerate(SCEN):
        fac_term = terminal_from_factors(st, c, s)
        maxdiff = max(maxdiff, float(np.max(np.abs(fac_term - curves[:, -1, si]))))
    log(f"FACTOR_CHECK {uname} max_abs_diff_9cells_x_30seeds={maxdiff:.3e}")
    assert maxdiff < 1e-9, "factor decomposition mismatch STOP"
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    half = dict(trades_med=float(np.median([x["ntr"] for x in st])),
                trades_min=int(min(x["ntr"] for x in st)),
                trades_max=int(max(x["ntr"] for x in st)),
                rand_trades_med=float(np.median([x["ntr"] for x in rst])),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                eqw_terminal=EQW[uname]["terminal"], cells={})
    for si, (c, s) in enumerate(SCEN):
        cur = curves[:, :, si]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur); rcur = rcurves[:, :, si]; rfin = rcur[:, -1]; wr = weekly(rcur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rec = dict(cost=c, slip=s, med=float(np.median(fin)),
                   p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                   ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                   above_eqw=bool(np.median(fin) > EQW[uname]["terminal"]),
                   above_1=bool(np.median(fin) > 1),
                   rand_med=float(np.median(rfin)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median(tr)))
        half["cells"][f"c{c}_s{s}"] = rec
        log(f"CELL {uname} cost={c} slip={s} med={rec['med']:.4f} p10={rec['p10']:.4f} "
            f"p90={rec['p90']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={EQW[uname]['terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
            f"ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} above_eqw={rec['above_eqw']} above_1={rec['above_1']} "
            f"rand_med={rec['rand_med']:.4f} rand_inc={rec['rand_inc']:+.4f} "
            f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    anchor_med[uname] = half["cells"]["c0.005_s0.0"]["med"]
    # 平衡点二分
    be = {}
    for var, fixed, tag in (("cost", 0.0, "cost_star_slip0"),
                            ("slip", 0.005, "slip_star_cost0.5pct")):
        for tname, target in (("vs1", 1.0), ("vsEQW", EQW[uname]["terminal"])):
            root, med_at, gmin = bisect_root(st, target, var, fixed)
            be[f"{tag}_{tname}"] = dict(root=root, target=target, med_at_root=med_at)
            log(f"BREAKEVEN {uname} {tag} {tname} target={target:.4f} root={root:.6f} "
                f"root_pct={root*100:.4f}% med_at_root={med_at:.6f} gmin={gmin:.4f}")
    half["breakeven"] = be
    results["halves"][uname] = half

# 锚断言 (复现不过停报; 已算完两半但此处断言失败即非零退出不写结论)
for uname in ("odd", "even"):
    log(f"ANCHOR {uname} cost0.5% slip0 med={anchor_med[uname]:.4f} expect2394={ANCHOR[uname]:.4f} "
        f"diff={anchor_med[uname]-ANCHOR[uname]:+.6f}")
    assert round(anchor_med[uname], 4) == ANCHOR[uname], f"ANCHOR FAIL {uname} STOP"

common = {}
for tag in ("cost_star_slip0", "slip_star_cost0.5pct"):
    for tname in ("vs1", "vsEQW"):
        o = results["halves"]["odd"]["breakeven"][f"{tag}_{tname}"]["root"]
        e = results["halves"]["even"]["breakeven"][f"{tag}_{tname}"]["root"]
        common[f"{tag}_{tname}"] = dict(odd=o, even=e, common=min(o, e),
                                        binding="odd" if o <= e else "even")
        log(f"COMMON_BE {tag} {tname} odd={o*100:.4f}% even={e*100:.4f}% "
            f"common_min={min(o,e)*100:.4f}% binding={'odd' if o<=e else 'even'}")
results["common_breakeven"] = common
# 破等权明报
for uname in ("odd", "even"):
    bad_cells = [k for k, v in results["halves"][uname]["cells"].items() if not v["above_eqw"]]
    bad1 = [k for k, v in results["halves"][uname]["cells"].items() if not v["above_1"]]
    log(f"BELOW_EQW {uname} cells={bad_cells if bad_cells else 'none'} below_1={bad1 if bad1 else 'none'}")
log(f"EQW_REF odd={EQW['odd']['terminal']:.4f} even={EQW['even']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("VERDICT 只报压力边界 不升级过线候选; 破等权格见BELOW_EQW")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
