#!/usr/bin/env python3
"""2402 W4窄带成交可行性: 原带[0.96,0.97]带内位置分档 + 竞价可判定性量化(只判别,不选新带)。
预注册分档(写死,不据结果改档): lo_half=[0.960,0.965) / hi_half=[0.965,0.970],
中点二分理由=带宽1pp等宽二分、无数据依赖; 两档并集=原带(0.965归上档,0.970含)。
原带整行作锚复现3.7996@0.5%。复用2394 W4原格/2397带外对照引擎与sha断言,其余规则全同:
 t-1涨停(R>=9.5%,valid)且t-2未涨停、rp60[t-1]<=0.5、main/valid/非ST/Cf>=3、
 en开盘O/Cf[t-1]落档、en+1收盘卖顺延、单票1万整手lot、同时1只、30种子rng(seed)抽1只。
随机对照: 同信号日历随机池main&valid[t-1]&非ST&Cf>=3,1000模拟(原带种子2392同2397,两档2402/2403)。
成本往返0.25/0.5/1%同交易集重算。竞价可判定性: 日线开盘价只能事后判定;
 9:25竞价价与开盘价差异、委托填充率无数据=未核实,不编造。可量化: 前置信号次日开盘
 落带比例(分母=全部W4前置候选)、开盘比分布、距带界脆弱度(预注册0.1pp/0.2pp内占比)。
不选新带、不称过线(W4奇偶分半偶半3/5已不过,降级观察,正式过线=0)。
试验数: 3行(原带+两档)x(30种子+1000随机),参数搜索=0,分档为预注册等宽二分。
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
# (name, (lo, hi, hi_inclusive), rand_seed) 预注册等宽二分,不据结果改档
BANDS = [("orig_0.960_0.970", (0.960, 0.970, True), 2392),
         ("lo_half_0.960_0.965", (0.960, 0.965, False), 2402),
         ("hi_half_0.965_0.970", (0.965, 0.970, True), 2403)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS rows=3(orig+2halves) actual=3x30seeds random=3x1000sims costs=3_same_trades param_search=0 new_band_selection=0 split=pre_registered_equal_width_midpoint_0.965")
log("NOTE 正式过线=0; W4分半偶半3/5不过降级观察; 只判别带内位置, 不选新带不称过线; 9:25竞价价与开盘价差异/填充率=未核实(无数据)")

m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_year = {}
for y in range(2021, 2027):
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    eqw_year[y] = float(np.prod(1+mret[idx[0]:idx[-1]+1]))
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
    " ".join(f"{y}={eqw_year[y]:.4f}" for y in eqw_year))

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

# 预带候选 (漏斗上层, 三带共用)
preband = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand): preband[en] = cand
log(f"FUNNEL preband_candidates={sum(len(v) for v in preband.values())} preband_days={len(preband)} "
    f"(涨停首板+rp60<=0.5+main/valid/非ST/Cf>=3, 入场窗en in ({days[s0]},{days[e0]}))")

# 竞价可判定性可量化部分: 前置候选次日开盘比分布/落带比例/距界脆弱度
_all_op, _all_yr = [], []
for en, cand in preband.items():
    _all_op.append(O[en, cand]/Cf[en-1, cand]); _all_yr += [int(yrs[en])]*len(cand)
all_op = np.concatenate(_all_op); all_yr = np.array(_all_yr)
fin = np.isfinite(all_op)
inband = fin & (all_op >= 0.96) & (all_op <= 0.97)
log(f"AUCTION preband_total={len(all_op)} open_finite={int(fin.sum())} open_nan={int((~fin).sum())} "
    f"inband={int(inband.sum())} inband_share_of_all={inband.mean():.4f} "
    f"inband_share_of_finite={inband.sum()/fin.sum():.4f}")
_buckets = [("<0.94", -np.inf, 0.94), ("[0.94,0.96)", 0.94, 0.96), ("[0.96,0.965)", 0.96, 0.965),
            ("[0.965,0.97]", 0.965, 0.9700001), ("(0.97,0.98]", 0.9700001, 0.98),
            ("(0.98,1.00]", 0.98, 1.00), (">1.00", 1.00, np.inf)]
log("OPENRATIO_DIST " + " ".join(
    f"{nm}={int((fin&(all_op>=lo)&(all_op<hi)).sum())}({(fin&(all_op>=lo)&(all_op<hi)).mean():.4f})"
    for nm, lo, hi in _buckets))
for y in range(2021, 2027):
    m = all_yr == y
    log(f"AUCTION_YEAR {y} preband={int(m.sum())} inband={int((inband&m).sum())} "
        f"share={float((inband&m).sum()/m.sum()) if m.sum() else float('nan'):.4f}")
_days_inband = sum(1 for en, cand in preband.items()
                   if ((O[en, cand]/Cf[en-1, cand] >= 0.96) & (O[en, cand]/Cf[en-1, cand] <= 0.97)).any())
log(f"AUCTION_DAYS preband_days={len(preband)} days_with_inband={_days_inband} "
    f"share={_days_inband/len(preband):.4f} inband_per_inband_day={inband.sum()/_days_inband:.3f}")
_ib = all_op[inband]; _dist = np.minimum(_ib-0.96, 0.97-_ib)
log(f"BOUNDARY_FRAGILITY inband_n={len(_ib)} within_0.1pp_of_boundary={int((_dist<0.001).sum())} "
    f"share={float((_dist<0.001).mean()):.4f} within_0.2pp={int((_dist<0.002).sum())} "
    f"share={float((_dist<0.002).mean()):.4f} median_dist_to_boundary={float(np.median(_dist)):.4f} "
    f"openratio_inband_mean={float(_ib.mean()):.4f} median={float(np.median(_ib)):.4f}")
log("AUCTION_UNVERIFIED 9:25竞价价与日线开盘价差异=未核实 委托填充率/排队=未核实 (无竞价/逐笔数据, 不编造)")

def w4_signals(band):
    sig = {}; boundary = 0
    for en, cand in preband.items():
        op = O[en, cand]/Cf[en-1, cand]
        keep = cand[(op >= band[0]) & ((op <= band[1]) if band[2] else (op < band[1]))]
        boundary += int(((op == band[0]) | (op == band[1])).sum())
        if len(keep): sig[en] = keep
    return sig, boundary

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

def run_random1000(pool, S=NSIM, seed=2397):
    rng = np.random.default_rng(seed)
    pool_fin = {en: pool[en][np.isfinite(O[en, pool[en]])] for en in pool}
    free = np.full(S, s0, dtype=int); cap = np.ones((S, len(COSTS)))
    ntr = np.zeros(S, dtype=int)
    year_log = np.zeros((S, 6, len(COSTS)))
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
        factor = 1+tf[:, None]*(r[:, None]-COSTS[None, :])
        base = cap[tsub].copy()
        cap[tsub] *= factor; ntr[tsub] += 1
        year_log[tsub, int(yrs[en])-2021] += np.log(factor)
        for k in range(len(tsub)):
            trades[tsub[k]].append((en, int(tex[k]), int(ti[k]), float(tf[k]),
                                     float(r[k]), base[k].copy(), factor[k].copy()))
    curves = np.ones((S, e0-s0+1, len(COSTS)))
    for s_ in range(S):
        cur = np.ones(len(COSTS)); last = 0
        for en, ex, i, f, r, base, factor in trades[s_]:
            curves[s_, last:en-s0] = cur
            for tt in range(en, min(ex, e0+1)):
                curves[s_, tt-s0] = base*(1-f+f*Cf[tt, i]/O[en, i])
            if ex <= e0:
                cur = base*factor; curves[s_, ex-s0] = cur; last = ex-s0+1
            else:
                last = e0-s0+1
        if last <= e0-s0: curves[s_, last:] = cur
    return curves, cap, ntr, year_log

def basket_curves(runs, cost):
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
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq)
    return np.array(curves)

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

def seg_year_trades(runs, cost):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

results = dict(task="2402 W4窄带带内位置二分+竞价可判定性 (只判别, 不选新带, 正式过线=0, W4分半偶半不过降级观察)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=[float(c) for c in COSTS],
               trials="3 rows (orig+2 pre-registered equal-width halves) x (30 seeds + 1000 random); 3 costs same trades; no param search; no new band selection",
               auction=dict(preband_total=int(len(all_op)), open_finite=int(fin.sum()),
                            inband=int(inband.sum()), inband_share_of_all=float(inband.mean()),
                            days_with_inband=int(_days_inband), preband_days=len(preband),
                            within_0p1pp_share=float((_dist<0.001).mean()),
                            auction_price_vs_open="未核实", fill_rate="未核实"),
               preband_candidates=int(sum(len(v) for v in preband.values())),
               preband_days=len(preband),
               eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd,
                        years={str(y): eqw_year[y] for y in eqw_year}),
               nweeks=len(GROUPS), rolling_oos="未核实（本项未做）", bands={})

for name, band, rseed in BANDS:
    sig, boundary = w4_signals(band)
    # 事件层: 全部信号(不重叠约束外) en开盘->en+1收盘顺延 毛收益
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
    rcurves, rterm, rntr, ryear_log = run_random1000(pool, seed=rseed)
    ntr_med = float(np.median([len(r["trades"]) for r in runs]))
    log(f"FUNNEL {name} band=[{band[0]},{band[1]}{chr(93) if band[2] else chr(41)} signals={sum(len(v) for v in sig.values())} "
        f"signal_days={len(sig)} boundary_exact={boundary} "
        f"rand_pool_med={np.median([len(v) for v in pool.values()]):.0f} "
        f"actual_trades_med={ntr_med:.0f} rand1000_trades_med={np.median(rntr):.0f}")
    log(f"EVENT {name} n={len(ev_r)} gross_mean={ev_r.mean():+.4f} gross_med={np.median(ev_r):+.4f} "
        f"win={float((ev_r>0).mean()):.4f} net_mean_0.5pct={ev_r.mean()-0.005:+.4f} "
        f"by_year_n=" + ",".join(f"{y}:{int((ev_yr==y).sum())}" for y in range(2021,2027)) +
        " by_year_gross_mean=" + ",".join(
            f"{y}:{(ev_r[ev_yr==y].mean() if (ev_yr==y).any() else float('nan')):+.4f}" for y in range(2021,2027)))
    band_out = dict(band=[band[0], band[1]], hi_inclusive=bool(band[2]), signals=int(sum(len(v) for v in sig.values())),
                    signal_days=len(sig), boundary_exact=int(boundary),
                    actual_trades_med=ntr_med,
                    rand_trades_med=float(np.median(rntr)),
                    event=dict(n=int(len(ev_r)), gross_mean=float(ev_r.mean()),
                               gross_med=float(np.median(ev_r)),
                               win=float((ev_r > 0).mean())),
                    costs={})
    for ci, cost in enumerate(COSTS):
        cur = basket_curves(runs, float(cost)); fin = cur[:, -1]
        rc = rcurves[:, :, ci]; rfin = rterm[:, ci]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rext = np.hstack([np.ones((len(rc), 1)), rc])
        rmdd = (rext/np.maximum.accumulate(rext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rc)
        t0 = tstat_rows(w); te = tstat_rows(w-W_EQW[None, :])
        ac = w-w.mean(1, keepdims=True); rcc = wr-wr.mean(1, keepdims=True)
        cov = ac@rcc.T/(w.shape[1]-1)
        var_d = w.var(1, ddof=1)[:, None]+wr.var(1, ddof=1)[None, :]-2*cov
        t_pairs = (w.mean(1)[:, None]-wr.mean(1)[None, :])/(np.sqrt(np.maximum(var_d, 1e-18))/np.sqrt(w.shape[1]))
        segs, yrs_out = seg_year_trades(runs, float(cost))
        yl = ryear_log[:, :, ci]
        rsegs = [float(np.median(np.exp(yl[:, :3].sum(1)))), float(np.median(np.exp(yl[:, 3:].sum(1))))]
        ryrs = [float(np.median(np.exp(yl[:, k]))) for k in range(6)]
        med = float(np.median(fin))
        rec = dict(med=med, p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)), wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   diff_vs_eqw=float(med-eqw[-1]), ratio_vs_eqw=float(med/eqw[-1]),
                   rand_p5=float(np.percentile(rfin, 5)), rand_p50=float(np.percentile(rfin, 50)),
                   rand_p95=float(np.percentile(rfin, 95)), rand_max=float(rfin.max()),
                   rand_mdd_med=float(np.median(rmdd)), rand_segs=rsegs, rand_yrs=ryrs,
                   actual_med_percentile=float((rfin < med).mean()*100),
                   rand_ge_actual_share_pct=float((rfin >= med).mean()*100),
                   wk_t_vsRAND_allpairs_med=float(np.median(t_pairs)),
                   wk_t_vsRAND_allpairs_p10=float(np.percentile(t_pairs, 10)),
                   wk_t_vsRAND_allpairs_p90=float(np.percentile(t_pairs, 90)))
        band_out["costs"][str(float(cost))] = rec
        log(f"{name} cost={float(cost)} actual_med={med:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
        log(f"{name}_RAND1000 cost={float(cost)} p5={rec['rand_p5']:.4f} p50={rec['rand_p50']:.4f} "
            f"p95={rec['rand_p95']:.4f} max={rec['rand_max']:.4f} mdd_med={rec['rand_mdd_med']:.4f} "
            f"seg21-23={rsegs[0]:.4f} seg24-26={rsegs[1]:.4f} "
            f"percentile={rec['actual_med_percentile']:.2f} rand_ge_pct={rec['rand_ge_actual_share_pct']:.2f} "
            f"wk_t_vsRAND_med={rec['wk_t_vsRAND_allpairs_med']:.3f} "
            f"p10={rec['wk_t_vsRAND_allpairs_p10']:.3f} p90={rec['wk_t_vsRAND_allpairs_p90']:.3f}")
    results["bands"][name] = band_out

log("CHECK orig_med_0.5pct=%.4f (锚3.7996) halves_signals_sum=%d orig_signals=%d" % (
    results["bands"]["orig_0.960_0.970"]["costs"]["0.005"]["med"],
    results["bands"]["lo_half_0.960_0.965"]["signals"]+results["bands"]["hi_half_0.965_0.970"]["signals"],
    results["bands"]["orig_0.960_0.970"]["signals"]))
log("ROLLING_OOS 未核实（本项未做） SPLIT_HALF 本项未重跑(2394:奇5/5偶3/5,降级观察)")
log("CONCLUSION_INPUT med_0.5pct orig=%.4f lo_half=%.4f hi_half=%.4f event_gross_mean orig=%+.4f lo=%+.4f hi=%+.4f inband_share=%.4f" % (
    results["bands"]["orig_0.960_0.970"]["costs"]["0.005"]["med"],
    results["bands"]["lo_half_0.960_0.965"]["costs"]["0.005"]["med"],
    results["bands"]["hi_half_0.965_0.970"]["costs"]["0.005"]["med"],
    results["bands"]["orig_0.960_0.970"]["event"]["gross_mean"],
    results["bands"]["lo_half_0.960_0.965"]["event"]["gross_mean"],
    results["bands"]["hi_half_0.965_0.970"]["event"]["gross_mean"],
    float(inband.mean())))
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
