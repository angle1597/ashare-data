#!/usr/bin/env python3
"""2483 纸面判停规则历史回放: 2466判停三条在2021-2026确定性合并曲线上回放。

2466 STOP原文: first_judge=12mo+cold_closed>=80+w4_closed>=20
  mdd_stop=-0.30(either_nav) slippage_median_stop=0.15%(per_sleeve,>=30legs,
  buy/sell>=10) data_gap_pause=5_signal_days
判停三条=(1)任一NAV最大回撤触-0.30停 (2)单袖滑点中位数>0.15%停
  (3)数据缺口达5个信号日暂停。首次判定门槛一并回放时点(非判停)。
只诊断不改规则: 不扫阈值选参、不换分半、不调权重; 距阈值距离/滚动起点
  分布只作松紧诊断, 不据此改2466冻结值。
口径同2462: 确定性冷门袖(amt_raw升序,8槽hold10d)+W4袖(rng seed k抽1只,
  k=0..29) 50/50; 主NAV=日0.5/0.5收益再平衡, 物理NAV=0.5*冷门曲线+
  0.5*W4曲线(两子账户不调拨, 用2462袖曲线近似: W4整手为1万口径而非
  2466的袖内全部现金, merged_lot_version=未核实); 全宇宙为主判(纸面
  实际口径), 奇/偶半为对照; 成本0.25/0.5/1%三档, 0.5%主判; 再平衡
  本身成本未计=未核实。净值2021-01-04..2026-11-30, 假设纸面2021-01-04
  起算(NAV=1)。
回放定义(事前写定):
- 回撤 dd_t=NAV_t/max(1,max_{<=t}NAV)-1; dd<=-0.30首次触及=触发。
  单路径全程 + 滚动起点(每交易日起算, 后242交易日≈12月, 起点须有完整
  242日)触发率; 滚动起点用全程曲线重定基近似, 非逐起点重跑引擎(槽位
  占用路径依赖未核实)。
- 滑点: 历史回测无真实成交价vs参考价记录, 固定成本假设不是滑点,
  可评价腿数=0, 触发次数=未核实(不记0); 只回放腿数前置条件
  (>=30腿且买卖各>=10)首次满足时点。滑点参考价定义2466未声明=未核实。
- 数据缺口: 2466未定义缺口判定口径=未核实; 诊断口径=信号日主板已交易
  股票中amount或raw close缺失比例>50%记缺口日, 数连续缺口日; 另报
  CSV3Y 2026-12-07后amount/isST全缺天数(2466同法)。
- 首次判定: max(起算+12月, 冷门第80笔平仓日, W4第20笔平仓日)。
纸面回测不动真钱、不下单; 正式过线=0, 只称合并候选(2462/2466)。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace")
F1 = f"{W}/18w-work/data/cache_full5_v2.npz"; F2 = f"{W}/18w-work/bs_aligned_v2.npz"
CSV3Y = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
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
log("STOP2466 first_judge=12mo+cold_closed>=80+w4_closed>=20 mdd_stop=-0.30(either_nav) "
    "slippage_median_stop=0.15%(per_sleeve,>=30legs,buy/sell>=10) data_gap_pause=5_signal_days")
log("TRIALS det_cold_1path + W4_30seeds x full/odd/even x 3costs(parallel) + merged_primary/physical "
    "+ rolling_start_242d_mdd_replay + first_judge/slippage_precond/data_gap replay; "
    "param_search=0 threshold_scan=0 split_change=0 weight_search=0 rule_change=0")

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
COSTS = (0.0025, 0.005, 0.01); UNIV = [("full", None), ("odd", 1), ("even", 0)]
dts = days[s0:e0+1]; ND = len(dts)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")

def pmask(par): return np.ones(N, bool) if par is None else (parity == par)
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    ec = np.cumprod(1+mr[s0:e0+1]); ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

# ---------- 冷门确定性(2462引擎, 增记入场/平仓日) ----------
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
    nc = len(COSTS); cap = np.full((K, nc), 1.0/K)
    hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); entries = []; exits = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                for j, i in zip(free, cl):
                    hold[j] = i; exd[j] = t+Hd; entries.append(t)
                    ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); exits.append(t); hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    return eq, entries, exits

# ---------- W4(2462引擎) ----------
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
def run_w4(sig, a, b, cost, seeds=range(30)):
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
                              realized=bool(x <= b)))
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
                    cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, curve=eq, trades=taken))
    return runs

# ---------- 统计/回放工具 ----------
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
def weekly(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def dd_series(cur):
    ext = np.concatenate([[1.0], cur])
    return ext[1:]/np.maximum.accumulate(ext)[1:]-1
def seg_year(cur):
    segs, yo = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yo.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yo
def rolling_mdd(curves, horizon=242):
    """每起点后horizon交易日重定基最大回撤; 返回(seeds x starts)矩阵。"""
    curves = np.atleast_2d(curves); out = []
    for cur in curves:
        ext = np.concatenate([[1.0], cur])           # ext[a]=起点前日NAV(基)
        win = sw(ext, horizon+1)[:-0 or None]        # win[a]=ext[a:a+horizon+1]
        win = win[:ND-horizon+1]
        peak = np.maximum.accumulate(win, axis=1)
        out.append((win/peak-1).min(axis=1))
    return np.array(out)
def nth_date(idxs, n):
    return days[sorted(idxs)[n-1]] if len(idxs) >= n else None
def precond_date(buys, sells):
    legs = sorted(list(buys)+list(sells))
    if len(buys) < 10 or len(sells) < 10 or len(legs) < 30: return None
    return days[max(sorted(buys)[9], sorted(sells)[9], legs[29])]

EXP = dict(full=dict(det_cold=3.5854, w4=3.7996, merged=4.0432),
           odd=dict(det_cold=1.8854, w4=2.1283, merged=2.1381),
           even=dict(det_cold=2.2684, w4=1.6787, merged=2.0583))
results = dict(task="2483 纸面判停规则历史回放(2466三条,2021-2026确定性合并曲线)",
               stop2466="first_judge=12mo+cold_closed>=80+w4_closed>=20 mdd_stop=-0.30(either_nav) "
                        "slippage_median_stop=0.15%(per_sleeve,>=30legs,buy/sell>=10) data_gap_pause=5_signal_days",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], nav_start=days[s0],
                          nav_end=days[e0], ndays=ND),
               universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    det_eq, cold_entries, cold_exits = run_cold_det(cands, s0, e0)
    sig = {en: v for en, v in w4_signals(par=par).items() if en > s0}
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} "
        f"cold_det_entries={len(cold_entries)} cold_det_closed={len(cold_exits)} "
        f"w4_signals={sum(len(v) for v in sig.values())} w4_signal_days={len(sig)}")
    urec = dict(univ_main=int((main&pm).sum()), cold_entries=len(cold_entries),
                cold_closed=len(cold_exits), by_cost={})
    for ci, c in enumerate(COSTS):
        cold_cur = det_eq[:, ci]
        w4_runs = run_w4(sig, s0, e0, cost=c)
        w4_cur = np.array([r["curve"] for r in w4_runs])
        primary = np.cumprod(1+0.5*daily_ret(cold_cur[None, :])+0.5*daily_ret(w4_cur), axis=1)
        physical = 0.5*cold_cur[None, :]+0.5*w4_cur
        rec = {}
        for nav_name, curves in (("primary", primary), ("physical", physical)):
            fin = curves[:, -1]
            dds = np.array([dd_series(x) for x in curves])
            mdd = dds.min(axis=1)
            trig = [int(np.argmax(dds[k] <= -0.30)) if (dds[k] <= -0.30).any() else -1
                    for k in range(30)]
            roll = rolling_mdd(curves)
            segs, yo = seg_year(curves)
            w = weekly(curves); w_eqw = weekly(EQW[uname]["curve"])[0]
            rec[nav_name] = dict(
                terminal_med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                mdd_worst=float(mdd.min()), segs=segs, yrs=yo,
                wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(30)])),
                wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(30)])),
                eqw_terminal=EQW[uname]["terminal"],
                mdd_trigger_curves=int(sum(1 for x in trig if x >= 0)),
                mdd_trigger_first_dates=[dts[x] for x in trig if x >= 0],
                margin_to_stop_med=float(np.median(mdd)+0.30),
                margin_to_stop_worst=float(mdd.min()+0.30),
                rolling242_starts=int(roll.shape[1]),
                rolling242_trigger_frac=float((roll <= -0.30).mean()),
                rolling242_mdd_med=float(np.median(roll)),
                rolling242_mdd_p05=float(np.percentile(roll, 5)),
                rolling242_mdd_min=float(roll.min()))
            r = rec[nav_name]
            log(f"MERGED {uname} cost={c} nav={nav_name} med={r['terminal_med']:.4f} "
                f"p10={r['p10']:.4f} p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} "
                f"mdd_worst={r['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
                f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo)) +
                f" wk_t_vs0_med={r['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={r['wk_t_vsEQW_med']:.3f} "
                f"eqw={r['eqw_terminal']:.4f}")
            log(f"STOP1_MDD {uname} cost={c} nav={nav_name} trigger_curves={r['mdd_trigger_curves']}/30 "
                f"first_dates={r['mdd_trigger_first_dates']} margin_med={r['margin_to_stop_med']:+.4f} "
                f"margin_worst={r['margin_to_stop_worst']:+.4f} "
                f"rolling242 starts={r['rolling242_starts']} trigger_frac={r['rolling242_trigger_frac']:.4f} "
                f"roll_mdd_med={r['rolling242_mdd_med']:.4f} roll_mdd_p05={r['rolling242_mdd_p05']:.4f} "
                f"roll_mdd_min={r['rolling242_mdd_min']:.4f}")
        # 袖级回撤对照(非规则口径, 只诊断)
        cold_dd = dd_series(cold_cur); w4_dds = np.array([dd_series(x) for x in w4_cur])
        w4_mdd = w4_dds.min(axis=1)
        rec["sleeve_dd"] = dict(
            cold_mdd=float(cold_dd.min()), cold_mdd_trough=dts[int(np.argmin(cold_dd))],
            cold_trigger=bool((cold_dd <= -0.30).any()),
            w4_mdd_med=float(np.median(w4_mdd)), w4_mdd_worst=float(w4_mdd.min()),
            w4_curves_beyond_030=int((w4_mdd <= -0.30).sum()))
        s_ = rec["sleeve_dd"]
        log(f"SLEEVE_DD {uname} cost={c} cold_mdd={s_['cold_mdd']:.4f} trough={s_['cold_mdd_trough']} "
            f"cold_beyond_-0.30={s_['cold_trigger']} w4_mdd_med={s_['w4_mdd_med']:.4f} "
            f"w4_mdd_worst={s_['w4_mdd_worst']:.4f} w4_curves_beyond_-0.30={s_['w4_curves_beyond_030']}/30 "
            f"(sleeve_not_rule_nav)")
        rec["det_cold_terminal"] = float(cold_cur[-1])
        rec["w4_terminal_med"] = float(np.median(w4_cur[:, -1]))
        rec["w4_trades_med"] = float(np.median([len(r["trades"]) for r in w4_runs]))
        urec["by_cost"][str(c)] = rec
        if c == 0.005:
            e = EXP[uname]
            got = dict(det_cold=rec["det_cold_terminal"], w4=rec["w4_terminal_med"],
                       merged=rec["primary"]["terminal_med"])
            log(f"BASELINE {uname} det_cold={got['det_cold']:.4f} target2462={e['det_cold']} "
                f"w4_med={got['w4']:.4f} target2462={e['w4']} merged_primary_med={got['merged']:.4f} "
                f"target2462={e['merged']} w4_trades_med={rec['w4_trades_med']:.0f}")
            for k in e:
                assert round(got[k], 4) == e[k], f"baseline mismatch {uname} {k} STOP"
            # 中位种子曲线水下诊断(primary)
            fin = primary[:, -1]; mk = int(np.argsort(fin)[15])
            dd = dd_series(primary[mk]); trough = int(np.argmin(dd))
            ext = np.concatenate([[1.0], primary[mk]])
            peak = int(np.argmax(ext[:trough+2]))-1  # ext下标-1=曲线下标, -1=起算前
            recov = next((dts[i] for i in range(trough, ND) if primary[mk][i] >= ext[peak+1]), None)
            uw = dd < 0; longest = cur_run = 0
            for x in uw:
                cur_run = cur_run+1 if x else 0; longest = max(longest, cur_run)
            urec["median_seed_primary"] = dict(
                seed=mk, terminal=float(fin[mk]), mdd=float(dd.min()),
                peak_date=(dts[peak] if peak >= 0 else "start"), trough_date=dts[trough],
                recovery_date=recov, longest_underwater_days=int(longest),
                days_dd_le_m015=int((dd <= -0.15).sum()), days_dd_le_m020=int((dd <= -0.20).sum()),
                days_dd_le_m025=int((dd <= -0.25).sum()), days_dd_le_m030=int((dd <= -0.30).sum()))
            m = urec["median_seed_primary"]
            log(f"MEDSEED {uname} cost=0.005 nav=primary seed={mk} terminal={m['terminal']:.4f} "
                f"mdd={m['mdd']:.4f} peak={m['peak_date']} trough={m['trough_date']} "
                f"recovery={m['recovery_date']} longest_underwater_days={m['longest_underwater_days']} "
                f"days_dd<=-0.15:{m['days_dd_le_m015']} <=-0.20:{m['days_dd_le_m020']} "
                f"<=-0.25:{m['days_dd_le_m025']} <=-0.30:{m['days_dd_le_m030']}")
            # 首次判定 + 滑点前置条件(与成本无关, 用0.5%档交易日历)
            judge12 = next(x for x in dts if x >= "2022-01-04")
            j12_idx = s0 + dts.index(judge12)
            cold80 = nth_date(cold_exits, 80)
            w4_20 = [nth_date([z["ex"] for z in r["trades"] if z["realized"]], 20) for r in w4_runs]
            w4_20_ok = sorted(x for x in w4_20 if x)
            first_judge = sorted(max(judge12, cold80, x) for x in w4_20_ok) if cold80 else []
            urec["first_judge"] = dict(
                start=days[s0], plus12mo=judge12,
                cold_closed_by_12mo=int(sum(1 for x in cold_exits if x <= j12_idx)),
                w4_closed_by_12mo_med=float(np.median(
                    [sum(1 for z in r["trades"] if z["realized"] and z["ex"] <= j12_idx) for r in w4_runs])),
                cold_80th_close=cold80,
                w4_20th_close_med=(w4_20_ok[len(w4_20_ok)//2] if w4_20_ok else None),
                w4_20th_close_range=([w4_20_ok[0], w4_20_ok[-1]] if w4_20_ok else None),
                first_judge_med=(first_judge[len(first_judge)//2] if first_judge else None),
                first_judge_range=([first_judge[0], first_judge[-1]] if first_judge else None))
            fj = urec["first_judge"]
            log(f"FIRST_JUDGE {uname} start={fj['start']} plus12mo={fj['plus12mo']} "
                f"cold_closed_by_12mo={fj['cold_closed_by_12mo']} w4_closed_by_12mo_med={fj['w4_closed_by_12mo_med']:.0f} "
                f"cold_80th_close={fj['cold_80th_close']} w4_20th_close_med={fj['w4_20th_close_med']} "
                f"w4_20th_range={fj['w4_20th_close_range']} first_judge_med={fj['first_judge_med']} "
                f"first_judge_range={fj['first_judge_range']}")
            # 滚动242日平仓数分布(速率诊断)
            def roll_counts(idxs):
                arr = np.zeros(ND, int)
                for x in idxs:
                    if s0 <= x <= e0: arr[x-s0] += 1
                cs = np.concatenate([[0], np.cumsum(arr)])
                return cs[242:]-cs[:-242]
            rc_cold = roll_counts(cold_exits)
            rc_w4 = roll_counts([z["ex"] for z in w4_runs[mk]["trades"] if z["realized"]])
            urec["rolling242_closed"] = dict(
                cold_min=int(rc_cold.min()), cold_med=float(np.median(rc_cold)), cold_max=int(rc_cold.max()),
                cold_frac_ge80=float((rc_cold >= 80).mean()),
                w4_medseed_min=int(rc_w4.min()), w4_medseed_med=float(np.median(rc_w4)),
                w4_medseed_max=int(rc_w4.max()), w4_medseed_frac_ge20=float((rc_w4 >= 20).mean()))
            rc = urec["rolling242_closed"]
            log(f"ROLL_CLOSED242 {uname} cold min/med/max={rc['cold_min']}/{rc['cold_med']:.0f}/{rc['cold_max']} "
                f"frac>=80={rc['cold_frac_ge80']:.3f} w4_medseed min/med/max="
                f"{rc['w4_medseed_min']}/{rc['w4_medseed_med']:.0f}/{rc['w4_medseed_max']} "
                f"frac>=20={rc['w4_medseed_frac_ge20']:.3f} windows={len(rc_cold)}")
            cold_pre = precond_date(cold_entries, cold_exits)
            w4_pre = sorted(x for x in (precond_date(
                [z["en"] for z in r["trades"]],
                [z["ex"] for z in r["trades"] if z["realized"]]) for r in w4_runs) if x)
            urec["slippage"] = dict(
                evaluable_legs=0, trigger="未核实",
                cold_precond_date=cold_pre,
                w4_precond_med=(w4_pre[len(w4_pre)//2] if w4_pre else None),
                w4_precond_range=([w4_pre[0], w4_pre[-1]] if w4_pre else None))
            log(f"STOP2_SLIPPAGE {uname} evaluable_legs=0 trigger=未核实(no_real_fill_vs_reference_records; "
                f"fixed_cost_assumption_is_not_slippage) cold_precond(>=30legs,buy/sell>=10)={cold_pre} "
                f"w4_precond_med={urec['slippage']['w4_precond_med']} w4_precond_range={urec['slippage']['w4_precond_range']}")
    results["universes"][uname] = urec

# ---------- STOP3 数据缺口 ----------
gap_flags = []; amt_frac = []; raw_frac = []
for s in sig_days:
    m = main & traded[s]
    amt_frac.append(float((~(np.isfinite(AMTBS[s]) & (AMTBS[s] > 0)))[m].mean()))
    raw_frac.append(float((~np.isfinite(RAW[s]))[m].mean()))
    gap_flags.append(amt_frac[-1] > 0.5 or raw_frac[-1] > 0.5)
maxrun = run = 0
for x in gap_flags:
    run = run+1 if x else 0; maxrun = max(maxrun, run)
results["data_gap_panel"] = dict(signal_days=len(sig_days), gap_days=int(sum(gap_flags)),
                                 max_consecutive_gap_days=int(maxrun),
                                 amt_missing_frac_max=float(max(amt_frac)),
                                 raw_missing_frac_max=float(max(raw_frac)),
                                 definition="diagnostic_only: >50% traded main missing amount or raw close; 2466 definition 未核实")
log(f"STOP3_DATAGAP panel signal_days={len(sig_days)} gap_days(>50%_missing)={int(sum(gap_flags))} "
    f"max_consecutive={maxrun} amt_missing_frac_max={max(amt_frac):.4f} "
    f"raw_missing_frac_max={max(raw_frac):.4f} trigger_5consecutive={maxrun >= 5}")
cols = ["date", "code", "amount", "isST", "source"]
parts = []
for ch in pd.read_csv(CSV3Y, usecols=cols, chunksize=400000, dtype={"code": str}):
    parts.append(ch[ch["date"] >= "2026-12-07"])
recent = pd.concat(parts, ignore_index=True)
csv_rows = []
for dt, g in recent.groupby("date"):
    csv_rows.append(dict(date=dt, rows=len(g), amount_missing=int(g["amount"].isna().sum()),
                         isST_missing=int(g["isST"].isna().sum()),
                         sources=sorted(str(x) for x in g["source"].unique())))
    log(f"CSV3Y {dt} rows={len(g)} amount_missing={int(g['amount'].isna().sum())} "
        f"isST_missing={int(g['isST'].isna().sum())} sources={csv_rows[-1]['sources']}")
allmiss = [r["date"] for r in csv_rows if r["amount_missing"] == r["rows"] and r["isST_missing"] == r["rows"]]
results["data_gap_csv3y_recent"] = dict(rows=csv_rows, all_missing_days=allmiss,
                                        note="post-panel(NAV ends 2026-11-30, panel ends 2026-12-08)")
log(f"STOP3_DATAGAP csv3y_all_missing_days={allmiss} count={len(allmiss)} trigger_5={len(allmiss) >= 5} "
    f"(post-panel, 2466同法)")
log("GAPS slippage_reference_price=未核实 data_gap_definition=未核实 rebal_cost=未核实 "
    "merged_lot_version=未核实 rolling_restart_path_dependence=未核实 paper_start_date=未核实(假设2021-01-04回放)")
log("VERDICT 只诊断不改规则; 正式过线=0; 合并候选地位不变(2462/2466)")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
