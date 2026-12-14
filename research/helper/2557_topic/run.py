#!/usr/bin/env python3
"""2557 复现包: 一键复跑脚本汇总所有有效结论, 输出核心数字表, 对照report.md逐项核对.
范围写死: 核心结论=2539-2556稳健性批次+基线(det奇1.8854/偶2.2684, 合并奇2.1381/偶2.0583,
等权奇1.3569/偶1.3691 @0.5%). 本脚本两部分:
(1) 基线引擎实跑(helper2517口径, 引擎代码同2556 none档原样): cache_full5_v2+bs_aligned_v2
    sha256 assert后实跑det冷门+W4 30种子+合并50/50, assert六个基线数字(4位小数).
(2) 2539-2556每项4个核心结论数字: 读本地 results.json 指定路径值, 按report小数位格式化,
    与report.md结论数字逐项比对(格式化值==report转录值 且 该字符串确在report.md内);
    另核 formal_pass=0(无该字段的2543/2552核report含正式过线0表述)与四文件齐全.
其余topic未全量复跑(以results.json对照为准, 如实标注); 不一致逐项列明并以非零退出.
正式过线=0; 纸面不动真钱; 执行口径/真实滑点未核实.
用法: python3 run.py [helper-1307目录]  # 默认脚本上级目录; 仓库内无25*_topic时须传本地目录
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
log("PARAMS_DET_COLD Hd=10 K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 amt_raw=20d均 gate=MA20above nhist>=120; W4 band[0.96,0.97] rp60<=0.5 hold1d; merged50/50")
log("BASELINE none-variant only: cold det1 + W4 30seeds + merged50/50 x 2halves x costs0.25/0.5/1%(主0.5); split=code_last_digit_only")
log("NOTE 复现包: 基线引擎实跑assert + 2539-2556 results.json vs report.md逐项核对; 其余topic未全量复跑; 正式过线=0")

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

def run_cold_det(cands_, a, b, K=8, Hd=10, stop=None):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    entd = [0]*K; stop_due = [False]*K; stopped_pending=[0]*K; trig_day=[0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    stopped = []  # dicts: trigger/exit/defer/stop_ret/hold_ret(gross)
    n_trig = 0; defer_days = 0
    def orig_expiry(i, ex):
        x = ex
        while x < b and not (traded[x, i] and not dnS[x, i]): x += 1
        return x
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; entd[j] = t; stop_due[j] = False; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i < 0: continue
            if stop_due[j] and t > entd[j]:
                sellable = traded[t, i] and np.isfinite(O[t, i]) and O[t, i] > 0 and np.isfinite(open_gap[t, i]) and open_gap[t, i] > -0.095 and not (dnS[t, i] and open_gap[t, i] <= -0.095)
                if sellable or t == b:
                    if sellable:
                        exit_adj = P[t-1, i]*O[t, i]/Cf[t-1, i]; r = exit_adj/ent_adj[j]-1
                    else:
                        r = P[t, i]/ent_adj[j]-1
                    xo = orig_expiry(i, exd[j])
                    stopped.append(dict(sym=syms[i], ent=days[entd[j]], trig_day=days[trig_day[j]],
                                        exit_day=days[t], defer=int(t-stopped_pending[j]),
                                        stop_ret=float(r), hold_ret=float(P[xo, i]/ent_adj[j]-1),
                                        orig_exit=days[xo]))
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1; stop_due[j] = False
                    continue
                else:
                    defer_days += 1
                    continue
            if t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1; continue
            if stop is not None and t < exd[j] and traded[t, i]:
                fl = P[t, i]/ent_adj[j]-1
                if fl <= stop:
                    stop_due[j] = True; n_trig += 1
                    stopped_pending[j] = t+1; trig_day[j] = t
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    for s_ in stopped:
        pass
    return eq, dict(ntr=ntr, nent=nent, n_trig=n_trig, defer_days=defer_days, stopped=stopped)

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

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30), stop=None):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x_def = exit_defer(en, i, en+1)
            if x_def is None or x_def <= en: continue
            x, price, trig, defer = x_def, None, None, 0
            if stop is not None:
                s = en
                while s < x_def:
                    if traded[s, i] and np.isfinite(C[s, i]) and C[s, i]/O[en, i]-1 <= stop:
                        trig = s; sell = s+1
                        while sell <= b and not (traded[sell, i] and np.isfinite(O[sell, i]) and O[sell, i] > 0
                                                 and np.isfinite(open_gap[sell, i]) and open_gap[sell, i] > -0.095):
                            sell += 1; defer += 1
                        if sell <= b:
                            x, price = sell, O[sell, i]
                        else:
                            x, price = b+1, None  # unrealized at b close
                        break
                    s += 1
            tl.append((en, x, i, x_def, price, trig, defer)); free = min(x, b)+1
        taken, free2 = [], a
        for en, x, i, x_def, price, trig, defer in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            realized = bool(x <= b)
            if realized:
                r = ((price if price is not None else C[x, i])/O[en, i]-1)
            else:
                r = Cf[b, i]/O[en, i]-1
            hold_ret = float(C[min(x_def, b), i]/O[en, i]-1) if x_def <= b else float(Cf[b, i]/O[en, i]-1)
            taken.append(dict(en=en, ex=x, i=i, f=f, r=float(r), realized=realized, cost=cost,
                              yr=int(yrs[en]), trig=(int(trig) if trig is not None else None),
                              defer=int(defer), hold_ret=hold_ret,
                              stop_ret=(float(r) if trig is not None else None)))
            free2 = min(x, b)+1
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
def mdd_of(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return (ext/np.maximum.accumulate(ext, 1)-1).min(1)
def counter_stats(stopped):
    if not stopped:
        return dict(n=0)
    sr = np.array([z["stop_ret"] for z in stopped]); hr = np.array([z["hold_ret"] for z in stopped])
    d = sr-hr
    return dict(n=int(len(stopped)), stop_ret_mean=float(sr.mean()), stop_ret_med=float(np.median(sr)),
                hold_ret_mean=float(hr.mean()), hold_ret_med=float(np.median(hr)),
                diff_mean=float(d.mean()), diff_med=float(np.median(d)),
                frac_stop_better=float((d > 0).mean()), frac_hold_recovered_above_stop=float((hr > sr).mean()),
                frac_hold_pos=float((hr > 0).mean()), frac_hold_below_minus20=float((hr <= -0.20).mean()),
                defer_total=int(sum(z["defer"] for z in stopped)),
                defer_max=int(max(z["defer"] for z in stopped)),
                n_deferred=int(sum(1 for z in stopped if z["defer"] > 0)))


# ============ 2557 核对部分 ============
import sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
TOPICS = list(range(2539, 2557))
# (编号, 结论数字标签, results.json路径, 小数位, 倍率, report.md转录值)
CHECKS = [
 (2539,"邻域最小合并奇","universes/odd/neigh/min",4,1,"1.6819"),
 (2539,"邻域最小合并偶","universes/even/neigh/min",4,1,"1.4241"),
 (2539,"邻域中位奇","universes/odd/neigh/med_of_meds",4,1,"1.9604"),
 (2539,"邻域中位偶","universes/even/neigh/med_of_meds",4,1,"1.8102"),
 (2540,"滑点0.5%合并奇","universes/odd/by_combo/cost0.005_slip0.005/merged/med",4,1,"1.4497"),
 (2540,"滑点0.5%合并偶","universes/even/by_combo/cost0.005_slip0.005/merged/med",4,1,"1.5002"),
 (2540,"平衡滑点vs等权奇%","universes/odd/breakeven_slip_cost05/merged_med_vs_eqw/s_star",4,100,"0.5873"),
 (2540,"平衡滑点vs等权偶%","universes/even/breakeven_slip_cost05/merged_med_vs_eqw/s_star",4,100,"0.6368"),
 (2541,"200万1%合并成交比奇","universes/odd/grid/partial_day_C200w_p1pct/merged/fill_ratio_med",4,1,"0.9378"),
 (2541,"200万1%合并成交比偶","universes/even/grid/partial_day_C200w_p1pct/merged/fill_ratio_med",4,1,"0.9517"),
 (2541,"200万1%det成交比奇","universes/odd/grid/partial_day_C200w_p1pct/det/fill_ratio",4,1,"0.8180"),
 (2541,"200万1%det成交比偶","universes/even/grid/partial_day_C200w_p1pct/det/fill_ratio",4,1,"0.8069"),
 (2542,"滚动OOS重选拼接奇","universes/odd/splice/oos_terminal_med",4,1,"1.3229"),
 (2542,"滚动OOS重选拼接偶","universes/even/splice/oos_terminal_med",4,1,"1.5992"),
 (2542,"固定参拼接奇","universes/odd/splice/fixed_terminal_med",4,1,"1.4199"),
 (2542,"固定参拼接偶","universes/even/splice/fixed_terminal_med",4,1,"1.2308"),
 (2543,"A唯一入场偏差%","A_0932/dev_vs_record",2,100,"-6.69"),
 (2543,"B对账偏差中位%","B_recon/dev/median",2,100,"-2.10"),
 (2543,"C次日开盘偏差中位%","C_w4/dev/median",2,100,"1.54"),
 (2543,"C开盘涨停数","C_w4/limit_open",0,1,"60"),
 (2544,"any反事实合并贡献奇","universes/odd/counterfactual/any/merged_contrib_med",4,1,"0.0323"),
 (2544,"any反事实合并贡献偶","universes/even/counterfactual/any/merged_contrib_med",4,1,"0.0841"),
 (2544,"冷门交易奇","universes/odd/cold_entries",0,1,"512"),
 (2544,"冷门交易偶","universes/even/cold_entries",0,1,"495"),
 (2545,"4月信号剔除合并奇","universes/odd/windows/april/signal_excl/merged/excl/med",4,1,"2.1795"),
 (2545,"4月信号剔除合并偶","universes/even/windows/april/signal_excl/merged/excl/med",4,1,"2.0677"),
 (2545,"剔春节收益合并奇","universes/odd/windows/cny/return_excl/merged/excl/med",4,1,"2.0370"),
 (2545,"剔春节收益合并偶","universes/even/windows/cny/return_excl/merged/excl/med",4,1,"1.8640"),
 (2546,"det随机分位奇","universes/odd/rand_cold_by_cost/0.005/det_pctile/pctile",1,1,"48.5"),
 (2546,"det随机分位偶","universes/even/rand_cold_by_cost/0.005/det_pctile/pctile",1,1,"66.7"),
 (2546,"随机冷门中位奇","universes/odd/rand_cold_by_cost/0.005/dist/median",4,1,"1.8933"),
 (2546,"随机冷门中位偶","universes/even/rand_cold_by_cost/0.005/dist/median",4,1,"2.1432"),
 (2547,"冷门行业HHI奇","universes/odd/dist_cold_hold/hhi_mapped_amt",4,1,"0.0460"),
 (2547,"冷门行业HHI偶","universes/even/dist_cold_hold/hhi_mapped_amt",4,1,"0.0446"),
 (2547,"W4行业HHI奇","universes/odd/dist_w4_hold/hhi_mapped_amt",4,1,"0.0610"),
 (2547,"W4行业HHI偶","universes/even/dist_w4_hold/hhi_mapped_amt",4,1,"0.0693"),
 (2548,"年线线上合并拼接奇","universes/odd/regime_segments/merged/above/spliced/median",4,1,"1.6166"),
 (2548,"年线线上合并拼接偶","universes/even/regime_segments/merged/above/spliced/median",4,1,"1.9237"),
 (2548,"年线线下合并拼接奇","universes/odd/regime_segments/merged/below/spliced/median",4,1,"1.1663"),
 (2548,"年线线下合并拼接偶","universes/even/regime_segments/merged/below/spliced/median",4,1,"1.1408"),
 (2549,"市值FM Spearman奇","universes/odd/spearman_fm_net05/rho",3,1,"0.018"),
 (2549,"市值FM Spearman偶","universes/even/spearman_fm_net05/rho",3,1,"-0.010"),
 (2549,"det基线奇","universes/odd/baseline_by_cost/0.005/det_cold",4,1,"1.8854"),
 (2549,"det基线偶","universes/even/baseline_by_cost/0.005/det_cold",4,1,"2.2684"),
 (2550,"年化单向换手合并奇","universes/odd/turnover/0.005/merged_internal_scaled/ann_oneway250",4,1,"25.8933"),
 (2550,"年化单向换手合并偶","universes/even/turnover/0.005/merged_internal_scaled/ann_oneway250",4,1,"23.3854"),
 (2550,"合并终值@1%奇","universes/odd/by_cost/0.01/merged/med",4,1,"1.4534"),
 (2550,"合并终值@1%偶","universes/even/by_cost/0.01/merged/med",4,1,"1.4745"),
 (2551,"已完成项数m下限","done_items",0,1,"2539"),
 (2551,"可解析统计量","parsed_stats",0,1,"186"),
 (2551,"BH存活x1总数","survivor_counts/x1/bh/total",0,1,"17"),
 (2551,"Bonf正向存活x1(除复现)","survivor_counts/x1/bonf/pos_excl_replication",0,1,"0"),
 (2552,"审计通过格","tally/通过",0,1,"40"),
 (2552,"审计标注格","tally/标注",0,1,"11"),
 (2552,"审计风险格","tally/风险",0,1,"14"),
 (2552,"被查脚本数","__len_scripts__",0,1,"13"),
 (2553,"最差10周合并周收益中位奇","universes/odd/summary/worst10_merged_med",4,1,"-0.0410"),
 (2553,"最差10周合并周收益中位偶","universes/even/summary/worst10_merged_med",4,1,"-0.0400"),
 (2553,"最大单股负贡献占比中位奇","universes/odd/summary/worst10_conc_max1_med",4,1,"0.6111"),
 (2553,"最大单股负贡献占比中位偶","universes/even/summary/worst10_conc_max1_med",4,1,"0.6929"),
 (2554,"门开日候选均值奇","universes/odd/overall/cand_per_day_gateopen/mean",4,1,"3.5985"),
 (2554,"门开日候选均值偶","universes/even/overall/cand_per_day_gateopen/mean",4,1,"3.4541"),
 (2554,"门开占比2023","universes/odd/years/2023/gate_open_frac",4,1,"0.4669"),
 (2554,"门开占比2025","universes/odd/years/2025/gate_open_frac",4,1,"0.7325"),
 (2555,"小市值代理终值奇","universes/odd/benchmarks/smallcap_proxy/terminal",4,1,"1.8803"),
 (2555,"小市值代理终值偶","universes/even/benchmarks/smallcap_proxy/terminal",4,1,"1.9216"),
 (2555,"周超额t对等权奇","universes/odd/comparison/merged_med/vs/mainboard_ew/weekly/t",3,1,"0.816"),
 (2555,"周超额t对等权偶","universes/even/comparison/merged_med/vs/mainboard_ew/weekly/t",3,1,"0.677"),
 (2556,"-8%止损合并奇","universes/odd/variants/stop8/by_cost/0.005/merge_med",4,1,"2.0366"),
 (2556,"-8%止损合并偶","universes/even/variants/stop8/by_cost/0.005/merge_med",4,1,"2.1041"),
 (2556,"-12%止损合并奇","universes/odd/variants/stop12/by_cost/0.005/merge_med",4,1,"2.0748"),
 (2556,"-12%止损合并偶","universes/even/variants/stop12/by_cost/0.005/merge_med",4,1,"1.9841"),
]
EXP = {"det": {"odd": 1.8854, "even": 2.2684}, "merge": {"odd": 2.1381, "even": 2.0583},
       "eqw": {"odd": 1.3569, "even": 1.3691}}

def dig(obj, path):
    if path == "__len_scripts__":
        return len(obj["scripts"])
    cur = obj
    for k in path.split("/"):
        cur = cur[k]
    return cur

rows, mismatches = [], []
# (1) 基线引擎实跑
baseline = {}
for uname, par in UNIV:
    pm = pmask(par)
    elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3.0) & (amt_raw > 0) & pm[None, :])
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10, stop=None)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    runs = run_w4_segment(sig, s0, e0, cost=0.005, seeds=range(30), stop=None)
    wcur = np.array([r["curve"] for r in runs])
    merged = np.cumprod(1 + 0.5*daily_ret(det_eq[:, CI][None, :]) + 0.5*daily_ret(wcur), axis=1)
    vals = dict(det=float(det_eq[-1, CI]), merge=float(np.median(merged[:, -1])),
                eqw=float(EQW[uname]["terminal"]), det_trades=int(det_st["ntr"]),
                w4_trades_med=float(np.median([len(r["trades"]) for r in runs])))
    baseline[uname] = vals
    for key in ("det", "merge", "eqw"):
        got = f"{vals[key]:.4f}"; exp = f"{EXP[key][uname]:.4f}"
        ok = got == exp
        rows.append(dict(topic="基线实跑", label=f"{key}_{uname}@0.5%", report=exp, results=got, ok=ok, src="engine_rerun"))
        log(f"BASELINE {uname} {key} rerun={got} expect={exp} {'OK' if ok else 'MISMATCH'}")
        assert ok, f"baseline mismatch {uname} {key} STOP"
    log(f"BASELINE {uname} det_trades={vals['det_trades']} w4_trades_med={vals['w4_trades_med']:.0f}")

# (2) 2539-2556 results vs report
log(f"ROOT {ROOT}")
for topic in TOPICS:
    d = os.path.join(ROOT, f"{topic}_topic")
    for fn in ("report.md", "run.py", "output.txt", "results.json"):
        ok = os.path.isfile(os.path.join(d, fn))
        rows.append(dict(topic=topic, label=f"文件齐全:{fn}", report="存在", results="存在" if ok else "缺失", ok=ok, src="file"))
        if not ok: mismatches.append(f"{topic} 缺文件 {fn}")
    rep = open(os.path.join(d, "report.md"), encoding="utf-8").read()
    res = json.load(open(os.path.join(d, "results.json"), encoding="utf-8"))
    if "formal_pass" in res:
        ok = res["formal_pass"] == 0
        rows.append(dict(topic=topic, label="formal_pass", report="0", results=str(res["formal_pass"]), ok=ok, src="results.json"))
    else:
        ok = ("正式过线" in rep and "0" in rep)
        rows.append(dict(topic=topic, label="formal_pass(无字段,核report表述)", report="正式过线0", results="无字段", ok=ok, src="report"))
    if not ok: mismatches.append(f"{topic} formal_pass异常")
    for (tp, label, path, dec, scale, repval) in [c for c in CHECKS if c[0] == topic]:
        try:
            raw = dig(res, path); got = f"{raw*scale:.{dec}f}"
        except Exception as e:
            got = f"ERR:{e}"
        inrep = repval in rep
        ok = (got == repval) and inrep
        rows.append(dict(topic=tp, label=label, report=repval, results=got, ok=ok, src=path))
        log(f"CHECK {tp} {label} report={repval} results={got} in_report={inrep} {'OK' if ok else 'MISMATCH'}")
        if not ok: mismatches.append(f"{tp} {label} report={repval} results={got} in_report={inrep}")

n = len(rows); npass = sum(r["ok"] for r in rows)
log(f"SUMMARY checks={n} pass={npass} fail={n-npass} topics={len(TOPICS)} core_numbers={len(CHECKS)} baseline_rerun=6 formal_pass=0")
for m in mismatches: log(f"MISMATCH {m}")
log("NOTE 2539-2556其余结论未全量复跑, 以results.json对照report.md为准; 基线6数字为引擎实跑assert")
log("DONE" if not mismatches else "DONE_WITH_MISMATCHES")
out = dict(task="2557 reproduction pack: baseline engine rerun assert + 2539-2556 core numbers results.json vs report.md cross-check, formal_pass=0",
           root=ROOT, baseline_rerun=baseline, baseline_expect=EXP,
           checks_total=n, checks_pass=npass, checks_fail=n-npass,
           core_numbers=len(CHECKS), topics=TOPICS, mismatches=mismatches, rows=rows,
           not_full_rerun="2539-2556其余结论未全量复跑, 以results.json对照为准",
           formal_pass=0)
with open(f"{HERE}/results.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json checks={n} pass={npass}")
sys.exit(0 if not mismatches else 1)
