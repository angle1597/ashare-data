#!/usr/bin/env python3
"""2413 W4边际消失环境分解 (判边际消失是否只是弱市环境, 不选新带不改规则, 参数搜索=0)。
环境分档口径 (事前写死, 本项唯一分档定义, 不扫阈值):
  等权日收益 mret[t] = main&traded&~bad 股票 Rc 日均 (2394/2408等权锚同口径);
  等权开收 eqw_oc[t] = 同宇宙 C/O-1 日均 (|C/O-1|<=0.25);
  事件持有期等权收益 eqw_hold = (1+eqw_oc[en]) * prod_{d=en+1..ex}(1+mret[d]) - 1
    (en开盘买入后至ex收盘卖出的市场环境, ex=en+1顺延同引擎);
  涨跌档: eqw_hold>=0 为涨日档, <0 为跌日档 (同期环境, 非事前信号, 只作分解诊断);
  波动 vol20 = mret 在信号日t=en-1及此前共20个交易日的样本标准差 (事前可得);
  高低波档阈值 = 2021-23全部交易日 vol20 中位数 (冻结参照, 两段同阈值),
    vol20>阈值高波, 否则低波; 阈值仅诊断分档, 不构成交易规则。
分解 (事前): 事件层净均值 (毛-0.5%) 段差 B-A 做 Shapley 对称 shift-share:
  Δmu = Σ Δshare_k*(muA_k+muB_k)/2 [构成腿: 环境构成变化]
        + Σ Δmu_k*(shareA_k+shareB_k)/2 [档内腿: 同环境下边际变化],
  分别对涨跌2档/波动2档/交叉4档计算, 精确无残差;
  反事实 = B构成 x A档内均值、A构成 x B档内均值。
  判读规则 (事前): 构成腿为负且占|Δmu|>=50% 且反事实(B构成xA档内)接近实际B
    => 主要是弱市环境构成; 档内腿占>=50% => 不是只是弱市, 同环境边际亦消失;
    B段跌日/高波占比不高于A段则构成腿不可能解释衰减。
  辅助回归 (事前): 事件净收益 ~ 1 + B段哑变量 + eqw_hold (+vol20), 按en聚类SE;
    看控制同期等权收益后B段系数较原始段差的收缩幅度。
以下为复用的2408/2394冻结口径说明:
2408 W4衰减量价分解 (只判别衰减主因, 不选新带, 参数搜索=0)。

W4原格 (2394引擎原样, 口径不改): 信号日t=en-1涨停(R>=9.5%,valid)且t-1未涨停
  (注: 引擎为t-1单日非连板, 非"前2日均无涨停", 2380已纠正, 本项沿用引擎),
  rp60[t]=(Cf-L60)/(H60-L60)<=0.5, main/valid/非ST/Cf[t]>=3;
  en开盘且O/Cf[t] in [0.96,0.97]买, en+1收盘卖(缺失/跌停顺延);
  单票全仓1万100股整手(lot占比f), 两遍式lot0剔除, rng(seed)每信号日抽1只,
  同时只持1只, 30种子, 成本往返因子1+f*(r-cost), 三档0.25/0.5/1%。
验收: 0.5%全期终值中位复现2394的3.7996 (assert四舍五入4位相等)。

归属年: 全部按入场年en归属 (漏斗各级以t=en-1计入en年, 与逐年终值因子一致);
  en in (2021-01-04, 2026-11-30)开区间同引擎, 2026年至11-30未满年。
漏斗五级 (逐年计数): A涨停事件LU[t]&main -> B +t-1未涨停 ->
  C +valid/非ST/Cf>=3 -> D +rp60有限且<=0.5 (前置候选/过滤后信号) ->
  E落带O/Cf in [0.96,0.97]; 落带率=E/D。
事件层: 全部落带信号en开盘->en+1收盘顺延毛收益r (不含整手f/不重叠约束);
  入选层: 30种子实际入选交易池化 (同信号可跨种子重复计, 明标)。
净均值 = 毛均值-0.5% (单笔口径; 终值因子另含f)。

分解公式 (事前写死, Shapley/Bennet对称分解, 精确无残差):
  入选层对数终值: lnT = N * m, N=段内入选笔数各种子中位,
    m=ln(段终值因子中位)/N (隐含单笔平均对数因子, 0.5%成本)。
    ΔlnT = ΔN*(mA+mB)/2  [量腿] + Δm*(NA+NB)/2  [价腿/单笔边际腿]。
  事件层算术和: S = n * mu, n=落带数, mu=事件净均值(扣0.5%),
    ΔS = Δn*(muA+muB)/2 [量腿] + Δmu*(nA+nB)/2 [价腿]。
  对照: A=2021-23, B=2024-26 (段总量, B含2026至11-30);
    2026单年 vs A年均 (NA/3, lnTA/3, nA/3, muA不变)。
  另拆量腿上游: 入选笔数中位 = 信号日数 * 每信号日入选率, 同式分解。
判读规则 (事前): 量腿为负且占|Δ|过半=信号枯竭主因; 价腿为负且占过半=
  单笔边际消失主因; 两腿同负各占可观=两者; 量腿为正而价腿负超总量=
  非枯竭、边际消失且被量增掩盖一部分。
试验数: 1格 x 30种子 x 3档成本(同交易集重算) + 随机30种子对照;
  不选新带, 参数搜索=0, 阈值扫描=0。W4维持降级观察 (2394偶半3/5), 不报过线。
数据 cache_full5_v2 + bs_aligned_v2 sha256断言同2394。纸面, 不动真钱。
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
ISST = bs["isST"].astype(bool); T, N = C.shape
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
log("TRIALS 1cell x30seeds x3costs(same_trades) + rand30seeds param_search=0 new_band=0 threshold_scan=0 bucket_def=pre-registered(eqw_hold_sign, vol20_vs_2021-23_median)")
log("DECOMP pre-registered Shapley: lnT=N*m dlnT=dN*(mA+mB)/2 + dm*(NA+NB)/2; event S=n*mu same form")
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
        events.append((en, int(yrs[en]), float(C[x, i]/O[en, i]-1), eqw_hold, float(vol20[en-1]), int(x)))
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

# ---------- 段对照 + 分解 ----------
def period(lo, hi, label):
    ev = stat_r([r for _, yy, r, *_ in events if lo <= yy <= hi])
    sel_trades = [t for r in runs[0.005] for t in r["trades"] if lo <= t["yr"] <= hi]
    sel = stat_r([t["r"] for t in sel_trades])
    nsel = [sum(1 for t in r["trades"] if lo <= t["yr"] <= hi) for r in runs[0.005]]
    fu = {k: sum(funnel[y][k] for y in YEARS if lo <= y <= hi) for k in funnel[2021]}
    fac = {str(c): seg_factor(runs[c], lo, hi)[0] for c in COSTS}
    logfac_pool = float(np.mean([np.log(1+t["f"]*(t["r"]-0.005)) for t in sel_trades]))
    p = dict(label=label, lo=lo, hi=hi, funnel=fu, band_rate=fu["E"]/fu["D"], event=ev,
             selected_pooled=sel, sel_med=float(np.median(nsel)),
             sel_min=int(min(nsel)), sel_max=int(max(nsel)), factor=fac,
             logfac_pool_mean=logfac_pool)
    log(f"PERIOD {label} LU={fu['A']} precand={fu['D']} band={fu['E']} band_rate={fu['E']/fu['D']:.4%} "
        f"sig_days={fu['sig_days']} sel_med={p['sel_med']:.0f} ev_gross_mean={ev['gross_mean']:+.4f} "
        f"ev_gross_med={ev['gross_med']:+.4f} ev_win={ev['win']:.4f} ev_net05_mean={ev['net05_mean']:+.4f} "
        f"ev_t_vs_cost={ev['t_vs_cost']:+.3f} sel_gross_mean={sel['gross_mean']:+.4f} sel_gross_med={sel['gross_med']:+.4f} "
        f"sel_win={sel['win']:.4f} sel_net05_mean={sel['net05_mean']:+.4f} logfac_pool_mean={logfac_pool:+.5f} "
        f"factor025={fac['0.0025']:.4f} factor05={fac['0.005']:.4f} factor10={fac['0.01']:.4f}")
    return p

PA = period(2021, 2023, "2021-23")
PB = period(2024, 2026, "2024-26")
P2425 = period(2024, 2025, "2024-25")
P26 = period(2026, 2026, "2026")
PALL = period(2021, 2026, "2021-26")

def shapley(nA, mA, nB, mB):
    vol = (nB-nA)*(mA+mB)/2; price = (mB-mA)*(nA+nB)/2
    return vol, price, vol+price

def decomp(label, NA, lnTA, nA_ev, muA, sdA, takeA, NB, lnTB, nB_ev, muB, sdB, takeB):
    mA, mB = lnTA/NA, lnTB/NB
    vol, price, tot_d = shapley(NA, mA, NB, mB)
    evol, eprice, etot = shapley(nA_ev, muA, nB_ev, muB)
    svol, sprice, stot = shapley(sdA, takeA, sdB, takeB)
    log(f"DECOMP {label} selected_log: NA={NA:.1f} mA={mA:+.5f} lnTA={lnTA:+.4f} NB={NB:.1f} mB={mB:+.5f} lnTB={lnTB:+.4f} "
        f"dlnT={tot_d:+.4f} vol_leg={vol:+.4f} price_leg={price:+.4f} "
        f"vol_share_of_abs={abs(vol)/(abs(vol)+abs(price)):.4f} price_share_of_abs={abs(price)/(abs(vol)+abs(price)):.4f}")
    log(f"DECOMP {label} event_net_sum: nA={nA_ev:.1f} muA={muA:+.4f} SA={nA_ev*muA:+.4f} nB={nB_ev:.1f} muB={muB:+.4f} SB={nB_ev*muB:+.4f} "
        f"dS={etot:+.4f} vol_leg={evol:+.4f} price_leg={eprice:+.4f}")
    log(f"DECOMP {label} sel_volume_upstream: sigdaysA={sdA:.1f} takeA={takeA:.4f} sigdaysB={sdB:.1f} takeB={takeB:.4f} "
        f"dN={stot:+.2f} sigday_leg={svol:+.2f} take_leg={sprice:+.2f}")
    return dict(label=label, NA=NA, mA=mA, lnTA=lnTA, NB=NB, mB=mB, lnTB=lnTB,
                dlnT=tot_d, vol_leg=vol, price_leg=price,
                event=dict(nA=nA_ev, muA=muA, nB=nB_ev, muB=muB, dS=etot, vol_leg=evol, price_leg=eprice),
                upstream=dict(sdA=sdA, takeA=takeA, sdB=sdB, takeB=takeB, dN=stot, sigday_leg=svol, take_leg=sprice))

takeA = PA["sel_med"]/PA["funnel"]["sig_days"]; takeB = PB["sel_med"]/PB["funnel"]["sig_days"]
take26 = P26["sel_med"]/P26["funnel"]["sig_days"]
D1 = decomp("2024-26_vs_2021-23",
            PA["sel_med"], np.log(PA["factor"]["0.005"]), PA["event"]["n"], PA["event"]["net05_mean"],
            PA["funnel"]["sig_days"], takeA,
            PB["sel_med"], np.log(PB["factor"]["0.005"]), PB["event"]["n"], PB["event"]["net05_mean"],
            PB["funnel"]["sig_days"], takeB)
D2 = decomp("2026_vs_2021-23_annualavg",
            PA["sel_med"]/3, np.log(PA["factor"]["0.005"])/3, PA["event"]["n"]/3, PA["event"]["net05_mean"],
            PA["funnel"]["sig_days"]/3, takeA,
            P26["sel_med"], np.log(P26["factor"]["0.005"]), P26["event"]["n"], P26["event"]["net05_mean"],
            P26["funnel"]["sig_days"], take26)
# 反事实: B量 x A边际 / A量 x B边际 (对数终值)
for lab, nn, mm in (("B量xA边际", D1["NB"], D1["mA"]), ("A量xB边际", D1["NA"], D1["mB"]),
                    ("2026量xA边际", D2["NB"], D2["mA"]), ("A年均量x2026边际", D2["NA"], D2["mB"])):
    log(f"COUNTERFACTUAL {lab} lnT={nn*mm:+.4f} factor={np.exp(nn*mm):.4f} (N={nn:.1f} m={mm:+.5f})")

# ---------- 2413 环境分解 ----------
evA = [e for e in events if e[1] <= 2023]; evB = [e for e in events if e[1] >= 2024]
def bucket_key(e, kind):
    if kind == "updown": return "up" if e[3] >= 0 else "down"
    if kind == "vol": return "hivol" if e[4] > vol_thr else "lovol"
    return ("up" if e[3] >= 0 else "down") + "_" + ("hivol" if e[4] > vol_thr else "lovol")
ENV = {}
for kind, keys in (("updown", ["up", "down"]), ("vol", ["lovol", "hivol"]),
                   ("cross", ["up_lovol", "up_hivol", "down_lovol", "down_hivol"])):
    cells = {}
    for lab, evs in (("A2021-23", evA), ("B2024-26", evB)):
        for k in keys:
            sub = [e for e in evs if bucket_key(e, kind) == k]
            st = stat_r([e[2] for e in sub])
            cells[(lab, k)] = dict(share=len(sub)/len(evs), eqw_hold_mean=float(np.mean([e[3] for e in sub])) if sub else float("nan"),
                                   vol20_mean=float(np.mean([e[4] for e in sub])) if sub else float("nan"), **st)
            log(f"ENV {kind} {lab} {k} n={st.get('n',0)} share={len(sub)/len(evs):.4f} "
                f"gross_mean={st.get('gross_mean',float('nan')):+.4f} gross_med={st.get('gross_med',float('nan')):+.4f} "
                f"net05_mean={st.get('net05_mean',float('nan')):+.4f} win={st.get('win',float('nan')):.4f} "
                f"t_vs_cost={st.get('t_vs_cost',float('nan')):+.3f} eqw_hold_mean={cells[(lab,k)]['eqw_hold_mean']:+.4f} vol20_mean={cells[(lab,k)]['vol20_mean']:.5f}")
    muA = np.mean([e[2] for e in evA]) - 0.005; muB = np.mean([e[2] for e in evB]) - 0.005
    comp = sum((cells[("B2024-26",k)]["share"]-cells[("A2021-23",k)]["share"]) *
               (cells[("A2021-23",k)]["net05_mean"]+cells[("B2024-26",k)]["net05_mean"])/2 for k in keys)
    within = sum((cells[("B2024-26",k)]["net05_mean"]-cells[("A2021-23",k)]["net05_mean"]) *
                 (cells[("A2021-23",k)]["share"]+cells[("B2024-26",k)]["share"])/2 for k in keys)
    cf_Bshare_Amean = sum(cells[("B2024-26",k)]["share"]*cells[("A2021-23",k)]["net05_mean"] for k in keys)
    cf_Ashare_Bmean = sum(cells[("A2021-23",k)]["share"]*cells[("B2024-26",k)]["net05_mean"] for k in keys)
    log(f"ENV_DECOMP {kind} muA_net05={muA:+.4f} muB_net05={muB:+.4f} dmu={muB-muA:+.4f} "
        f"composition_leg={comp:+.4f} within_leg={within:+.4f} sum={comp+within:+.4f} "
        f"comp_share_of_dmu={comp/(muB-muA):.4f} within_share_of_dmu={within/(muB-muA):.4f} "
        f"counterfactual_Bshare_x_Ameans={cf_Bshare_Amean:+.4f} counterfactual_Ashare_x_Bmeans={cf_Ashare_Bmean:+.4f}")
    ENV[kind] = dict(cells={f"{a}|{k}": v for (a, k), v in cells.items()}, muA=float(muA), muB=float(muB),
                     dmu=float(muB-muA), composition_leg=float(comp), within_leg=float(within),
                     cf_Bshare_Amean=float(cf_Bshare_Amean), cf_Ashare_Bmean=float(cf_Ashare_Bmean))
# 环境本身: 事件层 vs 全部交易日
for lab, evs, lo, hi in (("A2021-23", evA, 2021, 2023), ("B2024-26", evB, 2024, 2026),
                         ("2026", [e for e in events if e[1] == 2026], 2026, 2026)):
    days_idx = [t for t in range(s0+1, e0) if lo <= yrs[t] <= hi]
    log(f"ENV_DIST {lab} ev_n={len(evs)} ev_eqw_hold_mean={np.mean([e[3] for e in evs]):+.4f} "
        f"ev_eqw_hold_med={np.median([e[3] for e in evs]):+.4f} ev_up_share={np.mean([e[3]>=0 for e in evs]):.4f} "
        f"ev_vol20_med={np.median([e[4] for e in evs]):.5f} ev_hivol_share={np.mean([e[4]>vol_thr for e in evs]):.4f} "
        f"alldays_n={len(days_idx)} alldays_mret_mean={mret_pre[days_idx].mean():+.5f} "
        f"alldays_up_share={np.mean(mret_pre[days_idx]>=0):.4f} alldays_vol20_med={np.nanmedian(vol20[days_idx]):.5f} "
        f"alldays_hivol_share={np.nanmean(vol20[days_idx]>vol_thr):.4f}")
for y in YEARS:
    evs = [e for e in events if e[1] == y]
    log(f"ENV_YEAR {y} n={len(evs)} net05_mean={np.mean([e[2] for e in evs])-0.005:+.4f} "
        f"eqw_hold_mean={np.mean([e[3] for e in evs]):+.4f} up_share={np.mean([e[3]>=0 for e in evs]):.4f} "
        f"hivol_share={np.mean([e[4]>vol_thr for e in evs]):.4f} vol20_med={np.median([e[4] for e in evs]):.5f}")
# 辅助回归: net ~ 1 + B + eqw_hold (+vol20), 按en聚类SE
def ols_cluster(X, yv, groups, names):
    XtX_inv = np.linalg.inv(X.T @ X); beta = XtX_inv @ X.T @ yv; u = yv - X @ beta
    meat = np.zeros((X.shape[1], X.shape[1]))
    for g in np.unique(groups):
        m = groups == g; sc = X[m].T @ u[m]; meat += np.outer(sc, sc)
    G = len(np.unique(groups)); n, k = X.shape
    cov = XtX_inv @ meat @ XtX_inv * (G/(G-1)) * ((n-1)/(n-k))
    se = np.sqrt(np.diag(cov))
    for nm, b, s_ in zip(names, beta, se):
        log(f"REG coef {nm}={b:+.5f} cluster_se={s_:.5f} t={b/s_:+.3f}")
    return beta, se
yv = np.array([e[2]-0.005 for e in events]); B_d = np.array([1.0 if e[1] >= 2024 else 0.0 for e in events])
eh = np.array([e[3] for e in events]); v20 = np.array([e[4] for e in events]); grp = np.array([e[0] for e in events])
log(f"REG raw_dmu_B_minus_A={yv[B_d==1].mean()-yv[B_d==0].mean():+.5f} n={len(yv)} clusters_en={len(np.unique(grp))}")
log("REG model1 net05 ~ 1 + B + eqw_hold")
b1, s1 = ols_cluster(np.column_stack([np.ones(len(yv)), B_d, eh]), yv, grp, ["const", "B2024-26", "eqw_hold"])
log("REG model2 net05 ~ 1 + B + eqw_hold + vol20")
b2, s2 = ols_cluster(np.column_stack([np.ones(len(yv)), B_d, eh, v20]), yv, grp, ["const", "B2024-26", "eqw_hold", "vol20"])
ENV["regression"] = dict(raw_dmu=float(yv[B_d==1].mean()-yv[B_d==0].mean()),
                         model1_B=float(b1[1]), model1_B_se=float(s1[1]), model1_eqw=float(b1[2]),
                         model2_B=float(b2[1]), model2_B_se=float(s2[1]), model2_eqw=float(b2[2]), model2_vol20=float(b2[3]),
                         vol_thr=vol_thr)

log("ROLLING_OOS 未核实（本项未做; 2380滚动OOS拼接1.4795为既有记录）")
log("DONE")

results = dict(task="2413 W4边际消失环境分解 (不选新带不改规则, 参数搜索=0)", env=ENV,
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), nweeks=len(GROUPS), eqw_terminal=eqw_term,
               eqw_years={str(y): eqw_years[y] for y in YEARS},
               summary=summary,
               yearly={str(y): yearly[y] for y in YEARS},
               periods={p["label"]: p for p in (PA, PB, P2425, P26, PALL)},
               decomp=[D1, D2],
               acceptance="0.5% med 3.7996 reproduced",
               rolling_oos="未核实（本项未做）")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
