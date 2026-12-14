#!/usr/bin/env python3
"""2384 交易成本敏感度：主线候选（非正式过线，正式过线=0）三档成本全表。
对象: (1) 冷门池 canonical 版，复用 helper2374/run.py 引擎口径
      (8槽固定分区各1/8、持10日、信号日s收盘候选->t=s+1开盘入场、
       大盘门above[s]、候选先过滤次日开盘可成交再rng((seed,t))抽、30种子、
       收益截尾累乘价P、成本卖出时cap*=(1+r-cost))；
      随机对照 mask:=elig 同门同可成交。
      (2) W4 原格，复用 helper2380/run.py 定义
      (t-1涨停且t-2未涨停、rp60[t-1]<=0.5、main/valid/非ST/Cf>=3、
       入场en=t开盘且O/Cf[t-1] in [0.96,0.97]、卖en+1收盘顺延、
       单票1万100股整手两遍式lot0、rng(seed)抽1只、30种子)；
      随机对照同信号日历随机1只(main&valid[t-1]&非ST&Cf>=3, 同en+1卖, seeds1000+)。
      (3) 主板等权 main&traded&~bad 日均Rc复利，未扣成本（对照锚）。
成本: 往返 0.25/0.5/1% 三档；冷门并行记账，W4同种子同交易逐档重算
      (选股与成本无关，交易集三档相同)。
数据 cache_full5_v2 + bs_aligned_v2，净值区间 2021-01-04..2026-11-30，
主板前缀600/601/603/605/000/001/002/003含退市，逐日真实isST。
两段/逐年: 冷门=段终值/段首前日净值各种子中位(2374口径);
W4=入场年在段内交易因子连乘各种子中位(2380口径)。
周t: ISO周收益配对t，各种子中位。无参数搜索、不扫阈值、未分半、不称过线。
试验数: 冷门2 mask x30种子(3档并行) + W4 1格x30种子x3档 + W4随机30种子x3档。
"""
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

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS cold_masks=2x30seeds(3costs_parallel) W4=1cellx30seedsx3costs "
    "W4rand=30seedsx3costs param_search=0 threshold_scan=0")
log("NOTE 正式过线=0; 冷门62/W4均为观察/纸面候选; 本项只测成本敏感度, 未分半, 不称过线")

# 等权 + 大盘门
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
# 2374 门口径: m 含 arange>0, 与 m_eq 仅 t=0 差, 区间内等价; 照 2374 写
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
eqw = np.cumprod(1+mret[s0:e0+1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_year = {}
for y in range(2021, 2027):
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    eqw_year[y] = float(np.prod(1+mret[idx[0]:idx[-1]+1]))
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
    " ".join(f"{y}={eqw_year[y]:.4f}" for y in eqw_year))

# ---------- 冷门池 (2374 原样) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; entry_days = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; entry_days.append(t)
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr, entry_days=entry_days))
    return np.array(curves), stats_l

sig_days = list(range(s0-1, e0-1))
log(f"FUNNEL cold signal_days={len(sig_days)} "
    f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
    f"gate_open_days={int(sum(1 for s in sig_days if above[s]))}/{len(sig_days)} "
    f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
cold_curves, cold_stats = run_cold(cands_by_entry(mask))
cold_rand_curves, cold_rand_stats = run_cold(cands_by_entry(elig))
log(f"SELECTED cold trades_med={np.median([x['ntr'] for x in cold_stats]):.0f} "
    f"trades_range={min(x['ntr'] for x in cold_stats)}..{max(x['ntr'] for x in cold_stats)} "
    f"rand_trades_med={np.median([x['ntr'] for x in cold_rand_stats]):.0f}")

# ---------- W4 原格 (2380 原样) ----------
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

def w4_signals(band=(0.96, 0.97), rp_thr=0.5):
    sig = {}
    for en in range(s0+1, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= rp_thr))[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_basket(sig, hold=1, cost=0.005, seeds=range(30)):
    ens = sorted(sig); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x = exit_defer(en, i, en+hold)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], s0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f, r=C[x, i]/O[en, i]-1,
                              cost=cost, yr=int(yrs[en])))
            free2 = x+1
        term = float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in taken])) if taken else 1.0
        runs.append(dict(seed=sd, terminal=term, trades=taken))
    return runs

def basket_curves(runs):
    curves = []
    for r in runs:
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0
        tr = sorted(r["trades"], key=lambda z: z["en"]); cur = None
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]:
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq)
    return np.array(curves)

w4sig = w4_signals()
log(f"FUNNEL W4 signals={sum(len(v) for v in w4sig.values())} signal_days={len(w4sig)} "
    f"band=[0.96,0.97] rp60<=0.5 hold=1")
w4_pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in w4sig}
w4_runs = {c: run_basket(w4sig, cost=c) for c in COSTS}
w4_rand_runs = {c: run_basket(w4_pool, cost=c, seeds=range(1000, 1030)) for c in COSTS}
log(f"SELECTED W4 trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} "
    f"rand_trades_med={np.median([len(r['trades']) for r in w4_rand_runs[0.005]]):.0f}")

# ---------- 统一统计 ----------
dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
W_EQW = weekly(eqw[None, :])[0]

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

def seg_year_trades(runs):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

def summarize(name, curves_by_cost, rand_curves_by_cost, seg_fn):
    """curves_by_cost: dict cost->(30,ndays); seg_fn(cost)->(segs,yrs)"""
    out = {"costs": {}}
    for cost in COSTS:
        cur = curves_by_cost[cost]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], W_EQW).statistic for k in range(len(cur))]
        segs, yrs_out = seg_fn(cost)
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   diff_vs_eqw=float(np.median(fin)-eqw[-1]),
                   ratio_vs_eqw=float(np.median(fin)/eqw[-1]))
        extra = ""
        if rand_curves_by_cost is not None:
            rcur = rand_curves_by_cost[cost]; rfin = rcur[:, -1]
            wr = weekly(rcur)
            tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
            rec.update(rand_med=float(np.median(rfin)),
                       rand_p10=float(np.percentile(rfin, 10)),
                       rand_p90=float(np.percentile(rfin, 90)),
                       rand_inc=float(np.median(fin)-np.median(rfin)),
                       wk_t_vsRAND_med=float(np.median(tr)))
            extra = (f" rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} "
                     f"rand_p90={rec['rand_p90']:.4f} rand_inc={rec['rand_inc']:+.4f} "
                     f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
        out["costs"][str(cost)] = rec
        log(f"{name} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}" + extra)
    # 成本拖累与盈亏平衡粗估 (log终值对成本线性外推, 仅量级)
    meds = [out["costs"][str(c)]["med"] for c in COSTS]
    out["drag_025_to_05"] = meds[1]/meds[0]; out["drag_05_to_1"] = meds[2]/meds[1]
    slope = (np.log(meds[2])-np.log(meds[0]))/(COSTS[2]-COSTS[0])
    be = COSTS[0] - np.log(meds[0])/slope if slope != 0 else float("nan")
    out["breakeven_cost_rough"] = float(be)
    log(f"{name} drag med_ratio 0.25->0.5%={out['drag_025_to_05']:.4f} "
        f"0.5->1%={out['drag_05_to_1']:.4f} breakeven_cost_rough={be*100:.2f}% "
        f"(log终值-成本两点线性外推, 粗估) still_profit_at_1pct={meds[2] > 1} "
        f"p10_profit_at_1pct={out['costs']['0.01']['p10'] > 1} "
        f"beat_eqw_at_1pct={meds[2] > eqw[-1]}")
    return out

cold_by = {c: cold_curves[:, :, i] for i, c in enumerate(COSTS)}
cold_rand_by = {c: cold_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
cold = summarize("COLD62", cold_by, cold_rand_by,
                 lambda c: seg_year_curve(cold_by[c]))
w4_by = {c: basket_curves(w4_runs[c]) for c in COSTS}
w4_rand_by = {c: basket_curves(w4_rand_runs[c]) for c in COSTS}
w4 = summarize("W4", w4_by, w4_rand_by,
               lambda c: seg_year_trades(w4_runs[c]))
log(f"EQW_REF terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动选参; W4滚动见2380, 冷门见2378）")
log("CONCLUSION_INPUT cold_1pct_med=%.4f w4_1pct_med=%.4f eqw=%.4f" %
    (cold["costs"]["0.01"]["med"], w4["costs"]["0.01"]["med"], eqw[-1]))

results = dict(
    task="2384 交易成本敏感度 (主线候选, 正式过线=0)",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               nav_start=days[s0], nav_end=days[e0]),
    costs=list(COSTS),
    trials="cold 2 masks x30 seeds 3 costs parallel; W4 1 cell x30 seeds x3 costs; "
           "W4 rand 30 seeds x3 costs; no param search",
    cold=dict(trades_med=float(np.median([x["ntr"] for x in cold_stats])),
              rand_trades_med=float(np.median([x["ntr"] for x in cold_rand_stats])), **cold),
    w4=dict(signals=int(sum(len(v) for v in w4sig.values())),
            signal_days=len(w4sig),
            trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
            rand_trades_med=float(np.median([len(r["trades"]) for r in w4_rand_runs[0.005]])), **w4),
    eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd, years={str(y): eqw_year[y] for y in eqw_year}),
    nweeks=len(GROUPS),
    rolling_oos="未核实（本项未做）",
)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
