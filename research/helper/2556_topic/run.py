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
log("PARAMS_DET_COLD Hd=10 K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 amt_raw=20d均 gate=MA20above nhist>=120; W4 band[0.96,0.97] rp60<=0.5 hold1d; merged50/50")
log("VARIANTS none/stop8(-8%)/stop12(-12%) x 2halves x costs0.25/0.5/1%(主0.5); cold det1 + W4 30seeds + merged; split=code_last_digit_only")
log("NOTE 只诊断止损不立规则不挑档升级; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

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

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
VARIANTS = [("none", None), ("stop8", -0.08), ("stop12", -0.12)]
results = dict(task="2556 stop-loss comparison none/-8%/-12% terminal & drawdown with limit-down unsellable deferral, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS), variants=[v[0] for v in VARIANTS],
 stop_rule="close floating<=-8%/-12% vs entry -> next-day open sell (T+1); limit-down open(open_gap<=-9.5%)/one-word/suspended unsellable, defer day by day to sellable open; expiry-day close trigger not counted separately",
 trials="2halves x 3variants(none/-8/-12) x (cold det1 + W4 30seeds + merged50/50) x costs0.25/0.5/1%; no threshold scan/no picking better档 upgrade; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")
log("STOP_RULE close_float<=-8%/-12% -> next open sell; open_gap<=-9.5%/suspended defer to sellable open; cold main, W4 1d, merged 50/50")

for uname, par in UNIV:
    pm = pmask(par)
    elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3.0) & (amt_raw > 0) & pm[None, :])
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    cands = cands_by_entry(mask)
    u = dict(univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
             tradable_stockdays=trad_sd, gate_open_days=gate_open,
             w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
             eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"], variants={})
    for vname, stop in VARIANTS:
        det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10, stop=stop)
        cold_mdd = mdd_of(det_eq.T)  # per cost
        cs_cold = counter_stats(det_st["stopped"])
        vd = dict(stop=stop, cold=dict(trades=int(det_st["ntr"]), entries=int(det_st["nent"]),
                  n_trig=int(det_st["n_trig"]), defer_days=int(det_st["defer_days"]),
                  terminal_by_cost={str(c): float(det_eq[-1, k]) for k, c in enumerate(COSTS)},
                  mdd_by_cost={str(c): float(cold_mdd[k]) for k, c in enumerate(COSTS)},
                  counter=cs_cold, stopped=det_st["stopped"]),
                  by_cost={})
        log(f"COLD {uname} {vname} trades={det_st['ntr']} entries={det_st['nent']} trig={det_st['n_trig']} defer_days={det_st['defer_days']} " +
            " ".join(f"term@{c}={det_eq[-1,k]:.4f} mdd@{c}={cold_mdd[k]:.4f}" for k, c in enumerate(COSTS)) +
            (f" counter n={cs_cold['n']} stop_ret_mean={cs_cold['stop_ret_mean']:.4f} med={cs_cold['stop_ret_med']:.4f} hold_ret_mean={cs_cold['hold_ret_mean']:.4f} med={cs_cold['hold_ret_med']:.4f} diff_mean={cs_cold['diff_mean']:.4f} diff_med={cs_cold['diff_med']:.4f} frac_stop_better={cs_cold['frac_stop_better']:.4f} frac_hold_pos={cs_cold['frac_hold_pos']:.4f} frac_hold_le-20={cs_cold['frac_hold_below_minus20']:.4f} n_deferred={cs_cold['n_deferred']} defer_max={cs_cold['defer_max']}" if cs_cold["n"] else " counter n=0"))
        for c, cost in enumerate(COSTS):
            runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30), stop=stop)
            wcur = np.array([r["curve"] for r in runs]); wfin = wcur[:, -1]; wmdd = mdd_of(wcur)
            trig_per_seed = [sum(1 for z in r["trades"] if z["trig"] is not None) for r in runs]
            pooled = [dict(stop_ret=z["stop_ret"], hold_ret=z["hold_ret"], defer=z["defer"])
                      for r in runs for z in r["trades"] if z["trig"] is not None]
            cs_w4 = counter_stats(pooled)
            r_cold = daily_ret(det_eq[:, c][None, :])[0]
            merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*daily_ret(wcur), axis=1)
            mfin = merged[:, -1]; mmdd = mdd_of(merged)
            entry = dict(cost=cost,
                w4_med=float(np.median(wfin)), w4_p10=float(np.percentile(wfin, 10)),
                w4_p90=float(np.percentile(wfin, 90)), w4_mdd_seed_med=float(np.median(wmdd)),
                w4_trades_med=float(np.median([len(r["trades"]) for r in runs])),
                w4_trig_med=float(np.median(trig_per_seed)), w4_trig_total_pooled=int(sum(trig_per_seed)),
                w4_counter_pooled=cs_w4,
                merge_med=float(np.median(mfin)), merge_p10=float(np.percentile(mfin, 10)),
                merge_p90=float(np.percentile(mfin, 90)), merge_mdd_seed_med=float(np.median(mmdd)),
                merge_mdd_worst=float(mmdd.min()))
            if cost == 0.005:
                segs_m, yrs_m = seg_year_curve(merged)
                med_curve = np.median(merged, axis=0)
                wk_m = weekly_curves(med_curve[None, :])[0]
                wk_e = weekly_curves(eqw_curve[None, :])[0]
                entry.update(segs=segs_m, yearly=yrs_m, wk_n=int(len(wk_m)),
                             wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
            vd["by_cost"][str(cost)] = entry
            log(f"MERGE {uname} {vname} cost={cost} merge_med={entry['merge_med']:.4f} p10={entry['merge_p10']:.4f} p90={entry['merge_p90']:.4f} mdd_seed_med={entry['merge_mdd_seed_med']:.4f} mdd_worst={entry['merge_mdd_worst']:.4f} w4_med={entry['w4_med']:.4f} w4_mdd_med={entry['w4_mdd_seed_med']:.4f} w4_trades_med={entry['w4_trades_med']:.0f} w4_trig_med={entry['w4_trig_med']:.0f} w4_trig_pooled30={entry['w4_trig_total_pooled']}" +
                (f" seg21-23={entry['segs'][0]:.4f} seg24-26={entry['segs'][1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), entry['yearly'])) + f" wk_t_vs0={entry['wk_t_vs0']:.3f} wk_t_diff_eqw={entry['wk_t_diff_vs_eqw']:.3f}" if cost == 0.005 else "") +
                (f" w4_counter_pooled n={cs_w4['n']} diff_mean={cs_w4['diff_mean']:.4f} frac_stop_better={cs_w4['frac_stop_better']:.4f}" if cs_w4["n"] else " w4_counter_pooled n=0"))
        if vname == "none":
            assert round(vd["by_cost"]["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
            assert round(vd["cold"]["terminal_by_cost"]["0.005"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
            log(f"REPRO_ASSERT {uname} merge_med05={vd['by_cost']['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={vd['cold']['terminal_by_cost']['0.005']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK")
        u["variants"][vname] = vd
    # deltas vs none @0.5
    base_c = u["variants"]["none"]["cold"]; base_m = u["variants"]["none"]["by_cost"]["0.005"]
    for vname in ("stop8", "stop12"):
        vc = u["variants"][vname]["cold"]; vm = u["variants"][vname]["by_cost"]["0.005"]
        log(f"DELTA {uname} {vname} vs none @0.5 cold_term {base_c['terminal_by_cost']['0.005']:.4f}->{vc['terminal_by_cost']['0.005']:.4f} ({vc['terminal_by_cost']['0.005']/base_c['terminal_by_cost']['0.005']-1:+.4f}) cold_mdd {base_c['mdd_by_cost']['0.005']:.4f}->{vc['mdd_by_cost']['0.005']:.4f} merge_med {base_m['merge_med']:.4f}->{vm['merge_med']:.4f} ({vm['merge_med']/base_m['merge_med']-1:+.4f}) merge_mdd_med {base_m['merge_mdd_seed_med']:.4f}->{vm['merge_mdd_seed_med']:.4f} w4_med {base_m['w4_med']:.4f}->{vm['w4_med']:.4f}")
    results["universes"][uname] = u

log("NOTE diagnostic only; no picking better stop档 upgrade/no threshold scan/no rule change; formal_pass=0; execution/real slippage/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
