#!/usr/bin/env python3
"""2545 交易日历稳健: 剔除春节前后各5日/年报季, 看终值是否依赖特定窗口. 只诊断.
事前写定口径(跑前锁定):
- 引擎复用2539/2517确定性合并引擎逐字(det冷门amt_raw升序8槽持10日单路径 x W4
  seed0..29, 50/50日再平衡, 代码末位奇偶分半); assert复现合并中位奇2.1381/偶2.0583
  @0.5%, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691后才跑剔除.
- 春节窗口: 每年2021-2026在交易日历中定位春节长假缺口=该年1-3月内相邻交易日
  自然日间隔最大者(逐年打印缺口两端日期与间隔), 窗口=缺口前最后5个交易日+
  缺口后最初5个交易日, 共10日/年.
- 年报季窗口: 选每年4月全部交易日(不选3-4月). 理由: 年报披露截止4-30, 披露与
  业绩雷集中在4月; 3月以预告/快报为主且与春节后窗口邻近, 并入会稀释归因.
- 两种剔除都报, 逐袖(det/W4/合并)逐奇偶半, 0.5%成本主表(基线另报三档):
  (a)收益剔除: 窗口日各袖日收益置0后重算终值(判窗口收益贡献; 贡献占比=
     (ln基线终值-ln剔除终值)/ln基线终值, 逐路径/种子算后取中位);
  (b)信号剔除: 窗口内不开新仓(冷门入场日/W4入场日在窗口内则该入场取消,
     已有持仓照常持有到期出场), 重跑引擎(判可交易依赖). 引擎两法都支持.
  窗口组三组: 春节 / 4月年报季 / 两者并集. 等权只报(a)作市场对照.
- 判读(事前): 若(a)贡献占比远超窗口日占比(>2倍)且剔除后终值逼近/低于等权,
  判终值依赖该窗口; 若(b)终值相对基线跌幅>10%, 判可交易依赖. 只诊断,
  不立日历择时规则(先例TODO49: 日历效应46桶校正后0显著/择时全跑输持有),
  不扫窗口宽度/不换分半/不重判五线, 正式过线=0.
执行口径/真实滑点/滚动样本外/同期随机对照未核实; 纸面不动真钱.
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
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("ENGINE det_cold Hd=10 K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 gate=MA20above; W4 band=[0.96,0.97] rp60<=0.5; merged 50/50 daily rebal")
log("WINDOWS cny=+-5 trading days around CNY calendar gap per year; april=all April days; both=union; methods=return_excl+signal_excl; sleeves=det/w4/merged(+eqw return_excl); main cost 0.5%, baseline 3 tiers; split=code_last_digit_only")
log("NOTE 只诊断不立日历择时规则不升级不扫窗口; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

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

# ---------- 窗口定义(事前口径, 见docstring) ----------
import datetime as _dt
_dto = [_dt.date.fromisoformat(x) for x in days]
cny_detail = []; cny_set = set()
for y in range(2021, 2027):
    best = None
    for i in range(1, T):
        if _dto[i-1].year == y and _dto[i-1].month in (1, 2, 3):
            gap = (_dto[i] - _dto[i-1]).days
            if best is None or gap > best[0]:
                best = (gap, i)
    gap, i = best
    assert gap >= 7, f"CNY gap too small {y} {gap} STOP"
    pre = list(range(i-5, i)); post = list(range(i, i+5))
    cny_set.update(pre + post)
    cny_detail.append(dict(year=y, gap_days=int(gap), last_before=days[i-1],
                           first_after=days[i], pre=[days[j] for j in pre],
                           post=[days[j] for j in post]))
    log(f"CNY {y} gap={gap}d {days[i-1]}->{days[i]} pre5={days[pre[0]]}..{days[pre[-1]]} post5={days[post[0]]}..{days[post[-1]]}")
apr_set = {t for t in range(T) if days[t][5:7] == "04"}
WINDOWS = {"cny": cny_set, "april": apr_set, "both": cny_set | apr_set}
win_info = {}
for wname, wset in WINDOWS.items():
    innav = sorted(t for t in wset if s0 <= t <= e0)
    win_info[wname] = dict(ndays_nav=len(innav), share_nav=len(innav)/ND,
                           dates=[days[t] for t in innav])
    log(f"WINDOW {wname} ndays_in_nav={len(innav)}/{ND} share={len(innav)/ND:.4f} "
        f"per_year=" + ",".join(f"{y}:{sum(1 for t in innav if yrs[t]==y)}" for y in range(2021, 2027)))
log(f"WINDOW overlap_cny_april={len(cny_set & apr_set)}")

results = dict(task="2545 trading-calendar robustness: exclude CNY +-5 trading days / April annual-report season, return-exclusion + signal-exclusion, per sleeve per parity half @0.5%, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS),
 window_def=dict(cny="per year 2021-2026 largest Jan-Mar trading-calendar gap = CNY holiday; window=5 trading days before gap + 5 after",
                 april="all April trading days each year (annual-report deadline Apr-30; March excluded to avoid dilution/CNY adjacency)",
                 both="union"),
 cny_detail=cny_detail, windows=win_info,
 trials="2halves x (baseline x3costs + 3 window groups x 2 exclusion methods x 3 sleeves @0.5%); window width not scanned; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

def q3(x):
    x = np.asarray(x, float)
    return dict(med=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)))
def excl_terminal(r, pos):
    """日收益矩阵(路径x日)窗口位置置0后终值."""
    r2 = r.copy(); r2[:, pos] = 0.0
    return np.prod(1 + r2, axis=1)
def contrib(base_fin, excl_fin):
    """log贡献占比逐路径; 基线终值<=1时无定义记nan."""
    lb, le = np.log(base_fin), np.log(excl_fin)
    return np.where(lb > 0, (lb - le) / lb, np.nan)

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    cands0 = cands_by_entry(mask)
    sig_all = w4_signals(par=par); sig0 = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig0.values())} signal_entry_days={len(sig0)} band=[0.96,0.97] rp60<=0.5 price>=3")
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]

    # ---- 基线(三档)先assert ----
    det_eq0, det_st0 = run_cold_det(cands0, s0, e0, Hd=10)
    w4_r = {}; w4_fin = {}; w4_trades_med = None; w4_entries_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig0, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    def merged_from(r_cold, r_w4):
        return np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*r_w4, axis=1)
    baseline = {}
    for c, cost in enumerate(COSTS):
        r_cold_c = daily_ret(det_eq0[:, c][None, :])[0]
        merged = merged_from(r_cold_c, w4_r[cost]); fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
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
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK -> run exclusions")

    # ---- 0.5% 日收益矩阵 ----
    r_det = daily_ret(det_eq0[:, CI][None, :])          # (1,ND)
    r_w4 = w4_r[0.005]                                   # (30,ND)
    r_mg = daily_ret(merged_from(r_det[0], r_w4))        # (30,ND)
    r_eq = daily_ret(eqw_curve[None, :])
    base_fin = dict(det=r_det.prod(axis=1) if False else np.prod(1+r_det, axis=1),
                    w4=np.prod(1+r_w4, axis=1), merged=np.prod(1+r_mg, axis=1),
                    eqw=np.prod(1+r_eq, axis=1))
    urec = dict(univ_main=int((main&pm).sum()), elig_stockdays=elig_sd,
                cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                gate_open_days=gate_open, cold_trades=int(det_st0["ntr"]),
                cold_entries=int(det_st0["nent"]), w4_trades_med=w4_trades_med,
                w4_signals=int(sum(len(v) for v in sig0.values())),
                w4_signal_days=len(sig0), eqw_terminal=float(eqw_curve[-1]),
                eqw_mdd=EQW[uname]["mdd"], baseline_by_cost=baseline, windows={})

    for wname, wset in WINDOWS.items():
        pos = np.array(sorted(t - s0 for t in wset if s0 <= t <= e0))
        share = len(pos) / ND
        wrec = dict(ndays=int(len(pos)), share=float(share))
        # (a) 收益剔除
        a_rec = {}
        for sleeve, r in (("det", r_det), ("w4", r_w4), ("merged", r_mg), ("eqw", r_eq)):
            ex = excl_terminal(r, pos)
            ct = contrib(base_fin[sleeve], ex)
            a_rec[sleeve] = dict(base=q3(base_fin[sleeve]), excl=q3(ex),
                                 ratio_excl_over_base=q3(ex / base_fin[sleeve]),
                                 log_contrib_share=q3(ct),
                                 contrib_over_dayshare=float(np.median(ct) / share))
            log(f"RET_EXCL {uname} {wname} {sleeve} base_med={np.median(base_fin[sleeve]):.4f} excl_med={np.median(ex):.4f} excl_p10={np.percentile(ex,10):.4f} excl_p90={np.percentile(ex,90):.4f} ratio_med={np.median(ex/base_fin[sleeve]):.4f} log_contrib_share_med={np.median(ct):.4f} day_share={share:.4f} contrib/dayshare={np.median(ct)/share:.3f}")
        wrec["return_excl"] = a_rec
        # (b) 信号剔除: 窗口内不开新仓
        cands_b = [None if t in wset else cands0[t] for t in range(T)]
        det_eq_b, det_st_b = run_cold_det(cands_b, s0, e0, Hd=10)
        r_det_b = daily_ret(det_eq_b[:, CI][None, :])
        sig_b = {en: v for en, v in sig0.items() if en not in wset}
        runs_b = run_w4_segment(sig_b, s0, e0, cost=0.005, seeds=range(30))
        cur_b = np.array([r["curve"] for r in runs_b])
        r_w4_b = daily_ret(cur_b)
        mg_b = merged_from(r_det_b[0], r_w4_b)
        fin_b = dict(det=np.array([det_eq_b[-1, CI]]), w4=cur_b[:, -1],
                     merged=mg_b[:, -1])
        ext_b = np.hstack([np.ones((len(mg_b), 1)), mg_b])
        mdd_b = (ext_b/np.maximum.accumulate(ext_b, 1)-1).min(1)
        b_rec = dict(cold_trades=int(det_st_b["ntr"]), cold_entries=int(det_st_b["nent"]),
                     w4_trades_med=float(np.median([len(r["trades"]) for r in runs_b])),
                     w4_signals_kept=int(sum(len(v) for v in sig_b.values())),
                     merged_mdd_med=float(np.median(mdd_b)))
        for sleeve in ("det", "w4", "merged"):
            ex = fin_b[sleeve]
            # det单路径对单路径; w4/merged种子与基线同种子配对
            ratio = ex / base_fin[sleeve]
            b_rec[sleeve] = dict(excl=q3(ex), ratio_excl_over_base=q3(ratio),
                                 log_contrib_share=q3(contrib(base_fin[sleeve], ex)))
            log(f"SIG_EXCL {uname} {wname} {sleeve} base_med={np.median(base_fin[sleeve]):.4f} excl_med={np.median(ex):.4f} excl_p10={np.percentile(ex,10):.4f} excl_p90={np.percentile(ex,90):.4f} ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f}")
        log(f"SIG_EXCL_COUNTS {uname} {wname} cold_trades {det_st0['ntr']}->{det_st_b['ntr']} cold_entries {det_st0['nent']}->{det_st_b['nent']} w4_trades_med {w4_trades_med:.0f}->{b_rec['w4_trades_med']:.0f} w4_signals {urec['w4_signals']}->{b_rec['w4_signals_kept']} merged_mdd_med={b_rec['merged_mdd_med']:.4f}")
        wrec["signal_excl"] = b_rec
        urec["windows"][wname] = wrec
    results["universes"][uname] = urec

log("VERDICT 见RET_EXCL/SIG_EXCL两半三窗口; 只诊断不立日历择时规则不扫窗口不换分半不重判五线 执行口径/真实滑点未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
