#!/usr/bin/env python3
"""2426 W4中心格按月份逐月净收益与回撤表 (2021-01..2026-11可得, 2026-12无数据未核实; 只描述不改规则不选新带, 参数搜索=0)。
复用2422/2417/2394冻结W4引擎原样: 信号日t=en-1涨停(R>=9.5%,valid)且t-1未涨停,
  rp60[t]<=0.5, main/valid/非ST/Cf[t]>=3; en开盘O/Cf[t] in [0.96,0.97]买,
  en+1收盘卖(缺失/跌停顺延), 持1日; 单票全仓1万100股整手, 两遍式lot0, 30种子,
  成本往返因子1+f*(r-cost), 三档0.25/0.5/1%。基线assert: 落带247/信号日186/0.5%终值中位3.7996。
逐月口径(事前写定): 月归属=入场en所在自然月; 月终值因子=各种子该月入场交易因子连乘
  (无成交=1.0)的30种子中位(p10/p90), 主档0.5%, 附0.25/1%中位; 信号笔数=落带事件数,
  成交笔数=入选交易数各种子中位(min..max); 单笔净均值=落带事件 net05=r-0.5% 均值
  (附入选池化均值); 月内最大回撤=0.5%日净值曲线在该自然月内(含月初前一日净值为起点峰)
  的峰谷回撤, 报30种子中位与最差; 跨月交易因子归en月、回撤按日历月净值, 两者口径不同已注明。
最差三月=月终值因子中位(0.5%)最低三月(并列取更早月); 共同特征对照=该三月各自的
  等权月收益(prod(1+mret)-1, main&traded&~bad日均Rc复利未扣成本)/等权日波动std/
  落带笔数/单笔净均值/左尾占比(net05<-5%, 附[-10%,-5%)箱占比) vs 其余月份中位
  (净均值/左尾中位仅取有信号月), 只描述不改规则。
试验数: 1格x30种子x3档成本(同交易集)+随机30种子对照+71月描述; 参数搜索=0, 阈值扫描=0。
W4维持降级观察(2394偶半3/5, 2026衰减), 不报过线。纸面, 不动真钱、不下单。
数据 cache_full5_v2 + bs_aligned_v2 sha256断言同2422。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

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
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float); T, N = C.shape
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
COSTS = (0.0025, 0.005, 0.01); YEARS = list(range(2021, 2027))
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS 1cell x30seeds x3costs(same_trades) + rand30seeds + monthly71_descriptive param_search=0 new_band=0 threshold_scan=0")
log("MONTH_DEF month=en_ym factor=median30seeds prod(1+f*(r-cost)) trades in month (none=1.0) mdd=intra-month peak-to-trough on 0.5% daily curve incl prev-day start worst3=lowest factor05 median")
log("NOTE W4降级观察(2394偶半3/5) 不报过线; 归属年=入场年en; 2026至11-30")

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

# ---------- 漏斗 + 落带信号 (2394 w4_signals原样, 附各级计数) ----------
funnel = {y: dict(A=0, B=0, C=0, D=0, E=0, D_open_finite=0, precand_days=0, sig_days=0)
          for y in YEARS}
sig = {}
for en in range(s0+1, e0):
    t = en-1; y = int(yrs[en]); fu = funnel[y]
    mA = LU[t] & main
    mB = mA & ~LU[t-1]
    mC = mB & valid[t] & ~ISST[t] & (Cf[t] >= 3)
    mD = mC & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
    cand = np.where(mD)[0]
    fu["A"] += int(mA.sum()); fu["B"] += int(mB.sum()); fu["C"] += int(mC.sum())
    fu["D"] += int(mD.sum())
    if len(cand):
        fu["precand_days"] += 1
        op = O[en, cand]/Cf[t, cand]
        fu["D_open_finite"] += int(np.isfinite(op).sum())
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        fu["E"] += len(keep)
        if len(keep):
            sig[en] = keep; fu["sig_days"] += 1
for y in YEARS:
    fu = funnel[y]
    log(f"FUNNEL {y} A_LU={fu['A']} B_first={fu['B']} C_valid_nonST_ge3={fu['C']} "
        f"D_precand_rp60={fu['D']} D_open_finite={fu['D_open_finite']} precand_days={fu['precand_days']} "
        f"E_band={fu['E']} band_rate={fu['E']/fu['D']:.4%} sig_days={fu['sig_days']}")
tot = {k: sum(funnel[y][k] for y in YEARS) for k in funnel[2021]}
log(f"FUNNEL TOTAL A={tot['A']} B={tot['B']} C={tot['C']} D={tot['D']} E={tot['E']} "
    f"band_rate={tot['E']/tot['D']:.4%} sig_days={tot['sig_days']} precand_days={tot['precand_days']}")
assert tot["D"] == 12993 and tot["E"] == 247 and tot["sig_days"] == 186, "funnel anchor mismatch vs 2402"

# ---------- 环境序列 (2413, 事前口径见docstring) ----------
m_eq_pre = main & traded & ~bad
mret_pre = np.array([Rc[t, m_eq_pre[t]].mean() if m_eq_pre[t].any() else 0 for t in range(T)])
eqw_oc = np.zeros(T)
for t in range(T):
    m = m_eq_pre[t] & np.isfinite(O[t]) & (O[t] > 0)
    if m.any():
        ratio = C[t, m]/O[t, m] - 1
        ratio = ratio[np.abs(ratio) <= 0.25]
        eqw_oc[t] = ratio.mean() if len(ratio) else 0.0
vol20 = np.full(T, np.nan)
for t in range(19, T):
    vol20[t] = mret_pre[t-19:t+1].std(ddof=1)
vol_thr = float(np.nanmedian(vol20[(yrs >= 2021) & (yrs <= 2023) & (np.arange(T) >= s0) & (np.arange(T) <= e0)]))
log(f"ENV_DEF eqw_hold=(1+eqw_oc[en])*prod(1+mret[en+1..ex])-1 up_if>=0 vol20=std(mret[t-19..t]) t=en-1 vol_thr_2021-23_alldays_median={vol_thr:.5f}")

# ---------- 事件层 ----------
events = []  # (en, yr, r)
for en in sorted(sig):
    for i in sig[en]:
        x = exit_defer(en, int(i), en+1)
        if x is None or x <= en:
            log(f"EVENT_MISSING_EXIT en={days[en]} i={i}"); continue
        eqw_hold = float((1+eqw_oc[en]) * np.prod(1+mret_pre[en+1:x+1]) - 1)
        events.append((en, int(yrs[en]), float(C[x, i]/O[en, i]-1), eqw_hold, float(vol20[en-1]), int(x), int(i)))
assert len(events) == 247

def stat_r(rs):
    rs = np.array(rs, float)
    if len(rs) == 0: return dict(n=0)
    return dict(n=int(len(rs)), gross_mean=float(rs.mean()), gross_med=float(np.median(rs)),
                win=float((rs > 0).mean()), net05_mean=float(rs.mean()-0.005),
                net05_win=float((rs > 0.005).mean()), sd=float(rs.std(ddof=1)) if len(rs) > 1 else 0.0,
                t_vs_cost=float((rs.mean()-0.005)/(rs.std(ddof=1)/np.sqrt(len(rs)))) if len(rs) > 1 else float("nan"))

# ---------- 入选层 (2394 run_basket原样) ----------
def run_basket(sig_, hold=1, cost=0.005, seeds=range(30)):
    ens = sorted(sig_); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig_[en][np.isfinite(O[en, sig_[en]])]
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
            taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1),
                              cost=cost, yr=int(yrs[en])))
            free2 = x+1
        term = float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in taken])) if taken else 1.0
        runs.append(dict(seed=sd, terminal=term, trades=taken))
    return runs

def basket_curves(runs):
    curves = []
    for r in runs:
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0
        tr = sorted(r["trades"], key=lambda z: z["en"]); cur = None
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]:
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq)
    return np.array(curves)

runs = {c: run_basket(sig, cost=c) for c in COSTS}
pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig}
rruns = {c: run_basket(pool, cost=c, seeds=range(1000, 1030)) for c in COSTS}

def seg_factor(runs_c, lo, hi):
    vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if lo <= t["yr"] <= hi]))
            if any(lo <= t["yr"] <= hi for t in r["trades"]) else np.nan for r in runs_c]
    return float(np.nanmedian(vals)), vals

# 等权锚 + 周t (2394口径)
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw_curve = np.cumprod(1+mret[s0:e0+1]); eqw_term = float(eqw_curve[-1])
eqw_years = {}
for y in YEARS:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    eqw_years[y] = float(np.prod(1+mret[idx[0]:idx[-1]+1]))
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
w_eqw = weekly(eqw_curve[None, :])[0]
log(f"EQW terminal={eqw_term:.4f} years=" + " ".join(f"{y}={eqw_years[y]:.4f}" for y in YEARS) +
    f" nweeks={len(GROUPS)}")

summary = {}
for c in COSTS:
    fin = np.array([r["terminal"] for r in runs[c]])
    rfin = np.array([r["terminal"] for r in rruns[c]])
    cur = basket_curves(runs[c]); rcur = basket_curves(rruns[c])
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur); wr = weekly(rcur)
    segA, _ = seg_factor(runs[c], 2021, 2023); segB, _ = seg_factor(runs[c], 2024, 2026)
    yfac = {y: seg_factor(runs[c], y, y)[0] for y in YEARS}
    rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               segA=segA, segB=segB, years=yfac,
               wk_t0=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))])),
               wk_tEQW=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))])),
               rand_med=float(np.median(rfin)), rand_p10=float(np.percentile(rfin, 10)),
               rand_p90=float(np.percentile(rfin, 90)),
               wk_tRAND=float(np.median([stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))])))
    summary[str(c)] = rec
    log(f"W4 cost={c} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segA:.4f} seg24-26={segB:.4f} "
        f"yrs=" + ",".join(f"{y}:{yfac[y]:.4f}" for y in YEARS) +
        f" wk_t0={rec['wk_t0']:.3f} wk_tEQW={rec['wk_tEQW']:.3f} rand_med={rec['rand_med']:.4f} "
        f"rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} wk_tRAND={rec['wk_tRAND']:.3f}")
assert round(summary["0.005"]["med"], 4) == 3.7996, "acceptance: W4 0.5% median != 3.7996"
log("ACCEPTANCE W4 full 0.5% med=3.7996 reproduced OK")

# ---------- 逐年表 ----------
yearly = {}
for y in YEARS:
    ev = stat_r([r for _, yy, r, *_ in events if yy == y])
    sel_trades = [t for r in runs[0.005] for t in r["trades"] if t["yr"] == y]
    sel = stat_r([t["r"] for t in sel_trades])
    nsel_per_seed = [sum(1 for t in r["trades"] if t["yr"] == y) for r in runs[0.005]]
    fu = funnel[y]
    yearly[y] = dict(funnel=fu, band_rate=fu["E"]/fu["D"], event=ev, selected_pooled=sel,
                     sel_med=float(np.median(nsel_per_seed)),
                     sel_min=int(min(nsel_per_seed)), sel_max=int(max(nsel_per_seed)),
                     sel_f_mean=float(np.mean([t["f"] for t in sel_trades])),
                     factor={str(c): summary[str(c)]["years"][y] for c in COSTS},
                     eqw=eqw_years[y])
    log(f"YEAR {y} LU={fu['A']} precand={fu['D']} band={fu['E']} band_rate={fu['E']/fu['D']:.4%} "
        f"sig_days={fu['sig_days']} sel_med={np.median(nsel_per_seed):.0f} sel_range={min(nsel_per_seed)}..{max(nsel_per_seed)} "
        f"ev_n={ev['n']} ev_gross_mean={ev['gross_mean']:+.4f} ev_gross_med={ev['gross_med']:+.4f} ev_win={ev['win']:.4f} "
        f"ev_net05_mean={ev['net05_mean']:+.4f} sel_pool_n={sel['n']} sel_gross_mean={sel['gross_mean']:+.4f} "
        f"sel_gross_med={sel['gross_med']:+.4f} sel_win={sel['win']:.4f} sel_net05_mean={sel['net05_mean']:+.4f} "
        f"factor025={yearly[y]['factor']['0.0025']:.4f} factor05={yearly[y]['factor']['0.005']:.4f} "
        f"factor10={yearly[y]['factor']['0.01']:.4f} eqw={eqw_years[y]:.4f}")


# ---------- 2426 逐月表 (2021-01..2026-11, 71月) ----------
MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13)
          if (y, m) <= (2026, 11)]
assert len(MONTHS) == 71 and days[e0] == "2026-11-30"
log("MONTH_RANGE 2021-01..2026-11 n_months=71 2026-12=无数据(净值至2026-11-30)未核实")
curves05 = basket_curves(runs[0.005])
monthly = {}
for ym in MONTHS:
    idx = [t for t in range(s0, e0 + 1) if days[t][:7] == ym]
    evs = [e for e in events if days[e[0]][:7] == ym]
    nets = np.array([e[2] - 0.005 for e in evs]) if evs else np.array([])
    rec = dict(ym=ym, ndays=len(idx), first=days[idx[0]], last=days[idx[-1]],
               eqw_factor=float(np.prod(1 + mret[idx[0]:idx[-1] + 1])),
               eqw_vol=float(np.std(mret[idx], ddof=1)) if len(idx) > 1 else float("nan"),
               eqw_down_share=float(np.mean(mret[idx] < 0)),
               n_sig=len(evs),
               sig_days=len(set(e[0] for e in evs)),
               net05_mean=float(nets.mean()) if len(nets) else None,
               net05_med=float(np.median(nets)) if len(nets) else None,
               gross_win=float(np.mean([e[2] > 0 for e in evs])) if evs else None,
               left_share=float(np.mean(nets < -0.05)) if len(nets) else None,
               box_share=float(np.mean((nets >= -0.10) & (nets < -0.05))) if len(nets) else None)
    for c in COSTS:
        facs, cnts = [], []
        for r_ in runs[c]:
            tr = [t for t in r_["trades"] if days[t["en"]][:7] == ym]
            cnts.append(len(tr))
            facs.append(float(np.prod([1 + t["f"] * (t["r"] - t["cost"]) for t in tr])) if tr else 1.0)
        rec[f"factor_{c}"] = dict(med=float(np.median(facs)), p10=float(np.percentile(facs, 10)),
                                  p90=float(np.percentile(facs, 90)))
        if c == 0.005:
            rec["sel_med"] = float(np.median(cnts)); rec["sel_min"] = int(min(cnts)); rec["sel_max"] = int(max(cnts))
    pool_tr = [t for r_ in runs[0.005] for t in r_["trades"] if days[t["en"]][:7] == ym]
    rec["sel_pool_n"] = len(pool_tr)
    rec["sel_net05_mean"] = float(np.mean([t["r"] - 0.005 for t in pool_tr])) if pool_tr else None
    # 月内最大回撤: 0.5%日净值, 起点=月初前一日净值(首月=1.0)
    p0, p1 = idx[0] - s0, idx[-1] - s0
    mdds = []
    for k in range(len(curves05)):
        start = curves05[k][p0 - 1] if p0 > 0 else 1.0
        seg = np.concatenate([[start], curves05[k][p0:p1 + 1]])
        mdds.append(float((seg / np.maximum.accumulate(seg) - 1).min()))
    rec["mdd_med"] = float(np.median(mdds)); rec["mdd_worst"] = float(min(mdds))
    monthly[ym] = rec
    log(f"MONTH {ym} ndays={rec['ndays']} n_sig={rec['n_sig']} sig_days={rec['sig_days']} "
        f"sel_med={rec['sel_med']:.0f} sel_range={rec['sel_min']}..{rec['sel_max']} "
        f"factor025={rec['factor_0.0025']['med']:.4f} factor05={rec['factor_0.005']['med']:.4f} "
        f"factor05_p10={rec['factor_0.005']['p10']:.4f} factor05_p90={rec['factor_0.005']['p90']:.4f} "
        f"factor10={rec['factor_0.01']['med']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
        f"net05_mean={rec['net05_mean']:+.4f}" if rec["net05_mean"] is not None else
        f"MONTH {ym} ndays={rec['ndays']} n_sig=0 sig_days=0 sel_med=0 sel_range=0..0 "
        f"factor025=1.0000 factor05=1.0000 factor05_p10=1.0000 factor05_p90=1.0000 factor10=1.0000 "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} net05_mean=NA")
    if rec["net05_mean"] is not None:
        log(f"MONTH_DETAIL {ym} net05_med={rec['net05_med']:+.4f} gross_win={rec['gross_win']:.4f} "
            f"left_share={rec['left_share']:.4f} box_share={rec['box_share']:.4f} "
            f"sel_pool_n={rec['sel_pool_n']} sel_net05_mean={rec['sel_net05_mean']:+.4f} "
            f"eqw_factor={rec['eqw_factor']:.4f} eqw_ret={rec['eqw_factor']-1:+.4f} "
            f"eqw_vol={rec['eqw_vol']:.5f} eqw_down_share={rec['eqw_down_share']:.4f}")
    else:
        log(f"MONTH_DETAIL {ym} net05_med=NA gross_win=NA left_share=NA box_share=NA sel_pool_n=0 "
            f"sel_net05_mean=NA eqw_factor={rec['eqw_factor']:.4f} eqw_ret={rec['eqw_factor']-1:+.4f} "
            f"eqw_vol={rec['eqw_vol']:.5f} eqw_down_share={rec['eqw_down_share']:.4f}")
assert sum(monthly[ym]["n_sig"] for ym in MONTHS) == 247
fac05 = np.array([monthly[ym]["factor_0.005"]["med"] for ym in MONTHS])
log(f"MONTH_SUMMARY n_months=71 n_sig_total=247 months_no_sig={sum(1 for ym in MONTHS if monthly[ym]['n_sig']==0)} "
    f"months_factor05_lt1={int((fac05<1).sum())} eq1={int((fac05==1).sum())} gt1={int((fac05>1).sum())} "
    f"factor05_med_of_months={np.median(fac05):.4f} min={fac05.min():.4f} max={fac05.max():.4f} "
    f"prod_of_monthly_medians={float(np.prod(fac05)):.4f} (note: != overall median 3.7996, median not multiplicative)")
best3 = sorted(MONTHS, key=lambda ym: (-monthly[ym]["factor_0.005"]["med"], ym))[:3]
worst3 = sorted(MONTHS, key=lambda ym: (monthly[ym]["factor_0.005"]["med"], ym))[:3]
log("BEST3 " + " ".join(f"{ym}:{monthly[ym]['factor_0.005']['med']:.4f}" for ym in best3))
log("WORST3 " + " ".join(f"{ym}:{monthly[ym]['factor_0.005']['med']:.4f}" for ym in worst3))

# 最差三月共同特征 vs 其余月份中位 (只描述)
rest = [ym for ym in MONTHS if ym not in worst3]
def _med(yms, key, need_sig=False):
    vals = [monthly[ym][key] for ym in yms
            if monthly[ym][key] is not None and (not need_sig or monthly[ym]["n_sig"] > 0)]
    return float(np.median(vals)), len(vals)
FEATS = [("eqw_ret", lambda r: r["eqw_factor"] - 1, False),
         ("eqw_vol", lambda r: r["eqw_vol"], False),
         ("eqw_down_share", lambda r: r["eqw_down_share"], False),
         ("n_sig", lambda r: float(r["n_sig"]), False),
         ("sel_med", lambda r: r["sel_med"], False),
         ("net05_mean", lambda r: r["net05_mean"], True),
         ("left_share", lambda r: r["left_share"], True),
         ("box_share", lambda r: r["box_share"], True),
         ("mdd_med", lambda r: r["mdd_med"], False)]
worst_cmp = {}
for name, fn, need_sig in FEATS:
    rvals = [fn(monthly[ym]) for ym in rest if fn(monthly[ym]) is not None
             and (not need_sig or monthly[ym]["n_sig"] > 0)]
    rmed = float(np.median(rvals))
    wvals = {ym: (float(fn(monthly[ym])) if fn(monthly[ym]) is not None else None) for ym in worst3}
    wmed = float(np.median([v for v in wvals.values() if v is not None]))
    worst_cmp[name] = dict(worst=wvals, worst_med=wmed, rest_med=rmed, rest_n=len(rvals),
                           diff_med=wmed - rmed)
    log(f"WORST_CMP {name} " + " ".join(f"{ym}={wvals[ym]:+.4f}" if wvals[ym] is not None else f"{ym}=NA"
                                        for ym in worst3) +
        f" worst3_med={wmed:+.4f} rest_med={rmed:+.4f} rest_n={len(rvals)} diff={wmed-rmed:+.4f}")
for ym in worst3:
    evs = [e for e in events if days[e[0]][:7] == ym]
    for e in sorted(evs, key=lambda z: z[2]):
        log(f"WORST_EVENT {ym} en={days[e[0]]} sym={syms[e[6]]} net05={e[2]-0.005:+.4f} eqw_hold={e[3]:+.4f}")
log("WORST_NOTE descriptive only, worst3 defined by factor05 median, no rule change, no new band")
log("ROLLING_OOS 未核实（本项未做; 2380滚动OOS拼接1.4795、2394奇偶分半偶半3/5为既有记录）")
log("DONE")

results = dict(task="2426 W4中心格逐月净收益与回撤表 (2021-01..2026-11, 只描述不改规则, 参数搜索=0)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), nweeks=len(GROUPS), eqw_terminal=eqw_term,
               eqw_years={str(y): eqw_years[y] for y in YEARS}, summary=summary,
               yearly={str(y): {k: v for k, v in yearly[y].items()} for y in YEARS},
               monthly=monthly, worst3=worst3, best3=best3, worst_cmp=worst_cmp,
               acceptance="0.5% med 3.7996 reproduced; n_sig total 247",
               rolling_oos="未核实（本项未做）")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
