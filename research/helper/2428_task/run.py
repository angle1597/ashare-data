#!/usr/bin/env python3
"""2428 W4固定规则下滑点逐档终值与周t, 找盈亏平衡滑点。不改规则不选新带。
复用 helper2397 W4原格引擎(带[0.96,0.97]), 滑点口径参照 helper2400:
 仅买入滑点、无卖出滑点; 入场价上浮s: 有效入场价=O[en]*(1+s);
 逐笔毛收益 r=C[ex]/O[en]-1 变为 r_s=(1+r)/(1+s)-1;
 逐笔因子=1+f*(r_s-cost), f=1万100股整手占比(按原始开盘价O算, 固定不变),
 cost=往返成本比例; s=0时逐数退化为2397的 1+f*(r-cost)。
 选股/信号带/入场离场日历/整手f/交易集与s、cost无关(同种子同一交易集),
 滑点不改变低开带判定(带按原始O/Cf[t]判, 滑点是成交价差非信号)。
事前写定滑点档(任务要求0.1/0.2/0.3%, 另加0与更高档定位平衡点):
 s in {0, 0.1%, 0.2%, 0.3%, 0.5%, 1%}, 固定cost=0.5%逐档;
 P2固定表为s=0、cost in {0.25%,0.5%,1%}三列(照填)。
盈亏平衡滑点: 全期/晚段2024-26/2026单年三口径 x 两定义
 (中位终值=1 / 中位终值=同口径主板等权), 在相邻滑点档之间对
 「中位值 vs s」做线性插值(明示插值区间); s=0已低于目标则报
 无非负平衡点并给首两档线性外推值(标注外推, 非插值)。
 段/单年中位=各种子段内入场交易因子连乘的中位(同2397);
 等权段值=段内日历日等权日收益连乘(未扣成本/滑点)。
与2385平衡成本1.46%对照: 滑点s的逐笔等价额外成本=(1+r)*s/(1+s)
 (r-r_s), 近似s*(1+r), 与cost同为入场资金比例口径但乘(1+r)因子,
 非严格1:1; 2385的1.46%为各种子二分根的中位(slip=0、终值=1),
 本项为中位终值曲线的插值根, 定义不同只作量级对照。
基线assert: s=0、cost=0.5%终值中位=3.7996(2397)。
W4已降级观察, 本项只测滑点压力边界, 不报过线, 正式过线=0。
试验数: 30种子x8格(3成本s=0 + 6滑点cost=0.5%, 重叠1格)
 + 随机1000x3成本(s=0, P2对照行) + 平衡点6根线性插值; 无参数搜索。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = np.array([0.0025, 0.005, 0.01]); NSIM = 1000
SLIPS = [0.0, 0.001, 0.002, 0.003, 0.005, 0.01]   # 事前写定
BAND = (0.96, 0.97)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS actual=30seedsx8cells(3costs_slip0+6slips_cost0.5pct,overlap1) random=1000x3costs_slip0 "
    "breakeven=6roots_linear_interp param_search=0 rule_change=0 new_band=0")
log("SLIP_DEF buy_only entry_price=O*(1+s) no_sell_slip factor=1+f*((1+r)/(1+s)-1-cost) "
    "f_from_raw_open_fixed band_from_raw_open slip0=2397_exact")
log("NOTE W4降级观察, 只测滑点压力边界, 不报过线, 正式过线=0")

# 等权(未扣成本/滑点)及段值
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
def eqw_seg(lo, hi):
    idx = [i for i in range(s0, e0+1) if lo <= yrs[i] <= hi]
    return float(np.prod(1+mret[idx[0]:idx[-1]+1]))
EQW = dict(full=float(eqw[-1]), seg21_23=eqw_seg(2021, 2023),
           seg24_26=eqw_seg(2024, 2026), y2026=eqw_seg(2026, 2026),
           years={y: eqw_seg(y, y) for y in range(2021, 2027)})
log(f"EQW terminal={EQW['full']:.4f} mdd={eqw_mdd:.4f} seg21-23={EQW['seg21_23']:.4f} "
    f"seg24-26={EQW['seg24_26']:.4f} 2026={EQW['y2026']:.4f} years=" +
    " ".join(f"{y}={EQW['years'][y]:.4f}" for y in EQW['years']))

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

preband = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand): preband[en] = cand
log(f"FUNNEL preband_candidates={sum(len(v) for v in preband.values())} preband_days={len(preband)} "
    f"(涨停首板+rp60<=0.5+main/valid/非ST/Cf>=3, 入场窗en in ({days[s0]},{days[e0]}))")

sig = {}; boundary = 0
for en, cand in preband.items():
    op = O[en, cand]/Cf[en-1, cand]
    keep = cand[(op >= BAND[0]) & (op <= BAND[1])]
    boundary += int(((op == BAND[0]) | (op == BAND[1])).sum())
    if len(keep): sig[en] = keep

def run_basket_actual(sig, hold=1, seeds=range(30)):
    ens = sorted(sig); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x = exit_defer(en, i, en+hold)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], s0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f, r=C[x, i]/O[en, i]-1, yr=int(yrs[en])))
            free2 = x+1
        runs.append(dict(seed=sd, trades=taken))
    return runs

def factor(tr, cost, slip):
    return 1 + tr["f"]*((1+tr["r"])/(1+slip) - 1 - cost)

def basket_curves(runs, cost, slip):
    curves = []
    for r_ in runs:
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0
        tr = sorted(r_["trades"], key=lambda z: z["en"]); cur = None
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]:
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/(O[z["en"], z["i"]]*(1+slip)))
                elif tt == z["ex"]:
                    cap = base*factor(z, cost, slip); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq)
    return np.array(curves)

# 随机对照(slip=0, P2行; 同2397原带种子2392)
def run_random1000(pool, S=NSIM, seed=2392):
    rng = np.random.default_rng(seed)
    pool_fin = {en: pool[en][np.isfinite(O[en, pool[en]])] for en in pool}
    free = np.full(S, s0, dtype=int); cap = np.ones((S, len(COSTS)))
    ntr = np.zeros(S, dtype=int); year_log = np.zeros((S, 6, len(COSTS)))
    trades = [[] for _ in range(S)]
    for en in sorted(pool_fin):
        cand = pool_fin[en]
        if len(cand) == 0: continue
        active = en >= free
        if not active.any(): continue
        sub = np.where(active)[0]
        iis = cand[rng.integers(0, len(cand), size=len(sub))]
        exs = np.full(len(sub), en+1, dtype=int)
        while True:
            act = exs < T
            if not act.any(): break
            defer = np.zeros(len(sub), bool)
            ea, ia = exs[act], iis[act]
            defer[act] = (~np.isfinite(C[ea, ia])) | (valid[ea, ia] & (R[ea, ia] <= -0.095))
            if not defer.any(): break
            exs[defer] += 1
        valid_ex = (exs < T) & (exs > en)
        valid_ex[valid_ex] &= np.isfinite(C[exs[valid_ex], iis[valid_ex]])
        if not valid_ex.any(): continue
        free[sub[valid_ex]] = exs[valid_ex]+1
        p = O[en, iis]
        with np.errstate(invalid="ignore", divide="ignore"):
            sh = np.where(np.isfinite(p) & (p > 0), (10000//(p*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000, 0.0)
        taken = valid_ex & (f > 0)
        if not taken.any(): continue
        tsub, ti, tex, tf = sub[taken], iis[taken], exs[taken], f[taken]
        r = C[tex, ti]/O[en, ti]-1
        fac = 1+tf[:, None]*(r[:, None]-COSTS[None, :])
        base = cap[tsub].copy()
        cap[tsub] *= fac; ntr[tsub] += 1
        year_log[tsub, int(yrs[en])-2021] += np.log(fac)
        for k in range(len(tsub)):
            trades[tsub[k]].append((en, int(tex[k]), int(ti[k]), float(tf[k]),
                                     float(r[k]), base[k].copy(), fac[k].copy()))
    curves = np.ones((S, e0-s0+1, len(COSTS)))
    for s_ in range(S):
        cur = np.ones(len(COSTS)); last = 0
        for en, ex, i, f, r, base, fac in trades[s_]:
            curves[s_, last:en-s0] = cur
            for tt in range(en, min(ex, e0+1)):
                curves[s_, tt-s0] = base*(1-f+f*Cf[tt, i]/O[en, i])
            if ex <= e0:
                cur = base*fac; curves[s_, ex-s0] = cur; last = ex-s0+1
            else:
                last = e0-s0+1
        if last <= e0-s0: curves[s_, last:] = cur
    return curves, cap, ntr, year_log

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
W_EQW = weekly(eqw[None, :])[0]
def tstat_rows(w):
    return w.mean(1)/(w.std(1, ddof=1)/np.sqrt(w.shape[1]))

def seg_med(runs, cost, slip, lo, hi):
    vals = []
    for r_ in runs:
        fac = [factor(t, cost, slip) for t in r_["trades"] if lo <= t["yr"] <= hi]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals))

def cell_stats(runs, cost, slip):
    cur = basket_curves(runs, cost, slip); fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur)
    t0 = tstat_rows(w); te = tstat_rows(w-W_EQW[None, :])
    return dict(cost=cost, slip=slip, med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                seg21_23=seg_med(runs, cost, slip, 2021, 2023),
                seg24_26=seg_med(runs, cost, slip, 2024, 2026),
                y2026=seg_med(runs, cost, slip, 2026, 2026),
                years={y: seg_med(runs, cost, slip, y, y) for y in range(2021, 2027)},
                wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                diff_vs_eqw=float(np.median(fin)-EQW["full"]),
                ratio_vs_eqw=float(np.median(fin)/EQW["full"]))

# 事件层
ev_r, ev_yr = [], []
for en in sorted(sig):
    for i in sig[en]:
        if not np.isfinite(O[en, i]): continue
        x = exit_defer(en, int(i), en+1)
        if x is None or x <= en: continue
        ev_r.append(C[x, i]/O[en, i]-1); ev_yr.append(int(yrs[en]))
ev_r = np.array(ev_r); ev_yr = np.array(ev_yr)

runs = run_basket_actual(sig)
pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig}
ntr_med = float(np.median([len(r["trades"]) for r in runs]))
log(f"FUNNEL band=[{BAND[0]},{BAND[1]}] signals={sum(len(v) for v in sig.values())} "
    f"signal_days={len(sig)} boundary_exact={boundary} "
    f"rand_pool_med={np.median([len(v) for v in pool.values()]):.0f} actual_trades_med={ntr_med:.0f} "
    f"trades_by_year_med=" + ",".join(
        f"{y}:{float(np.median([sum(1 for t in r['trades'] if t['yr']==y) for r in runs])):.0f}"
        for y in range(2021, 2027)))
log(f"EVENT n={len(ev_r)} gross_mean={ev_r.mean():+.4f} gross_med={np.median(ev_r):+.4f} "
    f"win={float((ev_r>0).mean()):.4f} net_mean_0.5pct={ev_r.mean()-0.005:+.4f} "
    f"by_year_n=" + ",".join(f"{y}:{int((ev_yr==y).sum())}" for y in range(2021,2027)) +
    " by_year_gross_mean=" + ",".join(
        f"{y}:{(ev_r[ev_yr==y].mean() if (ev_yr==y).any() else float('nan')):+.4f}" for y in range(2021,2027)))

results = dict(task="2428 W4固定规则滑点逐档 (不改规则不选新带, W4降级观察, 正式过线=0)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               slip_def="buy_only entry=O*(1+s), factor=1+f*((1+r)/(1+s)-1-cost), f/band from raw open",
               slips=SLIPS, costs=[float(c) for c in COSTS],
               trials="30 seeds x 8 cells (3 costs slip0 + 6 slips cost0.5%, overlap1); "
                      "random1000x3costs slip0; 6 breakeven roots by linear interpolation; no param search",
               funnel=dict(preband_candidates=int(sum(len(v) for v in preband.values())),
                           preband_days=len(preband),
                           signals=int(sum(len(v) for v in sig.values())),
                           signal_days=len(sig), boundary_exact=int(boundary),
                           actual_trades_med=ntr_med),
               eqw=dict(terminal=EQW["full"], mdd=eqw_mdd, seg21_23=EQW["seg21_23"],
                        seg24_26=EQW["seg24_26"], y2026=EQW["y2026"],
                        years={str(y): EQW["years"][y] for y in EQW["years"]}),
               nweeks=len(GROUPS), rolling_oos="未核实（本项未做）",
               event=dict(n=int(len(ev_r)), gross_mean=float(ev_r.mean()),
                          gross_med=float(np.median(ev_r)), win=float((ev_r > 0).mean())),
               p2_costs_slip0={}, slip_ladder_cost0p5={}, breakeven={})

# P2: slip=0 三档成本 + 随机1000
rcurves, rterm, rntr, ryear_log = run_random1000(pool)
log(f"FUNNEL rand1000_trades_med={np.median(rntr):.0f} nweeks={len(GROUPS)}")
for ci, cost in enumerate(COSTS):
    rec = cell_stats(runs, float(cost), 0.0)
    rc = rcurves[:, :, ci]; rfin = rterm[:, ci]
    rext = np.hstack([np.ones((len(rc), 1)), rc])
    rmdd = (rext/np.maximum.accumulate(rext, 1)-1).min(1)
    w = weekly(basket_curves(runs, float(cost), 0.0)); wr = weekly(rc)
    ac = w-w.mean(1, keepdims=True); rcc = wr-wr.mean(1, keepdims=True)
    cov = ac@rcc.T/(w.shape[1]-1)
    var_d = w.var(1, ddof=1)[:, None]+wr.var(1, ddof=1)[None, :]-2*cov
    t_pairs = (w.mean(1)[:, None]-wr.mean(1)[None, :])/(np.sqrt(np.maximum(var_d, 1e-18))/np.sqrt(w.shape[1]))
    yl = ryear_log[:, :, ci]
    rec.update(rand_p5=float(np.percentile(rfin, 5)), rand_p50=float(np.percentile(rfin, 50)),
               rand_p95=float(np.percentile(rfin, 95)), rand_max=float(rfin.max()),
               rand_mdd_med=float(np.median(rmdd)),
               rand_seg21_23=float(np.median(np.exp(yl[:, :3].sum(1)))),
               rand_seg24_26=float(np.median(np.exp(yl[:, 3:].sum(1)))),
               actual_med_percentile=float((rfin < rec["med"]).mean()*100),
               rand_ge_actual_share_pct=float((rfin >= rec["med"]).mean()*100),
               wk_t_vsRAND_med=float(np.median(t_pairs)),
               wk_t_vsRAND_p10=float(np.percentile(t_pairs, 10)),
               wk_t_vsRAND_p90=float(np.percentile(t_pairs, 90)))
    rec["years"] = {str(y): rec["years"][y] for y in rec["years"]}
    results["p2_costs_slip0"][str(float(cost))] = rec
    log(f"P2 cost={float(cost)} slip=0 actual_med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
        f"seg21-23={rec['seg21_23']:.4f} seg24-26={rec['seg24_26']:.4f} "
        f"yrs=" + ",".join(f"{y}:{rec['years'][str(y)]:.4f}" for y in range(2021, 2027)) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
    log(f"P2_RAND1000 cost={float(cost)} p5={rec['rand_p5']:.4f} p50={rec['rand_p50']:.4f} "
        f"p95={rec['rand_p95']:.4f} max={rec['rand_max']:.4f} mdd_med={rec['rand_mdd_med']:.4f} "
        f"seg21-23={rec['rand_seg21_23']:.4f} seg24-26={rec['rand_seg24_26']:.4f} "
        f"percentile={rec['actual_med_percentile']:.2f} rand_ge_pct={rec['rand_ge_actual_share_pct']:.2f} "
        f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} p10={rec['wk_t_vsRAND_p10']:.3f} p90={rec['wk_t_vsRAND_p90']:.3f}")

base_med = results["p2_costs_slip0"]["0.005"]["med"]
log(f"CHECK baseline_cost0.5pct_slip0_med={base_med:.4f} expect2397=3.7996")
assert round(base_med, 4) == 3.7996, f"baseline mismatch {base_med}"

# 滑点逐档 cost=0.5%
ladder = []
for s in SLIPS:
    rec = cell_stats(runs, 0.005, s)
    rec["years"] = {str(y): rec["years"][y] for y in rec["years"]}
    ladder.append(rec)
    results["slip_ladder_cost0p5"][str(s)] = rec
    log(f"SLIP cost=0.005 slip={s} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
        f"seg21-23={rec['seg21_23']:.4f} seg24-26={rec['seg24_26']:.4f} y2026={rec['y2026']:.4f} "
        f"wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")

# 盈亏平衡滑点: 线性插值(中位值 vs s)
def breakeven_interp(xs, ys, target):
    if ys[0] < target:
        # 无非负根: 首两档线性外推
        x_ext = xs[0] + (ys[0]-target)*(xs[1]-xs[0])/(ys[0]-ys[1])
        return dict(root=None, kind="no_nonnegative_root_extrapolated",
                    bracket=[xs[0], xs[1]], y_bracket=[ys[0], ys[1]],
                    extrapolated_root=float(x_ext))
    for k in range(len(xs)-1):
        if ys[k] >= target >= ys[k+1]:
            x = xs[k] + (ys[k]-target)*(xs[k+1]-xs[k])/(ys[k]-ys[k+1])
            return dict(root=float(x), kind="linear_interp",
                        bracket=[xs[k], xs[k+1]], y_bracket=[ys[k], ys[k+1]],
                        extrapolated_root=None)
    x_ext = xs[-1] + (ys[-1]-target)*(xs[-1]-xs[-2])/(ys[-2]-ys[-1])
    return dict(root=None, kind="above_max_grid_extrapolated",
                bracket=[xs[-2], xs[-1]], y_bracket=[ys[-2], ys[-1]],
                extrapolated_root=float(x_ext))

SCOPES = [("full", "med", EQW["full"]), ("seg24_26", "seg24_26", EQW["seg24_26"]),
          ("y2026", "y2026", EQW["y2026"])]
for scope, key, eqw_val in SCOPES:
    ys = [rec[key] for rec in ladder]
    for tname, target in (("vs1", 1.0), ("vsEQW", eqw_val)):
        be = breakeven_interp(SLIPS, ys, target)
        be.update(scope=scope, target_name=tname, target=float(target),
                  y_at_slip0=float(ys[0]))
        results["breakeven"][f"{scope}_{tname}"] = be
        root_s = f"{be['root']:.6f}({be['root']*100:.4f}%)" if be["root"] is not None else "none"
        ext_s = (f" extrapolated={be['extrapolated_root']:.6f}({be['extrapolated_root']*100:.4f}%)"
                 if be["extrapolated_root"] is not None else "")
        log(f"BREAKEVEN scope={scope} {tname} target={target:.4f} y_slip0={ys[0]:.4f} "
            f"root={root_s} kind={be['kind']} bracket_slip=[{be['bracket'][0]},{be['bracket'][1]}] "
            f"bracket_y=[{be['y_bracket'][0]:.4f},{be['y_bracket'][1]:.4f}]{ext_s}")

# 与2385平衡成本对照: 滑点等价额外成本
all_r = np.array([t["r"] for r_ in runs for t in r_["trades"]])
all_f = np.array([t["f"] for r_ in runs for t in r_["trades"]])
be_full = results["breakeven"]["full_vs1"]["root"]
equiv = dict(pooled_trades=int(len(all_r)), pooled_r_mean=float(all_r.mean()),
             pooled_r_med=float(np.median(all_r)), pooled_f_mean=float(all_f.mean()))
if be_full is not None:
    extra = (1+all_r.mean())*be_full/(1+be_full)
    equiv.update(slip_star_full_vs1=float(be_full),
                 equiv_extra_cost_at_rmean=float(extra),
                 total_cost_equiv=float(0.005+extra),
                 ref2385_breakeven_cost_med=0.0146)
    log(f"EQUIV pooled_trades={len(all_r)} r_mean={all_r.mean():+.4f} r_med={np.median(all_r):+.4f} "
        f"f_mean={all_f.mean():.4f} slip_star_full_vs1={be_full:.6f}({be_full*100:.4f}%) "
        f"equiv_extra_cost=(1+r_mean)*s/(1+s)={extra:.6f}({extra*100:.4f}%) "
        f"total_cost_equiv=0.5%+extra={0.005+extra:.6f}({(0.005+extra)*100:.4f}%) "
        f"ref2385_breakeven_cost_med=1.46%(per-seed roots median, slip0, vs1)")
results["equiv_vs_2385"] = equiv
log("ROLLING_OOS 未核实（本项未做滚动选参） SPLIT_HALF 本项未做(不报过线)")
log("CONCLUSION_INPUT slip_med_cost0.5pct " +
    " ".join(f"s={s}:{rec['med']:.4f}" for s, rec in zip(SLIPS, ladder)) +
    " seg24-26 " + " ".join(f"s={s}:{rec['seg24_26']:.4f}" for s, rec in zip(SLIPS, ladder)) +
    " y2026 " + " ".join(f"s={s}:{rec['y2026']:.4f}" for s, rec in zip(SLIPS, ladder)))

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
