#!/usr/bin/env python3
"""2550 换手与成本敏感: 实际换手率下1%往返成本终值是否仍>1倍(只压力不升级).

复用2486/2525确定性合并引擎: 冷门det(amt_raw升序8槽持10日单路径) x W4 seed0..29,
50/50日再平衡, 代码末位奇偶分半. 成本四档0/0.25/0.5/1%(0档仅作拖累对账基线),
成本定义与引擎一致=往返总成本, 每笔退出时一次扣除(冷门cap*(g-C), W4 f*(r-C)),
不是单边费率. 选股/日历与成本档无关.
换手两口径并列:
 (a) 持仓单向换手(2486口径, 主): 每日收盘目标权重 vs 昨收漂移权重,
     oneway=0.5*sum|dw|(含现金), 占袖净值; 买入x与卖出x各计x, 一笔往返仓位x
     累计单向约2x. 冷门/W4/合并总/合并内部(0.5冷+0.5W4)/袖间转移tau分别报.
     持仓层在0.5%与1%两档各测(路径依赖小, 并列看敏感性).
 (b) 逐笔名义换手(交叉核对): 买入名义/袖净值(冷门槽资本/昨收净值近似,
     W4整手仓位f)与卖出名义/袖净值逐日加总; 成本基数和=每笔扣费基数/净值之和
     (冷门槽资本/昨收净值, W4 f), 是引擎扣费的直接基数.
年化换手=日均单向*250; 累计单向=日序列和; 往返等效次数=累计单向/2(全净值往返),
另报实际笔数与笔数/年. 年数=1431/250.
拖累对账: 成本档差dc下终值log差实际值 vs 两预测:
 持仓预测=-0.5*累计单向*dc(往返成本C摊到两腿, 每腿C/2);
 名义预测=-成本基数和*dc(合并=0.5冷+0.5W4中位). 残差来源明标(扣费时点/复利/
 中位vs种子/卖出腿含收益/首日换手缺测等), 不调参凑平.
assert: 合并中位三档复现2525/2486(奇2.5947/2.1381/1.4534, 偶2.4325/2.0583/1.4745),
det冷门@0.5%奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691,
2486 tau均值@0.5%奇0.2642%/偶0.2298%, 袖内合并口径奇10.3573%/偶9.3542%/日.
先例对照: 2489/2496/2512成本平衡总成本奇1.0892/偶1.1113%(引用, 本项不重估平衡点).
只压力不升级, 不重判五线, 正式过线=0; 真实成交/滑点/滚动样本外/随机对照未核实.
试验数: 2半x(冷门det1路径+W4 30种子+合并30)x4成本档 + 持仓换手2档; 参数搜索=0.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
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
COSTS = (0.0, 0.0025, 0.005, 0.01)
HOLD_COSTS = (0.005, 0.01)
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
YEARS = ND/250.0
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND} years250={YEARS:.4f}")
log("TRIALS 2halves x (cold_det_1path + W4_30seeds + merged_30) x 4costs(0/0.25/0.5/1%) "
    "+ holdings_turnover_2costs(0.5/1%) + event_notional_turnover; param_search=0 "
    "weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
log("COST_DEF roundtrip_total_cost deducted once at exit: cold cap*(g-C), W4 1+f*(r-C); "
    "NOT one-side rate; selection/calendar cost-invariant")
log("TURNOVER_DEF holdings_oneway=0.5*sum|w_target-w_drifted| incl cash (2486); "
    "ann_oneway=mean_daily*250; cum_oneway=sum; roundtrip_equiv=cum_oneway/2; "
    "event_notional=buy_notional/NAV+sell_notional/NAV per day")
log("NOTE 只压力不升级; 正式过线=0; 真实成交/滑点/执行口径未核实; 滚动样本外未核实; 随机对照未核实")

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
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} (未扣成本)")

# ---------- 冷门(2486引擎 + 持仓/逐笔名义记录) ----------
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
    """2486确定性引擎逐字 + 持仓权重(0.5/1%两档) + 逐笔名义/成本基数记录(四档)."""
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    ent_day = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    holds = {c: [] for c in HOLD_COSTS}
    buy_sum = np.zeros(nc); sell_sum = np.zeros(nc); base_sum = np.zeros(nc)
    event_daily = {c: np.zeros(b-a+1) for c in HOLD_COSTS}
    hold_days = []
    def nav_prev(t, ci):
        return eq[t-1-a, ci] if t > a else 1.0
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; ent_day[j] = t; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        for ci in range(nc):
                            frac = cap[j, ci]/nav_prev(t, ci)
                            buy_sum[ci] += frac
                            if COSTS[ci] in event_daily:
                                event_daily[COSTS[ci]][t-a] += frac
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                g = P[t, i]/ent_adj[j]
                for ci in range(nc):
                    base_sum[ci] += cap[j, ci]/nav_prev(t, ci)
                    sfrac = cap[j, ci]*g/nav_prev(t, ci)
                    sell_sum[ci] += sfrac
                    if COSTS[ci] in event_daily:
                        event_daily[COSTS[ci]][t-a] += sfrac
                hold_days.append(t-ent_day[j])
                cap[j] *= (g-np.array(COSTS)); ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
        for c in HOLD_COSTS:
            ci = COSTS.index(c); nav = v[:, ci].sum(); hw = {}; cash = 0.0
            for j in range(K):
                if hold[j] >= 0: hw[hold[j]] = hw.get(hold[j], 0.0) + v[j, ci]/nav
                else: cash += v[j, ci]/nav
            holds[c].append((hw, cash))
    stats = dict(ntr=ntr, nent=nent, buy_sum=buy_sum, sell_sum=sell_sum,
                 base_sum=base_sum, hold_days=np.array(hold_days, float))
    return eq, stats, holds, event_daily

# ---------- W4(2486引擎 + 持仓记录) ----------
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
        event = np.zeros(b-a+1)
        for z in taken:
            event[z["en"]-a] += z["f"]
            event[min(z["ex"], b)-a] += z["f"]*(1+z["r"])
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
                         holds=holds, event_daily=event,
                         buy_sum=float(sum(z["f"] for z in taken)),
                         sell_sum=float(sum(z["f"]*(1+z["r"]) for z in taken)),
                         base_sum=float(sum(z["f"] for z in taken)),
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
def mdd_of(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return (ext/np.maximum.accumulate(ext, 1)-1).min(1)
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")
def dist(x):
    x = np.asarray(x, float).ravel()
    return dict(mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                p99=float(np.percentile(x, 99)), max=float(x.max()),
                frac_pos=float((x > 1e-12).mean()), cum=float(x.sum()),
                ann_oneway250=float(x.mean()*250))
def drift_weights(prev_hw, prev_cash, t):
    g = {i: w*(P[t, i]/P[t-1, i]) for i, w in prev_hw.items()}
    tot = sum(g.values()) + prev_cash
    return {i: w/tot for i, w in g.items()}, prev_cash/tot
def oneway(hw_t, cash_t, hw_d, cash_d):
    keys = set(hw_t) | set(hw_d)
    return 0.5*(sum(abs(hw_t.get(i, 0.0)-hw_d.get(i, 0.0)) for i in keys)
                + abs(cash_t-cash_d))
def turnover_series(holds):
    out = np.zeros(len(holds))
    for i in range(1, len(holds)):
        dhw, dcash = drift_weights(*holds[i-1], s0+i)
        out[i] = oneway(*holds[i], dhw, dcash)
    return out

EXP_MERGE_MED = {("odd", 0.0025): 2.5947, ("odd", 0.005): 2.1381, ("odd", 0.01): 1.4534,
                 ("even", 0.0025): 2.4325, ("even", 0.005): 2.0583, ("even", 0.01): 1.4745}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
EXP_TAU05_PCT = {"odd": 0.2642, "even": 0.2298}
EXP_INTERNAL05_PCT = {"odd": 10.3573, "even": 9.3542}
EXP_COLD_INT05_PCT = {"odd": 8.1462, "even": 7.7434}
EXP_W4_INT05_PCT = {"odd": 12.5685, "even": 10.9649}
# 先例引用(不重估): 2489/2496/2512 合并成本平衡总成本
BREAKEVEN_COST_REF = {"odd": 0.010892, "even": 0.011113}

results = dict(task="2550 turnover & cost sensitivity: actual turnover by sleeve/parity, "
                    "terminal at 1% roundtrip cost vs 1 and equal-weight, drag reconciliation; "
                    "descriptive stress only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND, years250=YEARS, nweeks=len(GROUPS)),
 costs=list(COSTS), hold_costs=list(HOLD_COSTS),
 cost_definition="roundtrip total cost deducted once at exit (cold cap*(g-C), W4 1+f*(r-C))",
 turnover_definition="holdings oneway=0.5*sum|w_target-w_drifted| incl cash (2486); "
                     "ann=mean_daily*250; roundtrip_equiv=cum_oneway/2; event notional cross-check",
 breakeven_cost_ref_2489_2496_2512=BREAKEVEN_COST_REF,
 trials="2halves x (cold_det1 + W4 30seeds + merged30) x 4costs + holdings turnover 2costs; "
        "param/weight/threshold search=0; split=code_last_digit_only",
 execution="未核实(真实成交/滑点/整手再平衡未实测)",
 rolling_oos="未核实（本项未做滚动样本外）", random_control="未核实（本项未做同期随机对照）",
 formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par); elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} "
        f"cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_eq, det_st, cold_holds, cold_event = run_cold_det(cands, s0, e0)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={int(sum(len(v) for v in sig.values()))} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    w4_trades = np.array([len(r["trades"]) for r in w4_runs[0.005]], float)
    log(f"SELECTED {uname} cold_trades={det_st['ntr']} cold_entries={det_st['nent']} "
        f"cold_hold_days_med={np.median(det_st['hold_days']):.1f} mean={det_st['hold_days'].mean():.4f} "
        f"w4_trades_med={np.median(w4_trades):.0f} p10={np.percentile(w4_trades,10):.1f} "
        f"p90={np.percentile(w4_trades,90):.1f} "
        f"w4_hold_days_med={np.median([z['ex']-z['en'] for r in w4_runs[0.005] for z in r['trades']]):.1f}")
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    urec = dict(univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        cold_trades=int(det_st["ntr"]), cold_entries=int(det_st["nent"]),
        cold_hold_days_med=float(np.median(det_st["hold_days"])),
        cold_hold_days_mean=float(det_st["hold_days"].mean()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=float(np.median(w4_trades)),
        w4_trades_p10=float(np.percentile(w4_trades, 10)),
        w4_trades_p90=float(np.percentile(w4_trades, 90)),
        eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        breakeven_cost_ref=BREAKEVEN_COST_REF[uname],
        by_cost={}, turnover={}, drag={})
    fin_by = {}
    for ci, c in enumerate(COSTS):
        cold_cur = det_eq[:, ci]
        w4_cur = np.array([r["curve"] for r in w4_runs[c]])
        r_cold = daily_ret(cold_cur[None, :])[0]; r_w4 = daily_ret(w4_cur)
        r_merge = 0.5*r_cold[None, :] + 0.5*r_w4
        merged = np.cumprod(1+r_merge, axis=1)
        fin, w4_fin = merged[:, -1], w4_cur[:, -1]
        fin_by[c] = dict(merged=fin, w4=w4_fin, cold=float(cold_cur[-1]),
                         merged_curves=merged)
        mdd_m, mdd_w = mdd_of(merged), mdd_of(w4_cur)
        mdd_c = float(mdd_of(cold_cur)[0])
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(EQW[uname]["curve"][None, :])[0]
        tau = 0.25*np.abs(r_cold[None, :] - r_w4)/(1.0+r_merge)
        rec = dict(cost=c,
            merged=dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                        p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd_m)),
                        mdd_worst=float(mdd_m.min()), segs=segs_m, yearly=yrs_m,
                        wk_t_vs0_medcurve=wk_t(wk_m), wk_t_diff_eqw_medcurve=wk_t(wk_m-wk_e),
                        diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                        ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                        above_1_med=bool(np.median(fin) > 1), above_eqw_med=bool(np.median(fin) > EQW[uname]["terminal"]),
                        frac_seeds_above_1=float((fin > 1).mean()),
                        frac_seeds_above_eqw=float((fin > EQW[uname]["terminal"]).mean())),
            cold=dict(terminal=float(cold_cur[-1]), mdd=mdd_c,
                      diff_vs_eqw=float(cold_cur[-1]-EQW[uname]["terminal"])),
            w4=dict(med=float(np.median(w4_fin)), p10=float(np.percentile(w4_fin, 10)),
                    p90=float(np.percentile(w4_fin, 90)), mdd_med=float(np.median(mdd_w)),
                    mdd_worst=float(mdd_w.min()),
                    diff_vs_eqw=float(np.median(w4_fin)-EQW[uname]["terminal"]),
                    frac_seeds_above_1=float((w4_fin > 1).mean()),
                    frac_seeds_above_eqw=float((w4_fin > EQW[uname]["terminal"]).mean())),
            tau_sleeve=dist(tau))
        urec["by_cost"][str(c)] = rec
        log(f"COST {uname} cost={c:.4f} merged_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
            f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd_m):.4f} mdd_worst={mdd_m.min():.4f} "
            f"cold={cold_cur[-1]:.4f} cold_mdd={mdd_c:.4f} w4_med={np.median(w4_fin):.4f} "
            f"w4_p10={np.percentile(w4_fin,10):.4f} w4_p90={np.percentile(w4_fin,90):.4f} "
            f"w4_mdd_med={np.median(mdd_w):.4f} w4_mdd_worst={mdd_w.min():.4f} "
            f"eqw={EQW[uname]['terminal']:.4f} merged_diff_eqw={np.median(fin)-EQW[uname]['terminal']:+.4f} "
            f"merged_ratio_eqw={np.median(fin)/EQW[uname]['terminal']:.4f} "
            f"merged_above1={int(np.median(fin)>1)} merged_above_eqw={int(np.median(fin)>EQW[uname]['terminal'])} "
            f"seeds_above1={float((fin>1).mean()):.4f} seeds_above_eqw={float((fin>EQW[uname]['terminal']).mean()):.4f} "
            f"seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_m)) +
            f" wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_eqw={wk_t(wk_m-wk_e):.3f} "
            f"tau_mean={tau.mean()*100:.4f}%/day tau_med={np.median(tau)*100:.4f}% tau_p90={np.percentile(tau,90)*100:.4f}%")
        if (uname, c) in EXP_MERGE_MED:
            assert round(float(np.median(fin)), 4) == EXP_MERGE_MED[(uname, c)], \
                f"2525 merge med mismatch {uname} {c} STOP"
            log(f"REPRO_ASSERT {uname} cost={c} merged_med={np.median(fin):.4f} "
                f"expect2525={EXP_MERGE_MED[(uname,c)]} OK")
    assert round(urec["by_cost"]["0.005"]["cold"]["terminal"], 4) == EXP_DET_COLD05[uname]
    assert round(urec["by_cost"]["0.005"]["tau_sleeve"]["mean"]*100, 4) == EXP_TAU05_PCT[uname]
    log(f"REPRO_ASSERT {uname} det_cold_0.5%={urec['by_cost']['0.005']['cold']['terminal']:.4f} "
        f"expect={EXP_DET_COLD05[uname]} eqw={EQW[uname]['terminal']:.4f} expect={EXP_EQW[uname]} "
        f"tau05_mean={urec['by_cost']['0.005']['tau_sleeve']['mean']*100:.4f}%/day "
        f"expect2486={EXP_TAU05_PCT[uname]} OK")

    # ---------- 换手: 持仓层(0.5/1%) + 逐笔名义 ----------
    for c in HOLD_COSTS:
        ci = COSTS.index(c)
        cold_to = turnover_series(cold_holds[c])[1:]
        w4_to = np.array([turnover_series(r["holds"])[1:] for r in w4_runs[c]])
        merged_to = np.zeros_like(w4_to)
        for k in range(30):
            chw_list, wh_list = cold_holds[c], w4_runs[c][k]["holds"]
            mholds = []
            for i in range(ND):
                chw, ccash = chw_list[i]; wwh, wcash = wh_list[i]
                mhw = {j: 0.5*chw.get(j, 0.0)+0.5*wwh.get(j, 0.0) for j in set(chw) | set(wwh)}
                mholds.append((mhw, 0.5*ccash+0.5*wcash))
            merged_to[k] = turnover_series(mholds)[1:]
        internal_scaled = 0.5*cold_to[None, :] + 0.5*w4_to
        incr = merged_to - internal_scaled
        cold_cash = np.array([h[1] for h in cold_holds[c]])
        w4_cash = np.array([[h[1] for h in r["holds"]] for r in w4_runs[c]])
        # 逐笔名义
        cold_ev = cold_event[c]
        w4_ev = np.array([r["event_daily"] for r in w4_runs[c]])
        w4_base = np.array([r["base_sum"] for r in w4_runs[c]])
        w4_buy = np.array([r["buy_sum"] for r in w4_runs[c]])
        w4_sell = np.array([r["sell_sum"] for r in w4_runs[c]])
        trec = dict(
            cold_hold=dist(cold_to), w4_hold=dist(w4_to),
            w4_hold_seed_mean_med=float(np.median(w4_to.mean(1))),
            merged_hold_total=dist(merged_to),
            merged_internal_scaled=dist(internal_scaled),
            merged_internal_seed_mean_med=float(np.median(internal_scaled.mean(1))),
            incr_net=dist(incr),
            cold_event=dist(cold_ev), w4_event=dist(w4_ev),
            cold_buy_sum=float(det_st["buy_sum"][ci]), cold_sell_sum=float(det_st["sell_sum"][ci]),
            cold_base_sum=float(det_st["base_sum"][ci]),
            w4_buy_sum_med=float(np.median(w4_buy)), w4_sell_sum_med=float(np.median(w4_sell)),
            w4_base_sum_med=float(np.median(w4_base)),
            w4_base_sum_p10=float(np.percentile(w4_base, 10)),
            w4_base_sum_p90=float(np.percentile(w4_base, 90)),
            merged_base_sum_med=float(0.5*det_st["base_sum"][ci] + 0.5*np.median(w4_base)),
            cold_cash_mean=float(cold_cash.mean()), cold_cash_med=float(np.median(cold_cash)),
            w4_cash_mean=float(w4_cash.mean()), w4_cash_med=float(np.median(w4_cash)),
            merged_cash_mean=float(0.5*cold_cash.mean()+0.5*w4_cash.mean()))
        seed_cum = dict(w4_hold=float(np.median(w4_to.sum(1))),
                        merged_hold_total=float(np.median(merged_to.sum(1))),
                        merged_internal_scaled=float(np.median(internal_scaled.sum(1))))
        for nm in ("cold_hold", "w4_hold", "merged_hold_total", "merged_internal_scaled"):
            trec[nm]["cum_per_path"] = trec[nm]["cum"] if nm == "cold_hold" else seed_cum[nm]
            trec[nm]["roundtrip_equiv"] = trec[nm]["cum_per_path"]/2
            trec[nm]["roundtrip_equiv_per_year"] = trec[nm]["roundtrip_equiv"]/YEARS
        trec["cold_trades_per_year"] = det_st["ntr"]/YEARS
        trec["w4_trades_per_year_med"] = float(np.median(w4_trades))/YEARS
        trec["cold_avg_pos_frac"] = float(det_st["base_sum"][ci]/det_st["ntr"])
        trec["w4_avg_pos_frac_med"] = float(np.median(w4_base/w4_trades))
        # 逐年日均单向(持仓口径)
        yr_to = {}
        for y in range(2021, 2027):
            idx = [i-1 for i, x in enumerate(dts) if int(x[:4]) == y and i >= 1]
            yr_to[str(y)] = dict(cold=float(cold_to[idx].mean()),
                                 w4=float(w4_to[:, idx].mean()),
                                 internal=float(internal_scaled[:, idx].mean()))
        trec["year_mean_oneway"] = yr_to
        urec["turnover"][str(c)] = trec
        for nm, lab in (("cold_hold", "COLD"), ("w4_hold", "W4"),
                        ("merged_internal_scaled", "MERGED_INTERNAL"),
                        ("merged_hold_total", "MERGED_TOTAL")):
            s = trec[nm]
            log(f"TURNOVER {uname} cost={c} sleeve={lab} mean={s['mean']*100:.4f}%/day "
                f"med={s['med']*100:.4f}% p10={s['p10']*100:.4f}% p90={s['p90']*100:.4f}% "
                f"p99={s['p99']*100:.4f}% max={s['max']*100:.4f}% frac_pos={s['frac_pos']:.4f} "
                f"ann_oneway250={s['ann_oneway250']:.4f} cum_oneway_per_path={s['cum_per_path']:.4f} "
                f"roundtrip_equiv={s['roundtrip_equiv']:.4f} rt_per_year={s['roundtrip_equiv_per_year']:.4f}")
        log(f"TURNOVER_EVENT {uname} cost={c} cold_event_mean={trec['cold_event']['mean']*100:.4f}%/day "
            f"med={trec['cold_event']['med']*100:.4f}% p90={trec['cold_event']['p90']*100:.4f}% "
            f"cum={trec['cold_event']['cum']:.4f} cold_buy_sum={trec['cold_buy_sum']:.4f} "
            f"cold_sell_sum={trec['cold_sell_sum']:.4f} cold_base_sum={trec['cold_base_sum']:.4f} "
            f"w4_event_mean={trec['w4_event']['mean']*100:.4f}%/day med={trec['w4_event']['med']*100:.4f}% "
            f"p90={trec['w4_event']['p90']*100:.4f}% w4_buy_sum_med={trec['w4_buy_sum_med']:.4f} "
            f"w4_sell_sum_med={trec['w4_sell_sum_med']:.4f} w4_base_sum_med={trec['w4_base_sum_med']:.4f} "
            f"merged_base_sum_med={trec['merged_base_sum_med']:.4f} "
            f"cold_trades_per_year={trec['cold_trades_per_year']:.4f} "
            f"w4_trades_per_year_med={trec['w4_trades_per_year_med']:.4f} "
            f"cold_avg_pos={trec['cold_avg_pos_frac']:.4f} w4_avg_pos_med={trec['w4_avg_pos_frac_med']:.4f}")
        log(f"TURNOVER_YEAR {uname} cost={c} " + " ".join(
            f"{y}:cold{yr_to[str(y)]['cold']*100:.4f}%/w4{yr_to[str(y)]['w4']*100:.4f}%/int{yr_to[str(y)]['internal']*100:.4f}%"
            for y in range(2021, 2027)) +
            f" incr_net_mean={trec['incr_net']['mean']*100:.4f}%/day med={trec['incr_net']['med']*100:.4f}% "
            f"cold_cash_mean={trec['cold_cash_mean']*100:.2f}% w4_cash_mean={trec['w4_cash_mean']*100:.2f}% "
            f"merged_cash_mean={trec['merged_cash_mean']*100:.2f}%")
    t05 = urec["turnover"]["0.005"]
    assert round(t05["merged_internal_scaled"]["mean"]*100, 4) == EXP_INTERNAL05_PCT[uname]
    assert round(t05["cold_hold"]["mean"]*100, 4) == EXP_COLD_INT05_PCT[uname]
    assert round(t05["w4_hold"]["mean"]*100, 4) == EXP_W4_INT05_PCT[uname]
    log(f"REPRO_ASSERT {uname} internal05_mean={t05['merged_internal_scaled']['mean']*100:.4f}%/day "
        f"expect2486={EXP_INTERNAL05_PCT[uname]} cold={t05['cold_hold']['mean']*100:.4f} "
        f"expect={EXP_COLD_INT05_PCT[uname]} w4={t05['w4_hold']['mean']*100:.4f} "
        f"expect={EXP_W4_INT05_PCT[uname]} OK")

    # ---------- 拖累对账 ----------
    # 持仓累计单向/成本基数取0.5%档路径(1%档并列于turnover, 差小)
    cum = dict(cold=t05["cold_hold"]["cum"],
               w4=t05["w4_hold"]["cum_per_path"],
               merged_internal=t05["merged_internal_scaled"]["cum_per_path"])
    base = dict(cold=t05["cold_base_sum"], w4=t05["w4_base_sum_med"],
                merged_internal=t05["merged_base_sum_med"])
    ann = dict(cold=t05["cold_hold"]["ann_oneway250"], w4=t05["w4_hold"]["ann_oneway250"],
               merged_internal=t05["merged_internal_scaled"]["ann_oneway250"])
    for nm in ("cold", "w4", "merged_internal"):
        urec["drag"][nm] = dict(cum_oneway_per_path=cum[nm], base_sum=base[nm],
            ann_oneway250=ann[nm],
            ann_drag_at_1pct_holdings=ann[nm]/2*0.01,
            ann_drag_at_1pct_notional=base[nm]/YEARS*0.01,
            ann_drag_at_05pct_holdings=ann[nm]/2*0.005,
            pairs={})
        log(f"DRAG_ANN {uname} sleeve={nm} ann_oneway250={ann[nm]:.4f} cum_oneway={cum[nm]:.4f} "
            f"base_sum={base[nm]:.4f} ann_drag_1pct_holdings={ann[nm]/2*0.01*100:.4f}%/yr "
            f"ann_drag_1pct_notional={base[nm]/YEARS*0.01*100:.4f}%/yr "
            f"ann_drag_0.5pct_holdings={ann[nm]/2*0.005*100:.4f}%/yr")
    for c_lo, c_hi in ((0.0, 0.005), (0.005, 0.01), (0.0, 0.01), (0.0025, 0.005)):
        dc = c_hi-c_lo
        actual = dict(
            cold=float(np.log(fin_by[c_hi]["cold"]/fin_by[c_lo]["cold"])),
            w4=float(np.log(np.median(fin_by[c_hi]["w4"])/np.median(fin_by[c_lo]["w4"]))),
            merged_internal=float(np.log(np.median(fin_by[c_hi]["merged"])/np.median(fin_by[c_lo]["merged"]))),
            merged_seed_med=float(np.median(np.log(fin_by[c_hi]["merged"]/fin_by[c_lo]["merged"]))))
        for nm in ("cold", "w4", "merged_internal"):
            pred_h = -0.5*cum[nm]*dc
            pred_n = -base[nm]*dc
            act = actual[nm]
            urec["drag"][nm]["pairs"][f"{c_lo}->{c_hi}"] = dict(
                dc=dc, actual_log=act, pred_holdings_log=pred_h, pred_notional_log=pred_n,
                resid_holdings=act-pred_h, resid_notional=act-pred_n,
                ratio_holdings=float(pred_h/act) if act != 0 else None,
                ratio_notional=float(pred_n/act) if act != 0 else None)
            log(f"DRAG_PAIR {uname} sleeve={nm} cost {c_lo}->{c_hi} dc={dc:.4f} "
                f"actual_log={act:.4f} pred_holdings_log={pred_h:.4f} resid_h={act-pred_h:+.4f} "
                f"pred_notional_log={pred_n:.4f} resid_n={act-pred_n:+.4f} "
                f"actual_factor={np.exp(act):.4f} pred_h_factor={np.exp(pred_h):.4f} "
                f"pred_n_factor={np.exp(pred_n):.4f}" +
                (f" merged_seed_med_log={actual['merged_seed_med']:.4f}" if nm == "merged_internal" else ""))
    # 1%档 vs 1/等权/平衡成本先例
    m1 = urec["by_cost"]["0.01"]["merged"]
    log(f"VERDICT_1PCT {uname} merged_med={m1['med']:.4f} p10={m1['p10']:.4f} p90={m1['p90']:.4f} "
        f"mdd_med={m1['mdd_med']:.4f} above_1={int(m1['med']>1)} above_eqw={int(m1['med']>EQW[uname]['terminal'])} "
        f"diff_eqw={m1['diff_vs_eqw']:+.4f} ratio_eqw={m1['ratio_vs_eqw']:.4f} "
        f"breakeven_cost_ref={BREAKEVEN_COST_REF[uname]*100:.4f}% headroom_pp={(BREAKEVEN_COST_REF[uname]-0.01)*100:.4f} "
        f"cold_1pct={urec['by_cost']['0.01']['cold']['terminal']:.4f} "
        f"w4_1pct_med={urec['by_cost']['0.01']['w4']['med']:.4f}")
    results["universes"][uname] = urec

log("NOTE stress only; no rule/threshold/split/weight change; formal_pass=0; "
    "real execution/slippage/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
