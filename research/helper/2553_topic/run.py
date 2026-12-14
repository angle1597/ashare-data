#!/usr/bin/env python3
"""2553 最差十周复盘: 两袖合并(det冷门8槽xW4 seed0..29,50/50日再平衡)奇偶半各最差10周
的原因/涨跌停/个股贡献. 只复盘不立规则, 正式过线=0.
事前口径: 合并周收益=30种子各自ISO周收益的中位(周=净值日按ISO年-周分组, 周收益=
周末净值/周前一净值日净值-1, 首周基=1); 最差10周按该中位排序. 同期等权=同半主板
等权周收益及其在全部303周中的分位(<=该值周数/303). 两袖拆分: 冷门det周收益(单路径)
+W4周收益种子中位, 与合并中位并列(日再平衡复利使合并!=两袖周收益简单均值, 差列残差).
个股贡献精确归因@0.5%: 每日合并收益=0.5*r冷+0.5*rW4(seed); 冷门逐槽日P&L/昨冷门净值
归到当日持仓股(入场/持有/离场股), W4日P&L/昨W4净值归到当日持仓股; 周贡献=
sum_t (合并净值(t-1)/周基)*0.5*(冷归因+W4归因), 逐种子断言个股贡献和=该种子周收益.
集中度=负贡献内最大单股占比/前3占比, 逐种子算后取种子中位; 个股榜=逐股贡献种子中位.
涨跌停口径: 跌停收盘=有成交&R<=-9.5%&收盘<=最低*1.001; 一字跌停=R<=-9.5%&当日
O/H/L/C极差<=0.1%; 涨停收盘=R>=9.5%&收盘>=最高*0.999; 一字涨停同理极差<=0.1%.
计数=当周持仓股日(冷门确定值+W4种子中位)与 distinct 股数(冷门确定+W4种子中位).
原因归类只用数据内证据, 事前阈值: 普跌=等权周分位<=0.10; 单股集中=最大单股负贡献
占比(种子中位)>=0.50; 单袖=两袖周贡献(0.5*袖周收益)负部中一袖占比>=0.75.
标签可叠加; 主因层级: 单股集中>单袖(且非普跌)>普跌>混合. 外部事件未核实不编.
assert复现基线合并中位奇2.1381/偶2.0583@0.5%, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691.
不扫阈值/不立规则/不升级; 执行口径/真实滑点/滚动样本外/随机对照未核实; 纸面不动真钱.
"""
import hashlib, json, os, warnings
from collections import defaultdict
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
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("DEF merged_wk=median_over_30seeds(ISO week ret); worst10 per half by merged_wk; eqw_pctile=#weeks(eqw<=val)/303; contrib exact daily attribution@0.5% assert sum=seed wk ret; conc=max1/top3 share of negative contrib, seed-median")
log("DEF limit dn_close=traded&R<=-0.095&C<=L*1.001 dn_oneword=R<=-0.095&OHLC range<=0.1% up_close=R>=0.095&C>=H*0.999 up_oneword=R>=0.095&range<=0.1%; counts=held stock-days(cold exact + W4 seed-median)")
log("DEF cause tags: broad(eq_wk_pctile<=0.10) single_stock(max1_neg_share_med>=0.50) single_sleeve(one sleeve >=0.75 of negative sleeve contrib); primary hierarchy single_stock>single_sleeve(non-broad)>broad>mixed; external events 未核实")
log("NOTE 只复盘不立规则不升级; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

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

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
upS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
with np.errstate(invalid="ignore", divide="ignore"):
    ohlc_hi = np.nanmax(np.stack([O, H, L, C]), axis=0)
    ohlc_lo = np.nanmin(np.stack([O, H, L, C]), axis=0)
    ohlc_range = ohlc_hi/np.where(ohlc_lo > 0, ohlc_lo, np.nan)-1
oneword = traded & np.isfinite(ohlc_range) & (ohlc_range <= 0.001)
dn_one = oneword & (R <= -0.095); up_one = oneword & (R >= 0.095)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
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
    """原引擎 + 记录@0.5%: 每日逐股P&L(dict)与当日持仓股集合(入场/持有/离场)."""
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    daily_pnl = [dict() for _ in range(b-a+1)]   # stock -> pnl (net-value units, @CI)
    daily_held = [set() for _ in range(b-a+1)]
    prev_v = cap[:, CI].copy()
    for t in range(a, b+1):
        slot_stock = list(hold)  # 当日归因股: 先记昨持仓, 入场覆盖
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
                        slot_stock[j] = i
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                slot_stock[j] = i
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
        for j in range(K):
            i = slot_stock[j]
            if i >= 0:
                daily_held[t-a].add(int(i))
                pnl = float(v[j, CI]-prev_v[j])
                if pnl != 0.0:
                    daily_pnl[t-a][int(i)] = daily_pnl[t-a].get(int(i), 0.0)+pnl
        prev_v = v[:, CI].copy()
    return eq, dict(ntr=ntr, nent=nent), daily_pnl, daily_held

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
        held = np.full(b-a+1, -1, dtype=int)
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt <= min(z["ex"], b): held[tt-a] = z["i"]
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq, held=held))
    return runs

dts = days[s0:e0+1]
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk_labels = list(iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2))
GROUPS = list(pd.Series(wk_labels).groupby(pd.Series(wk_labels), sort=False).indices.values())
WK_LABEL = [wk_labels[g[0]] for g in GROUPS]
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
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")
def med(x): return float(np.median(np.asarray(x, float)))

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
results = dict(task="2553 worst-10-weeks review of merged det-cold x W4 (cause/limit-up-down/stock contribution), diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
 costs=list(COSTS),
 trials="2halves x (cold_det1 + W4_30seeds + merged30) x 3costs baseline; worst10 per half @0.5%; no rule/threshold search; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", external_events="未核实（不编）",
 formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)}")
    det_eq, det_st, cold_pnl, cold_held = run_cold_det(cands_by_entry(mask), s0, e0)
    w4_r = {}; w4_fin = {}; w4_runs05 = None; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_runs05 = runs
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    baseline = {}
    merged_by_cost = {}
    for c, cost in enumerate(COSTS):
        r_cold = daily_ret(det_eq[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        merged_by_cost[cost] = merged
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(eqw_curve[None, :])[0]
        baseline[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
            w4_med=float(np.median(w4_fin[cost])),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) + f" det_cold={det_eq[-1,c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} cold_trades={det_st['ntr']} cold_entries={det_st['nent']} w4_trades_med={w4_trades_med:.0f} wk_n={len(wk_m)} wk_t_vs0_medcurve={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK")

    # ---- weekly layer @0.5% ----
    merged = merged_by_cost[0.005]
    wk_seed = weekly_curves(merged)                    # 30 x 303
    wk_med = np.median(wk_seed, axis=0)
    wk_cold = weekly_curves(det_eq[:, CI][None, :])[0]
    w4_curves = np.array([r["curve"] for r in w4_runs05])
    wk_w4_seed = weekly_curves(w4_curves)
    wk_w4_med = np.median(wk_w4_seed, axis=0)
    wk_eqw = weekly_curves(eqw_curve[None, :])[0]
    eqw_pctile = np.array([(wk_eqw <= v).mean() for v in wk_eqw])
    worst_idx = list(np.argsort(wk_med)[:10])
    log(f"WEEKS {uname} n={len(GROUPS)} merged_wk_med_overall={med(wk_med):.4f} wk_med_min={wk_med.min():.4f} wk_med_p10={np.percentile(wk_med,10):.4f} eqw_wk_min={wk_eqw.min():.4f} worst10_labels=" + ",".join(WK_LABEL[i] for i in worst_idx))

    cold_eq05 = det_eq[:, CI]
    cold_prev = np.concatenate([[1.0], cold_eq05[:-1]])
    # cold daily attribution as return of cold sleeve: pnl/prev_eq
    cold_attr = [ {i: p/cold_prev[t] for i, p in cold_pnl[t].items()} for t in range(ND) ]
    # sanity: sum attr == cold daily ret
    r_cold05 = daily_ret(cold_eq05[None, :])[0]
    max_attr_err = max(abs(sum(cold_attr[t].values())-r_cold05[t]) for t in range(ND))
    assert max_attr_err < 1e-9, f"cold attr err {max_attr_err} STOP"
    log(f"ATTR_CHECK {uname} cold_daily_attr_max_err={max_attr_err:.2e}")

    def week_detail(wi):
        idx = GROUPS[wi]  # offsets in ND
        per_seed_contrib = []
        conc1, conc3, n_neg = [], [], []
        w4_lim = defaultdict(list)   # per-seed counts
        for k, run in enumerate(w4_runs05):
            mc = merged[k]; base = mc[idx[0]-1] if idx[0] > 0 else 1.0
            w4c = run["curve"]; w4_prev = np.concatenate([[1.0], w4c[:-1]])
            contrib = defaultdict(float)
            for t in idx:
                factor = (mc[t-1] if t > 0 else 1.0)/base
                for i, a in cold_attr[t].items():
                    contrib[i] += factor*0.5*a
                pnl_w4 = w4c[t]-w4_prev[t]
                hi = int(run["held"][t])
                if pnl_w4 != 0.0:
                    assert hi >= 0, "W4 pnl without held stock STOP"
                    contrib[hi] += factor*0.5*pnl_w4/w4_prev[t]
            assert abs(sum(contrib.values())-wk_seed[k, wi]) < 1e-9, "contrib sum != wk ret STOP"
            per_seed_contrib.append(contrib)
            neg = sorted([v for v in contrib.values() if v < 0])
            tot_neg = -sum(neg)
            if tot_neg > 0:
                conc1.append(-neg[0]/tot_neg)
                conc3.append(-sum(neg[:3])/tot_neg)
                n_neg.append(len(neg))
            held_days = [(t, int(run["held"][t])) for t in idx if run["held"][t] >= 0]
            w4_lim["held_stockdays"].append(len(held_days))
            w4_lim["held_distinct"].append(len(set(i for _, i in held_days)))
            for name, flag in (("dn_close", dnS), ("dn_one", dn_one), ("up_close", upS), ("up_one", up_one)):
                w4_lim[name].append(sum(1 for t, i in held_days if flag[s0+t, i]))
                w4_lim[name+"_distinct"].append(len(set(i for t, i in held_days if flag[s0+t, i])))
        # median contribution per stock
        stocks = set()
        for cdict in per_seed_contrib: stocks |= set(cdict)
        med_contrib = {i: med([cd.get(i, 0.0) for cd in per_seed_contrib]) for i in stocks}
        top_neg = sorted([(i, v) for i, v in med_contrib.items() if v < 0], key=lambda x: x[1])[:5]
        top_pos = sorted([(i, v) for i, v in med_contrib.items() if v > 0], key=lambda x: -x[1])[:3]
        # cold limits (exact)
        cold_days = [(t, i) for t in idx for i in cold_held[t]]
        cold_lim = dict(held_stockdays=len(cold_days),
                        held_distinct=len(set(i for _, i in cold_days)))
        for name, flag in (("dn_close", dnS), ("dn_one", dn_one), ("up_close", upS), ("up_one", up_one)):
            cold_lim[name] = sum(1 for t, i in cold_days if flag[s0+t, i])
            cold_lim[name+"_distinct"] = len(set(i for t, i in cold_days if flag[s0+t, i]))
        w4_lim_med = {k: med(v) for k, v in w4_lim.items()}
        sleeve_c = dict(cold=0.5*float(wk_cold[wi]), w4=0.5*float(wk_w4_med[wi]))
        neg_parts = {k: -v for k, v in sleeve_c.items() if v < 0}
        sleeve_share = (max(neg_parts.values())/sum(neg_parts.values())) if neg_parts else float("nan")
        sleeve_dom = max(neg_parts, key=neg_parts.get) if neg_parts else None
        tags = []
        if eqw_pctile[wi] <= 0.10: tags.append("broad")
        if conc1 and med(conc1) >= 0.50: tags.append("single_stock")
        if sleeve_share == sleeve_share and sleeve_share >= 0.75: tags.append("single_sleeve")
        if "single_stock" in tags: primary = "single_stock"
        elif "single_sleeve" in tags and "broad" not in tags: primary = "single_sleeve"
        elif "broad" in tags: primary = "broad"
        else: primary = "mixed"
        return dict(week=WK_LABEL[wi], wi=int(wi),
            date_from=dts[idx[0]], date_to=dts[idx[-1]], ndays=len(idx),
            merged_wk_med=float(wk_med[wi]),
            merged_wk_p10=float(np.percentile(wk_seed[:, wi], 10)),
            merged_wk_p90=float(np.percentile(wk_seed[:, wi], 90)),
            eqw_wk=float(wk_eqw[wi]), eqw_pctile=float(eqw_pctile[wi]),
            excess_vs_eqw=float(wk_med[wi]-wk_eqw[wi]),
            cold_wk=float(wk_cold[wi]), w4_wk_med=float(wk_w4_med[wi]),
            sleeve_avg_resid=float(wk_med[wi]-0.5*(wk_cold[wi]+wk_w4_med[wi])),
            sleeve_neg_share=float(sleeve_share), sleeve_dom=sleeve_dom,
            conc_max1_med=med(conc1) if conc1 else None,
            conc_top3_med=med(conc3) if conc3 else None,
            n_neg_stocks_med=med(n_neg) if n_neg else None,
            top_neg=[dict(sym=syms[i], contrib_med=float(v)) for i, v in top_neg],
            top_pos=[dict(sym=syms[i], contrib_med=float(v)) for i, v in top_pos],
            cold_limits=cold_lim, w4_limits_med=w4_lim_med,
            tags=tags, primary=primary)

    worst = [week_detail(wi) for wi in worst_idx]
    for rank, wrec in enumerate(worst, 1):
        cl, wl = wrec["cold_limits"], wrec["w4_limits_med"]
        log(f"WORST {uname} rank={rank} week={wrec['week']} {wrec['date_from']}..{wrec['date_to']} nd={wrec['ndays']} merged={wrec['merged_wk_med']:.4f} (seed p10={wrec['merged_wk_p10']:.4f} p90={wrec['merged_wk_p90']:.4f}) eqw={wrec['eqw_wk']:.4f} eqw_pctile={wrec['eqw_pctile']:.4f} excess={wrec['excess_vs_eqw']:.4f} cold={wrec['cold_wk']:.4f} w4med={wrec['w4_wk_med']:.4f} resid={wrec['sleeve_avg_resid']:.4f} sleeve_neg_share={wrec['sleeve_neg_share']:.4f} dom={wrec['sleeve_dom']} conc_max1={wrec['conc_max1_med']:.4f} conc_top3={wrec['conc_top3_med']:.4f} n_neg={wrec['n_neg_stocks_med']:.1f} primary={wrec['primary']} tags={'+'.join(wrec['tags']) or 'none'}")
        log(f"WORST_LIM {uname} rank={rank} week={wrec['week']} cold_held_sd={cl['held_stockdays']} cold_distinct={cl['held_distinct']} cold_dn_close={cl['dn_close']}({cl['dn_close_distinct']}股) cold_dn_one={cl['dn_one']} cold_up_close={cl['up_close']} cold_up_one={cl['up_one']} | w4_held_sd_med={wl['held_stockdays']:.1f} w4_distinct_med={wl['held_distinct']:.1f} w4_dn_close_med={wl['dn_close']:.1f} w4_dn_one_med={wl['dn_one']:.1f} w4_up_close_med={wl['up_close']:.1f} w4_up_one_med={wl['up_one']:.1f} | top_neg=" + ",".join(f"{x['sym']}:{x['contrib_med']:.4f}" for x in wrec["top_neg"]) + " top_pos=" + ",".join(f"{x['sym']}:{x['contrib_med']:.4f}" for x in wrec["top_pos"]))
    # all-weeks context for concentration/limits (median over weeks of seed-median)
    all_conc1, all_conc3, all_dn = [], [], []
    for wi in range(len(GROUPS)):
        rec = week_detail(wi) if wi not in worst_idx else worst[worst_idx.index(wi)]
        if rec["conc_max1_med"] is not None:
            all_conc1.append(rec["conc_max1_med"]); all_conc3.append(rec["conc_top3_med"])
        all_dn.append(rec["cold_limits"]["dn_close"]+rec["w4_limits_med"]["dn_close"])
    from collections import Counter
    prim = Counter(w["primary"] for w in worst)
    tagc = Counter(t for w in worst for t in w["tags"])
    summary = dict(
        worst10_merged_med=med([w["merged_wk_med"] for w in worst]),
        worst10_merged_min=min(w["merged_wk_med"] for w in worst),
        worst10_eqw_med=med([w["eqw_wk"] for w in worst]),
        worst10_eqw_pctile_med=med([w["eqw_pctile"] for w in worst]),
        worst10_cold_med=med([w["cold_wk"] for w in worst]),
        worst10_w4_med=med([w["w4_wk_med"] for w in worst]),
        worst10_both_sleeves_neg=int(sum(1 for w in worst if w["cold_wk"] < 0 and w["w4_wk_med"] < 0)),
        worst10_conc_max1_med=med([w["conc_max1_med"] for w in worst]),
        worst10_conc_top3_med=med([w["conc_top3_med"] for w in worst]),
        allweeks_conc_max1_med=med(all_conc1), allweeks_conc_top3_med=med(all_conc3),
        worst10_dn_close_sd_med=med([w["cold_limits"]["dn_close"]+w["w4_limits_med"]["dn_close"] for w in worst]),
        worst10_dn_one_sd_med=med([w["cold_limits"]["dn_one"]+w["w4_limits_med"]["dn_one"] for w in worst]),
        worst10_up_close_sd_med=med([w["cold_limits"]["up_close"]+w["w4_limits_med"]["up_close"] for w in worst]),
        allweeks_dn_close_sd_med=med(all_dn),
        primary_counts=dict(prim), tag_counts=dict(tagc),
        worst10_years=dict(Counter(w["week"][:4] for w in worst)))
    log(f"SUMMARY {uname} worst10 merged_med={summary['worst10_merged_med']:.4f} min={summary['worst10_merged_min']:.4f} eqw_med={summary['worst10_eqw_med']:.4f} eqw_pctile_med={summary['worst10_eqw_pctile_med']:.4f} cold_med={summary['worst10_cold_med']:.4f} w4_med={summary['worst10_w4_med']:.4f} both_neg={summary['worst10_both_sleeves_neg']}/10 conc_max1_med={summary['worst10_conc_max1_med']:.4f} conc_top3_med={summary['worst10_conc_top3_med']:.4f} (allweeks conc_max1={summary['allweeks_conc_max1_med']:.4f} top3={summary['allweeks_conc_top3_med']:.4f}) dn_close_sd_med={summary['worst10_dn_close_sd_med']:.1f} dn_one_sd_med={summary['worst10_dn_one_sd_med']:.1f} up_close_sd_med={summary['worst10_up_close_sd_med']:.1f} (allweeks dn_close_sd_med={summary['allweeks_dn_close_sd_med']:.1f}) primary={dict(prim)} tags={dict(tagc)} years={summary['worst10_years']}")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline, worst10=worst, summary=summary)

o, e = results["universes"]["odd"], results["universes"]["even"]
overlap = sorted(set(w["week"] for w in o["worst10"]) & set(w["week"] for w in e["worst10"]))
results["overlap_worst10_weeks"] = overlap
log(f"OVERLAP worst10 odd∩even n={len(overlap)} weeks={','.join(overlap) or 'none'}")
log("NOTE diagnostic only; no rule from worst weeks; external events 未核实; formal_pass=0; execution/real slippage/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
