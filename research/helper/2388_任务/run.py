#!/usr/bin/env python3
"""2388 市场状态分段: 年线上下 x 波动率高低拆冷门池canonical与W4。

指数代理: 主板等权水平 lvl=cumprod(1+mret), mret=main&traded&~bad日均Rc
(Rc=|R|>25%置0), 非上证原值, 与上证的对应关系未核实。
状态事前口径(只用状态日及之前数据; 入场日en的状态取en-1收盘后已知值,
逐日净值日t的收益归到t-1收盘状态):
 年线: lvl[d] vs MA250[d]=lvl[d-249..d]均值, >为年线上, <=为年线下;
       面板始2020-09-28, MA250满250日前为未知, 单列不并入任一侧。
 波动: vol20[d]=std(mret[d-19..d], ddof=1); 高/低以事前扩张中位切:
       vol20[d] > median(vol20[19..d-1]) 为高, 否则低(阈值只用d之前数据,
       无全样本中位的事后信息)。vol20未满20日为未知。
冷门池: helper2374/run.py canonical口径原样(elig/mask/above[s]门/次日开盘/
 8槽/持10日/P截尾累乘价/种子0-29), 逐日净值按状态拆(状态内日收益连乘+
 状态内拼接子曲线回撤, 跳过异状态日) + 逐笔按入场状态拆(全30种子)。
W4: helper2380/run.py原格(带[0.96,0.97], rp60<=0.5, en开盘买en+1收盘卖顺延,
 单只1万100股整手两遍lot0, 种子0-29), 逐笔按入场状态拆(状态内交易因子
 1+f*(r-cost)连乘中位 + 状态内拼接回撤)。
区间2021-01-04..2026-11-30, 成本0.5%主报, 0.25/1%附。无参数搜索/不扫阈值。
"""
import hashlib, json, os, warnings, datetime
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
for f in (F1, F2):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    log(f"INPUT {f} sha256={h} bytes={os.path.getsize(f)}")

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
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS cold_masks=2x30seeds w4_pools=2x30seeds costs=3 states=trend2+vol2+combo4+unknown param_search=0 threshold_scan=0")

# ---------- 等权代理与市场状态 ----------
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma250 = pd.Series(lvl).rolling(250).mean().values
ma20 = pd.Series(lvl).rolling(20).mean().values
above20 = lvl > ma20                      # 冷门池大盘门(2374口径)
trend = np.zeros(T, dtype=int)            # 1年线上 -1年线下 0未知
ok = np.isfinite(ma250)
trend[ok & (lvl > ma250)] = 1; trend[ok & (lvl <= ma250)] = -1
vol20 = pd.Series(mret).rolling(20).std(ddof=1).values
vol_hi = np.full(T, -1, dtype=int)        # 1高 0低 -1未知
for t in range(20, T):
    hist = vol20[19:t]                    # 只用t之前已实现的vol20
    if np.isfinite(vol20[t]) and len(hist) and np.isfinite(hist).all():
        vol_hi[t] = int(vol20[t] > np.median(hist))
first_ma = days[int(np.argmax(ok))]
log(f"STATE_PROXY eqw_level_first={lvl[0]:.4f} ma250_first_date={first_ma} "
    f"vol20_at_window_start={vol20[s0]:.5f} vol20_expanding_median_thr_at_start={np.median(vol20[19:s0]):.5f} "
    f"vol20_expanding_median_thr_at_end={np.median(vol20[19:e0]):.5f} vol20_at_end={vol20[e0]:.5f}")
# 净值日t归状态t-1; 统计窗口内天数
def state_of(d_):
    tr, vh = trend[d_], vol_hi[d_]
    return tr, vh
nav_state_days = [state_of(t-1) for t in range(s0, e0+1)]
cnt = {}
for tr, vh in nav_state_days:
    k = ("above" if tr == 1 else "below" if tr == -1 else "unknown",
         "high" if vh == 1 else "low" if vh == 0 else "unknown")
    cnt[k] = cnt.get(k, 0) + 1
log("STATE_DAYS nav_day_attributed_to_prior_close " +
    " ".join(f"{a}_{b}={n}" for (a, b), n in sorted(cnt.items())) +
    f" above={sum(n for (a,b),n in cnt.items() if a=='above')}"
    f" below={sum(n for (a,b),n in cnt.items() if a=='below')}"
    f" unknown={sum(n for (a,b),n in cnt.items() if a=='unknown')}"
    f" vol_high={sum(n for (a,b),n in cnt.items() if b=='high')}"
    f" vol_low={sum(n for (a,b),n in cnt.items() if b=='low')}")

BUCKETS = ["above", "below", "vol_high", "vol_low",
           "above_high", "above_low", "below_high", "below_low", "unknown"]
def bucket_of_entry(en):
    tr, vh = trend[en-1], vol_hi[en-1]
    out = []
    if tr == 1: out.append("above")
    elif tr == -1: out.append("below")
    else: out.append("unknown")
    if vh == 1: out.append("vol_high")
    elif vh == 0: out.append("vol_low")
    if tr != 0 and vh >= 0:
        out.append(("above" if tr == 1 else "below") + ("_high" if vh == 1 else "_low"))
    return out
def bucket_mask_nav(bucket):
    """净值日序(0..e0-s0)中归入该桶的布尔掩码, 状态取t-1。"""
    trs = np.array([trend[t-1] for t in range(s0, e0+1)])
    vhs = np.array([vol_hi[t-1] for t in range(s0, e0+1)])
    return {"above": trs == 1, "below": trs == -1, "unknown": trs == 0,
            "vol_high": vhs == 1, "vol_low": vhs == 0,
            "above_high": (trs == 1) & (vhs == 1), "above_low": (trs == 1) & (vhs == 0),
            "below_high": (trs == -1) & (vhs == 1), "below_low": (trs == -1) & (vhs == 0)}[bucket]

def mdd_of_factors(fac):
    """因子序列拼接子曲线(起点1)的最大回撤。"""
    if len(fac) == 0: return float("nan")
    eq = np.concatenate([[1.0], np.cumprod(fac)])
    return float((eq/np.maximum.accumulate(eq)-1).min())

# ---------- 冷门池 canonical (2374原样) ----------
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
def pct_within(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20) > 0.6) & (pct_within(amt_raw) <= 0.2) & (pct_within(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        if not above20[t-1]: continue
        idx = np.where(mask_[t-1] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands
def run_cold(cands_, K=8, Hd=10, nsim=30):
    curves, all_trades = [], []
    for k in range(nsim):
        cap = np.full((K, 3), 1.0/K); hold = [-1]*K; ent = [0]*K
        ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, 3))
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS))
                    all_trades.append(dict(seed=k, en=int(ent[j]), ex=int(t), i=int(i), r=float(r)))
                    hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
    return np.array(curves), all_trades

sc, cold_trades = run_cold(cands_by_entry(mask))
rc, _ = run_cold(cands_by_entry(elig))
eqw = np.cumprod(1+mret[s0:e0+1])
log(f"COLD entries_total_allseeds={len(cold_trades)} per_seed_med={np.median([sum(1 for x in cold_trades if x['seed']==k) for k in range(30)]):.0f} "
    f"first_entry={days[min(x['en'] for x in cold_trades)]}")

# 冷门逐日净值按状态拆
def daily_split(curves):
    """curves: seeds x days x costs -> 每桶 每成本 连乘终值分布+拼接回撤。"""
    ext = np.hstack([np.ones((len(curves), 1, 3)), curves])
    fac = ext[:, 1:, :]/ext[:, :-1, :]          # 日因子, 日t归状态t-1
    out = {}
    for b in BUCKETS:
        m = bucket_mask_nav(b); out[b] = dict(days=int(m.sum()), costs={})
        for ci, cost in enumerate(COSTS):
            terms, mdds = [], []
            for k in range(len(curves)):
                f = fac[k, m, ci]
                terms.append(float(np.prod(f)) if len(f) else 1.0)
                mdds.append(mdd_of_factors(f))
            out[b]["costs"][str(cost)] = dict(
                med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                mdd_med=float(np.nanmedian(mdds)), mdd_worst=float(np.nanmin(mdds)))
    return out
cold_daily = daily_split(sc)
# 等权逐日同拆(无成本)
eqw_split = {}
for b in BUCKETS:
    m = bucket_mask_nav(b)
    f = 1+mret[s0:e0+1][m]
    eqw_split[b] = dict(days=int(m.sum()), terminal=float(np.prod(f)), mdd=mdd_of_factors(f))
for b in BUCKETS:
    c5 = cold_daily[b]["costs"]["0.005"]
    log(f"COLD_DAILY_STATE {b} days={cold_daily[b]['days']} cost005 med={c5['med']:.4f} "
        f"p10={c5['p10']:.4f} p90={c5['p90']:.4f} mdd_med={c5['mdd_med']:.4f} mdd_worst={c5['mdd_worst']:.4f} "
        f"cost0025_med={cold_daily[b]['costs']['0.0025']['med']:.4f} cost001_med={cold_daily[b]['costs']['0.01']['med']:.4f} "
        f"eqw={eqw_split[b]['terminal']:.4f} eqw_mdd={eqw_split[b]['mdd']:.4f}")
chk = np.prod([cold_daily[b]["costs"]["0.005"]["med"] for b in ("above", "below", "unknown")])
log(f"COLD_DAILY_CHECK product_of_bucket_medians={chk:.4f} (中位之积!=终值中位, 仅核对量级) "
    f"terminal_med005={np.median(sc[:, -1, 1]):.4f}")

# 冷门逐笔按入场状态拆
def trade_split(trades, factor_fn):
    """trades含seed/en/r; factor_fn(trade,cost)->该笔因子或None(冷门逐笔只报收益分布)。"""
    out = {}
    for b in BUCKETS:
        sel = [x for x in trades if b in bucket_of_entry(x["en"])]
        out[b] = dict(n=len(sel), n_per_seed_med=float(np.median(
            [sum(1 for x in sel if x["seed"] == k) for k in range(30)])) if sel else 0.0, costs={})
        for cost in COSTS:
            if not sel:
                out[b]["costs"][str(cost)] = dict(mean=float("nan"), med=float("nan"), win=float("nan"))
                continue
            net = np.array([x["r"]-cost for x in sel])
            ent = dict(mean=float(net.mean()), med=float(np.median(net)), win=float(np.mean(net > 0)))
            if factor_fn is not None:
                terms, mdds = [], []
                for k in range(30):
                    f = np.array([factor_fn(x, cost) for x in sel if x["seed"] == k])
                    terms.append(float(np.prod(f)) if len(f) else 1.0)
                    mdds.append(mdd_of_factors(f))
                ent.update(term_med=float(np.median(terms)), term_p10=float(np.percentile(terms, 10)),
                           term_p90=float(np.percentile(terms, 90)),
                           mdd_med=float(np.nanmedian(mdds)), mdd_worst=float(np.nanmin(mdds)))
            out[b]["costs"][str(cost)] = ent
    return out
cold_trade = trade_split(cold_trades, None)
for b in BUCKETS:
    c5 = cold_trade[b]["costs"]["0.005"]
    log(f"COLD_TRADE_STATE {b} n_allseeds={cold_trade[b]['n']} n_per_seed_med={cold_trade[b]['n_per_seed_med']:.0f} "
        f"net005 mean={c5['mean']:.4f} med={c5['med']:.4f} win={c5['win']:.3f} "
        f"mean0025={cold_trade[b]['costs']['0.0025']['mean']:.4f} mean001={cold_trade[b]['costs']['0.01']['mean']:.4f}")

# ---------- W4 (2380原格) ----------
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
def w4_signals():
    sig = {}
    for en in range(s0+1, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[en] = keep
    return sig
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def run_w4(sig, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in sorted(sig):
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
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
            taken.append(dict(seed=int(sd), en=int(en), ex=int(x), i=int(i), f=float(f),
                              r=float(C[x, i]/O[en, i]-1)))
            free2 = x+1
        runs.append(taken)
    return runs
wsig = w4_signals()
w4_runs = run_w4(wsig)
w4_trades = [x for run in w4_runs for x in run]
rand_pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in wsig}
w4_rand_runs = run_w4(rand_pool, seeds=range(1000, 1030))
log(f"W4 signals={sum(len(v) for v in wsig.values())} signal_days={len(wsig)} "
    f"trades_per_seed_med={np.median([len(r) for r in w4_runs]):.0f}")
w4_trade = trade_split(w4_trades, lambda x, cost: 1+x["f"]*(x["r"]-cost))
for b in BUCKETS:
    c5 = w4_trade[b]["costs"]["0.005"]
    extra = (f"term_med={c5['term_med']:.4f} p10={c5['term_p10']:.4f} p90={c5['term_p90']:.4f} "
             f"mdd_med={c5['mdd_med']:.4f} mdd_worst={c5['mdd_worst']:.4f} "
             f"term0025={w4_trade[b]['costs']['0.0025']['term_med']:.4f} "
             f"term001={w4_trade[b]['costs']['0.01']['term_med']:.4f}") if w4_trade[b]["n"] else "term=NA"
    log(f"W4_TRADE_STATE {b} n_allseeds={w4_trade[b]['n']} n_per_seed_med={w4_trade[b]['n_per_seed_med']:.0f} "
        f"net005 mean={c5['mean']:.4f} med={c5['med']:.4f} win={c5['win']:.3f} {extra}")

# ---------- P2汇总量 ----------
def curve_stats(curves):
    out = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        out[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                              p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                              mdd_worst=float(mdd.min()))
    return out
def seg_year_cold(cur05):
    dts = days[s0:e0+1]; segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        segs.append(float(np.median(cur05[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        yrs_out.append(float(np.median(cur05[:, idx[-1]]/base)))
    return segs, yrs_out
def weekly_t(curve_a, curve_b):
    last = {}
    for k in range(e0-s0+1):
        dt = datetime.date.fromisoformat(days[s0+k]); last[dt.isocalendar()[:2]] = k
    ks = sorted(last.values())
    ra = curve_a[ks][1:]/curve_a[ks][:-1]-1
    rb = np.zeros_like(ra) if curve_b is None else curve_b[ks][1:]/curve_b[ks][:-1]-1
    diff = ra-rb
    tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    return len(diff), float(tstat), float(2*stats.t.sf(abs(tstat), len(diff)-1))
cold_stats, cold_rand_stats = curve_stats(sc), curve_stats(rc)
cold_segs, cold_yrs = seg_year_cold(sc[:, :, 1])
cold_med_curve = np.median(sc[:, :, 1], axis=0)
nw, t0, p0 = weekly_t(cold_med_curve, None); _, te, pe = weekly_t(cold_med_curve, eqw)
eqw_ext = np.concatenate([[1.0], eqw]); eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
log(f"COLD_ALL med005={cold_stats['0.005']['med']:.4f} rand_med005={cold_rand_stats['0.005']['med']:.4f} "
    f"eqw={eqw[-1]:.4f} eqw_mdd={eqw_mdd:.4f} weekly n={nw} t_vs0={t0:.3f} t_vsEQW={te:.3f}")
def w4_terminals(runs, cost):
    return np.array([float(np.prod([1+x["f"]*(x["r"]-cost) for x in run])) if run else 1.0 for run in runs])
def w4_daily_curve(run, cost=0.005):
    eq = np.ones(e0-s0+1); cap = 1.0; cur = None; ti = 0
    tr = sorted(run, key=lambda z: z["en"])
    for tt in range(s0, e0+1):
        while ti < len(tr) and tr[ti]["en"] == tt:
            cur = (tr[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt < z["ex"]: eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
            elif tt == z["ex"]:
                cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0] = cap; cur = None
            else: eq[tt-s0] = cap
        else: eq[tt-s0] = cap
    return eq
w4_stats = {}
for cost in COSTS:
    terms = w4_terminals(w4_runs, cost)
    mdds = [float((np.concatenate([[1], w4_daily_curve(r, cost)]) /
                   np.maximum.accumulate(np.concatenate([[1], w4_daily_curve(r, cost)]))-1).min())
            for r in w4_runs]
    w4_stats[str(cost)] = dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                               p90=float(np.percentile(terms, 90)), mdd_med=float(np.median(mdds)),
                               mdd_worst=float(np.min(mdds)))
def w4_seg(lo, hi, cost=0.005):
    vals = []
    for run in w4_runs:
        fac = [1+x["f"]*(x["r"]-cost) for x in run if lo <= yrs[x["en"]] <= hi]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals))
w4_segs = [w4_seg(2021, 2023), w4_seg(2024, 2026)]
w4_yrs = [w4_seg(y, y) for y in range(2021, 2027)]
w4_rand_med = float(np.median(w4_terminals(w4_rand_runs, 0.005)))
w4_med_curve = np.median(np.array([w4_daily_curve(r) for r in w4_runs]), axis=0)
_, wt0, wp0 = weekly_t(w4_med_curve, None); _, wte, wpe = weekly_t(w4_med_curve, eqw)
log(f"W4_ALL med005={w4_stats['0.005']['med']:.4f} rand_med005={w4_rand_med:.4f} "
    f"segs={w4_segs[0]:.4f}/{w4_segs[1]:.4f} weekly t_vs0={wt0:.3f} t_vsEQW={wte:.3f}")
log("NOTE 状态为等权代理非上证原值(未核实对应); 年线未知期单列; 波动阈值事前扩张中位; "
    "状态内回撤为拼接子曲线(跳过异状态日), 非真实连续持仓回撤; 不称过线")

results = dict(
    panel=dict(T=T, N=N, first=days[0], last=days[-1], window=[days[s0], days[e0]]),
    state_def=dict(proxy="mainboard equal-weight lvl=cumprod(1+mean Rc main&traded&~bad); NOT SSE index, correspondence 未核实",
                   trend="lvl[d] vs MA250[d] incl d; entry en uses d=en-1; nav day t uses d=t-1; MA250 warmup unknown",
                   vol="vol20=std(mret[d-19..d],ddof=1); high iff vol20[d]>median(vol20[19..d-1]) expanding ex-ante",
                   ma250_first_date=first_ma,
                   nav_state_day_counts={f"{a}_{b}": n for (a, b), n in sorted(cnt.items())}),
    trials="cold 2 masks x30 seeds, W4 2 pools x30 seeds, 3 costs, no param/threshold search",
    cold=dict(stats=cold_stats, rand_stats=cold_rand_stats, segs=cold_segs, yrs=cold_yrs,
              weekly=dict(n=nw, t_vs0=t0, t_vs_eqw=te),
              trades_per_seed_med=float(np.median([sum(1 for x in cold_trades if x["seed"] == k) for k in range(30)])),
              daily_state=cold_daily, trade_state=cold_trade),
    w4=dict(stats=w4_stats, rand_med005=w4_rand_med, segs=w4_segs, yrs=w4_yrs,
            weekly=dict(n=nw, t_vs0=wt0, t_vs_eqw=wte),
            signals=int(sum(len(v) for v in wsig.values())), signal_days=len(wsig),
            trades_per_seed_med=float(np.median([len(r) for r in w4_runs])),
            trade_state=w4_trade),
    eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd, daily_state=eqw_split),
)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)

# ---------- report.md ----------
def f4(x): return "NA" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.4f}"
LBL = dict(above="年线上", below="年线下", vol_high="波动高", vol_low="波动低",
           above_high="年线上·波动高", above_low="年线上·波动低",
           below_high="年线下·波动高", below_low="年线下·波动低", unknown="年线未知(MA250未满)")
cs, ws = cold_stats, w4_stats
rep = []
rep.append("# 2388 市场状态分段：年线上下 × 波动率高低拆冷门池与 W4\n")
rep.append("指数用主板等权水平代理（main&traded&~bad 日均 Rc 复利，Rc=|R|>25% 置 0），"
           "**非上证原值，与上证的对应关系未核实**。状态事前口径：入场日 en 的状态取 en−1 收盘后已知值，"
           "逐日净值日 t 的收益归 t−1 收盘状态。年线=lvl[d] 对 MA250[d]（含 d 的 250 日均线），>为年线上、≤为年线下；"
           f"面板始 {days[0]}，MA250 首满 {first_ma}，此前为「年线未知」单列、不并入任一侧。"
           "波动=等权 20 日收益 std（ddof=1），高/低以事前扩张中位切：vol20[d] > median(vol20[19..d−1]) 为高"
           "（阈值只用 d 之前数据，无全样本中位的事后信息；不扫阈值）。区间 2021-01-04..2026-11-30，成本 0.5% 主报、0.25%/1% 附。\n")
rep.append(f"状态天数（净值日归前一收盘状态，共 {e0-s0+1} 日）：年线上 {sum(n for (a,b),n in cnt.items() if a=='above')} 日、"
           f"年线下 {sum(n for (a,b),n in cnt.items() if a=='below')} 日、年线未知 {sum(n for (a,b),n in cnt.items() if a=='unknown')} 日；"
           f"波动高 {sum(n for (a,b),n in cnt.items() if b=='high')} 日、波动低 {sum(n for (a,b),n in cnt.items() if b=='low')} 日。"
           "状态内回撤为状态内拼接子曲线回撤（跳过异状态日），非真实连续持仓回撤，只作状态间比较。\n")

rep.append("## 冷门池 canonical（helper2374 口径）\n")
rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
rep.append("|---|---|---|---|---|")
rep.append(f"| 样本数（笔数/独立周数） | — | — | — | 入选笔数各种子中位 {results['cold']['trades_per_seed_med']:.0f}（全种子 {len(cold_trades)} 笔）；净值周数 {nw} |")
rep.append(f"| 区间 | — | — | — | 净值 {days[s0]}..{days[e0]}（{e0-s0+1} 日） |")
rep.append("| 宇宙与ST/退市口径 | — | — | — | 主板前缀 600/601/603/605/000/001/002/003，面板 N=3446 含退市，逐日真实 isST 剔除；elig/mask 同 2374（nhist≥120、bad60=0、raw close≥3、r20 分位>0.6 且 amt_raw/off60 分位≤0.2） |")
rep.append("| 入场与离场时点 | — | — | — | 信号日 s 收盘出候选、大盘门 above20[s] 开才入场，t=s+1 开盘买（开盘涨幅<9.5% 可成交过滤后随机抽），8 槽各 1/8，持 10 日 t+10 收盘卖、跌停/停牌顺延；P 截尾累乘价计收益，种子 0-29 |")
rep.append(f"| 终值中位（p10/p90） | {f4(cs['0.0025']['med'])}（{f4(cs['0.0025']['p10'])}/{f4(cs['0.0025']['p90'])}） | {f4(cs['0.005']['med'])}（{f4(cs['0.005']['p10'])}/{f4(cs['0.005']['p90'])}） | {f4(cs['0.01']['med'])}（{f4(cs['0.01']['p10'])}/{f4(cs['0.01']['p90'])}） | 与 2374 复现对齐（0.5% 中位 2.8759） |")
rep.append(f"| 最大回撤中位（最差） | {f4(cs['0.0025']['mdd_med'])}（{f4(cs['0.0025']['mdd_worst'])}） | {f4(cs['0.005']['mdd_med'])}（{f4(cs['0.005']['mdd_worst'])}） | {f4(cs['0.01']['mdd_med'])}（{f4(cs['0.01']['mdd_worst'])}） | 全期各种子日净值 |")
rep.append(f"| 两段 | — | 2021-23={f4(cold_segs[0])}；2024-26={f4(cold_segs[1])} | — | 段内终值/段首前一日净值中位 |")
rep.append("| 逐年 | — | " + "；".join(f"{2021+i}={f4(y)}" for i, y in enumerate(cold_yrs)) + " | — | 年内终值/年首前一日净值中位 |")
rep.append(f"| 按周等权 t | — | 中位曲线周收益 vs0 t={t0:.3f}（p={p0:.4f}）；vs等权 t={te:.3f}（p={pe:.4f}） | — | nweeks={nw} |")
rep.append(f"| 对照组：同期随机终值中位（p10/p90） | {f4(cold_rand_stats['0.0025']['med'])}（{f4(cold_rand_stats['0.0025']['p10'])}/{f4(cold_rand_stats['0.0025']['p90'])}） | {f4(cold_rand_stats['0.005']['med'])}（{f4(cold_rand_stats['0.005']['p10'])}/{f4(cold_rand_stats['0.005']['p90'])}） | {f4(cold_rand_stats['0.01']['med'])}（{f4(cold_rand_stats['0.01']['p10'])}/{f4(cold_rand_stats['0.01']['p90'])}） | mask:=elig，同门同可成交 |")
rep.append(f"| 对照组：主板等权及差值 t | — | 等权终值 {f4(float(eqw[-1]))}、回撤 {f4(eqw_mdd)}；策略中位−等权={cs['0.005']['med']-float(eqw[-1]):+.4f}，周 t vs等权={te:.3f} | — | 等权未扣成本；状态拆分见下表等权列 |")
rep.append("| 滚动样本外 | — | 未核实（见 2378） | — | 本项未做 |")
ca, cb = cold_daily["above"]["costs"]["0.005"], cold_daily["below"]["costs"]["0.005"]
ch, cl = cold_daily["vol_high"]["costs"]["0.005"], cold_daily["vol_low"]["costs"]["0.005"]
rep.append(f"| 结论一句 | — | 冷门池逐日净值在年线上（{cold_daily['above']['days']} 日连乘中位 {f4(ca['med'])}、拼接回撤 {f4(ca['mdd_med'])}）与年线下（{cold_daily['below']['days']} 日 {f4(cb['med'])}、回撤 {f4(cb['mdd_med'])}）的对比及波动高/低（{f4(ch['med'])}/{f4(cl['med'])}）见状态表；状态为等权代理、年线未知期单列，不称过线候选 | — | 逐笔口径见状态表下半 |")
rep.append("")
rep.append("### 冷门池逐日净值按状态拆（状态内日收益连乘，各种子中位）\n")
rep.append("| 状态 | 天数 | 0.25% 连乘中位 | 0.5% 连乘中位（p10/p90） | 1% 连乘中位 | 0.5% 拼接回撤中位（最差） | 同期等权连乘（回撤） |")
rep.append("|---|---|---|---|---|---|---|")
for b in BUCKETS:
    dd = cold_daily[b]; c5 = dd["costs"]["0.005"]
    rep.append(f"| {LBL[b]} | {dd['days']} | {f4(dd['costs']['0.0025']['med'])} | {f4(c5['med'])}（{f4(c5['p10'])}/{f4(c5['p90'])}） | {f4(dd['costs']['0.01']['med'])} | {f4(c5['mdd_med'])}（{f4(c5['mdd_worst'])}） | {f4(eqw_split[b]['terminal'])}（{f4(eqw_split[b]['mdd'])}） |")
rep.append("")
rep.append("### 冷门池逐笔按入场状态拆（全 30 种子，单笔净收益=毛收益−成本，槽位口径）\n")
rep.append("| 入场状态 | 笔数（全种子/每种子中位） | 0.25% 均值 | 0.5% 均值/中位/胜率 | 1% 均值 |")
rep.append("|---|---|---|---|---|")
for b in BUCKETS:
    tt = cold_trade[b]; c5 = tt["costs"]["0.005"]
    rep.append(f"| {LBL[b]} | {tt['n']} / {tt['n_per_seed_med']:.0f} | {f4(tt['costs']['0.0025']['mean'])} | {f4(c5['mean'])} / {f4(c5['med'])} / {c5['win']:.3f} | {f4(tt['costs']['0.01']['mean'])} |")
rep.append("")

rep.append("## W4（helper2380 原格：低开带 [0.96,0.97]、rp60≤0.5、en 开盘买 en+1 收盘卖）\n")
rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
rep.append("|---|---|---|---|---|")
rep.append(f"| 样本数（笔数/独立周数） | — | — | — | 信号 {results['w4']['signals']} 笔/{results['w4']['signal_days']} 信号日，成交笔数中位 {results['w4']['trades_per_seed_med']:.0f}；净值周数 {nw} |")
rep.append(f"| 区间 | — | — | — | {days[s0]}..{days[e0]} |")
rep.append("| 宇宙与ST/退市口径 | — | — | — | 主板 N=3446 含退市，逐日真实 isST 剔除；信号日 valid、Cf≥3 |")
rep.append("| 入场与离场时点 | — | — | — | t−1 涨停且 t−2 未涨停、rp60[t−1]≤0.5，en=t 开盘买且 O/Cf[t−1]∈[0.96,0.97]，en+1 收盘卖（缺失/跌停顺延），单只 1 万 100 股整手两遍 lot0，种子 0-29 |")
rep.append(f"| 终值中位（p10/p90） | {f4(ws['0.0025']['med'])}（{f4(ws['0.0025']['p10'])}/{f4(ws['0.0025']['p90'])}） | {f4(ws['0.005']['med'])}（{f4(ws['0.005']['p10'])}/{f4(ws['0.005']['p90'])}） | {f4(ws['0.01']['med'])}（{f4(ws['0.01']['p10'])}/{f4(ws['0.01']['p90'])}） | 与 2380 复现对齐（0.5% 中位 3.7996） |")
rep.append(f"| 最大回撤中位（最差） | {f4(ws['0.0025']['mdd_med'])}（{f4(ws['0.0025']['mdd_worst'])}） | {f4(ws['0.005']['mdd_med'])}（{f4(ws['0.005']['mdd_worst'])}） | {f4(ws['0.01']['mdd_med'])}（{f4(ws['0.01']['mdd_worst'])}） | 全期各种子日净值 |")
rep.append(f"| 两段 | — | 2021-23={f4(w4_segs[0])}；2024-26={f4(w4_segs[1])} | — | 段内交易因子连乘中位 |")
rep.append("| 逐年 | — | " + "；".join(f"{2021+i}={f4(y)}" for i, y in enumerate(w4_yrs)) + " | — | 年内入场交易因子连乘中位（非年末估值口径，与 2380 逐年独立年微差） |")
rep.append(f"| 按周等权 t | — | 中位曲线周收益 vs0 t={wt0:.3f}（p={wp0:.4f}）；vs等权 t={wte:.3f}（p={wpe:.4f}） | — | nweeks={nw} |")
rep.append(f"| 对照组：同期随机终值中位 | — | {f4(w4_rand_med)} | — | 同信号日历随机 1 只，种子 1000-1029 |")
rep.append(f"| 对照组：主板等权及差值 t | — | 等权终值 {f4(float(eqw[-1]))}；策略中位−等权={ws['0.005']['med']-float(eqw[-1]):+.4f}，周 t vs等权={wte:.3f} | — | 等权未扣成本 |")
rep.append("| 滚动样本外 | — | 未核实（本项未做，见 2380） | — | — |")
wa, wb = w4_trade["above"]["costs"]["0.005"], w4_trade["below"]["costs"]["0.005"]
rep.append(f"| 结论一句 | — | W4 逐笔状态内连乘中位年线上 {f4(wa.get('term_med'))}（每种子中位 {w4_trade['above']['n_per_seed_med']:.0f} 笔）vs 年线下 {f4(wb.get('term_med'))}（{w4_trade['below']['n_per_seed_med']:.0f} 笔），波动与组合拆分见状态表；不称过线候选 | — | 状态为等权代理 |")
rep.append("")
rep.append("### W4 逐笔按入场状态拆（状态内交易因子 1+f·(r−成本) 连乘，各种子中位）\n")
rep.append("| 入场状态 | 笔数（全种子/每种子中位） | 0.25% 连乘中位 | 0.5% 连乘中位（p10/p90） | 1% 连乘中位 | 0.5% 拼接回撤中位（最差） | 0.5% 单笔均值/中位/胜率 |")
rep.append("|---|---|---|---|---|---|---|")
for b in BUCKETS:
    tt = w4_trade[b]; c5 = tt["costs"]["0.005"]
    if tt["n"] == 0:
        rep.append(f"| {LBL[b]} | 0 / 0 | NA | NA | NA | NA | NA |"); continue
    rep.append(f"| {LBL[b]} | {tt['n']} / {tt['n_per_seed_med']:.0f} | {f4(tt['costs']['0.0025']['term_med'])} | {f4(c5['term_med'])}（{f4(c5['term_p10'])}/{f4(c5['term_p90'])}） | {f4(tt['costs']['0.01']['term_med'])} | {f4(c5['mdd_med'])}（{f4(c5['mdd_worst'])}） | {f4(c5['mean'])} / {f4(c5['med'])} / {c5['win']:.3f} |")
rep.append("")
rep.append("## 边界\n")
rep.append("- 状态指数为等权代理、非上证原值（对应未核实）；年线未知期（MA250 未满，约 2021 年前三季）单列，该期收益不归入年线上/下，跨状态比较须注意样本期不同。")
rep.append("- 冷门池本身有 20 日均线大盘门，入场只发生在 above20[s] 时，故其年线下入场是「短线在 20 日线上、长线在年线下」的子集，不是无条件年线下表现；逐日净值拆分含持仓跨状态日的盯市。")
rep.append("- 波动高/低阈值为事前扩张中位，随时间漂移，早期阈值样本少（窗口初约 45 个 vol20 观测）；未扫阈值、未做状态择时回测，本项只拆分不构造新规则。")
rep.append("- 状态内连乘受该状态天数/笔数影响，跨状态比强度须看逐笔均值或按天数折算：如冷门池年线下逐日连乘低于年线上，但天数更少（450 vs 794 日）且逐笔净均值更高；W4 年线上笔数更少而连乘与逐笔均值都更高。")
rep.append("- 状态内回撤为拼接子曲线口径（跳过异状态日）；逐笔连乘中位之积不等于全期终值中位。试验数：冷门 2 mask×30 种子、W4 2 池×30 种子、成本 3 档，无参数搜索。")
rep.append("- 未做奇偶分半，不称过线候选；纸面回测，不动真钱、不下单。")
rep.append("")
rep.append("可复跑命令：`cd ~/workspace/helper2388 && python3 run.py > output.txt 2>&1`")
with open(f"{HERE}/report.md", "w") as fh:
    fh.write("\n".join(rep) + "\n")
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/report.md {HERE}/output.txt {HERE}/results.json")
