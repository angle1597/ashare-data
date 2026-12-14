#!/usr/bin/env python3
"""2502 W4 roll50触发后收益回放: 2490 roll50<=0触发后20/50笔净均
分布与未触发对照, 判滞后读数误报代价, 只诊断不立规则。

事前写定(不调权重/不换分半/不扫阈值/不改2466判停/不立新规则):
- 曲线/引擎同2490/2497(2462/2483/2484): 确定性冷门袖+W4袖(rng seed0..29)
  50/50合并主/物理NAV; 全宇宙+代码末位奇/偶半; 成本0.25/0.5/1%三档,
  0.5%主判; 净值2021-01-04..2026-11-30。再平衡成本未计=未核实。
- 触发定义同2490: W4已实现入选交易 net=r-cost(不含整手f), 滚动50笔
  净均 roll50<=0, 窗末笔平仓日为触发日。三层事件并列(不选层):
  (a)first=每种子首次<=0窗; (b)episode=<=0段首窗(前窗>0或首窗);
  (c)all_le0=全部<=0窗。对照: all_gt0=全部roll50>0窗(未触发窗),
  all_windows=全部窗(无条件); 另报从未触发种子(全程roll50>0或窗不足)
  的全程净均/终值与已触发种子终值对照(种子级未触发对照, 非因果匹配)。
- 前看: 触发窗末笔之后紧接的20/50笔已实现交易 net 均值(须满20/50笔,
  不满记censored剔除并计数); 分布报 n/种子数/删失/均值/中位/p10/p90/
  >0占比。另报部分前看(可用>=1笔)作删失敏感性。事件/前看窗可重叠,
  池化分布非独立样本, 只作诊断。触发多在样本尾部, 删失预计极重,
  满窗版与部分版必须并列读(2497方法教训)。
- 误报代价诊断(非停规则模拟): first后剩余全部交易净均、W4袖NAV
  期末/触发日比、first触发当日W4/主NAV回撤(滞后量)、episode后roll50
  回正所需笔数(<=20/<=50/期末未回正占比), 及first按触发年份分组前看。
  假设停后资金去向/再入场未核实, 不据此立停/降权/再入场规则。
- 保留2490监控读数作锚(同引擎同口径); 基线assert同2490/2497,
  roll50首触种子数/首触中位与2490逐数assert。
纸面回测不动真钱、不下单; 正式过线=0, 只称合并候选。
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
log("POST2502 ref2490 roll50_le0 first_med full=2026-07-14 odd=2025-04-17 even=2026-09-18 @0.5% seeds=14/30,5/30,25/30; diagnostic_only no_new_rule")
log("TRIALS det_cold_1path + W4_30seeds x full/odd/even x 3costs(parallel) + merged_primary/physical "
    "+ monitor_anchor2490 + post_roll50_fwd20/50(first/episode/all_le0 vs all_gt0/all/never_seeds) + recovery + first_remaining; "
    "param_search=0 threshold_scan=0 split_change=0 weight_search=0 rule_change=0 new_rule=0")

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


# ---------- 2490 单袖监控读数(锚) + 2502 roll50触发后回放 ----------
DD_THRESH = (0.15, 0.20, 0.30)
ROLL_TRADES = (20, 50)
ROLL_DAYS = (60, 242)

def first_idx(mask):
    idx = np.where(mask)[0]
    return int(idx[0]) if len(idx) else -1

def date_med(idxs):
    ok = sorted(i for i in idxs if i >= 0)
    if not ok: return None, None, None
    return dts[ok[0]], dts[ok[len(ok)//2]], dts[ok[-1]]

def med_or_nan(v):
    v = np.array([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.median(v)) if len(v) else float("nan")

def longest_run(mask):
    best = cur = 0
    for x in mask:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best

def n_episodes(mask):
    return int(sum(1 for i, x in enumerate(mask) if x and (i == 0 or not mask[i-1])))

EXP = dict(full=dict(det_cold=3.5854, w4=3.7996, merged=4.0432, cold_mdd=-0.2112,
                     w4_mdd_med=-0.3338, beyond=26, merged_mdd_med=-0.1802),
           odd=dict(det_cold=1.8854, w4=2.1283, merged=2.1381, cold_mdd=-0.2140,
                    w4_mdd_med=-0.2937, beyond=9, merged_mdd_med=-0.1464),
           even=dict(det_cold=2.2684, w4=1.6787, merged=2.0583, cold_mdd=-0.2903,
                     w4_mdd_med=-0.3830, beyond=30, merged_mdd_med=-0.1987))
results = dict(task="2502 W4 roll50触发后收益回放(2490 roll50<=0触发后20/50笔净均与未触发对照, 判滞后读数误报代价, 只诊断不立规则)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], nav_start=days[s0],
                          nav_end=days[e0], ndays=ND),
               universes={})
sig_days = list(range(s0 - 1, e0 - 1))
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
        primary = np.cumprod(1 + 0.5*daily_ret(cold_cur[None, :]) + 0.5*daily_ret(w4_cur), axis=1)
        physical = 0.5*cold_cur[None, :] + 0.5*w4_cur
        rec = {}
        # 合并层P2基线(同2483/2484)
        for nav_name, curves in (("primary", primary), ("physical", physical)):
            fin = curves[:, -1]
            mdd = np.array([dd_series(x).min() for x in curves])
            segs, yo = seg_year(curves)
            w = weekly(curves); w_eqw = weekly(EQW[uname]["curve"])[0]
            rec[nav_name] = dict(
                terminal_med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                mdd_worst=float(mdd.min()), segs=segs, yrs=yo,
                wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(30)])),
                wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(30)])),
                eqw_terminal=EQW[uname]["terminal"],
                trigger_curves=int((mdd <= -0.30).sum()))
            r = rec[nav_name]
            log(f"MERGED {uname} cost={c} nav={nav_name} med={r['terminal_med']:.4f} "
                f"p10={r['p10']:.4f} p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} "
                f"mdd_worst={r['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
                f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo)) +
                f" wk_t_vs0_med={r['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={r['wk_t_vsEQW_med']:.3f} "
                f"eqw={r['eqw_terminal']:.4f} trigger_-0.30={r['trigger_curves']}/30")
        # W4袖自身终值/回撤
        w4_fin = w4_cur[:, -1]
        w4_dds = np.array([dd_series(x) for x in w4_cur]); w4_mdd = w4_dds.min(axis=1)
        cold_dd = dd_series(cold_cur)
        segs_w, yo_w = seg_year(w4_cur)
        w_w4 = weekly(w4_cur)
        rec["w4_sleeve"] = dict(
            terminal_med=float(np.median(w4_fin)), p10=float(np.percentile(w4_fin, 10)),
            p90=float(np.percentile(w4_fin, 90)), segs=segs_w, yrs=yo_w,
            wk_t_vs0_med=float(np.median([stats.ttest_1samp(w_w4[k], 0).statistic for k in range(30)])),
            trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
            mdd_med=float(np.median(w4_mdd)), mdd_p10=float(np.percentile(w4_mdd, 10)),
            mdd_p90=float(np.percentile(w4_mdd, 90)), mdd_worst=float(w4_mdd.min()),
            mdd_best=float(w4_mdd.max()), beyond_030=int((w4_mdd <= -0.30).sum()),
            cold_terminal=float(cold_cur[-1]), cold_mdd=float(cold_dd.min()),
            cold_mdd_trough=dts[int(np.argmin(cold_dd))],
            cold_beyond_030=bool((cold_dd <= -0.30).any()))
        s_ = rec["w4_sleeve"]
        log(f"W4SLEEVE {uname} cost={c} terminal_med={s_['terminal_med']:.4f} "
            f"p10={s_['p10']:.4f} p90={s_['p90']:.4f} seg21-23={segs_w[0]:.4f} seg24-26={segs_w[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo_w)) +
            f" wk_t_vs0_med={s_['wk_t_vs0_med']:.3f} trades_med={s_['trades_med']:.0f} "
            f"mdd_med={s_['mdd_med']:.4f} mdd_p10={s_['mdd_p10']:.4f} mdd_p90={s_['mdd_p90']:.4f} "
            f"mdd_worst={s_['mdd_worst']:.4f} mdd_best={s_['mdd_best']:.4f} "
            f"beyond_-0.30={s_['beyond_030']}/30 cold_terminal={s_['cold_terminal']:.4f} "
            f"cold_mdd={s_['cold_mdd']:.4f} cold_trough={s_['cold_mdd_trough']} "
            f"cold_beyond_-0.30={s_['cold_beyond_030']}")

        # ---- 监控(1) 回撤首越线: 袖 vs 合并层 ----
        prim_dds = np.array([dd_series(x) for x in primary])
        phys_dds = np.array([dd_series(x) for x in physical])
        dd_objs = dict(w4=w4_dds, primary=prim_dds, physical=phys_dds,
                       cold=cold_dd[None, :])
        rec["mon_dd"] = {}
        first_dd = {}   # (obj, thresh) -> per-curve first idx list
        for name, dds in dd_objs.items():
            rec["mon_dd"][name] = {}
            for th in DD_THRESH:
                fi = [first_idx(dds[k] <= -th) for k in range(len(dds))]
                first_dd[(name, th)] = fi
                dmin, dmed, dmax = date_med(fi)
                entry = dict(crossed=int(sum(1 for i in fi if i >= 0)), ncurves=int(len(dds)),
                             first_min=dmin, first_med=dmed, first_max=dmax,
                             days_below_med=float(np.median([(dds[k] <= -th).sum()
                                                             for k in range(len(dds))])),
                             end_dd_med=float(np.median(dds[:, -1])))
                rec["mon_dd"][name][str(th)] = entry
                log(f"MON_DD {uname} cost={c} obj={name} thresh=-{th:.2f} "
                    f"crossed={entry['crossed']}/{entry['ncurves']} "
                    f"first_min/med/max={dmin}/{dmed}/{dmax} "
                    f"days_below_med={entry['days_below_med']:.1f} end_dd_med={entry['end_dd_med']:.4f}")

        # ---- 监控(2) W4滚动净均(笔): net=r-cost, 已实现入选 ----
        rec["mon_rolltrade"] = {}
        roll_first = {}     # window -> per-seed first idx (dts下标)
        roll_series = {}    # window -> per-seed (exit_idx array, rollmean array)
        for W_ in ROLL_TRADES:
            rows = []
            for k, run in enumerate(w4_runs):
                tr = sorted([z for z in run["trades"] if z["realized"]], key=lambda z: z["ex"])
                net = np.array([z["r"] - c for z in tr])
                ex_idx = np.array([z["ex"] - s0 for z in tr])
                if len(net) >= W_:
                    rm = np.convolve(net, np.ones(W_)/W_, mode="valid")
                    rm_idx = ex_idx[W_-1:]
                else:
                    rm = np.array([]); rm_idx = np.array([], int)
                roll_series.setdefault(W_, []).append((rm_idx, rm))
                le0 = rm <= 0
                fi = int(rm_idx[first_idx(le0)]) if len(rm) and le0.any() else -1
                rows.append(dict(seed=k, n_realized=len(tr), n_windows=len(rm),
                                 first_le0_idx=fi,
                                 first_le0_date=dts[fi] if fi >= 0 else None,
                                 share_le0=float(le0.mean()) if len(rm) else np.nan,
                                 min_roll=float(rm.min()) if len(rm) else np.nan,
                                 min_roll_date=(dts[int(rm_idx[int(np.argmin(rm))])]
                                                if len(rm) else None),
                                 end_roll=float(rm[-1]) if len(rm) else np.nan,
                                 episodes_le0=n_episodes(le0) if len(rm) else 0,
                                 longest_le0_run=longest_run(le0) if len(rm) else 0,
                                 end_le0=bool(len(rm) and rm[-1] <= 0)))
            roll_first[W_] = [r["first_le0_idx"] for r in rows]
            dmin, dmed, dmax = date_med(roll_first[W_])
            min_dates = sorted(r["min_roll_date"] for r in rows if r["min_roll_date"])
            entry = dict(window=W_, seeds_full=int(sum(1 for r in rows if r["n_windows"] > 0)),
                         first_le0_seeds=int(sum(1 for r in rows if r["first_le0_idx"] >= 0)),
                         first_min=dmin, first_med=dmed, first_max=dmax,
                         share_le0_med=med_or_nan([r["share_le0"] for r in rows]),
                         min_roll_med=med_or_nan([r["min_roll"] for r in rows]),
                         min_roll_date_med=(min_dates[len(min_dates)//2] if min_dates else None),
                         end_roll_med=med_or_nan([r["end_roll"] for r in rows]),
                         end_le0_seeds=int(sum(1 for r in rows if r["end_le0"])),
                         episodes_le0_med=float(np.median([r["episodes_le0"] for r in rows])),
                         longest_le0_run_med=float(np.median([r["longest_le0_run"] for r in rows])),
                         per_seed=rows)
            rec["mon_rolltrade"][str(W_)] = entry
            log(f"MON_ROLLTRADE {uname} cost={c} window={W_} seeds_full={entry['seeds_full']}/30 "
                f"first_le0_seeds={entry['first_le0_seeds']}/30 first_min/med/max={dmin}/{dmed}/{dmax} "
                f"share_le0_med={entry['share_le0_med']:.4f} min_roll_med={entry['min_roll_med']:+.4f} "
                f"min_roll_date_med={entry['min_roll_date_med']} end_roll_med={entry['end_roll_med']:+.4f} "
                f"end_le0_seeds={entry['end_le0_seeds']}/30 episodes_le0_med={entry['episodes_le0_med']:.1f} "
                f"longest_le0_run_med={entry['longest_le0_run_med']:.1f}")

        # ---- 监控(3) 滚动净均(日): 袖 vs 合并同口径 ----
        rec["mon_rollday"] = {}
        for name, curves in (("w4", w4_cur), ("primary", primary), ("physical", physical)):
            dr = daily_ret(curves)
            rec["mon_rollday"][name] = {}
            for W_ in ROLL_DAYS:
                cs = np.hstack([np.zeros((len(curves), 1)), np.cumsum(dr, axis=1)])
                rm = (cs[:, W_:] - cs[:, :-W_]) / W_     # rm[:,j] 窗末日下标 j+W_-1
                fi = []
                for k in range(len(curves)):
                    j = first_idx(rm[k] <= 0)
                    fi.append(j + W_ - 1 if j >= 0 else -1)
                dmin, dmed, dmax = date_med(fi)
                entry = dict(window=W_, first_le0_curves=int(sum(1 for i in fi if i >= 0)),
                             ncurves=int(len(curves)), first_min=dmin, first_med=dmed,
                             first_max=dmax,
                             share_le0_med=float(np.median((rm <= 0).mean(axis=1))),
                             min_roll_med=float(np.median(rm.min(axis=1))),
                             end_roll_med=float(np.median(rm[:, -1])),
                             end_le0_curves=int((rm[:, -1] <= 0).sum()))
                rec["mon_rollday"][name][str(W_)] = entry
                log(f"MON_ROLLDAY {uname} cost={c} obj={name} window={W_} "
                    f"first_le0={entry['first_le0_curves']}/{entry['ncurves']} "
                    f"first_min/med/max={dmin}/{dmed}/{dmax} "
                    f"share_le0_med={entry['share_le0_med']:.4f} min_roll_med={entry['min_roll_med']:+.6f} "
                    f"end_roll_med={entry['end_roll_med']:+.6f} end_le0={entry['end_le0_curves']}/{entry['ncurves']}")

        # ---- 先后对照(同种子配对) ----
        def lead_stats(a_idx, b_idx):
            """b相对a的领先: a先触天数=b_idx-a_idx, 仅两者都触的种子。"""
            pairs = [(a, b) for a, b in zip(a_idx, b_idx) if a >= 0 and b >= 0]
            if not pairs:
                return dict(n_both=0, lead_med=None, a_first=int(sum(1 for a, b in zip(a_idx, b_idx) if a >= 0 and (b < 0 or a < b))),
                            b_first=int(sum(1 for a, b in zip(a_idx, b_idx) if b >= 0 and (a < 0 or b < a))))
            leads = [b - a for a, b in pairs]
            return dict(n_both=len(pairs), lead_med=float(np.median(leads)),
                        lead_p10=float(np.percentile(leads, 10)),
                        lead_p90=float(np.percentile(leads, 90)),
                        a_first=int(sum(1 for a, b in zip(a_idx, b_idx) if a >= 0 and (b < 0 or a < b))),
                        b_first=int(sum(1 for a, b in zip(a_idx, b_idx) if b >= 0 and (a < 0 or b < a))),
                        tie=int(sum(1 for a, b in pairs if a == b)))
        sleeve_first = []
        which = dict(w4dd30=0, roll20=0, roll50=0, tie=0, none=0)
        for k in range(30):
            cand = dict(w4dd30=first_dd[("w4", 0.30)][k],
                        roll20=roll_first[20][k], roll50=roll_first[50][k])
            ok = {kk: v for kk, v in cand.items() if v >= 0}
            if not ok:
                which["none"] += 1; sleeve_first.append(-1); continue
            mn = min(ok.values()); sleeve_first.append(mn)
            winners = [kk for kk, v in ok.items() if v == mn]
            which[winners[0] if len(winners) == 1 else "tie"] += 1
        lead = dict(
            which_first=which,
            roll20_vs_w4dd30=lead_stats(roll_first[20], first_dd[("w4", 0.30)]),
            roll50_vs_w4dd30=lead_stats(roll_first[50], first_dd[("w4", 0.30)]),
            sleeve_any_vs_prim_dd15=lead_stats(sleeve_first, first_dd[("primary", 0.15)]),
            sleeve_any_vs_prim_dd20=lead_stats(sleeve_first, first_dd[("primary", 0.20)]),
            sleeve_any_vs_phys_dd20=lead_stats(sleeve_first, first_dd[("physical", 0.20)]),
            w4dd30_vs_prim_dd20=lead_stats(first_dd[("w4", 0.30)], first_dd[("primary", 0.20)]),
            roll50_vs_prim_dd20=lead_stats(roll_first[50], first_dd[("primary", 0.20)]))
        rec["mon_lead"] = lead
        for kk, v in lead.items():
            if kk == "which_first":
                log(f"MON_LEAD {uname} cost={c} which_first w4dd30={v['w4dd30']} roll20={v['roll20']} "
                    f"roll50={v['roll50']} tie={v['tie']} none={v['none']} (of30)")
            else:
                log(f"MON_LEAD {uname} cost={c} {kk} n_both={v['n_both']} "
                    f"lead_med_days={v['lead_med']} lead_p10={v.get('lead_p10')} lead_p90={v.get('lead_p90')} "
                    f"a_first={v['a_first']} b_first={v['b_first']} tie={v.get('tie')}")
        # 触线当日另一指标读数
        def roll_at(W_, k, idx):
            rm_idx, rm = roll_series[W_][k]
            pos = np.where(rm_idx <= idx)[0]
            return float(rm[pos[-1]]) if len(pos) else np.nan
        cross_read = dict(
            at_w4dd30_roll20_med=med_or_nan([roll_at(20, k, first_dd[("w4", 0.30)][k])
                                             for k in range(30) if first_dd[("w4", 0.30)][k] >= 0]),
            at_w4dd30_roll50_med=med_or_nan([roll_at(50, k, first_dd[("w4", 0.30)][k])
                                             for k in range(30) if first_dd[("w4", 0.30)][k] >= 0]),
            at_w4dd30_prim_dd_med=med_or_nan([prim_dds[k][first_dd[("w4", 0.30)][k]]
                                              for k in range(30) if first_dd[("w4", 0.30)][k] >= 0]),
            at_roll50le0_w4_dd_med=med_or_nan([w4_dds[k][roll_first[50][k]]
                                               for k in range(30) if roll_first[50][k] >= 0]),
            at_roll50le0_prim_dd_med=med_or_nan([prim_dds[k][roll_first[50][k]]
                                                 for k in range(30) if roll_first[50][k] >= 0]),
            at_roll20le0_w4_dd_med=med_or_nan([w4_dds[k][roll_first[20][k]]
                                               for k in range(30) if roll_first[20][k] >= 0]))
        rec["mon_cross_read"] = cross_read
        log(f"MON_CROSSREAD {uname} cost={c} "
            + " ".join(f"{kk}={vv:+.4f}" for kk, vv in cross_read.items()))
        # 首触年份分布(0.5%主判另记, 三档都记)
        year_dist = {}
        for name, idxs in (("w4dd30", first_dd[("w4", 0.30)]), ("roll20", roll_first[20]),
                           ("roll50", roll_first[50]), ("prim_dd15", first_dd[("primary", 0.15)]),
                           ("prim_dd20", first_dd[("primary", 0.20)])):
            yd = {}
            for i in idxs:
                if i >= 0: yd[dts[i][:4]] = yd.get(dts[i][:4], 0) + 1
            year_dist[name] = yd
        rec["mon_first_year"] = year_dist
        log(f"MON_YEAR {uname} cost={c} " +
            " ".join(f"{kk}={year_dist[kk]}" for kk in year_dist))
        # 期末监控快照
        snap = dict(date=dts[-1],
                    w4_dd_med=float(np.median(w4_dds[:, -1])),
                    prim_dd_med=float(np.median(prim_dds[:, -1])),
                    phys_dd_med=float(np.median(phys_dds[:, -1])),
                    cold_dd=float(cold_dd[-1]),
                    roll20_med=rec["mon_rolltrade"]["20"]["end_roll_med"],
                    roll50_med=rec["mon_rolltrade"]["50"]["end_roll_med"],
                    w4_dd_le30_seeds=int((w4_dds[:, -1] <= -0.30).sum()),
                    prim_dd_le20_seeds=int((prim_dds[:, -1] <= -0.20).sum()))
        rec["mon_snapshot_end"] = snap
        log(f"MON_SNAPSHOT {uname} cost={c} date={snap['date']} w4_dd_med={snap['w4_dd_med']:.4f} "
            f"prim_dd_med={snap['prim_dd_med']:.4f} phys_dd_med={snap['phys_dd_med']:.4f} "
            f"cold_dd={snap['cold_dd']:.4f} roll20_med={snap['roll20_med']:+.4f} "
            f"roll50_med={snap['roll50_med']:+.4f} w4_dd_le-0.30_seeds={snap['w4_dd_le30_seeds']}/30 "
            f"prim_dd_le-0.20_seeds={snap['prim_dd_le20_seeds']}/30")
        # ---- 2502 roll50<=0 触发后前看20/50笔 + 未触发对照 ----
        def dist_stats(vals):
            v = np.array(vals, float)
            if len(v) == 0:
                return dict(n=0, mean=None, med=None, p10=None, p90=None,
                            pos_share=None, min=None, max=None)
            return dict(n=int(len(v)), mean=float(v.mean()), med=float(np.median(v)),
                        p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)),
                        pos_share=float((v > 0).mean()), min=float(v.min()),
                        max=float(v.max()))
        def _f(v, spec="+.4f"):
            return format(v, spec) if v is not None else "NA_censored"
        # 每种子: net序列(已实现, 按平仓序), roll50窗(窗j覆盖net[j..j+49],
        # 窗末笔下标 j+49), 前看H笔 = net[j+50 .. j+50+H-1]
        seed_net, seed_rm, seed_exidx = [], [], []
        for run in w4_runs:
            tr = sorted([z for z in run["trades"] if z["realized"]], key=lambda z: z["ex"])
            net = np.array([z["r"] - c for z in tr])
            seed_net.append(net)
            seed_rm.append(np.convolve(net, np.ones(50)/50, mode="valid")
                           if len(net) >= 50 else np.array([]))
            seed_exidx.append(np.array([z["ex"] - s0 for z in tr]))
        def event_windows(cat):
            """返回 [(seed, 窗j)] 列表。"""
            ev = []
            for k in range(30):
                rm = seed_rm[k]
                if len(rm) == 0: continue
                le0 = rm <= 0
                if cat == "first":
                    j = first_idx(le0)
                    if j >= 0: ev.append((k, j))
                elif cat == "episode":
                    ev += [(k, j) for j in range(len(rm))
                           if le0[j] and (j == 0 or not le0[j-1])]
                elif cat == "all_le0":
                    ev += [(k, j) for j in range(len(rm)) if le0[j]]
                elif cat == "all_gt0":
                    ev += [(k, j) for j in range(len(rm)) if not le0[j]]
                elif cat == "all_windows":
                    ev += [(k, j) for j in range(len(rm))]
            return ev
        rec["post_roll50_fwd"] = {}
        for H_ in (20, 50):
            rec["post_roll50_fwd"][str(H_)] = {}
            for cat in ("first", "episode", "all_le0", "all_gt0", "all_windows"):
                ev = event_windows(cat)
                vals, cens, seeds_with = [], 0, set()
                for k, j in ev:
                    seg = seed_net[k][j+50:j+50+H_]
                    if len(seg) < H_:
                        cens += 1; continue
                    vals.append(float(seg.mean())); seeds_with.add(k)
                st = dist_stats(vals)
                st.update(events=len(ev), censored=cens, seeds_with=len(seeds_with))
                rec["post_roll50_fwd"][str(H_)][cat] = st
                log(f"POST50_FWD {uname} cost={c} H={H_} cat={cat} events={len(ev)} "
                    f"n_full={st['n']} censored={cens} seeds_with={len(seeds_with)}/30 "
                    f"mean={_f(st['mean'])} med={_f(st['med'])} p10={_f(st['p10'])} "
                    f"p90={_f(st['p90'])} pos_share={_f(st['pos_share'], '.4f')} "
                    f"min={_f(st['min'])} max={_f(st['max'])}")
        # 删失敏感性: 部分前看(可用笔数>=1, 取min(H,剩余)笔均值), 与满窗版并列
        rec["post_roll50_fwd_partial"] = {}
        for H_ in (20, 50):
            rec["post_roll50_fwd_partial"][str(H_)] = {}
            for cat in ("first", "episode", "all_le0", "all_gt0"):
                ev = event_windows(cat)
                vals, rem_counts, n_partial = [], [], 0
                for k, j in ev:
                    seg = seed_net[k][j+50:j+50+H_]
                    if len(seg) == 0: continue
                    if len(seg) < H_: n_partial += 1
                    vals.append(float(seg.mean())); rem_counts.append(len(seg))
                st = dist_stats(vals)
                st.update(events=len(ev), n_partial=n_partial,
                          rem_trades_med=(float(np.median(rem_counts))
                                          if rem_counts else None))
                rec["post_roll50_fwd_partial"][str(H_)][cat] = st
                log(f"POST50_FWD_PARTIAL {uname} cost={c} H={H_} cat={cat} events={len(ev)} "
                    f"n={st['n']} n_partial={n_partial} rem_med={st['rem_trades_med']} "
                    f"mean={_f(st['mean'])} med={_f(st['med'])} p10={_f(st['p10'])} "
                    f"p90={_f(st['p90'])} pos_share={_f(st['pos_share'], '.4f')}")
        # first按触发年份分组前看中位(满窗+部分)
        rec["post_first_by_year"] = {}
        for H_ in (20, 50):
            by_year, by_year_p = {}, {}
            for k, j in event_windows("first"):
                yr = dts[int(seed_exidx[k][j+49])][:4]
                seg = seed_net[k][j+50:j+50+H_]
                if len(seg) >= H_:
                    by_year.setdefault(yr, []).append(float(seg.mean()))
                if len(seg) >= 1:
                    by_year_p.setdefault(yr, []).append(float(seg.mean()))
            rec["post_first_by_year"][str(H_)] = {
                yr: dist_stats(v) for yr, v in sorted(by_year.items())}
            rec["post_first_by_year"][str(H_)+"_partial"] = {
                yr: dist_stats(v) for yr, v in sorted(by_year_p.items())}
            log(f"POST50_FIRST_YEAR {uname} cost={c} H={H_} full[" + " ".join(
                f"{yr}:n={len(v)},med={float(np.median(v)):+.4f},"
                f"pos={float((np.array(v) > 0).mean()):.4f}"
                for yr, v in sorted(by_year.items())) + "] partial[" + " ".join(
                f"{yr}:n={len(v)},med={float(np.median(v)):+.4f},"
                f"pos={float((np.array(v) > 0).mean()):.4f}"
                for yr, v in sorted(by_year_p.items())) + "]")
        # episode/first后roll50回正所需笔数(窗步数); 期末未回正记删失
        recov, recov_cens, recov_first, recov_first_cens = [], 0, [], 0
        for cat, acc in (("episode", recov), ("first", recov_first)):
            for k, j in event_windows(cat):
                rm = seed_rm[k]
                back = [t for t in range(j+1, len(rm)) if rm[t] > 0]
                if back:
                    acc.append(back[0] - j)
                elif cat == "episode":
                    recov_cens += 1
                else:
                    recov_first_cens += 1
        def recov_stats(acc, cens):
            v = np.array(acc, float); tot = len(acc) + cens
            return dict(n_recovered=int(len(acc)), n_censored=int(cens),
                        med_trades=(float(np.median(v)) if len(v) else None),
                        p90_trades=(float(np.percentile(v, 90)) if len(v) else None),
                        share_le20=(float((v <= 20).sum()/tot) if tot else None),
                        share_le50=(float((v <= 50).sum()/tot) if tot else None),
                        share_never=(float(cens/tot) if tot else None))
        rec["post_recovery"] = dict(episode=recov_stats(recov, recov_cens),
                                    first=recov_stats(recov_first, recov_first_cens))
        for cat in ("episode", "first"):
            r_ = rec["post_recovery"][cat]
            log(f"POST50_RECOVERY {uname} cost={c} cat={cat} recovered={r_['n_recovered']} "
                f"censored_never={r_['n_censored']} med_trades={r_['med_trades']} "
                f"p90_trades={r_['p90_trades']} share_le20={_f(r_['share_le20'], '.4f')} "
                f"share_le50={_f(r_['share_le50'], '.4f')} share_never={_f(r_['share_never'], '.4f')}")
        # first后剩余全部交易净均 + NAV期末/触发日比 + 触发当日回撤(滞后量)
        rem_mean, rem_n, nav_ratio, prim_ratio = [], [], [], []
        dd_at_first, prim_dd_at_first, first_dates = [], [], []
        for k, j in event_windows("first"):
            seg = seed_net[k][j+50:]
            rem_n.append(len(seg))
            if len(seg): rem_mean.append(float(seg.mean()))
            tidx = int(seed_exidx[k][j+49]); first_dates.append(dts[tidx])
            nav_ratio.append(float(w4_cur[k, -1]/w4_cur[k, tidx]))
            prim_ratio.append(float(primary[k, -1]/primary[k, tidx]))
            dd_at_first.append(float(w4_dds[k][tidx]))
            prim_dd_at_first.append(float(prim_dds[k][tidx]))
        rec["post_first_remaining"] = dict(
            first_seeds=len(rem_n), first_dates=sorted(first_dates),
            rem_trades_med=(float(np.median(rem_n)) if rem_n else None),
            rem_netmean=dist_stats(rem_mean),
            w4_nav_ratio_end_over_trigger=dist_stats(nav_ratio),
            w4_nav_ratio_gt1_share=(float((np.array(nav_ratio) > 1).mean())
                                    if nav_ratio else None),
            prim_nav_ratio_end_over_trigger=dist_stats(prim_ratio),
            prim_nav_ratio_gt1_share=(float((np.array(prim_ratio) > 1).mean())
                                      if prim_ratio else None),
            w4_dd_at_first=dist_stats(dd_at_first),
            prim_dd_at_first=dist_stats(prim_dd_at_first))
        r_ = rec["post_first_remaining"]
        log(f"POST50_FIRST_REMAIN {uname} cost={c} first_seeds={r_['first_seeds']}/30 "
            f"rem_trades_med={r_['rem_trades_med']} "
            f"rem_netmean_med={_f(r_['rem_netmean']['med'])} "
            f"rem_netmean_p10={_f(r_['rem_netmean']['p10'])} "
            f"rem_netmean_p90={_f(r_['rem_netmean']['p90'])} "
            f"rem_pos_share={_f(r_['rem_netmean']['pos_share'], '.4f')} "
            f"w4_nav_ratio_med={_f(r_['w4_nav_ratio_end_over_trigger']['med'], '.4f')} "
            f"w4_nav_ratio_p10={_f(r_['w4_nav_ratio_end_over_trigger']['p10'], '.4f')} "
            f"w4_nav_ratio_p90={_f(r_['w4_nav_ratio_end_over_trigger']['p90'], '.4f')} "
            f"w4_nav_ratio_gt1_share={_f(r_['w4_nav_ratio_gt1_share'], '.4f')} "
            f"prim_nav_ratio_med={_f(r_['prim_nav_ratio_end_over_trigger']['med'], '.4f')} "
            f"w4_dd_at_first_med={_f(r_['w4_dd_at_first']['med'], '.4f')} "
            f"prim_dd_at_first_med={_f(r_['prim_dd_at_first']['med'], '.4f')}")
        # 种子级未触发对照: 从未roll50<=0种子 vs 已触发种子(全程量, 非因果)
        trig_seeds = set(k for k, j in event_windows("first"))
        never = [k for k in range(30) if k not in trig_seeds]
        def seed_group(ks):
            return dict(n_seeds=len(ks),
                        trades_med=(float(np.median([len(seed_net[k]) for k in ks]))
                                    if ks else None),
                        netmean_all=dist_stats([float(seed_net[k].mean())
                                                for k in ks if len(seed_net[k])]),
                        w4_terminal=dist_stats([float(w4_cur[k, -1]) for k in ks]),
                        prim_terminal=dist_stats([float(primary[k, -1]) for k in ks]),
                        end_roll50=dist_stats([float(seed_rm[k][-1])
                                               for k in ks if len(seed_rm[k])]))
        rec["post_seed_groups"] = dict(never_triggered=seed_group(never),
                                       triggered=seed_group(sorted(trig_seeds)))
        for gname in ("never_triggered", "triggered"):
            g = rec["post_seed_groups"][gname]
            log(f"POST50_SEEDGROUP {uname} cost={c} group={gname} n_seeds={g['n_seeds']}/30 "
                f"trades_med={g['trades_med']} netmean_all_med={_f(g['netmean_all']['med'])} "
                f"w4_terminal_med={_f(g['w4_terminal']['med'], '.4f')} "
                f"w4_terminal_p10={_f(g['w4_terminal']['p10'], '.4f')} "
                f"w4_terminal_p90={_f(g['w4_terminal']['p90'], '.4f')} "
                f"prim_terminal_med={_f(g['prim_terminal']['med'], '.4f')} "
                f"end_roll50_med={_f(g['end_roll50']['med'])}")
        # 锚assert: roll50首触种子数与2490逐数一致
        exp_first = {("full", 0.0025): 7, ("full", 0.005): 14, ("full", 0.01): 29,
                     ("odd", 0.0025): 0, ("odd", 0.005): 5, ("odd", 0.01): 27,
                     ("even", 0.0025): 2, ("even", 0.005): 25, ("even", 0.01): 30}
        assert len(event_windows("first")) == exp_first[(uname, c)], \
            f"roll50 first seeds {uname} {c} STOP"
        if c == 0.005:
            exp_med = dict(full="2026-07-14", odd="2025-04-17", even="2026-09-18")[uname]
            got_med = rec["mon_rolltrade"]["50"]["first_med"]
            assert got_med == exp_med, f"2490 anchor roll50 first_med {uname} {got_med} STOP"
            log(f"ANCHOR2490 {uname} roll50_first_med={got_med} "
                f"first_seeds={exp_first[(uname, c)]}/30 OK")
        urec["by_cost"][str(c)] = rec
        if c == 0.005:
            e = EXP[uname]
            got = dict(det_cold=s_["cold_terminal"], w4=s_["terminal_med"],
                       merged=rec["primary"]["terminal_med"], cold_mdd=s_["cold_mdd"],
                       w4_mdd_med=s_["mdd_med"], merged_mdd_med=rec["primary"]["mdd_med"])
            log(f"BASELINE {uname} det_cold={got['det_cold']:.4f} w4_med={got['w4']:.4f} "
                f"merged_med={got['merged']:.4f} cold_mdd={got['cold_mdd']:.4f} "
                f"w4_mdd_med={got['w4_mdd_med']:.4f} w4_beyond={s_['beyond_030']}/30 "
                f"merged_mdd_med={got['merged_mdd_med']:.4f} (targets2462/2483/2484)")
            for kk in ("det_cold", "w4", "merged", "cold_mdd", "w4_mdd_med", "merged_mdd_med"):
                assert round(got[kk], 4) == e[kk], f"baseline mismatch {uname} {kk} STOP"
            assert s_["beyond_030"] == e["beyond"], f"beyond mismatch {uname} STOP"
    results["universes"][uname] = urec

log("GAPS rebal_cost=未核实 merged_lot_version=未核实 stop_cash_destination=未核实 reentry=未核实 "
    "overlapping_events_not_independent control_gt0_not_causal paper_start_date=未核实(假设2021-01-04回放) "
    "diagnostic_only_not_rule")
log("VERDICT 只诊断roll50触发后收益与滞后读数误报代价不立规则不改判停; 正式过线=0; 合并候选地位不变(2462/2466)")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
