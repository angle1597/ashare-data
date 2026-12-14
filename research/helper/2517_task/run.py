#!/usr/bin/env python3
# 2517 W4袖与冷门袖周相关奇偶: 合并两袖周收益相关/同跌周占比, 判合并分散是否来自低相关, 只诊断。
# 事前写定: 复用2486/2501确定性合并引擎逐字(冷门amt_raw升序8槽持10日单路径 x W4 seed0..29,
# 50/50日再平衡, 代码末位奇偶分半, 往返成本0.5%单档); assert复现合并中位奇2.1381/偶2.0583(2462)、
# 确定性冷门终值奇1.8854/偶2.2684(2406)、等权奇1.3569/偶1.3691。
# 周收益=ISO年-周(303周)周末/周首前日-1; 诊断量每半30种子中位/p10/p90: Pearson/Spearman周相关、
# 同跌/同涨/异号周占比、条件同跌、独立基准p冷跌*pW4跌、周sd与分散比sd合并/(0.5sd冷+0.5sdW4)、
# rho=1反事实方差削减、beta。现金稀释对照(事前写定): W4现金约93-94%(2486)大量零周机械压低相关,
# 并列W4周收益!=0活跃周内相关/同跌、两袖均非零周相关, 只对照不挑口径。分段2021-23/2024-26+逐年;
# 两袖与等权周相关对照; 同跌周内平均收益。只诊断不立规则/不扫阈值/不换分半/不改权重/不重判五线,
# 正式过线=0; 执行口径/真实滑点未核实; 滚动样本外未核实; 纸面不动真钱。
# 数据cache_full5_v2+bs_aligned_v2 sha256 assert同2486; 净值2021-01-04..2026-11-30。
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
COSTS = (0.005,)  # 2517只0.5%基线档
DELTAS = tuple(c-0.005 for c in COSTS)  # vs原0.5%假设, pp为负=成本假设下调
TIER_LABEL = {0.005:'base_0.5000pct_orig_assumption',0.00102:'explicit_lo_0.1020pct_wan2.5',0.00127:'MAIN_explicit_median_0.1270pct_wan3.75',0.00152:'explicit_hi_0.1520pct_wan5',0.00202:'scenario_median_0.2020pct_incl_slip_scenario',0.00352:'scenario_max_0.3520pct_wan5_slipRT0.20'}
DELTA_OF = dict(zip(COSTS, DELTAS))
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS odd/even cold_det_1path + W4_30seeds + merged_30seeds @0.5% only; weekly_corr/co-down/vol-decomp per seed; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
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
    return dict(med=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)), mean=float(x.mean()),
                min=float(x.min()), max=float(x.max()))

results = dict(task="2517 W4袖与冷门袖周相关奇偶(合并两袖周收益相关/同跌周占比, 判合并分散是否来自低相关, 只诊断)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND),
               cost=0.005, nweeks=len(GROUPS),
               definition="ISO周收益(周末/周首前日-1); 冷门确定性单路径 x W4 seed0..29; 合并50/50日再平衡; 同跌=两袖周收益同<0; 活跃周=W4周收益!=0",
               trials="odd/even cold_det 1path + W4 30seeds + merged 30seeds @0.5%; param/weight/threshold search=0; split=code_last_digit_only",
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
    w4_runs = run_w4_segment(sig, s0, e0, cost=0.005, seeds=range(30))
    log(f"SELECTED {uname} cold_det_trades={det_st['ntr']} cold_det_entries={det_st['nent']} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f}")
    cold_cur = det_eq[:, 0]
    w4_cur = np.array([r["curve"] for r in w4_runs])
    r_cold = daily_ret(cold_cur[None, :])[0]
    r_w4 = daily_ret(w4_cur)
    merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*r_w4, axis=1)
    fin = merged[:, -1]
    ext = np.hstack([np.ones((len(merged), 1)), merged])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    assert round(float(np.median(fin)), 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(float(cold_cur[-1]), 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
    log(f"BASELINE {uname} merge_med={np.median(fin):.4f} target2462={EXP_MERGE_MED[uname]} "
        f"p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} "
        f"det_cold={cold_cur[-1]:.4f} target2406={EXP_DET_COLD05[uname]} "
        f"w4_term_med={np.median([r['terminal'] for r in w4_runs]):.4f} "
        f"eqw={EQW[uname]['terminal']:.4f} target={EXP_EQW[uname]}")
    wc = weekly_curves(cold_cur)[0]           # (303,)
    ww = weekly_curves(w4_cur)                # (30,303)
    wm = weekly_curves(merged)
    we = weekly_curves(EQW[uname]["curve"])[0]
    per = []
    for k in range(30):
        a, b, m = wc, ww[k], wm[k]
        act = np.abs(b) > 1e-12
        bothnz = act & (np.abs(a) > 1e-12)
        codown = (a < 0) & (b < 0); coup = (a > 0) & (b > 0)
        sd_c, sd_w, sd_m = a.std(ddof=1), b.std(ddof=1), m.std(ddof=1)
        var_rho1 = (0.5*sd_c + 0.5*sd_w)**2
        per.append(dict(
            pearson=corr(a, b), spearman=spear(a, b),
            pearson_active=corr(a[act], b[act]), spearman_active=spear(a[act], b[act]),
            pearson_bothnz=corr(a[bothnz], b[bothnz]),
            n_active=int(act.sum()), n_bothnz=int(bothnz.sum()),
            frac_cold_down=float((a < 0).mean()), frac_w4_down=float((b < 0).mean()),
            frac_w4_zero=float((np.abs(b) <= 1e-12).mean()),
            frac_cold_zero=float((np.abs(a) <= 1e-12).mean()),
            codown_frac=float(codown.mean()), coup_frac=float(coup.mean()),
            discord_frac=float((((a < 0) & (b > 0)) | ((a > 0) & (b < 0))).mean()),
            codown_active_frac=float(codown[act].mean()) if act.any() else float("nan"),
            p_w4down_given_colddown=float(b[a < 0].__lt__(0).mean()),
            p_colddown_given_w4down=float(a[b < 0].__lt__(0).mean()) if (b < 0).any() else float("nan"),
            indep_codown=float((a < 0).mean() * (b < 0).mean()),
            sd_cold=float(sd_c), sd_w4=float(sd_w), sd_merged=float(sd_m),
            div_ratio=float(sd_m / (0.5*sd_c + 0.5*sd_w)),
            var_cut_vs_rho1=float(1 - sd_m**2 / var_rho1),
            beta_w4_on_cold=float(np.cov(b, a, ddof=1)[0, 1] / np.var(a, ddof=1)),
            corr_w4_eqw=corr(b, we),
            wk_mean_cold=float(a.mean()), wk_mean_w4=float(b.mean()), wk_mean_merged=float(m.mean()),
            codown_wk_mean_merged=float(m[codown].mean()) if codown.any() else float("nan"),
            codown_wk_mean_cold=float(a[codown].mean()) if codown.any() else float("nan"),
            codown_wk_mean_w4=float(b[codown].mean()) if codown.any() else float("nan"),
            approx_gap=float(np.abs(m - 0.5*(a + b)).mean()),
            merged_worst_wk=float(m.min())))
    keys = list(per[0].keys())
    agg = {key: q3([p[key] for p in per]) for key in keys}
    # 分段/逐年相关(种子中位)
    segs = {}
    for lab, sel in [("2021-2023", wk_year <= 2023), ("2024-2026", wk_year >= 2024)] + \
                    [(str(y), wk_year == y) for y in range(2021, 2027)]:
        cs = [corr(wc[sel], ww[k][sel]) for k in range(30)]
        ca = [corr(wc[sel & (np.abs(ww[k]) > 1e-12)], ww[k][sel & (np.abs(ww[k]) > 1e-12)]) for k in range(30)]
        cd = [float(((wc[sel] < 0) & (ww[k][sel] < 0)).mean()) for k in range(30)]
        segs[lab] = dict(nweeks=int(sel.sum()), pearson=q3(cs), pearson_active=q3(ca), codown_frac=q3(cd), n_active=q3([int((sel & (np.abs(ww[k]) > 1e-12)).sum()) for k in range(30)]))
    urec = dict(univ_main=int((main&pm).sum()),
                cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                merge_med=float(np.median(fin)), merge_p10=float(np.percentile(fin, 10)),
                merge_p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                det_cold_terminal=float(cold_cur[-1]),
                w4_terminal_med=float(np.median([r["terminal"] for r in w4_runs])),
                eqw_terminal=EQW[uname]["terminal"],
                corr_cold_eqw=corr(wc, we),
                cold_wk_mean=float(wc.mean()), cold_wk_sd=float(wc.std(ddof=1)),
                cold_down_frac=float((wc < 0).mean()), cold_zero_frac=float((np.abs(wc) <= 1e-12).mean()),
                eqw_wk_sd=float(we.std(ddof=1)),
                agg=agg, segs=segs)
    results["universes"][uname] = urec
    A = agg
    log(f"CORR {uname} pearson_med={A['pearson']['med']:.4f} p10={A['pearson']['p10']:.4f} p90={A['pearson']['p90']:.4f} "
        f"spearman_med={A['spearman']['med']:.4f} pearson_active_med={A['pearson_active']['med']:.4f} "
        f"p10={A['pearson_active']['p10']:.4f} p90={A['pearson_active']['p90']:.4f} "
        f"spearman_active_med={A['spearman_active']['med']:.4f} pearson_bothnz_med={A['pearson_bothnz']['med']:.4f} "
        f"n_active_med={A['n_active']['med']:.0f}/{len(GROUPS)} n_bothnz_med={A['n_bothnz']['med']:.0f}")
    log(f"CODOWN {uname} codown_frac_med={A['codown_frac']['med']:.4f} p10={A['codown_frac']['p10']:.4f} p90={A['codown_frac']['p90']:.4f} "
        f"coup_med={A['coup_frac']['med']:.4f} discord_med={A['discord_frac']['med']:.4f} "
        f"cold_down={A['frac_cold_down']['med']:.4f} w4_down_med={A['frac_w4_down']['med']:.4f} "
        f"w4_zero_med={A['frac_w4_zero']['med']:.4f} cold_zero={A['frac_cold_zero']['med']:.4f} "
        f"codown_active_med={A['codown_active_frac']['med']:.4f} "
        f"p_w4down|colddown_med={A['p_w4down_given_colddown']['med']:.4f} "
        f"p_colddown|w4down_med={A['p_colddown_given_w4down']['med']:.4f} "
        f"indep_codown_med={A['indep_codown']['med']:.4f} "
        f"codown_over_indep={A['codown_frac']['med']/A['indep_codown']['med']:.4f}")
    log(f"VOL {uname} sd_cold={A['sd_cold']['med']:.4f} sd_w4_med={A['sd_w4']['med']:.4f} sd_merged_med={A['sd_merged']['med']:.4f} "
        f"div_ratio_med={A['div_ratio']['med']:.4f} p10={A['div_ratio']['p10']:.4f} p90={A['div_ratio']['p90']:.4f} "
        f"var_cut_vs_rho1_med={A['var_cut_vs_rho1']['med']:.4f} beta_w4_on_cold_med={A['beta_w4_on_cold']['med']:.4f} "
        f"wk_mean_cold={A['wk_mean_cold']['med']:.4f} wk_mean_w4_med={A['wk_mean_w4']['med']:.4f} wk_mean_merged_med={A['wk_mean_merged']['med']:.4f} "
        f"approx_gap_meanabs_med={A['approx_gap']['med']:.6f} merged_worst_wk_med={A['merged_worst_wk']['med']:.4f}")
    log(f"CODOWN_WK {uname} codown_wk_mean_merged_med={A['codown_wk_mean_merged']['med']:.4f} "
        f"codown_wk_mean_cold_med={A['codown_wk_mean_cold']['med']:.4f} codown_wk_mean_w4_med={A['codown_wk_mean_w4']['med']:.4f} "
        f"corr_cold_eqw={urec['corr_cold_eqw']:.4f} corr_w4_eqw_med={A['corr_w4_eqw']['med']:.4f} eqw_wk_sd={urec['eqw_wk_sd']:.4f}")
    for lab, srec in segs.items():
        log(f"SEG {uname} {lab} nweeks={srec['nweeks']} pearson_med={srec['pearson']['med']:.4f} "
            f"pearson_active_med={srec['pearson_active']['med']:.4f} codown_frac_med={srec['codown_frac']['med']:.4f} n_active_med={srec['n_active']['med']:.0f}")

log("VERDICT 见CORR/CODOWN/VOL两半; 只诊断不立规则不升级不扫阈值不换分半 执行口径/真实滑点未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
