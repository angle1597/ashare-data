#!/usr/bin/env python3
"""2486 确定性合并实际换手估算: 由两袖持仓变化估日再平衡换手率分布奇偶,
与2479平衡摩擦0.0285%/日(0.5%成本共同平衡点)对照。只估算不升级。

事前写定口径(假设明标, 执行口径未核实):
- 复用2462确定性合并引擎: 冷门确定性单路径(amt_raw升序8槽持10日) x
  W4 seed0..29, 50/50日再平衡(合并日收益=0.5冷门+0.5W4), 代码末位奇偶分半,
  成本三档0.25/0.5/1%(袖内引擎每笔退出时一次扣除, 同2462/2479)。
- 主估(袖间漂移转移, 增量口径): 每日收盘把两袖拉回50/50需转移的单向比例
  tau = |w_cold-0.5| = 0.25*|r_cold-r_w4|/(1+r_merge), 占合并净值;
  卖出额=买入额=tau, 双边毛换手=2*tau。此为2479额外摩擦f对应的增量换手
  (袖内入场/离场成本已在袖净值内扣除, 不重复计)。
- 摩擦翻译两读(费率定义未核实, 并列不选边):
  (a) 往返读: 成本档C=一笔往返总费率(与引擎退出一次扣C一致), 每腿C/2,
      f_t = tau_t*C;
  (b) 单边读: 成本档C=单边费率(每腿C), f_t = 2*tau_t*C。
  等效恒定摩擦 f_eq = 1-(prod_t(1-f_t))^(1/1431), 与2479各半平衡点
  f_be(奇0.0453/0.0318/0.0048, 偶0.0402/0.0285/0.0052 %/日, 三档成本)
  及共同平衡点(0.0402/0.0285/0.0048%/日)对照。滑点/冲击未含, 未核实。
- 持仓层(防重复计/净额对照, 0.5%成本): 记录两袖每日收盘持仓权重(股票+现金),
  合并目标权重=0.5冷门+0.5W4; 单向持仓换手=0.5*sum|目标-昨收漂移权重|。
  分解: 合并总换手 vs 0.5冷门内部+0.5W4内部(已计成本部分) vs 增量净额差。
  入场开盘/离场收盘以收盘权重近似成交额, 时点近似明标。
- 执行口径未核实: T+1(当日买入冷门股不可卖)、整手、停牌/涨跌停、现金缓冲
  净额、W4单票不可部分调仓、amt最低端滑点, 均未实测; tau是会计转移量
  上界式估算(假设转移全额成交), 不是可执行证明。不重判五线, 正式过线=0。
- 试验数见TRIALS行; 参数/权重/阈值/排序搜索=0。纸面估算不动真钱不下单。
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
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS odd/even: cold_det_1path(3costs parallel, holdings recorded) + W4_30seedsx3costs "
    "+ tau_sleeve_2halvesx3costsx30seeds + f_est_2readings(roundtrip/oneside)x2halvesx3costs "
    "+ holdings_layer_2halvesx30seeds(cost0.5%) ; param_search=0 weight_search=0 "
    "threshold_scan=0 other_sorts=0 split_method=code_last_digit_only")
log("NOTE 只估算不升级; tau=会计转移量假设全额成交, 执行口径(T+1/整手/停牌涨跌停/现金净额/滑点)未核实; 正式过线=0; 滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

# ---------- 冷门(2462引擎 + 持仓记录) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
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
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold_det(cands_, a, b, K=8, Hd=10):
    """2462确定性引擎逐字 + 每日收盘持仓权重记录(0.5%成本列, 股票dict+现金权重)。"""
    nc = len(COSTS); ci = COSTS.index(0.005)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; holds = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
        nav = v[:, ci].sum(); hw = {}; cash = 0.0
        for j in range(K):
            if hold[j] >= 0: hw[hold[j]] = hw.get(hold[j], 0.0) + v[j, ci]/nav
            else: cash += v[j, ci]/nav
        holds.append((hw, cash))
    return eq, dict(ntr=ntr, nent=nent), holds

# ---------- W4(2462引擎 + 持仓记录) ----------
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

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30)):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en])))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        holds = []
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            hw = {}; cash = 1.0
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    pos = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                    eq[tt-a] = pos
                    wstock = base*z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]/pos
                    hw = {z["i"]: float(wstock)}; cash = 1.0-float(wstock)
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
            holds.append((hw, cash))
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
                         holds=holds,
                         n_open_end=int(sum(1 for z in taken if not z["realized"]))))
    return runs

# ---------- 统计工具 ----------
dts = days[s0:e0+1]
def wk_groups_for(a, b):
    dd = days[a:b+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_for(s0, e0)
def weekly_curves(curves, groups=GROUPS):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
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
def dist(x):
    x = np.asarray(x, float)
    return dict(mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                p99=float(np.percentile(x, 99)), max=float(x.max()),
                frac_pos=float((x > 1e-12).mean()))

# 2479各半/共同平衡点(%/日, 原样引用, 本项assert合并中位复现后使用)
FBE_HALF_PCT = {("odd", 0.0025): 0.0453, ("odd", 0.005): 0.0318, ("odd", 0.01): 0.0048,
                ("even", 0.0025): 0.0402, ("even", 0.005): 0.0285, ("even", 0.01): 0.0052}
FBE_COMMON_PCT = {0.0025: 0.0402, 0.005: 0.0285, 0.01: 0.0048}
# 2462合并中位/确定性冷门终值/等权 基线
EXP_MERGE_MED = {("odd", 0.0025): 2.5947, ("odd", 0.005): 2.1381, ("odd", 0.01): 1.4534,
                 ("even", 0.0025): 2.4325, ("even", 0.005): 2.0583, ("even", 0.01): 1.4745}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

results = dict(task="2486 确定性合并实际换手估算(两袖持仓变化->日再平衡换手分布奇偶, 对照2479平衡摩擦)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND),
               costs=list(COSTS), nweeks=len(GROUPS),
               tau_definition="tau=0.25*|r_cold-r_w4|/(1+r_merge) 单向转移/合并净值; 双边毛=2tau",
               fee_readings="roundtrip: f=tau*C; oneside: f=2*tau*C; 费率定义未核实并列",
               execution="未核实(T+1/整手/停牌涨跌停/现金净额/滑点未实测, tau假设全额成交)",
               trials="odd/even cold_det 1path(3costs) + W4 30seedsx3costs + tau 2halvesx3costsx30seeds "
                      "+ f_est 2readingsx2halvesx3costs + holdings 2halvesx30seeds@0.5%; "
                      "param/weight/threshold/other-sort search=0",
               rolling_oos="未核实（本项未做滚动样本外）",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               fbe_half_pct={f"{u}_{c}": v for (u, c), v in FBE_HALF_PCT.items()},
               fbe_common_pct={str(c): v for c, v in FBE_COMMON_PCT.items()},
               universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_eq, det_st, cold_holds = run_cold_det(cands, s0, e0)
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    log(f"SELECTED {uname} cold_det_trades={det_st['ntr']} cold_det_entries={det_st['nent']} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f}")
    urec = dict(univ_main=int((main&pm).sum()),
                cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                merged={}, tau={}, f_est={}, holdings={})
    for ci_, c in enumerate(COSTS):
        cold_cur = det_eq[:, ci_]
        w4_cur = np.array([r["curve"] for r in w4_runs[c]])
        r_cold = daily_ret(cold_cur[None, :])[0]
        r_w4 = daily_ret(w4_cur)
        r_merge = 0.5*r_cold[None, :] + 0.5*r_w4
        merged = np.cumprod(1+r_merge, axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly_curves(merged); w_eqw = weekly_curves(EQW[uname]["curve"])[0]
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(merged))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(merged))]
        segs, yrs_out = seg_year_curve(merged)
        mrec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                    p90=float(np.percentile(fin, 90)),
                    mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                    segs=segs, yrs=yrs_out,
                    wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                    eqw_terminal=EQW[uname]["terminal"],
                    ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                    det_cold_terminal=float(cold_cur[-1]))
        urec["merged"][str(c)] = mrec
        log(f"MERGED_DET50 {uname} cost={c} med={mrec['med']:.4f} p10={mrec['p10']:.4f} "
            f"p90={mrec['p90']:.4f} mdd_med={mrec['mdd_med']:.4f} mdd_worst={mrec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={mrec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={mrec['wk_t_vsEQW_med']:.3f} "
            f"eqw={mrec['eqw_terminal']:.4f} ratio_vs_eqw={mrec['ratio_vs_eqw']:.4f} "
            f"det_cold_terminal={mrec['det_cold_terminal']:.4f}")
        assert round(mrec["med"], 4) == EXP_MERGE_MED[(uname, c)], f"2462 merge med mismatch {uname} {c} STOP"
        # --- 袖间漂移转移 tau (30种子 x 1431日) ---
        tau = 0.25*np.abs(r_cold[None, :] - r_w4)/(1.0+r_merge)
        pooled = tau.ravel(); seed_mean = tau.mean(1)
        trec = dist(pooled)
        trec.update(seed_mean_med=float(np.median(seed_mean)),
                    seed_mean_p10=float(np.percentile(seed_mean, 10)),
                    seed_mean_p90=float(np.percentile(seed_mean, 90)),
                    gross_mean=float(2*pooled.mean()),
                    ann_oneway_250=float(pooled.mean()*250),
                    frac_gt_0p5pct=float((pooled > 0.005).mean()),
                    frac_gt_1pct=float((pooled > 0.01).mean()),
                    frac_gt_2pct=float((pooled > 0.02).mean()),
                    cold_over_frac=float((r_cold[None, :] > r_w4).mean()))
        urec["tau"][str(c)] = trec
        log(f"TAU_SLEEVE {uname} cost={c} mean={trec['mean']*100:.4f}%/day med={trec['med']*100:.4f}% "
            f"p10={trec['p10']*100:.4f}% p90={trec['p90']*100:.4f}% p99={trec['p99']*100:.4f}% "
            f"max={trec['max']*100:.4f}% seed_mean_med={trec['seed_mean_med']*100:.4f}% "
            f"seed_mean_p10={trec['seed_mean_p10']*100:.4f}% seed_mean_p90={trec['seed_mean_p90']*100:.4f}% "
            f"gross_mean={trec['gross_mean']*100:.4f}%/day ann_oneway250={trec['ann_oneway_250']:.4f} "
            f"frac_pos={trec['frac_pos']:.4f} frac_gt0.5pct={trec['frac_gt_0p5pct']:.4f} "
            f"frac_gt1pct={trec['frac_gt_1pct']:.4f} frac_gt2pct={trec['frac_gt_2pct']:.4f} "
            f"cold_over_frac={trec['cold_over_frac']:.4f}")
        if c == 0.005:
            yr_tau = {}
            for y in range(2021, 2027):
                idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
                yr_tau[str(y)] = float(tau[:, idx].mean())
            urec["tau_year_mean_05"] = yr_tau
            log(f"TAU_YEAR {uname} cost=0.005 " +
                " ".join(f"{y}={yr_tau[str(y)]*100:.4f}%/day" for y in range(2021, 2027)))
            # W4持仓日 vs 空仓日 tau
            active = np.array([[len(w4_runs[0.005][k]["holds"][i][0]) > 0
                                for i in range(ND)] for k in range(30)])
            urec["tau_w4active_05"] = dict(
                active_frac=float(active.mean()),
                tau_mean_active=float(tau[active].mean()),
                tau_mean_inactive=float(tau[~active].mean()))
            log(f"TAU_W4ACTIVE {uname} cost=0.005 active_frac={active.mean():.4f} "
                f"tau_mean_active={tau[active].mean()*100:.4f}%/day "
                f"tau_mean_inactive={tau[~active].mean()*100:.4f}%/day")
        # --- 摩擦翻译两读 vs 2479平衡点 ---
        fbe = FBE_HALF_PCT[(uname, c)]/100.0
        frec = {}
        for reading, mult in (("roundtrip", 1.0), ("oneside", 2.0)):
            f_t = mult*tau*c
            f_eq = 1.0-np.prod(1.0-f_t, axis=1)**(1.0/ND)
            term_factor = np.prod(1.0-f_t, axis=1)
            frec[reading] = dict(
                f_eq_med_pct=float(np.median(f_eq)*100),
                f_eq_p10_pct=float(np.percentile(f_eq, 10)*100),
                f_eq_p90_pct=float(np.percentile(f_eq, 90)*100),
                f_mean_pct=float(f_t.mean()*100),
                term_factor_med=float(np.median(term_factor)),
                fbe_half_pct=FBE_HALF_PCT[(uname, c)],
                ratio_feq_med_to_fbe=float(np.median(f_eq)/fbe),
                below_fbe=bool(np.median(f_eq) < fbe))
            log(f"F_EST {uname} cost={c} reading={reading} f_eq_med={np.median(f_eq)*100:.4f}%/day "
                f"({np.median(f_eq)*10000:.2f}bp/day) f_eq_p10={np.percentile(f_eq,10)*100:.4f}% "
                f"f_eq_p90={np.percentile(f_eq,90)*100:.4f}% f_mean={f_t.mean()*100:.4f}%/day "
                f"term_factor_med={np.median(term_factor):.4f} fbe_half={FBE_HALF_PCT[(uname,c)]:.4f}%/day "
                f"ratio={np.median(f_eq)/fbe:.4f} below_fbe={np.median(f_eq) < fbe}")
        # 均值近似隐含费率上限: f_be = tau_mean*C* (往返) / =2*tau_mean*s* (单边)
        frec["implied_max_roundtrip_pct"] = float(fbe/pooled.mean()*100)
        frec["implied_max_oneside_pct"] = float(fbe/(2*pooled.mean())*100)
        log(f"IMPLIED {uname} cost={c} fbe_half={FBE_HALF_PCT[(uname,c)]:.4f}%/day "
            f"tau_mean={pooled.mean()*100:.4f}%/day implied_max_roundtrip={fbe/pooled.mean()*100:.4f}% "
            f"implied_max_oneside={fbe/(2*pooled.mean())*100:.4f}% (均值近似)")
        urec["f_est"][str(c)] = frec
    assert round(urec["merged"]["0.005"]["det_cold_terminal"], 4) == EXP_DET_COLD05[uname], "2406 det cold mismatch STOP"
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
    log(f"BASELINE {uname} merge_med_0.5%={urec['merged']['0.005']['med']:.4f} target2462={EXP_MERGE_MED[(uname,0.005)]} "
        f"det_cold_0.5%={urec['merged']['0.005']['det_cold_terminal']:.4f} target2406={EXP_DET_COLD05[uname]} "
        f"eqw={EQW[uname]['terminal']:.4f} target={EXP_EQW[uname]} fbe_half_0.5%={FBE_HALF_PCT[(uname,0.005)]:.4f}%/day(2479)")

    # ---------- 持仓层分解 (0.5%成本) ----------
    # 股票日收益(收盘漂移): P比-1, 现金0; 首日无昨收持仓, 从第2日计
    def drift_weights(prev_hw, prev_cash, t):
        g = {i: w*(P[t, i]/P[t-1, i]) for i, w in prev_hw.items()}
        tot = sum(g.values()) + prev_cash
        return {i: w/tot for i, w in g.items()}, prev_cash/tot
    def oneway(hw_t, cash_t, hw_d, cash_d):
        keys = set(hw_t) | set(hw_d)
        return 0.5*(sum(abs(hw_t.get(i, 0.0)-hw_d.get(i, 0.0)) for i in keys)
                    + abs(cash_t-cash_d))
    cold_tau_int = np.zeros(ND)
    for i in range(1, ND):
        t = s0+i
        dhw, dcash = drift_weights(*cold_holds[i-1], t)
        cold_tau_int[i] = oneway(*cold_holds[i], dhw, dcash)
    tau_hold = np.zeros((30, ND)); tau_w4_int = np.zeros((30, ND))
    overlap = np.zeros((30, ND), bool)
    for k in range(30):
        wh = w4_runs[0.005][k]["holds"]
        for i in range(1, ND):
            t = s0+i
            dhw_w, dcash_w = drift_weights(*wh[i-1], t)
            tau_w4_int[k, i] = oneway(*wh[i], dhw_w, dcash_w)
            chw, ccash = cold_holds[i]; wwh, wcash = wh[i]
            mhw = {j: 0.5*chw.get(j, 0.0)+0.5*wwh.get(j, 0.0)
                   for j in set(chw) | set(wwh)}
            mcash = 0.5*ccash+0.5*wcash
            pchw, pccash = cold_holds[i-1]; pwwh, pwcash = wh[i-1]
            pmhw = {j: 0.5*pchw.get(j, 0.0)+0.5*pwwh.get(j, 0.0)
                    for j in set(pchw) | set(pwwh)}
            dmhw, dmcash = drift_weights(pmhw, 0.5*pccash+0.5*pwcash, t)
            tau_hold[k, i] = oneway(mhw, mcash, dmhw, dmcash)
            overlap[k, i] = len(set(chw) & set(wwh)) > 0
    incr_net = tau_hold[:, 1:] - 0.5*cold_tau_int[None, 1:] - 0.5*tau_w4_int[:, 1:]
    cold_cash = np.array([h[1] for h in cold_holds])
    w4_cash = np.array([[h[1] for h in w4_runs[0.005][k]["holds"]] for k in range(30)])
    hrec = dict(
        tau_hold_total=dist(tau_hold[:, 1:].ravel()),
        tau_cold_internal=dist(cold_tau_int[1:]),
        tau_w4_internal=dist(tau_w4_int[:, 1:].ravel()),
        internal_scaled_mean=float(0.5*cold_tau_int[1:].mean()+0.5*tau_w4_int[:, 1:].mean()),
        incr_net=dist(incr_net.ravel()),
        incr_net_seed_mean_med=float(np.median(incr_net.mean(1))),
        cold_cash_mean=float(cold_cash.mean()), cold_cash_med=float(np.median(cold_cash)),
        w4_cash_mean=float(w4_cash.mean()), w4_cash_med=float(np.median(w4_cash)),
        merged_cash_mean=float(0.5*cold_cash.mean()+0.5*w4_cash.mean()),
        overlap_frac=float(overlap[:, 1:].mean()),
        ndays_hold=int(ND-1))
    urec["holdings"] = hrec
    log(f"HOLDINGS {uname} cost=0.005 ndays={ND-1} "
        f"tau_hold_total_mean={hrec['tau_hold_total']['mean']*100:.4f}%/day "
        f"med={hrec['tau_hold_total']['med']*100:.4f}% p90={hrec['tau_hold_total']['p90']*100:.4f}% "
        f"tau_cold_internal_mean={hrec['tau_cold_internal']['mean']*100:.4f}%/day "
        f"med={hrec['tau_cold_internal']['med']*100:.4f}% "
        f"tau_w4_internal_mean={hrec['tau_w4_internal']['mean']*100:.4f}%/day "
        f"med={hrec['tau_w4_internal']['med']*100:.4f}% "
        f"internal_scaled_mean={hrec['internal_scaled_mean']*100:.4f}%/day "
        f"incr_net_mean={hrec['incr_net']['mean']*100:.4f}%/day "
        f"med={hrec['incr_net']['med']*100:.4f}% p10={hrec['incr_net']['p10']*100:.4f}% "
        f"p90={hrec['incr_net']['p90']*100:.4f}% seed_mean_med={hrec['incr_net_seed_mean_med']*100:.4f}%/day")
    incr_pos_mean=float(np.maximum(incr_net,0).mean())
    hrec["incr_pos_mean"]=incr_pos_mean
    # 敏感度: 袖内往返成本若比假设档高delta, 额外日拖累≈internal_scaled_mean*delta/2
    # (每往返两腿单向换手合计=2x仓位); delta_max=2*f_be/internal_scaled_mean
    fbe05=FBE_HALF_PCT[(uname,0.005)]/100.0
    delta_max=2*fbe05/hrec["internal_scaled_mean"]
    hrec["internal_delta_max_roundtrip_pct"]=float(delta_max*100)
    log(f"SENSITIVITY {uname} cost=0.005 incr_pos_mean={incr_pos_mean*100:.4f}%/day "
        f"internal_scaled_mean={hrec['internal_scaled_mean']*100:.4f}%/day fbe_half={FBE_HALF_PCT[(uname,0.005)]:.4f}%/day "
        f"internal_delta_max_roundtrip={delta_max*100:.4f}% (袖内往返成本超假设档此数即吃掉平衡余量, 均值近似)")
    log(f"CASH {uname} cost=0.005 cold_cash_mean={cold_cash.mean()*100:.2f}% med={np.median(cold_cash)*100:.2f}% "
        f"w4_cash_mean={w4_cash.mean()*100:.2f}% med={np.median(w4_cash)*100:.2f}% "
        f"merged_cash_mean={hrec['merged_cash_mean']*100:.2f}% overlap_frac={hrec['overlap_frac']:.4f}")
    results["universes"][uname] = urec

# 共同对照(0.5%主判): 两半f_eq中位 vs 共同平衡点0.0285%/日
for c in COSTS:
    for reading in ("roundtrip", "oneside"):
        fo = results["universes"]["odd"]["f_est"][str(c)][reading]["f_eq_med_pct"]
        fe = results["universes"]["even"]["f_est"][str(c)][reading]["f_eq_med_pct"]
        log(f"COMMON_CMP cost={c} reading={reading} f_eq_med_odd={fo:.4f}%/day even={fe:.4f}%/day "
            f"max={max(fo,fe):.4f}%/day fbe_common2479={FBE_COMMON_PCT[c]:.4f}%/day "
            f"max_ratio={max(fo,fe)/FBE_COMMON_PCT[c]:.4f} both_below={max(fo,fe) < FBE_COMMON_PCT[c]}")
tau05o=results["universes"]["odd"]["tau"]["0.005"]["mean"]; tau05e=results["universes"]["even"]["tau"]["0.005"]["mean"]
log(f"ILLUSTRATIVE tau_mean_0.5% odd={tau05o*100:.4f}%/day even={tau05e*100:.4f}%/day; "
    f"若合并净值假设2万元(W4单票1万整手口径对应袖净值量级, 未核实)单向转移额奇={tau05o*20000:.1f}元/日 偶={tau05e*20000:.1f}元/日, 低于一手金额量级, 每日精确拉回50/50整手可行性未核实")
log("VERDICT 换手估算与2479平衡摩擦对照见F_EST/COMMON_CMP; 只估算不升级 执行口径未核实 正式过线=0")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
