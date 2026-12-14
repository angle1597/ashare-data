#!/usr/bin/env python3
"""2539 参数邻域: 合并冷门袖关键参数+-20%网格(持仓天数/价格门槛/成交额分位), 终值中位与热力表, 扣0.5%成本.
事前写定: 复用2525/2532确定性合并引擎(冷门det amt_raw升序8槽单路径 x W4 seed0..29,
50/50日再平衡, 代码末位奇偶分半). 先读引擎确认det冷门袖真实参数: 持仓Hd=10日(约2周,
非周数参数, 按日扰动), 价格门槛RAW>=3元, 成交额分位pct(amt_raw20日均)<=0.2;
另有r20分位>0.6/off60分位<=0.2/K=8/MA20门等本项按题面不扰动. 无"持仓周数"独立参数.
扰动五档-20/-10/0/+10/+20%: Hd=8/9/10/11/12日(整数恰落), 价格=2.4/2.7/3.0/3.3/3.6元
(<3档仅邻域诊断, 违反价>=3纪律不作候选), amt分位=0.16/0.18/0.20/0.22/0.24.
只扰冷门袖, W4袖原样(其价>=3/rp60<=0.5/低开带[0.96,0.97]不动). 价格扰动改elig后
分位在新elig内重算(原口径); amt分位扰动elig不变.
一参一变OAT每半13格(含基线)+全组合小网格{-20,0,+20}^3=27格, 去重每半33格, 两半66格,
每格冷门det1路径xW4 30种子合并@0.5%; 基线另三档成本0.25/0.5/1%齐全.
assert复现基线合并中位奇2.1381/偶2.0583@0.5%, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691后才跑网格.
判读只看平台vs孤峰/邻域中位最小/基线分位; 不扫阈值救活/不挑最优格升级/不改规则;
即使某格五线全过也不报过线(选择偏差, 本项不做五线判定), 降级观察, 正式过线=0.
执行口径/真实滑点/滚动样本外/同期随机对照未核实; 纸面不动真钱.
"""
import hashlib, itertools, json, os, warnings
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
log("PARAMS_DET_COLD Hd=10d(约2周,无独立周数参数) K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 amt_raw=20d均 gate=MA20above nhist>=120; 本项只扰Hd/price/amt_pct")
log("GRID levels=-20/-10/0/+10/+20% Hd=8/9/10/11/12 price=2.4/2.7/3.0/3.3/3.6 amt_pct=0.16/0.18/0.20/0.22/0.24; OAT13/半 + full{-20,0,+20}^3=27/半 dedup33/半 total66格x(cold1+W4_30seed合并@0.5%); baseline三档0.25/0.5/1%; split=code_last_digit_only")
log("NOTE 只诊断邻域不立规则不升级不挑最优格; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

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
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
def make_elig_base(price):
    return (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= price) & (amt_raw > 0))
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
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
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
    return eq, dict(ntr=ntr, nent=nent)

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
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq))
    return runs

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
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
HD_LEVELS = [8, 9, 10, 11, 12]
PRICE_LEVELS = [2.4, 2.7, 3.0, 3.3, 3.6]
AMT_LEVELS = [0.16, 0.18, 0.20, 0.22, 0.24]
PCT_LABEL = {-0.2: "-20%", -0.1: "-10%", 0.0: "0", 0.1: "+10%", 0.2: "+20%"}
results = dict(task="2539 merged cold-sleeve parameter neighbourhood +-20% grid (hold days/price floor/amt percentile), terminal median heat table @0.5%, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS),
 params_det_cold=dict(Hd_days=10, Hd_note="约2周,无独立持仓周数参数", K=8, price_RAW_ge=3.0,
                      amt_pct_le=0.2, r20_pct_gt=0.6, off60_pct_le=0.2, perturbed=["Hd", "price", "amt_pct"]),
 grid=dict(Hd=HD_LEVELS, price=PRICE_LEVELS, amt_pct=AMT_LEVELS,
           oat_per_half=13, full3_per_half=27, dedup_per_half=33, total_cells=66),
 trials="2halves x 33dedup cells(cold_det1 x W4_30seeds merged@0.5%) + baseline x3costs; no threshold rescue/no best-cell upgrade; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    # cache masks per (price, amt_pct): pct recomputed per price-elig
    mask_cache = {}
    def get_mask(price, amt_pct):
        key = (price, amt_pct)
        if key not in mask_cache:
            elig = make_elig_base(price) & pm[None, :]
            mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= amt_pct) \
                   & (pct_within(off60, elig) <= 0.2)
            mask_cache[key] = (elig, mask)
        return mask_cache[key]
    elig0, mask0 = get_mask(3.0, 0.20)
    elig_sd = int(sum(elig0[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask0[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask0[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3(不动)")
    # W4 daily returns per cost (baseline 3 tiers; grid reuses 0.5%)
    w4_r = {}; w4_fin = {}; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]

    def merged_stats(cold_curve, cost):
        r_cold = daily_ret(cold_curve[None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        return merged, fin, mdd

    # ---- baseline first, assert, then grid ----
    det_eq0, det_st0 = run_cold_det(cands_by_entry(mask0), s0, e0, Hd=10)
    baseline = {}
    for c, cost in enumerate(COSTS):
        merged, fin, mdd = merged_stats(det_eq0[:, c], cost)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(eqw_curve[None, :])[0]
        baseline[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq0[-1, c]),
            w4_med=float(np.median(w4_fin[cost])),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) + f" det_cold={det_eq0[-1,c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} cold_trades={det_st0['ntr']} cold_entries={det_st0['nent']} w4_trades_med={w4_trades_med:.0f} wk_n={len(wk_m)} wk_t_vs0_medcurve={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK -> run grid")

    # ---- grid cells: OAT 13 + full {-20,0,+20}^3, dedup ----
    cells = {}
    def add_cell(hd, price, amt_pct, kind):
        key = (hd, price, amt_pct)
        if key in cells:
            cells[key]["kinds"].append(kind); return
        cells[key] = dict(Hd=hd, price=price, amt_pct=amt_pct, kinds=[kind])
    add_cell(10, 3.0, 0.20, "baseline")
    for hd in HD_LEVELS:
        if hd != 10: add_cell(hd, 3.0, 0.20, "OAT_Hd")
    for pr in PRICE_LEVELS:
        if pr != 3.0: add_cell(10, pr, 0.20, "OAT_price")
    for am in AMT_LEVELS:
        if am != 0.20: add_cell(10, 3.0, am, "OAT_amt")
    for hd, pr, am in itertools.product([8, 10, 12], [2.4, 3.0, 3.6], [0.16, 0.20, 0.24]):
        add_cell(hd, pr, am, "full3")
    assert len(cells) == 33, f"dedup cells {len(cells)} != 33 STOP"
    log(f"GRID_CELLS {uname} dedup={len(cells)} oat_incl_base=13 full3=27 overlap=7")
    for key in sorted(cells):
        cell = cells[key]; hd, pr, am = key
        if key == (10, 3.0, 0.20):
            det_eq, det_st = det_eq0, det_st0
            _, mask_c = elig0, mask0
        else:
            _, mask_c = get_mask(pr, am)
            det_eq, det_st = run_cold_det(cands_by_entry(mask_c), s0, e0, Hd=hd)
        merged, fin, mdd = merged_stats(det_eq[:, CI], 0.005)
        cand_c = int(sum(mask_c[s_].sum() for s_ in sig_days))
        cell.update(merge_med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                    p90=float(np.percentile(fin, 90)), mdd_seed_med=float(np.median(mdd)),
                    det_cold=float(det_eq[-1, CI]), cold_trades=int(det_st["ntr"]),
                    cold_entries=int(det_st["nent"]), cand_stockdays=cand_c)
        log(f"CELL {uname} Hd={hd} price={pr:.1f} amt_pct={am:.2f} kinds={'+'.join(cell['kinds'])} merge_med={cell['merge_med']:.4f} p10={cell['p10']:.4f} p90={cell['p90']:.4f} mdd_med={cell['mdd_seed_med']:.4f} det_cold={cell['det_cold']:.4f} cold_trades={cell['cold_trades']} cand_stockdays={cand_c}")
    meds = np.array([c["merge_med"] for c in cells.values()])
    base_med = cells[(10, 3.0, 0.20)]["merge_med"]
    neigh = dict(n_cells=int(len(meds)), med_of_meds=float(np.median(meds)),
                 min=float(meds.min()), max=float(meds.max()),
                 p25=float(np.percentile(meds, 25)), p75=float(np.percentile(meds, 75)),
                 baseline=base_med,
                 baseline_pctile=float((meds < base_med).mean() + 0.5*(meds == base_med).mean()),
                 frac_above_eqw=float((meds > eqw_curve[-1]).mean()),
                 frac_above_1=float((meds > 1.0).mean()),
                 frac_within_10pct_of_base=float((np.abs(meds/base_med-1) <= 0.10).mean()),
                 frac_within_20pct_of_base=float((np.abs(meds/base_med-1) <= 0.20).mean()),
                 max_over_min=float(meds.max()/meds.min()),
                 worst_cell=dict(zip(["Hd", "price", "amt_pct"], min(cells, key=lambda k: cells[k]["merge_med"]))),
                 best_cell=dict(zip(["Hd", "price", "amt_pct"], max(cells, key=lambda k: cells[k]["merge_med"]))))
    log(f"NEIGH {uname} n={neigh['n_cells']} med_of_meds={neigh['med_of_meds']:.4f} min={neigh['min']:.4f} p25={neigh['p25']:.4f} p75={neigh['p75']:.4f} max={neigh['max']:.4f} baseline={base_med:.4f} baseline_pctile={neigh['baseline_pctile']:.4f} frac_above_eqw({eqw_curve[-1]:.4f})={neigh['frac_above_eqw']:.4f} frac_above_1={neigh['frac_above_1']:.4f} frac_within10pct_base={neigh['frac_within_10pct_of_base']:.4f} frac_within20pct_base={neigh['frac_within_20pct_of_base']:.4f} max/min={neigh['max_over_min']:.4f} worst={neigh['worst_cell']} best={neigh['best_cell']}(只记录不挑格升级)")
    # OAT summary lines
    oat = {}
    for name, keys in [("Hd", [(hd, 3.0, 0.20) for hd in HD_LEVELS]),
                       ("price", [(10, pr, 0.20) for pr in PRICE_LEVELS]),
                       ("amt_pct", [(10, 3.0, am) for am in AMT_LEVELS])]:
        vals = [cells[k]["merge_med"] for k in keys]
        oat[name] = dict(levels=[k[{"Hd": 0, "price": 1, "amt_pct": 2}[name]] for k in keys],
                         merge_meds=vals, min=float(min(vals)), max=float(max(vals)),
                         med=float(np.median(vals)),
                         det_colds=[cells[k]["det_cold"] for k in keys])
        log(f"OAT {uname} {name} levels={oat[name]['levels']} merge_meds=" + ",".join(f"{v:.4f}" for v in vals) + f" min={min(vals):.4f} med={np.median(vals):.4f} max={max(vals):.4f} det_colds=" + ",".join(f"{v:.4f}" for v in oat[name]['det_colds']))
    # heat slices from full3 (merge_med)
    def heat(name, row_vals, col_vals, keyfn):
        rows = []
        for rv in row_vals:
            row = [cells[keyfn(rv, cv)]["merge_med"] for cv in col_vals]
            rows.append(row)
            log(f"HEAT {uname} {name} row={rv} cols={col_vals} merge_meds=" + ",".join(f"{v:.4f}" for v in row))
        return dict(rows=row_vals, cols=col_vals, merge_meds=rows)
    heats = dict(
        Hd_x_amt_price3=heat("Hd_x_amt@price3.0", [8, 10, 12], [0.16, 0.20, 0.24], lambda r, c: (r, 3.0, c)),
        Hd_x_price_amt020=heat("Hd_x_price@amt0.20", [8, 10, 12], [2.4, 3.0, 3.6], lambda r, c: (r, c, 0.20)),
        price_x_amt_Hd10=heat("price_x_amt@Hd10", [2.4, 3.0, 3.6], [0.16, 0.20, 0.24], lambda r, c: (10, r, c)))
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        cold_det_trades=int(det_st0["ntr"]), cold_det_entries=int(det_st0["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline,
        cells=[cells[k] for k in sorted(cells)], neigh=neigh, oat=oat, heats=heats)

log("NOTE diagnostic only; no threshold rescue/no best-cell upgrade/no rule change; even if a cell passed five lines it would not be reported as pass (selection bias, five lines not judged here); formal_pass=0; execution/real slippage/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
