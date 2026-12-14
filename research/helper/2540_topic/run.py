#!/usr/bin/env python3
"""2540 滑点压力: 开盘买入滑点0/0.3/0.5/1.0%下两袖(det冷门+W4)及50/50合并终值与最大回撤, 含涨停买不进剔除计数.
复用2525/2517确定性合并引擎(冷门det amt_raw升序8槽持10日单路径 x W4 seed0..29, 50/50日再平衡,
代码末位奇偶分半). 滑点只加开盘买入价: 冷门ent_adj*=(1+s)(同2495, 每笔因子g/(1+s)-cost,
盯市同除(1+s)); W4买价=O*(1+s), 100股整手按滑点后买价重算(同393), 卖价不变, 往返成本加性扣.
档位: cost0.5% x slip{0,0.3,0.5,1.0%}主表 + slip0 x cost{0.25,1%}基线, 共6格, 选股/日历与格无关.
涨停买不进: 冷门原引擎tradable_entry=open_gap<0.095先过滤再选股, 本项复现计数不重复剔除;
W4原引擎入场带O/昨收[0.96,0.97]构造上不含涨停开盘, 本项对带前候选计数涨停开盘剔除.
assert滑点0基线: 合并中位奇2.1381/偶2.0583, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691,
合并cost0.25/1%奇2.5947/1.4534偶2.4325/1.4745(2525). 平衡滑点=相邻档log终值线性插值(合并中位=等权/1),
只标注不扫阈值选档. 真实滑点未核实只压力不升级; 不重判五线; 正式过线=0; 纸面不动真钱.
试验数: 2半x(冷门det1路径+W4 30种子)x6格+合并30x6格; 参数/权重/阈值搜索=0; 分半=代码末位奇偶.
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
# (cost, slip): 前4格主表 cost0.5%, 后2格 slip0 成本基线
COMBOS = [(0.005, 0.0), (0.005, 0.003), (0.005, 0.005), (0.005, 0.01),
          (0.0025, 0.0), (0.01, 0.0)]
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS 2halves x (cold_det_1path + W4_30seeds + merged_30seeds) x 6combos(cost0.5%xslip0/0.3/0.5/1.0% + slip0xcost0.25/1%); param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
log("SLIP_DEF buy-only: cold ent_adj*=(1+s) factor=g/(1+s)-cost mark-to-market/(1+s) (2495); W4 buy_px=O*(1+s) lot_f recomputed at slipped px (393), sell unchanged, cost additive; selection/calendar combo-invariant")
log("NOTE 只压力不立规则不升级; 正式过线=0; 真实滑点/执行口径未核实; 滚动样本外未核实")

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

# ---------- 冷门(2525引擎, 6格并行) ----------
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
limitup_open = np.isfinite(open_gap) & (open_gap >= 0.095)  # 开盘涨幅>=9.5%视为涨停买不进(原引擎tradable_entry的补集口径)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

COST_ARR = np.array([c for c, s in COMBOS]); SLIP_ARR = np.array([s for c, s in COMBOS])
def run_cold_det(cands_, a, b, K=8, Hd=10):
    """2525确定性引擎 + 6格(cost,slip)并行: 滑点只抬ent_adj, 选股不变。"""
    nc = len(COMBOS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; entries = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; entries.append((t, i))
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                g = P[t, i]/ent_adj[j]              # 毛因子(slip0)
                cap[j] *= (g/(1+SLIP_ARR) - COST_ARR)  # 2495口径: g/(1+s)-cost
                ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/ent_adj[j])/(1+SLIP_ARR)
        eq[t-a] = v.sum(0)
    return eq, dict(ntr=ntr, nent=len(entries)), entries

# ---------- W4(2525引擎 + 买入滑点) ----------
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

def w4_cand_pre(par, en):
    """带前候选(2525 w4_signals的cand): 前日首板+rp60<=0.5等, 未过开盘带。"""
    t = en-1
    return np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pmask(par))[0]

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}
    for en in range(s0, e0):
        cand = w4_cand_pre(par, en)
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[en-1, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, slip=0.0, seeds=range(30)):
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
            buy_px = O[en, i]*(1+slip)               # 滑点只加买入价
            f = lot_f(buy_px)                        # 整手按滑点后买价重算(393)
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f, buy_px=float(buy_px),
                              r=(C[x, i]/buy_px-1) if x <= b else (Cf[b, i]/buy_px-1),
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
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/z["buy_px"])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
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
def interp_breakeven(slips, terms, target):
    """相邻档log终值线性插值求终值=target的滑点; 档外返回None并标注方向。"""
    slips = np.asarray(slips, float); terms = np.asarray(terms, float)
    if terms[0] < target: return dict(s_star=None, where="below_at_slip0")
    for k in range(len(slips)-1):
        if terms[k] >= target >= terms[k+1]:
            w = (np.log(terms[k])-np.log(target))/(np.log(terms[k])-np.log(terms[k+1]))
            return dict(s_star=float(slips[k]+w*(slips[k+1]-slips[k])),
                        bracket=[float(slips[k]), float(slips[k+1])])
    return dict(s_star=None, where="above_at_max_slip")

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
EXP_MERGE_COST = {"odd": {0.0025: 2.5947, 0.01: 1.4534}, "even": {0.0025: 2.4325, 0.01: 1.4745}}
results = dict(task="2540 slippage stress: buy-side open slippage 0/0.3/0.5/1.0% at cost0.5% (+slip0 cost0.25/1% baseline), det-cold + W4 sleeves and 50/50 merged, terminal/MDD by code-last-digit parity, limit-up-unbuyable exclusion counts; descriptive stress only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 combos=[dict(cost=c, slip=s) for c, s in COMBOS],
 definition="slip buy-only: cold ent_adj*=(1+s) factor=g/(1+s)-cost (2495); W4 buy_px=O*(1+s) lot recomputed (393), sell unchanged; merged=cold det single path x W4 seed0..29 50/50 daily rebalance; limitup_open=open_gap>=0.095",
 trials="2halves x (cold_det1 + W4 30seeds + merged 30) x 6combos; param/weight/threshold search=0; split=code_last_digit_only",
 execution="未核实(真实滑点/竞价排队/成交率未实测)", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1)); gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par); elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    # 冷门涨停买不进计数: 门开信号日s的候选(mask[s]) -> 入场日t=s+1开盘
    cold_sig = cold_lu = cold_other = cold_trad = 0
    for s_ in sig_days:
        if not above[s_]: continue
        m = mask[s_]; t = s_+1
        cold_sig += int(m.sum())
        cold_lu += int((m & limitup_open[t]).sum())
        cold_trad += int((m & tradable_entry[t]).sum())
        cold_other += int((m & ~tradable_entry[t] & ~limitup_open[t]).sum())
    assert cold_sig == cold_lu + cold_trad + cold_other
    det_eq, det_st, cold_entries = run_cold_det(cands, s0, e0)
    cold_entry_lu = int(sum(1 for t, i in cold_entries if limitup_open[t, i]))
    assert cold_entry_lu == 0, "cold entry at limit-up open: engine filter broken STOP"
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"gate_open_days={gate_open}/{len(sig_days)} gateopen_signal_stockdays={cold_sig} "
        f"tradable={cold_trad} limitup_open_excluded={cold_lu} limitup_share={cold_lu/cold_sig:.4f} "
        f"other_untradable={cold_other} other_share={cold_other/cold_sig:.4f} "
        f"entries={det_st['nent']} entries_limitup_open={cold_entry_lu} trades={det_st['ntr']}")
    # W4涨停买不进计数: 带前候选 -> 开盘带过滤
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    w4_pre = w4_lu = w4_keep = w4_other = w4_nanopen = 0
    for en in range(s0+1, e0):
        cand = w4_cand_pre(par, en)
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[en-1, cand]
        w4_pre += len(cand)
        w4_lu += int((np.isfinite(op) & (op >= 1.095)).sum())
        w4_keep += int(((op >= 0.96) & (op <= 0.97)).sum())
        w4_nanopen += int((~np.isfinite(op)).sum())
    w4_other = w4_pre - w4_lu - w4_keep - w4_nanopen
    assert w4_keep == int(sum(len(v) for v in sig.values()))
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} preband_candidates={w4_pre} "
        f"band_keep_signals={w4_keep} signal_entry_days={len(sig)} "
        f"limitup_open_excluded={w4_lu} limitup_share_of_preband={w4_lu/w4_pre:.4f} "
        f"other_band_excluded={w4_other} nan_open={w4_nanopen} band=[0.96,0.97] rp60<=0.5")
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    urec = dict(univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        cold=dict(gateopen_signal_stockdays=cold_sig, tradable=cold_trad,
                  limitup_open_excluded=cold_lu, limitup_share=cold_lu/cold_sig,
                  other_untradable=cold_other, entries=int(det_st["nent"]),
                  entries_limitup_open=cold_entry_lu, trades=int(det_st["ntr"])),
        w4=dict(preband_candidates=w4_pre, band_keep_signals=w4_keep, signal_days=len(sig),
                limitup_open_excluded=w4_lu, limitup_share_of_preband=w4_lu/w4_pre,
                other_band_excluded=w4_other, nan_open=w4_nanopen),
        eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"], by_combo={})
    slip_terms = {"merged_med": [], "cold": [], "w4_med": []}
    for ci, (cost, slip) in enumerate(COMBOS):
        cold_cur = det_eq[:, ci]
        w4_runs = run_w4_segment(sig, s0, e0, cost=cost, slip=slip, seeds=range(30))
        w4_cur = np.array([r["curve"] for r in w4_runs])
        w4_entry_lu = int(sum(1 for r in w4_runs for z in r["trades"]
                              if O[z["en"], z["i"]]/Cf[z["en"]-1, z["i"]] >= 1.095))
        assert w4_entry_lu == 0
        r_cold = daily_ret(cold_cur[None, :])[0]; r_w4 = daily_ret(w4_cur)
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*r_w4, axis=1)
        fin = merged[:, -1]; w4_fin = w4_cur[:, -1]
        mdd_m = mdd_of(merged); mdd_w = mdd_of(w4_cur); mdd_c = float(mdd_of(cold_cur)[0])
        segs_m, yrs_m = seg_year_curve(merged)
        med_merged = np.median(merged, axis=0)
        wk_m = weekly_curves(med_merged[None, :])[0]; wk_e = weekly_curves(eqw_curve[None, :])[0]
        tag = f"cost{cost}_slip{slip}"
        log(f"COMBO {uname} cost={cost:.4f} slip={slip:.4f} "
            f"merged_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"merged_mdd_med={np.median(mdd_m):.4f} merged_mdd_worst={mdd_m.min():.4f} "
            f"cold_term={cold_cur[-1]:.4f} cold_mdd={mdd_c:.4f} "
            f"w4_med={np.median(w4_fin):.4f} w4_p10={np.percentile(w4_fin,10):.4f} w4_p90={np.percentile(w4_fin,90):.4f} "
            f"w4_mdd_med={np.median(mdd_w):.4f} w4_mdd_worst={mdd_w.min():.4f} "
            f"eqw={eqw_curve[-1]:.4f} merged_diff_vs_eqw={np.median(fin)-eqw_curve[-1]:+.4f} "
            f"merged_above_eqw={int(np.median(fin) > eqw_curve[-1])} merged_above_1={int(np.median(fin) > 1)} "
            f"cold_above_eqw={int(cold_cur[-1] > eqw_curve[-1])} w4_above_eqw={int(np.median(w4_fin) > eqw_curve[-1])} "
            f"seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} "
            f"yrs="+",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m))+
            f" wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f} "
            f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f} w4_entries_limitup_open={w4_entry_lu}")
        if ci == 0:
            assert round(float(np.median(fin)), 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
            assert round(float(cold_cur[-1]), 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
            log(f"REPRO_ASSERT {uname} slip0_cost0.5 merged_med={np.median(fin):.4f} expect={EXP_MERGE_MED[uname]} "
                f"det={cold_cur[-1]:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK")
        if slip == 0.0 and cost in EXP_MERGE_COST[uname]:
            assert round(float(np.median(fin)), 4) == EXP_MERGE_COST[uname][cost], "cost baseline mismatch STOP"
            log(f"REPRO_ASSERT {uname} slip0_cost{cost} merged_med={np.median(fin):.4f} expect2525={EXP_MERGE_COST[uname][cost]} OK")
        if cost == 0.005:
            slip_terms["merged_med"].append(float(np.median(fin)))
            slip_terms["cold"].append(float(cold_cur[-1]))
            slip_terms["w4_med"].append(float(np.median(w4_fin)))
        urec["by_combo"][tag] = dict(cost=cost, slip=slip,
            merged=dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                        p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd_m)),
                        mdd_worst=float(mdd_m.min()), segs=segs_m, yearly=yrs_m,
                        wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e),
                        diff_vs_eqw=float(np.median(fin)-eqw_curve[-1])),
            cold=dict(terminal=float(cold_cur[-1]), mdd=mdd_c),
            w4=dict(med=float(np.median(w4_fin)), p10=float(np.percentile(w4_fin, 10)),
                    p90=float(np.percentile(w4_fin, 90)), mdd_med=float(np.median(mdd_w)),
                    mdd_worst=float(mdd_w.min()),
                    trades_med=float(np.median([len(r['trades']) for r in w4_runs]))))
    slips_main = [s for c, s in COMBOS if c == 0.005]
    be = {}
    for nm, terms in slip_terms.items():
        for tgt_name, tgt in (("eqw", eqw_curve[-1]), ("one", 1.0)):
            r = interp_breakeven(slips_main, terms, tgt)
            be[f"{nm}_vs_{tgt_name}"] = r
            ss = f"{r['s_star']*100:.4f}%" if r["s_star"] is not None else r["where"]
            log(f"BREAKEVEN_SLIP {uname} {nm} vs_{tgt_name} target={tgt:.4f} s_star={ss} "
                f"terms=" + ",".join(f"{v:.4f}" for v in terms) + " (log-linear interp between tiers, cost0.5%)")
    urec["breakeven_slip_cost05"] = be
    results["universes"][uname] = urec

log("NOTE stress only; no rule/threshold/split/weight change; formal_pass=0; real slippage/execution/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh: json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
