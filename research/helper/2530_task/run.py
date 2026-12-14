#!/usr/bin/env python3
# 2530 两袖同跌周归因奇偶: 2522四格中同跌周(--冷跌W4跌)占比/幅度与独立基准对照, 只诊断。
# 事前写定: 复用2526/2522/2517两袖周收益构造逐字(冷门amt_raw升序8槽持10日确定性单路径 x W4 seed0..29,
# 50/50日再平衡, 代码末位奇偶分半, ISO周303周); 成本三档0.25%/0.5%/1%(0.5%档assert复现2526/2522:
# 合并中位奇2.1381/偶2.0583、冷门终值奇1.8854/偶2.2684、等权奇1.3569/偶1.3691、同涨奇0.0264/偶0.0396、
# 异号合计奇0.1023/偶0.0891、同跌奇0.0528/偶0.0429、同跌/独立奇0.8994/偶0.8502、同跌合并均值奇-0.0236/偶-0.0225)。
# 诊断量每半每档30种子中位/p10/p90: 同跌占比与周数、独立基准p冷跌*pW4跌及比值/超额、
# 同跌周内两袖/合并/等权周收益均值与中位及合并最大/最小、无条件与非同跌对照、
# 条件P(W4跌|冷跌)/P(冷跌|W4跌)vs无条件、四格++/--/+-/-+与任一零周、等权对照、
# 同跌周合并周收益算术和占全期合并周收益和/正周和/负周和份额; 0.5%档分段2021-23/2024-26+逐年同跌/独立基准。
# 只诊断不立规则不改判停不扫阈值不换分半不改权重不重判五线, 正式过线=0;
# 执行口径/真实滑点未核实; 滚动样本外未核实; 纸面不动真钱。
# 数据cache_full5_v2+bs_aligned_v2 sha256 assert同2522; 净值2021-01-04..2026-11-30。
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
COSTS = (0.0025, 0.005, 0.01)  # P2三档; 0.5%为2517复现档
DELTAS = tuple(c-0.005 for c in COSTS)  # vs原0.5%假设, pp为负=成本假设下调
TIER_LABEL = {0.005:'base_0.5000pct_orig_assumption',0.00102:'explicit_lo_0.1020pct_wan2.5',0.00127:'MAIN_explicit_median_0.1270pct_wan3.75',0.00152:'explicit_hi_0.1520pct_wan5',0.00202:'scenario_median_0.2020pct_incl_slip_scenario',0.00352:'scenario_max_0.3520pct_wan5_slipRT0.20'}
DELTA_OF = dict(zip(COSTS, DELTAS))
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS odd/even cold_det_1path + W4_30seeds + merged_30seeds @costs 0.25/0.5/1pct; co-down-week attribution per seed; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
log("NOTE 只诊断不立规则不升级; 正式过线=0; 执行口径/真实滑点未核实; 滚动样本外未核实")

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

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
EXP_COUP_MED = {"odd": 0.0264, "even": 0.0396}  # 2517/2522同涨中位(4位)
EXP_DISCORD_MED = {"odd": 0.1023, "even": 0.0891}  # 2522四格异号合计中位(4位, 0.5%档)
EXP_CODOWN_MED = {"odd": 0.0528, "even": 0.0429}  # 2526四格同跌中位(4位, 0.5%档)
EXP_CODOWN_INDEP_MED = {"odd": 0.0599, "even": 0.0505}  # 2526同跌独立基准中位
EXP_CODOWN_OVER_MED = {"odd": 0.8994, "even": 0.8502}  # 2526同跌/独立中位
EXP_CODOWN_MERGED_MEAN_MED = {"odd": -0.0236, "even": -0.0225}  # 2526同跌周合并均值中位
wk_labels = []
_iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
_wk = _iso.year.astype(str) + "-" + _iso.week.astype(str).str.zfill(2)
for g in GROUPS: wk_labels.append(_wk.iloc[g[0]])
wk_year = np.array([int(x[:4]) for x in wk_labels])

def corr(a, b):
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0: return float("nan")
    return float(np.corrcoef(a, b)[0, 1])
def spear(a, b):
    if len(a) < 3: return float("nan")
    return float(stats.spearmanr(a, b).statistic)
def q3(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) == 0:
        return dict(med=float("nan"), p10=float("nan"), p90=float("nan"),
                    mean=float("nan"), min=float("nan"), max=float("nan"))
    return dict(med=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)), mean=float(x.mean()),
                min=float(x.min()), max=float(x.max()))

results = dict(task="2530 两袖同跌周归因奇偶(2522四格同跌周占比/幅度与独立基准对照, 只诊断)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND),
               costs=list(COSTS), nweeks=len(GROUPS),
               definition="ISO周收益(周末/周首前日-1); 冷门确定性单路径 x W4 seed0..29; 合并50/50日再平衡; 同跌=--冷跌W4跌; 独立基准--=p冷跌*pW4跌(同涨=p冷涨*pW4涨, +-=p冷涨*pW4跌, -+=p冷跌*pW4涨); 四格++/--/+/-+及任一零周",
               trials="odd/even cold_det 1path + W4 30seeds + merged 30seeds @0.25/0.5/1%; param/weight/threshold search=0; split=code_last_digit_only",
               execution="未核实(T+1/整手/停牌涨跌停/现金净额/真实滑点未实测, 同2486)",
               rolling_oos="未核实（本项未做滚动样本外）",
               formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)} wk_first={wk_labels[0]} wk_last={wk_labels[-1]}")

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
    we = weekly_curves(EQW[uname]["curve"])[0]
    by_cost = {}
    w4_trades_med = None
    for cost in COSTS:
        ci = COSTS.index(cost)
        w4_runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        if w4_trades_med is None:
            w4_trades_med = float(np.median([len(r['trades']) for r in w4_runs]))
            log(f"SELECTED {uname} cold_det_trades={det_st['ntr']} cold_det_entries={det_st['nent']} "
                f"w4_trades_med={w4_trades_med:.0f}")
        cold_cur = det_eq[:, ci]
        w4_cur = np.array([r["curve"] for r in w4_runs])
        r_cold = daily_ret(cold_cur[None, :])[0]
        r_w4 = daily_ret(w4_cur)
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*r_w4, axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        if cost == 0.005:
            assert round(float(np.median(fin)), 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
            assert round(float(cold_cur[-1]), 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
            assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
        log(f"BASELINE {uname} cost={cost:.4f} merge_med={np.median(fin):.4f} "
            f"p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} "
            f"det_cold={cold_cur[-1]:.4f} w4_term_med={np.median([r['terminal'] for r in w4_runs]):.4f} "
            f"eqw={EQW[uname]['terminal']:.4f}")
        wc = weekly_curves(cold_cur)[0]           # (303,)
        ww = weekly_curves(w4_cur)                # (30,303)
        wm = weekly_curves(merged)
        per = []
        for k in range(30):
            a, b, m = wc, ww[k], wm[k]
            coup = (a > 0) & (b > 0); codown = (a < 0) & (b < 0)
            pm_ = (a > 0) & (b < 0); mp_ = (a < 0) & (b > 0)
            anyzero = (np.abs(a) <= 1e-12) | (np.abs(b) <= 1e-12)
            act = np.abs(b) > 1e-12
            pcu, pwu = float((a > 0).mean()), float((b > 0).mean())
            pcd, pwd = float((a < 0).mean()), float((b < 0).mean())
            indep = pcu * pwu; indep_dn = pcd * pwd
            disc = pm_ | mp_
            indep_pm = pcu * pwd; indep_mp = pcd * pwu; indep_disc = indep_pm + indep_mp
            def mm(x, sel):
                return float(x[sel].mean()) if sel.any() else float("nan")
            def md(x, sel):
                return float(np.median(x[sel])) if sel.any() else float("nan")
            per.append(dict(
                pearson=corr(a, b),
                coup_frac=float(coup.mean()), coup_n=int(coup.sum()),
                codown_frac=float(codown.mean()), pm_frac=float(pm_.mean()),
                mp_frac=float(mp_.mean()), anyzero_frac=float(anyzero.mean()),
                discord_frac=float((pm_ | mp_).mean()),
                p_cold_up=pcu, p_w4_up=pwu, p_cold_down=pcd, p_w4_down=pwd,
                frac_cold_zero=float((np.abs(a) <= 1e-12).mean()),
                frac_w4_zero=float((np.abs(b) <= 1e-12).mean()),
                indep_coup=float(indep),
                coup_over_indep=float(coup.mean()/indep) if indep > 0 else float("nan"),
                coup_excess=float(coup.mean() - indep),
                indep_codown=float(indep_dn),
                codown_over_indep=float(codown.mean()/indep_dn) if indep_dn > 0 else float("nan"),
                p_w4up_given_coldup=float(b[a > 0].__gt__(0).mean()) if (a > 0).any() else float("nan"),
                p_coldup_given_w4up=float(a[b > 0].__gt__(0).mean()) if (b > 0).any() else float("nan"),
                coup_frac_active=float(coup[act].mean()) if act.any() else float("nan"),
                n_active=int(act.sum()),
                coup_cold_mean=mm(a, coup), coup_cold_med=md(a, coup),
                coup_w4_mean=mm(b, coup), coup_w4_med=md(b, coup),
                coup_merged_mean=mm(m, coup), coup_merged_med=md(m, coup),
                coup_merged_max=float(m[coup].max()) if coup.any() else float("nan"),
                coup_eqw_mean=mm(we, coup), coup_eqw_med=md(we, coup),
                p_eqw_up_given_coup=float((we[coup] > 0).mean()) if coup.any() else float("nan"),
                noncoup_merged_mean=mm(m, ~coup), noncoup_eqw_mean=mm(we, ~coup),
                codown_merged_mean=mm(m, codown),
                uncond_cold_mean=float(a.mean()), uncond_cold_med=float(np.median(a)),
                uncond_w4_mean=float(b.mean()), uncond_w4_med=float(np.median(b)),
                uncond_merged_mean=float(m.mean()), uncond_merged_med=float(np.median(m)),
                coup_merged_sum_share=float(m[coup].sum()/m.sum()) if m.sum() != 0 else float("nan"),
                coup_merged_pos_share=float(m[coup].sum()/m[m > 0].sum()) if (m > 0).any() else float("nan"),
                coup_cold_sum_share=float(a[coup].sum()/a.sum()) if a.sum() != 0 else float("nan"),
                coup_w4_sum_share=float(b[coup].sum()/b.sum()) if b.sum() != 0 else float("nan"),
                pm_n=int(pm_.sum()), mp_n=int(mp_.sum()), discord_n=int(disc.sum()),
                indep_pm=float(indep_pm), indep_mp=float(indep_mp), indep_discord=float(indep_disc),
                pm_over_indep=float(pm_.mean()/indep_pm) if indep_pm > 0 else float("nan"),
                mp_over_indep=float(mp_.mean()/indep_mp) if indep_mp > 0 else float("nan"),
                discord_over_indep=float(disc.mean()/indep_disc) if indep_disc > 0 else float("nan"),
                pm_excess=float(pm_.mean() - indep_pm), mp_excess=float(mp_.mean() - indep_mp),
                discord_excess=float(disc.mean() - indep_disc),
                p_w4down_given_coldup=float((b[a > 0] < 0).mean()) if (a > 0).any() else float("nan"),
                p_w4up_given_colddown=float((b[a < 0] > 0).mean()) if (a < 0).any() else float("nan"),
                p_coldup_given_w4down=float((a[b < 0] > 0).mean()) if (b < 0).any() else float("nan"),
                p_colddown_given_w4up=float((a[b > 0] < 0).mean()) if (b > 0).any() else float("nan"),
                disc_cold_mean=mm(a, disc), disc_cold_med=md(a, disc),
                disc_w4_mean=mm(b, disc), disc_w4_med=md(b, disc),
                disc_merged_mean=mm(m, disc), disc_merged_med=md(m, disc),
                disc_merged_max=float(m[disc].max()) if disc.any() else float("nan"),
                disc_merged_min=float(m[disc].min()) if disc.any() else float("nan"),
                disc_eqw_mean=mm(we, disc), disc_eqw_med=md(we, disc),
                p_eqw_up_given_disc=float((we[disc] > 0).mean()) if disc.any() else float("nan"),
                p_merged_up_given_disc=float((m[disc] > 0).mean()) if disc.any() else float("nan"),
                nondisc_merged_mean=mm(m, ~disc), nondisc_eqw_mean=mm(we, ~disc),
                disc_merged_sum_share=float(m[disc].sum()/m.sum()) if m.sum() != 0 else float("nan"),
                disc_merged_pos_share=float(m[disc].sum()/m[m > 0].sum()) if (m > 0).any() else float("nan"),
                disc_merged_neg_share=float(m[disc].sum()/m[m < 0].sum()) if (m < 0).any() else float("nan"),
                disc_cold_sum_share=float(a[disc].sum()/a.sum()) if a.sum() != 0 else float("nan"),
                disc_w4_sum_share=float(b[disc].sum()/b.sum()) if b.sum() != 0 else float("nan"),
                pm_cold_mean=mm(a, pm_), pm_cold_med=md(a, pm_),
                pm_w4_mean=mm(b, pm_), pm_w4_med=md(b, pm_),
                pm_merged_mean=mm(m, pm_), pm_merged_med=md(m, pm_),
                pm_eqw_mean=mm(we, pm_), pm_eqw_med=md(we, pm_),
                p_eqw_up_given_pm=float((we[pm_] > 0).mean()) if pm_.any() else float("nan"),
                p_merged_up_given_pm=float((m[pm_] > 0).mean()) if pm_.any() else float("nan"),
                pm_merged_sum_share=float(m[pm_].sum()/m.sum()) if m.sum() != 0 else float("nan"),
                mp_cold_mean=mm(a, mp_), mp_cold_med=md(a, mp_),
                mp_w4_mean=mm(b, mp_), mp_w4_med=md(b, mp_),
                mp_merged_mean=mm(m, mp_), mp_merged_med=md(m, mp_),
                mp_eqw_mean=mm(we, mp_), mp_eqw_med=md(we, mp_),
                p_eqw_up_given_mp=float((we[mp_] > 0).mean()) if mp_.any() else float("nan"),
                p_merged_up_given_mp=float((m[mp_] > 0).mean()) if mp_.any() else float("nan"),
                mp_merged_sum_share=float(m[mp_].sum()/m.sum()) if m.sum() != 0 else float("nan"),
                disc_frac_active=float(disc[act].mean()) if act.any() else float("nan"),
                codown_n=int(codown.sum()),
                codown_excess=float(codown.mean() - indep_dn),
                codown_cold_mean=mm(a, codown), codown_cold_med=md(a, codown),
                codown_w4_mean=mm(b, codown), codown_w4_med=md(b, codown),
                codown_merged_med=md(m, codown),
                codown_merged_max=float(m[codown].max()) if codown.any() else float("nan"),
                codown_merged_min=float(m[codown].min()) if codown.any() else float("nan"),
                codown_eqw_mean=mm(we, codown), codown_eqw_med=md(we, codown),
                p_eqw_up_given_codown=float((we[codown] > 0).mean()) if codown.any() else float("nan"),
                p_merged_up_given_codown=float((m[codown] > 0).mean()) if codown.any() else float("nan"),
                noncodown_merged_mean=mm(m, ~codown), noncodown_eqw_mean=mm(we, ~codown),
                codown_merged_sum_share=float(m[codown].sum()/m.sum()) if m.sum() != 0 else float("nan"),
                codown_merged_pos_share=float(m[codown].sum()/m[m > 0].sum()) if (m > 0).any() else float("nan"),
                codown_merged_neg_share=float(m[codown].sum()/m[m < 0].sum()) if (m < 0).any() else float("nan"),
                codown_cold_sum_share=float(a[codown].sum()/a.sum()) if a.sum() != 0 else float("nan"),
                codown_w4_sum_share=float(b[codown].sum()/b.sum()) if b.sum() != 0 else float("nan"),
                p_w4down_given_colddown=float((b[a < 0] < 0).mean()) if (a < 0).any() else float("nan"),
                p_colddown_given_w4down=float((a[b < 0] < 0).mean()) if (b < 0).any() else float("nan"),
                codown_frac_active=float(codown[act].mean()) if act.any() else float("nan"),
                eqw_up_frac=float((we > 0).mean()), eqw_wk_mean=float(we.mean()),
                eqw_wk_med=float(np.median(we)),
                corr_cold_eqw=corr(a, we), corr_w4_eqw=corr(b, we),
                merged_best_wk=float(m.max()), merged_worst_wk=float(m.min())))
        agg = {key: q3([pp[key] for pp in per]) for key in per[0].keys()}
        if cost == 0.005:
            assert round(agg['coup_frac']['med'], 4) == EXP_COUP_MED[uname], f"coup med mismatch {uname} STOP"
            assert round(agg['discord_frac']['med'], 4) == EXP_DISCORD_MED[uname], f"discord med mismatch {uname} STOP"
            assert round(agg['codown_frac']['med'], 4) == EXP_CODOWN_MED[uname], f"codown med mismatch {uname} STOP"
            assert round(agg['indep_codown']['med'], 4) == EXP_CODOWN_INDEP_MED[uname], f"codown indep mismatch {uname} STOP"
            assert round(agg['codown_over_indep']['med'], 4) == EXP_CODOWN_OVER_MED[uname], f"codown over mismatch {uname} STOP"
            assert round(agg['codown_merged_mean']['med'], 4) == EXP_CODOWN_MERGED_MEAN_MED[uname], f"codown merged mean mismatch {uname} STOP"
        A = agg
        log(f"CODOWN {uname} cost={cost:.4f} codown_frac_med={A['codown_frac']['med']:.4f} "
            f"p10={A['codown_frac']['p10']:.4f} p90={A['codown_frac']['p90']:.4f} codown_n_med={A['codown_n']['med']:.0f}/{len(GROUPS)} "
            f"p_cold_down={A['p_cold_down']['med']:.4f} p_w4_down_med={A['p_w4_down']['med']:.4f} "
            f"indep_codown_med={A['indep_codown']['med']:.4f} codown_over_indep_med={A['codown_over_indep']['med']:.4f} "
            f"p10={A['codown_over_indep']['p10']:.4f} p90={A['codown_over_indep']['p90']:.4f} "
            f"codown_excess_med={A['codown_excess']['med']:.4f} "
            f"p_w4down|colddown_med={A['p_w4down_given_colddown']['med']:.4f} vs_p_w4down={A['p_w4_down']['med']:.4f} "
            f"p_colddown|w4down_med={A['p_colddown_given_w4down']['med']:.4f} vs_p_cold_down={A['p_cold_down']['med']:.4f} "
            f"codown_frac_active_med={A['codown_frac_active']['med']:.4f} n_active_med={A['n_active']['med']:.0f} pearson_med={A['pearson']['med']:.4f}")
        log(f"MAGCODOWN {uname} cost={cost:.4f} codown_cold_mean_med={A['codown_cold_mean']['med']:.4f} codown_cold_med_med={A['codown_cold_med']['med']:.4f} "
            f"codown_w4_mean_med={A['codown_w4_mean']['med']:.4f} codown_w4_med_med={A['codown_w4_med']['med']:.4f} "
            f"codown_merged_mean_med={A['codown_merged_mean']['med']:.4f} codown_merged_med_med={A['codown_merged_med']['med']:.4f} "
            f"codown_merged_max_med={A['codown_merged_max']['med']:.4f} codown_merged_min_med={A['codown_merged_min']['med']:.4f} "
            f"p_merged_up|codown_med={A['p_merged_up_given_codown']['med']:.4f} "
            f"uncond_cold_mean={A['uncond_cold_mean']['med']:.4f} uncond_w4_mean_med={A['uncond_w4_mean']['med']:.4f} "
            f"uncond_merged_mean_med={A['uncond_merged_mean']['med']:.4f} noncodown_merged_mean_med={A['noncodown_merged_mean']['med']:.4f} "
            f"codown_merged_sum_share_med={A['codown_merged_sum_share']['med']:.4f} codown_merged_pos_share_med={A['codown_merged_pos_share']['med']:.4f} "
            f"codown_merged_neg_share_med={A['codown_merged_neg_share']['med']:.4f} "
            f"codown_cold_sum_share_med={A['codown_cold_sum_share']['med']:.4f} codown_w4_sum_share_med={A['codown_w4_sum_share']['med']:.4f}")
        log(f"DISCORD {uname} cost={cost:.4f} discord_frac_med={A['discord_frac']['med']:.4f} "
            f"p10={A['discord_frac']['p10']:.4f} p90={A['discord_frac']['p90']:.4f} discord_n_med={A['discord_n']['med']:.0f}/{len(GROUPS)} "
            f"pm_frac_med={A['pm_frac']['med']:.4f} pm_n_med={A['pm_n']['med']:.0f} mp_frac_med={A['mp_frac']['med']:.4f} mp_n_med={A['mp_n']['med']:.0f} "
            f"p_cold_up={A['p_cold_up']['med']:.4f} p_cold_down={A['p_cold_down']['med']:.4f} p_w4_up_med={A['p_w4_up']['med']:.4f} p_w4_down_med={A['p_w4_down']['med']:.4f} "
            f"indep_pm_med={A['indep_pm']['med']:.4f} indep_mp_med={A['indep_mp']['med']:.4f} indep_discord_med={A['indep_discord']['med']:.4f} "
            f"discord_over_indep_med={A['discord_over_indep']['med']:.4f} p10={A['discord_over_indep']['p10']:.4f} p90={A['discord_over_indep']['p90']:.4f} "
            f"pm_over_indep_med={A['pm_over_indep']['med']:.4f} mp_over_indep_med={A['mp_over_indep']['med']:.4f} "
            f"discord_excess_med={A['discord_excess']['med']:.4f} pm_excess_med={A['pm_excess']['med']:.4f} mp_excess_med={A['mp_excess']['med']:.4f} pearson_med={A['pearson']['med']:.4f}")
        log(f"MAGDISC {uname} cost={cost:.4f} disc_cold_mean_med={A['disc_cold_mean']['med']:.4f} disc_cold_med_med={A['disc_cold_med']['med']:.4f} "
            f"disc_w4_mean_med={A['disc_w4_mean']['med']:.4f} disc_w4_med_med={A['disc_w4_med']['med']:.4f} "
            f"disc_merged_mean_med={A['disc_merged_mean']['med']:.4f} disc_merged_med_med={A['disc_merged_med']['med']:.4f} "
            f"disc_merged_max_med={A['disc_merged_max']['med']:.4f} disc_merged_min_med={A['disc_merged_min']['med']:.4f} "
            f"pm_cold_mean_med={A['pm_cold_mean']['med']:.4f} pm_cold_med_med={A['pm_cold_med']['med']:.4f} pm_w4_mean_med={A['pm_w4_mean']['med']:.4f} pm_w4_med_med={A['pm_w4_med']['med']:.4f} "
            f"pm_merged_mean_med={A['pm_merged_mean']['med']:.4f} pm_merged_med_med={A['pm_merged_med']['med']:.4f} "
            f"mp_cold_mean_med={A['mp_cold_mean']['med']:.4f} mp_cold_med_med={A['mp_cold_med']['med']:.4f} mp_w4_mean_med={A['mp_w4_mean']['med']:.4f} mp_w4_med_med={A['mp_w4_med']['med']:.4f} "
            f"mp_merged_mean_med={A['mp_merged_mean']['med']:.4f} mp_merged_med_med={A['mp_merged_med']['med']:.4f} "
            f"uncond_cold_mean={A['uncond_cold_mean']['med']:.4f} uncond_cold_med={A['uncond_cold_med']['med']:.4f} "
            f"uncond_w4_mean_med={A['uncond_w4_mean']['med']:.4f} uncond_w4_med_med={A['uncond_w4_med']['med']:.4f} "
            f"uncond_merged_mean_med={A['uncond_merged_mean']['med']:.4f} nondisc_merged_mean_med={A['nondisc_merged_mean']['med']:.4f} "
            f"p_merged_up|disc_med={A['p_merged_up_given_disc']['med']:.4f} p_merged_up|pm_med={A['p_merged_up_given_pm']['med']:.4f} p_merged_up|mp_med={A['p_merged_up_given_mp']['med']:.4f} "
            f"disc_merged_sum_share_med={A['disc_merged_sum_share']['med']:.4f} disc_merged_pos_share_med={A['disc_merged_pos_share']['med']:.4f} disc_merged_neg_share_med={A['disc_merged_neg_share']['med']:.4f} "
            f"pm_merged_sum_share_med={A['pm_merged_sum_share']['med']:.4f} mp_merged_sum_share_med={A['mp_merged_sum_share']['med']:.4f} "
            f"disc_cold_sum_share_med={A['disc_cold_sum_share']['med']:.4f} disc_w4_sum_share_med={A['disc_w4_sum_share']['med']:.4f}")
        log(f"CELLS {uname} cost={cost:.4f} pp={A['coup_frac']['med']:.4f} mm={A['codown_frac']['med']:.4f} "
            f"pm_coldup_w4down={A['pm_frac']['med']:.4f} mp_colddown_w4up={A['mp_frac']['med']:.4f} "
            f"anyzero={A['anyzero_frac']['med']:.4f} discord={A['discord_frac']['med']:.4f} "
            f"cold_zero={A['frac_cold_zero']['med']:.4f} w4_zero_med={A['frac_w4_zero']['med']:.4f} "
            f"p_w4up|coldup_med={A['p_w4up_given_coldup']['med']:.4f} vs_p_w4up={A['p_w4_up']['med']:.4f} "
            f"p_coldup|w4up_med={A['p_coldup_given_w4up']['med']:.4f} vs_p_cold_up={A['p_cold_up']['med']:.4f} "
            f"indep_codown_med={A['indep_codown']['med']:.4f} codown_over_indep_med={A['codown_over_indep']['med']:.4f} "
            f"codown_merged_mean_med={A['codown_merged_mean']['med']:.4f} "
            f"coup_frac_active_med={A['coup_frac_active']['med']:.4f} disc_frac_active_med={A['disc_frac_active']['med']:.4f} n_active_med={A['n_active']['med']:.0f} "
            f"p_w4down|coldup_med={A['p_w4down_given_coldup']['med']:.4f} vs_p_w4down={A['p_w4_down']['med']:.4f} "
            f"p_w4up|colddown_med={A['p_w4up_given_colddown']['med']:.4f} vs_p_w4up={A['p_w4_up']['med']:.4f} "
            f"p_coldup|w4down_med={A['p_coldup_given_w4down']['med']:.4f} vs_p_cold_up={A['p_cold_up']['med']:.4f} "
            f"p_colddown|w4up_med={A['p_colddown_given_w4up']['med']:.4f} vs_p_cold_down={A['p_cold_down']['med']:.4f}")
        log(f"EQWCTRL {uname} cost={cost:.4f} eqw_up_frac={A['eqw_up_frac']['med']:.4f} eqw_wk_mean={A['eqw_wk_mean']['med']:.4f} "
            f"eqw_wk_med={A['eqw_wk_med']['med']:.4f} disc_eqw_mean_med={A['disc_eqw_mean']['med']:.4f} "
            f"disc_eqw_med_med={A['disc_eqw_med']['med']:.4f} p_eqw_up|disc_med={A['p_eqw_up_given_disc']['med']:.4f} "
            f"pm_eqw_mean_med={A['pm_eqw_mean']['med']:.4f} pm_eqw_med_med={A['pm_eqw_med']['med']:.4f} p_eqw_up|pm_med={A['p_eqw_up_given_pm']['med']:.4f} "
            f"mp_eqw_mean_med={A['mp_eqw_mean']['med']:.4f} mp_eqw_med_med={A['mp_eqw_med']['med']:.4f} p_eqw_up|mp_med={A['p_eqw_up_given_mp']['med']:.4f} "
            f"nondisc_eqw_mean_med={A['nondisc_eqw_mean']['med']:.4f} "
            f"codown_eqw_mean_med={A['codown_eqw_mean']['med']:.4f} codown_eqw_med_med={A['codown_eqw_med']['med']:.4f} "
            f"p_eqw_up|codown_med={A['p_eqw_up_given_codown']['med']:.4f} noncodown_eqw_mean_med={A['noncodown_eqw_mean']['med']:.4f} "
            f"corr_cold_eqw={A['corr_cold_eqw']['med']:.4f} corr_w4_eqw_med={A['corr_w4_eqw']['med']:.4f} "
            f"merged_best_wk_med={A['merged_best_wk']['med']:.4f} merged_worst_wk_med={A['merged_worst_wk']['med']:.4f}")
        crec = dict(cost=cost, merge_med=float(np.median(fin)),
                    merge_p10=float(np.percentile(fin, 10)), merge_p90=float(np.percentile(fin, 90)),
                    mdd_med=float(np.median(mdd)), det_cold_terminal=float(cold_cur[-1]),
                    w4_terminal_med=float(np.median([r['terminal'] for r in w4_runs])),
                    agg=agg)
        if cost == 0.005:
            segs = {}
            for lab, sel in [("2021-2023", wk_year <= 2023), ("2024-2026", wk_year >= 2024)] + \
                            [(str(y), wk_year == y) for y in range(2021, 2027)]:
                cf, ind, rat, cmm, cn, pmf, mpf = [], [], [], [], [], [], []
                cdf, cdi, cdr, cdm, cdn = [], [], [], [], []
                for k in range(30):
                    a, b, m = wc[sel], ww[k][sel], wm[k][sel]
                    pm_ = (a > 0) & (b < 0); mp_ = (a < 0) & (b > 0); disc = pm_ | mp_
                    ii = float((a > 0).mean() * (b < 0).mean() + (a < 0).mean() * (b > 0).mean())
                    cf.append(float(disc.mean())); ind.append(ii)
                    rat.append(float(disc.mean()/ii) if ii > 0 else float("nan"))
                    cmm.append(float(m[disc].mean()) if disc.any() else float("nan"))
                    cn.append(int(disc.sum())); pmf.append(float(pm_.mean())); mpf.append(float(mp_.mean()))
                    cd = (a < 0) & (b < 0)
                    ci_ = float((a < 0).mean() * (b < 0).mean())
                    cdf.append(float(cd.mean())); cdi.append(ci_)
                    cdr.append(float(cd.mean()/ci_) if ci_ > 0 else float("nan"))
                    cdm.append(float(m[cd].mean()) if cd.any() else float("nan"))
                    cdn.append(int(cd.sum()))
                segs[lab] = dict(nweeks=int(sel.sum()), discord_frac=q3(cf), indep_discord=q3(ind),
                                 discord_over_indep=q3(rat), discord_merged_mean=q3(cmm), discord_n=q3(cn),
                                 pm_frac=q3(pmf), mp_frac=q3(mpf),
                                 codown_frac=q3(cdf), indep_codown=q3(cdi),
                                 codown_over_indep=q3(cdr), codown_merged_mean=q3(cdm),
                                 codown_n=q3(cdn))
                log(f"SEG {uname} {lab} nweeks={int(sel.sum())} discord_frac_med={segs[lab]['discord_frac']['med']:.4f} "
                    f"indep_med={segs[lab]['indep_discord']['med']:.4f} ratio_med={segs[lab]['discord_over_indep']['med']:.4f} "
                    f"discord_n_med={segs[lab]['discord_n']['med']:.0f} pm_frac_med={segs[lab]['pm_frac']['med']:.4f} mp_frac_med={segs[lab]['mp_frac']['med']:.4f} "
                    f"discord_merged_mean_med={segs[lab]['discord_merged_mean']['med']:.4f} "
                    f"codown_frac_med={segs[lab]['codown_frac']['med']:.4f} codown_indep_med={segs[lab]['indep_codown']['med']:.4f} "
                    f"codown_ratio_med={segs[lab]['codown_over_indep']['med']:.4f} codown_n_med={segs[lab]['codown_n']['med']:.0f} "
                    f"codown_merged_mean_med={segs[lab]['codown_merged_mean']['med']:.4f}")
            crec["segs"] = segs
        by_cost[str(cost)] = crec
    urec = dict(univ_main=int((main&pm).sum()),
                cold_det_trades=int(det_st['ntr']), cold_det_entries=int(det_st['nent']),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=w4_trades_med,
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                eqw_terminal=EQW[uname]["terminal"], by_cost=by_cost)
    results["universes"][uname] = urec

log("VERDICT 见CODOWN/MAGCODOWN/CELLS/EQWCTRL两半三档; 只诊断不立规则不改判停不扫阈值不换分半 执行口径/真实滑点未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
