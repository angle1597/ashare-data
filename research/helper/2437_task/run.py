#!/usr/bin/env python3
"""2437 连续亏损序列分析: W4与冷门池历史最长连亏、最大回撤持续天数、纸面跟踪心理预期。
复用 helper2394 冷门62 full 引擎 + helper2397/2394 W4原格引擎, 基线assert:
 冷门0.5%终值中位2.8759 / W4 3.7996 / 等权1.3631 (容差1.5e-4)。
逐笔净收益序列口径(写定):
 冷门: 按离场序 (离场日升序, 同日按槽号0..7), 单笔净收益=毛收益-成本(槽位口径);
       8槽并行, 连亏累计损失主报组合近似 1-prod(1+net/8) (忽略槽位资金漂移, 近似),
       附槽位口径 1-prod(1+net) (假定全仓逐笔, 高估组合损失)。
 W4: 按事件序(入场序, 单只不重叠), 单笔组合净收益=f*(r-成本), f=整手资金占比;
     连亏累计损失=1-prod(1+f*(r-成本)) 精确。
 连亏=净收益<0 的极大连续段 (0收益断开连亏, 本数据无恰0)。30种子分布报中位/p10/p90/最差。
回撤: 日净值(0.5%, 含期初1.0)峰值回撤段: 段始=峰日, 段终=净值>=峰值的首个修复日,
 持续天数=修复日-峰日(交易日); 期末未修复段持续=期末-峰日并标censored(下界)。
 报每种子最大回撤深度分布、回撤段深度/持续天数合并分位、最长水下持续(修复段与未修复分开)。
未来50笔心理预期(bootstrap, 方法写定): 每种子从自身逐笔净收益有放回重抽50笔x2000次,
 30种子合并60000条路径; 主法iid; 敏感性=循环块bootstrap块长5(10块拼50笔)。
 报最长连亏/连亏累计损失/50笔内最大回撤(组合口径连乘)/终值因子的p50/p90/p95/p99,
 及P(连亏>=5/8/10)。iid破坏自相关与行情聚集, 连亏尾部大概率低估, 块法对照。
成本0.25/0.5/1%三档(P2表+连亏成本敏感性), 主判0.5%。无参数搜索, 不报新过线, 正式过线=0。
试验数: 冷门2maskx30种子(3档并行) + W4(信号+随机)x30种子x3档 + bootstrap 2策略x2法x60000路径。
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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS cold=2maskx30seeds(3costs_parallel) W4=(sig+rand)x30seedsx3costs "
    "bootstrap=2stratx2methodsx60000paths_of_50 param_search=0")
log("NOTE 正式过线=0; 本项只给连亏/回撤心理预期, 不报新过线, 不动真钱")

# 等权
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f}")
assert abs(eqw[-1]-1.3631) < 1.5e-4, "EQW baseline mismatch"

# ---------- 冷门池 (2394 full) ----------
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
    nc = len(COSTS); curves = []; all_trades = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); trades = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
                    trades.append((t, j, float(r)))  # 离场日, 槽号, 毛收益
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        trades.sort(key=lambda z: (z[0], z[1]))  # 离场序, 同日槽号
        curves.append(eq); all_trades.append(trades)
    return np.array(curves), all_trades

sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL COLD62 univ_main={int(main.sum())} signal_days={len(sig_days)} "
    f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
    f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} "
    f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
cold_curves, cold_trades = run_cold(cands_by_entry(mask))
cold_rand_curves, _ = run_cold(cands_by_entry(elig))
cold_by = {c: cold_curves[:, :, i] for i, c in enumerate(COSTS)}
cold_rby = {c: cold_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
log(f"SELECTED COLD62 trades_med={np.median([len(x) for x in cold_trades]):.0f} "
    f"trades_range={min(len(x) for x in cold_trades)}..{max(len(x) for x in cold_trades)}")

# ---------- W4 (2397 orig / 2394) ----------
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

sig = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[en, cand]/Cf[t, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[en] = keep
pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig}
log(f"FUNNEL W4 signals={sum(len(v) for v in sig.values())} signal_days={len(sig)} "
    f"band=[0.96,0.97] rp60<=0.5 hold=1 rand_pool_med={int(np.median([len(v) for v in pool.values()]))}")

def run_basket(sig_, cost=0.005, seeds=range(30)):
    ens = sorted(sig_); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig_[en][np.isfinite(O[en, sig_[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], s0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f, r=C[x, i]/O[en, i]-1, yr=int(yrs[en])))
            free2 = x+1
        runs.append(dict(seed=sd, trades=taken))
    return runs

def basket_curves(runs, cost):
    curves = []
    for r_ in runs:
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0
        tr = sorted(r_["trades"], key=lambda z: z["en"]); cur = None
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]:
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        curves.append(eq)
    return np.array(curves)

w4_runs = {c: run_basket(sig, cost=c) for c in COSTS}
w4_rruns = {c: run_basket(pool, cost=c, seeds=range(1000, 1030)) for c in COSTS}
w4_by = {c: basket_curves(w4_runs[c], c) for c in COSTS}
w4_rby = {c: basket_curves(w4_rruns[c], c) for c in COSTS}
log(f"SELECTED W4 trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} "
    f"trades_range={min(len(r['trades']) for r in w4_runs[0.005])}..{max(len(r['trades']) for r in w4_runs[0.005])} "
    f"rand_trades_med={np.median([len(r['trades']) for r in w4_rruns[0.005]]):.0f}")

# 基线assert
cold_med05 = float(np.median(cold_by[0.005][:, -1]))
w4_med05 = float(np.median(w4_by[0.005][:, -1]))
log(f"BASELINE cold_med_0.5pct={cold_med05:.4f} (2394:2.8759) w4_med_0.5pct={w4_med05:.4f} (2397:3.7996)")
assert abs(cold_med05-2.8759) < 1.5e-4 and abs(w4_med05-3.7996) < 1.5e-4, "baseline mismatch STOP"

# ---------- P2表统计 ----------
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
W_EQW = weekly(eqw[None, :])[0]
def seg_year_curve(cur):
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
def seg_year_trades(runs, cost):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

def p2(name, by, rby, seg_fn):
    out = {}
    for cost in COSTS:
        cur = by[cost]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], W_EQW).statistic for k in range(len(cur))]
        segs, yo = seg_fn(cost)
        rfin = rby[cost][:, -1]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                   mdd_worst=float(mdd.min()), segs=segs, yrs=yo,
                   wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                   rand_med=float(np.median(rfin)), rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)))
        out[str(cost)] = rec
        log(f"P2 {name} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={eqw[-1]:.4f} diff_vs_eqw={rec['med']-eqw[-1]:+.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f}")
    return out

results = dict(task="2437 连续亏损序列分析 (W4/冷门连亏+回撤持续+未来50笔bootstrap预期, 正式过线=0)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="cold 2maskx30seeds 3costs parallel; W4 (sig+rand)x30seedsx3costs; "
                      "bootstrap 2stratx2methodsx60000 paths of 50; no param search",
               eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd),
               rolling_oos="未核实（本项未做）", p2={}, streak={}, drawdown={}, bootstrap50={})
results["p2"]["cold"] = p2("COLD62", cold_by, cold_rby, lambda c: seg_year_curve(cold_by[c]))
results["p2"]["w4"] = p2("W4", w4_by, w4_rby, lambda c: seg_year_trades(w4_runs[c], c))

# ---------- 连亏序列 ----------
def streak_stats(net, port_factor):
    """net: 单笔净收益(判号); port_factor: 组合口径单笔因子。返回连亏统计+最长段位置。"""
    loss = net < 0
    best_len, best_i, cur_len, cur_start = 0, -1, 0, 0
    streaks = []  # (len, start, cum_loss_port, cum_loss_slot)
    i = 0; n = len(net)
    while i < n:
        if loss[i]:
            j = i
            while j < n and loss[j]: j += 1
            streaks.append((j-i, i, 1-float(np.prod(port_factor[i:j])),
                            1-float(np.prod(1+net[i:j]))))
            i = j
        else:
            i += 1
    if streaks:
        mx = max(streaks, key=lambda z: z[0])
        worst_cum = max(streaks, key=lambda z: z[2])
    else:
        mx = (0, -1, 0.0, 0.0); worst_cum = mx
    # 最长连胜
    best_win, cur = 0, 0
    for x in net:
        cur = cur+1 if x > 0 else 0
        best_win = max(best_win, cur)
    return dict(n=n, win_rate=float((net > 0).mean()), mean=float(net.mean()),
                med=float(np.median(net)), longest_len=int(mx[0]), longest_start=int(mx[1]),
                longest_cum_port=float(mx[2]), longest_cum_slot=float(mx[3]),
                worst_cum_len=int(worst_cum[0]), worst_cum_port=float(worst_cum[2]),
                worst_cum_slot=float(worst_cum[3]), longest_win=int(best_win),
                n_streak_ge={str(k): int(sum(1 for s in streaks if s[0] >= k)) for k in (3, 5, 8, 10)},
                n_streaks=len(streaks))

def dist(vals):
    v = np.array(vals, dtype=float)
    return dict(p10=float(np.percentile(v, 10)), med=float(np.median(v)),
                p90=float(np.percentile(v, 90)), worst=float(v.max()), best=float(v.min()))

# 逐笔序列 (0.5%主, 三档连亏敏感性)
cold_seq = {}  # cost -> list per seed (net, port_factor, exit_days)
for cost in COSTS:
    per = []
    for trades in cold_trades:
        net = np.array([r-cost for _, _, r in trades])
        per.append((net, 1+net/8.0, [t for t, _, _ in trades]))
    cold_seq[cost] = per
w4_seq = {}
for cost in COSTS:
    per = []
    for r_ in w4_runs[0.005]:  # 交易集与成本无关
        net = np.array([t["f"]*(t["r"]-cost) for t in r_["trades"]])
        per.append((net, 1+net, [t["en"] for t in r_["trades"]],
                    [t["ex"] for t in r_["trades"]]))
    w4_seq[cost] = per

for name, seq in (("cold", cold_seq), ("w4", w4_seq)):
    results["streak"][name] = {}
    for cost in COSTS:
        stats_l = [streak_stats(p[0], p[1]) for p in seq[cost]]
        agg = dict(
            n_med=float(np.median([s["n"] for s in stats_l])),
            win_rate=dist([s["win_rate"] for s in stats_l]),
            mean_net=dist([s["mean"] for s in stats_l]),
            longest_len=dist([s["longest_len"] for s in stats_l]),
            longest_cum_port=dist([s["longest_cum_port"] for s in stats_l]),
            longest_cum_slot=dist([s["longest_cum_slot"] for s in stats_l]),
            worst_cum_port=dist([s["worst_cum_port"] for s in stats_l]),
            worst_cum_slot=dist([s["worst_cum_slot"] for s in stats_l]),
            longest_win=dist([s["longest_win"] for s in stats_l]),
            n_streak_ge_med={k: float(np.median([s["n_streak_ge"][k] for s in stats_l]))
                             for k in ("3", "5", "8", "10")})
        results["streak"][name][str(cost)] = agg
        log(f"STREAK {name} cost={cost} n_med={agg['n_med']:.0f} "
            f"win_rate_med={agg['win_rate']['med']:.4f} mean_net_med={agg['mean_net']['med']:+.4f} "
            f"longest_len p10={agg['longest_len']['p10']:.1f} med={agg['longest_len']['med']:.1f} "
            f"p90={agg['longest_len']['p90']:.1f} worst={agg['longest_len']['worst']:.0f} "
            f"longest_cum_port med={agg['longest_cum_port']['med']:.4f} p90={agg['longest_cum_port']['p90']:.4f} "
            f"worst={agg['longest_cum_port']['worst']:.4f} "
            f"longest_cum_slot med={agg['longest_cum_slot']['med']:.4f} worst={agg['longest_cum_slot']['worst']:.4f} "
            f"worst_cum_port med={agg['worst_cum_port']['med']:.4f} p90={agg['worst_cum_port']['p90']:.4f} "
            f"worst={agg['worst_cum_port']['worst']:.4f} "
            f"longest_win_med={agg['longest_win']['med']:.1f} "
            f"n_streak_ge_med 3={agg['n_streak_ge_med']['3']:.1f} 5={agg['n_streak_ge_med']['5']:.1f} "
            f"8={agg['n_streak_ge_med']['8']:.1f} 10={agg['n_streak_ge_med']['10']:.1f}")
    # 最差连亏段定位 (0.5%, 全种子最长段; 并列取累计损失大者)
    cand = []
    for sd, p in enumerate(seq[0.005]):
        s = streak_stats(p[0], p[1])
        cand.append((s["longest_len"], s["longest_cum_port"], sd, s))
    cand.sort(key=lambda z: (z[0], z[1]), reverse=True)
    ln, cum, sd, s = cand[0]
    p = seq[0.005][sd]; a = s["longest_start"]; b = a+ln-1
    if name == "cold":
        when = f"exit {days[p[2][a]]}..{days[p[2][b]]}"
    else:
        when = f"entry {days[p[2][a]]}..{days[p[2][b]]} last_exit {days[p[3][b]]}"
    log(f"STREAK_WORST {name} cost=0.005 seed={sd} longest_len={ln} cum_port={cum:.4f} "
        f"cum_slot={s['longest_cum_slot']:.4f} {when}")
    results["streak"][name]["worst_episode_0.005"] = dict(
        seed=int(sd), longest_len=int(ln), cum_port=float(cum),
        cum_slot=float(s["longest_cum_slot"]), when=when)

# ---------- 回撤段 (日净值 0.5%) ----------
def dd_episodes(curve):
    ext = np.concatenate([[1.0], curve])  # ext[0]=期初, ext[k]=第k-1个净值日
    eps = []; peak_i = 0; peak_v = ext[0]; trough_v = ext[0]
    in_dd = False
    for k in range(1, len(ext)):
        if ext[k] >= peak_v:
            if in_dd:
                eps.append(dict(peak_i=peak_i, rec_i=k, dur=k-peak_i,
                                depth=trough_v/peak_v-1, censored=False))
                in_dd = False
            peak_i, peak_v, trough_v = k, ext[k], ext[k]
        else:
            in_dd = True
            trough_v = min(trough_v, ext[k])
    if in_dd:
        eps.append(dict(peak_i=peak_i, rec_i=len(ext)-1, dur=(len(ext)-1)-peak_i,
                        depth=trough_v/peak_v-1, censored=True))
    return eps

def ext_day(k):
    return "期初(2021-01-04前)" if k == 0 else days[s0+k-1]

for name, by in (("cold", cold_by), ("w4", w4_by)):
    per_seed = [dd_episodes(by[0.005][k]) for k in range(30)]
    maxdd = [min(e["depth"] for e in eps) for eps in per_seed]
    longest_rec = [max([e["dur"] for e in eps if not e["censored"]], default=0) for eps in per_seed]
    longest_any = [max(e["dur"] for e in eps) for eps in per_seed]
    n_cens = [sum(1 for e in eps if e["censored"]) for eps in per_seed]
    cens_dur = [max([e["dur"] for e in eps if e["censored"]], default=0) for eps in per_seed]
    cens_depth = [min([e["depth"] for e in eps if e["censored"]], default=0.0) for eps in per_seed]
    # 最大回撤段的持续天数 (每种子)
    mdd_dur = []
    for eps in per_seed:
        e = min(eps, key=lambda z: z["depth"]); mdd_dur.append(e["dur"])
    all_depth = np.array([e["depth"] for eps in per_seed for e in eps])
    all_dur = np.array([e["dur"] for eps in per_seed for e in eps], dtype=float)
    rec_dur = np.array([e["dur"] for eps in per_seed for e in eps if not e["censored"]], dtype=float)
    agg = dict(
        maxdd_depth=dict(p10=float(np.percentile(maxdd, 10)), med=float(np.median(maxdd)),
                         p90=float(np.percentile(maxdd, 90)), worst=float(np.min(maxdd))),
        mdd_episode_dur=dist(mdd_dur),
        longest_recovered_dur=dist(longest_rec),
        longest_any_dur=dist(longest_any),
        n_episodes_med=float(np.median([len(eps) for eps in per_seed])),
        censored_seeds=int(sum(1 for x in n_cens if x > 0)),
        censored_dur_med=float(np.median([x for x in cens_dur if x > 0])) if any(cens_dur) else 0.0,
        censored_depth_med=float(np.median([x for x in cens_depth if x < 0])) if any(x < 0 for x in cens_depth) else 0.0,
        pooled_episode_depth=dict(p50=float(np.percentile(all_depth, 50)),
                                  p90=float(np.percentile(all_depth, 10)),
                                  p95=float(np.percentile(all_depth, 5)),
                                  worst=float(all_depth.min()), n=int(len(all_depth))),
        pooled_episode_dur=dict(p50=float(np.percentile(all_dur, 50)),
                                p90=float(np.percentile(all_dur, 90)),
                                p95=float(np.percentile(all_dur, 95)),
                                worst=float(all_dur.max())),
        pooled_recovered_dur=dict(p50=float(np.percentile(rec_dur, 50)),
                                  p90=float(np.percentile(rec_dur, 90)),
                                  p95=float(np.percentile(rec_dur, 95)),
                                  worst=float(rec_dur.max()), n=int(len(rec_dur))))
    results["drawdown"][name] = agg
    log(f"DRAWDOWN {name} cost=0.005 maxdd_depth p10={agg['maxdd_depth']['p10']:.4f} "
        f"med={agg['maxdd_depth']['med']:.4f} p90={agg['maxdd_depth']['p90']:.4f} worst={agg['maxdd_depth']['worst']:.4f} "
        f"mdd_episode_dur med={agg['mdd_episode_dur']['med']:.1f} p90={agg['mdd_episode_dur']['p90']:.1f} "
        f"worst={agg['mdd_episode_dur']['worst']:.0f} "
        f"longest_recovered_dur med={agg['longest_recovered_dur']['med']:.1f} "
        f"p90={agg['longest_recovered_dur']['p90']:.1f} worst={agg['longest_recovered_dur']['worst']:.0f} "
        f"longest_any_dur med={agg['longest_any_dur']['med']:.1f} worst={agg['longest_any_dur']['worst']:.0f} "
        f"n_episodes_med={agg['n_episodes_med']:.1f} censored_seeds={agg['censored_seeds']}/30 "
        f"censored_dur_med={agg['censored_dur_med']:.1f} censored_depth_med={agg['censored_depth_med']:.4f}")
    log(f"DD_POOLED {name} episodes_n={agg['pooled_episode_depth']['n']} "
        f"depth p50={agg['pooled_episode_depth']['p50']:.4f} p90deep={agg['pooled_episode_depth']['p90']:.4f} "
        f"p95deep={agg['pooled_episode_depth']['p95']:.4f} worst={agg['pooled_episode_depth']['worst']:.4f} "
        f"dur p50={agg['pooled_episode_dur']['p50']:.1f} p90={agg['pooled_episode_dur']['p90']:.1f} "
        f"p95={agg['pooled_episode_dur']['p95']:.1f} worst={agg['pooled_episode_dur']['worst']:.0f} "
        f"recovered_dur n={agg['pooled_recovered_dur']['n']} p50={agg['pooled_recovered_dur']['p50']:.1f} "
        f"p90={agg['pooled_recovered_dur']['p90']:.1f} p95={agg['pooled_recovered_dur']['p95']:.1f} "
        f"worst={agg['pooled_recovered_dur']['worst']:.0f}")
    # 最长水下段定位 (全种子)
    cand = []
    for sd, eps in enumerate(per_seed):
        for e in eps:
            cand.append((e["dur"], sd, e))
    cand.sort(key=lambda z: z[0], reverse=True)
    dur, sd, e = cand[0]
    log(f"DD_LONGEST {name} seed={sd} dur={dur} depth={e['depth']:.4f} censored={e['censored']} "
        f"peak {ext_day(e['peak_i'])} -> {'期末未修复' if e['censored'] else '修复 '+ext_day(e['rec_i'])}")
    results["drawdown"][name]["longest_episode"] = dict(
        seed=int(sd), dur=int(dur), depth=float(e["depth"]), censored=bool(e["censored"]),
        peak=ext_day(e["peak_i"]), recovery=("期末未修复" if e["censored"] else ext_day(e["rec_i"])))
    # 最深回撤段定位
    cand2 = sorted([(e["depth"], sd, e) for sd, eps in enumerate(per_seed) for e in eps],
                   key=lambda z: z[0])
    dep, sd2, e2 = cand2[0]
    log(f"DD_DEEPEST {name} seed={sd2} depth={dep:.4f} dur={e2['dur']} censored={e2['censored']} "
        f"peak {ext_day(e2['peak_i'])} -> {'期末未修复' if e2['censored'] else '修复 '+ext_day(e2['rec_i'])}")
    results["drawdown"][name]["deepest_episode"] = dict(
        seed=int(sd2), depth=float(dep), dur=int(e2["dur"]), censored=bool(e2["censored"]),
        peak=ext_day(e2["peak_i"]), recovery=("期末未修复" if e2["censored"] else ext_day(e2["rec_i"])))

# ---------- 未来50笔 bootstrap ----------
def boot_paths(net_seeds, port_seeds, method, reps=2000, horizon=50, block=5, seed0=2437):
    """net_seeds/port_seeds: 每种子数组。返回合并路径指标数组。"""
    rng = np.random.default_rng(seed0)
    all_len, all_cum, all_dd, all_term = [], [], [], []
    for net, pf in zip(net_seeds, port_seeds):
        n = len(net)
        if method == "iid":
            idx = rng.integers(0, n, size=(reps, horizon))
        else:  # circular block
            nb = horizon // block
            starts = rng.integers(0, n, size=(reps, nb))
            idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
            idx = idx.reshape(reps, horizon)
        nets = net[idx]; facs = pf[idx]
        loss = nets < 0
        cur_len = np.zeros(reps, dtype=int); max_len = np.zeros(reps, dtype=int)
        cur_prod = np.ones(reps); max_cum = np.zeros(reps)
        for j in range(horizon):
            lj = loss[:, j]
            cur_len = np.where(lj, cur_len+1, 0)
            cur_prod = np.where(lj, cur_prod*facs[:, j], 1.0)
            max_len = np.maximum(max_len, cur_len)
            max_cum = np.maximum(max_cum, np.where(lj, 1-cur_prod, 0.0))
        eq = np.cumprod(facs, axis=1)
        ext = np.hstack([np.ones((reps, 1)), eq])
        dd = (ext/np.maximum.accumulate(ext, axis=1)-1).min(axis=1)
        all_len.append(max_len); all_cum.append(max_cum)
        all_dd.append(dd); all_term.append(eq[:, -1])
    return (np.concatenate(all_len), np.concatenate(all_cum),
            np.concatenate(all_dd), np.concatenate(all_term))

years_span = (e0-s0+1)/252.0
for name, seq in (("cold", cold_seq), ("w4", w4_seq)):
    net_seeds = [p[0] for p in seq[0.005]]
    port_seeds = [p[1] for p in seq[0.005]]
    n_med = float(np.median([len(x) for x in net_seeds]))
    results["bootstrap50"][name] = dict(trades_per_year=n_med/years_span,
                                        years_for_50=50/(n_med/years_span))
    log(f"HORIZON {name} trades_med={n_med:.0f} span_years~{years_span:.2f} "
        f"trades_per_year~{n_med/years_span:.1f} years_for_50trades~{50/(n_med/years_span):.2f}")
    for method in ("iid", "block5"):
        ml, mc, dd, term = boot_paths(net_seeds, port_seeds, method,
                                      seed0=2437 if method == "iid" else 2438)
        q = lambda v, ps: {f"p{p}": float(np.percentile(v, p)) for p in ps}
        rec = dict(paths=int(len(ml)),
                   longest_len=dict(**q(ml, (50, 90, 95, 99)), worst=int(ml.max()),
                                    p_ge5=float((ml >= 5).mean()), p_ge8=float((ml >= 8).mean()),
                                    p_ge10=float((ml >= 10).mean())),
                   streak_cum_port=dict(**q(mc, (50, 90, 95, 99)), worst=float(mc.max())),
                   maxdd_50=dict(p50=float(np.percentile(dd, 50)), p90deep=float(np.percentile(dd, 10)),
                                 p95deep=float(np.percentile(dd, 5)), p99deep=float(np.percentile(dd, 1)),
                                 worst=float(dd.min())),
                   terminal50=dict(**q(term, (5, 10, 50, 90, 95)), p_below1=float((term < 1).mean())))
        results["bootstrap50"][name][method] = rec
        log(f"BOOT50 {name} method={method} paths={rec['paths']} "
            f"longest_len p50={rec['longest_len']['p50']:.1f} p90={rec['longest_len']['p90']:.1f} "
            f"p95={rec['longest_len']['p95']:.1f} p99={rec['longest_len']['p99']:.1f} worst={rec['longest_len']['worst']} "
            f"P_ge5={rec['longest_len']['p_ge5']:.4f} P_ge8={rec['longest_len']['p_ge8']:.4f} "
            f"P_ge10={rec['longest_len']['p_ge10']:.4f} "
            f"streak_cum_port p50={rec['streak_cum_port']['p50']:.4f} p90={rec['streak_cum_port']['p90']:.4f} "
            f"p95={rec['streak_cum_port']['p95']:.4f} p99={rec['streak_cum_port']['p99']:.4f} "
            f"maxdd50 p50={rec['maxdd_50']['p50']:.4f} p90deep={rec['maxdd_50']['p90deep']:.4f} "
            f"p95deep={rec['maxdd_50']['p95deep']:.4f} p99deep={rec['maxdd_50']['p99deep']:.4f} "
            f"terminal50 p5={rec['terminal50']['p5']:.4f} p10={rec['terminal50']['p10']:.4f} "
            f"p50={rec['terminal50']['p50']:.4f} p90={rec['terminal50']['p90']:.4f} "
            f"P_below1={rec['terminal50']['p_below1']:.4f}")

log("ROLLING_OOS 未核实（本项未做） SPLIT_HALF 本项未做(不涉及过线判定)")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
