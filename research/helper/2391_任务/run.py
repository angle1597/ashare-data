#!/usr/bin/env python3
"""2391 随机对照组: 主线候选(正式过线=0)实际收益在同持仓/同换手随机选股1000次分布中的分位。
对象/口径复用 helper2384/run.py:
 (1) 冷门池 canonical: 8槽各1/8、持10日、信号s收盘->t=s+1开盘、大盘门above[s]、
     候选先过滤次日开盘可成交再抽、收益截尾累乘价P、卖出cap*=(1+r-cost)。
     实际=mask策略30种子rng((seed,t))原样重跑(核对中位2.8759@0.5%);
     随机=mask:=elig同门同可成交同8槽同持10日,1000个模拟向量化(逐槽均匀无放回抽,
     与原shuffle取前k同分布,种子映射不同),主rng种子2391。
 (2) W4原格: t-1涨停且t-2未涨停、rp60[t-1]<=0.5、main/valid/非ST/Cf>=3、
     en开盘O/Cf[t-1] in [0.96,0.97]、en+1收盘卖顺延、单票1万整手lot、同时1只。
     实际=30种子rng(seed)原样重跑(核对中位3.7996@0.5%);
     随机=同信号日历每信号日从main&valid[t-1]&非ST&Cf>=3随机1只,同卖出/整手/不重叠,
     1000个模拟向量化,主rng种子2392。
成本往返0.25/0.5/1%三档:冷门并行记账,W4同交易集逐档重算(选股与成本无关)。
分位定义: 实际30种子终值中位在随机1000终值中的经验CDF分位=随机终值<实际中位占比*100;
随机>=实际占比另报。数据cache_full5_v2+bs_aligned_v2,净值2021-01-04..2026-11-30,
主板前缀600/601/603/605/000/001/002/003含退市,逐日真实isST。
周t: ISO周收益;实际vs随机为全部30x1000配对t的中位。无参数搜索/不扫阈值/未分半/不称过线。
试验数: 实际30+30种子,随机1000+1000模拟,三档成本同交易集。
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
COSTS = np.array([0.0025, 0.005, 0.01]); NSIM = 1000
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS actual=cold30+W4_30seeds random=cold1000+W4_1000sims costs=3_same_trades "
    "param_search=0 threshold_scan=0")
log("NOTE 正式过线=0; 冷门62/W4均为观察/纸面候选; 本项只做随机对照分位, 未分半, 不称过线")

# 等权 + 大盘门 (2384原样)
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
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

# ---------- 冷门池定义 (2384/2374原样) ----------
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

def run_cold_actual(cands_, K=8, Hd=10, nsim=30):
    """2384 run_cold原样(实际策略30种子)。"""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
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
                    cap[j] *= (1+r-COSTS); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr))
    return np.array(curves), stats_l

def run_cold_random1000(cands_, K=8, Hd=10, S=NSIM, seed=2391):
    """向量化1000模拟: 逐槽从候选均匀抽、拒重复/已持有(=shuffle取前k同分布);
    入场先于退出、退出日=首个>=t+Hd可卖日(或e0强制, exd>e0则期末盯市不卖),同原引擎。"""
    rng = np.random.default_rng(seed)
    cap = np.full((S, K, len(COSTS)), 1.0/K)
    hold = np.full((S, K), -1, dtype=int); exd = np.zeros((S, K), dtype=int)
    ent_adj = np.ones((S, K)); curves = np.empty((S, e0-s0+1, len(COSTS)))
    ntr = np.zeros(S, dtype=int); nentry = np.zeros(S, dtype=int)
    for t in range(s0, e0+1):
        if t < e0 and cands_[t] is not None:
            cand = cands_[t]; Lc = len(cand)
            for j in range(K):
                need = hold[:, j] < 0
                if not need.any(): continue
                chosen = cand[rng.integers(0, Lc, size=S)]
                for _ in range(100):
                    conflict = need & np.any(hold == chosen[:, None], axis=1)
                    if not conflict.any(): break
                    chosen[conflict] = cand[rng.integers(0, Lc, size=int(conflict.sum()))]
                else:
                    need = need & ~np.any(hold == chosen[:, None], axis=1)
                if not need.any(): continue
                sub = np.where(need)[0]; iis = chosen[sub]
                exs = np.full(len(sub), t+Hd, dtype=int)
                if t+Hd <= e0:
                    while True:
                        active = exs < e0
                        if not active.any(): break
                        ok = np.zeros(len(sub), bool)
                        ok[active] = traded[exs[active], iis[active]] & ~dnS[exs[active], iis[active]]
                        badm = active & ~ok
                        if not badm.any(): break
                        exs[badm] += 1
                hold[sub, j] = iis; exd[sub, j] = exs
                ent_adj[sub, j] = P[t-1, iis]*O[t, iis]/Cf[t-1, iis]
                nentry[sub] += 1
        for j in range(K):
            exiting = (hold[:, j] >= 0) & (exd[:, j] == t)
            if exiting.any():
                ii = hold[exiting, j]
                r = P[t, ii]/ent_adj[exiting, j]-1
                cap[exiting, j] *= (1+r[:, None]-COSTS[None, :])
                ntr[exiting] += 1; hold[exiting, j] = -1
        held = hold >= 0
        mark = np.where(held, P[t][np.maximum(hold, 0)]/np.where(held, ent_adj, 1.0), 1.0)
        curves[:, t-s0, :] = (cap*mark[:, :, None]).sum(1)
    return curves, ntr, nentry

sig_days = list(range(s0-1, e0-1))
log(f"FUNNEL cold signal_days={len(sig_days)} "
    f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
    f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
    f"gate_open_days={int(sum(1 for s in sig_days if above[s]))}/{len(sig_days)} "
    f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
    f"elig_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
cold_curves, cold_stats = run_cold_actual(cands_by_entry(mask))
cold_rand_curves, cold_rand_ntr, cold_rand_nentry = run_cold_random1000(cands_by_entry(elig))
log(f"SELECTED cold actual_trades_med={np.median([x['ntr'] for x in cold_stats]):.0f} "
    f"range={min(x['ntr'] for x in cold_stats)}..{max(x['ntr'] for x in cold_stats)} "
    f"rand1000_trades_med={np.median(cold_rand_ntr):.0f} "
    f"rand_trades_p5={np.percentile(cold_rand_ntr,5):.0f} rand_trades_p95={np.percentile(cold_rand_ntr,95):.0f} "
    f"rand_entry_med={np.median(cold_rand_nentry):.0f}")

# ---------- W4原格 (2384/2380原样) ----------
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

def run_basket_actual(sig, hold=1, seeds=range(30)):
    """2384 run_basket原样逻辑,但一次记三档成本(同交易集)。"""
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
            taken.append(dict(en=en, ex=x, i=i, f=f, r=C[x, i]/O[en, i]-1, yr=int(yrs[en])))
            free2 = x+1
        runs.append(dict(seed=sd, trades=taken))
    return runs

def run_w4_random1000(pool, S=NSIM, seed=2392):
    """向量化1000模拟: 同信号日历,每信号日随机1只,同不重叠/顺延/整手两遍式lot0语义
    (f<=0仍占位阻挡后续信号但不计收益,同2384 run_basket)。"""
    rng = np.random.default_rng(seed)
    pool_fin = {en: pool[en][np.isfinite(O[en, pool[en]])] for en in pool}
    free = np.full(S, s0, dtype=int); cap = np.ones((S, len(COSTS)))
    ntr = np.zeros(S, dtype=int)
    year_log = np.zeros((S, 6, len(COSTS)))  # 入场年2021..2026
    trades = [[] for _ in range(S)]
    for en in sorted(pool_fin):
        cand = pool_fin[en]
        if len(cand) == 0: continue
        active = en >= free
        if not active.any(): continue
        sub = np.where(active)[0]
        iis = cand[rng.integers(0, len(cand), size=len(sub))]
        exs = np.full(len(sub), en+1, dtype=int)
        while True:
            act = exs < T
            if not act.any(): break
            defer = np.zeros(len(sub), bool)
            ea, ia = exs[act], iis[act]
            defer[act] = (~np.isfinite(C[ea, ia])) | (valid[ea, ia] & (R[ea, ia] <= -0.095))
            if not defer.any(): break
            exs[defer] += 1
        valid_ex = (exs < T) & (exs > en)
        valid_ex[valid_ex] &= np.isfinite(C[exs[valid_ex], iis[valid_ex]])
        if not valid_ex.any(): continue
        free[sub[valid_ex]] = exs[valid_ex]+1  # 占位(含f<=0)
        p = O[en, iis]
        with np.errstate(invalid="ignore", divide="ignore"):
            sh = np.where(np.isfinite(p) & (p > 0), (10000//(p*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000, 0.0)
        taken = valid_ex & (f > 0)
        if not taken.any(): continue
        tsub, ti, tex, tf = sub[taken], iis[taken], exs[taken], f[taken]
        r = C[tex, ti]/O[en, ti]-1
        factor = 1+tf[:, None]*(r[:, None]-COSTS[None, :])
        base = cap[tsub].copy()
        cap[tsub] *= factor; ntr[tsub] += 1
        year_log[tsub, int(yrs[en])-2021] += np.log(factor)
        for k in range(len(tsub)):
            trades[tsub[k]].append((en, int(tex[k]), int(ti[k]), float(tf[k]),
                                     float(r[k]), base[k].copy(), factor[k].copy()))
    # 日净值曲线
    curves = np.ones((S, e0-s0+1, len(COSTS)))
    for s_ in range(S):
        cur = np.ones(len(COSTS)); last = 0
        for en, ex, i, f, r, base, factor in trades[s_]:
            curves[s_, last:en-s0] = cur
            for tt in range(en, min(ex, e0+1)):
                curves[s_, tt-s0] = base*(1-f+f*Cf[tt, i]/O[en, i])
            if ex <= e0:
                cur = base*factor; curves[s_, ex-s0] = cur; last = ex-s0+1
            else:
                last = e0-s0+1
        if last <= e0-s0: curves[s_, last:] = cur
    return curves, cap, ntr, year_log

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

w4sig = w4_signals()
log(f"FUNNEL W4 signals={sum(len(v) for v in w4sig.values())} signal_days={len(w4sig)} "
    f"band=[0.96,0.97] rp60<=0.5 hold=1")
w4_pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in w4sig}
log(f"FUNNEL W4 rand_pool_size_med={np.median([len(v) for v in w4_pool.values()]):.0f} "
    f"min={min(len(v) for v in w4_pool.values())} max={max(len(v) for v in w4_pool.values())}")
w4_runs = run_basket_actual(w4sig)
w4_rand_curves, w4_rand_term, w4_rand_ntr, w4_rand_year_log = run_w4_random1000(w4_pool)
log(f"SELECTED W4 actual_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f} "
    f"rand1000_trades_med={np.median(w4_rand_ntr):.0f} "
    f"rand_trades_p5={np.percentile(w4_rand_ntr,5):.0f} rand_trades_p95={np.percentile(w4_rand_ntr,95):.0f}")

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

def seg_year_trades(runs, cost):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

def tstat_rows(w):
    """每行周收益单样本t(向量化)。"""
    n = w.shape[1]
    return w.mean(1)/(w.std(1, ddof=1)/np.sqrt(n))

def summarize(name, actual_by, rand_by, seg_fn, rand_seg_fn, rand_term_override=None):
    out = {"costs": {}}
    for ci, cost in enumerate(COSTS):
        cur = actual_by[cost]; fin = cur[:, -1]
        rcur = rand_by[cost]
        rfin = rand_term_override[:, ci] if rand_term_override is not None else rcur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rext = np.hstack([np.ones((len(rcur), 1)), rcur])
        rmdd = (rext/np.maximum.accumulate(rext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rcur)
        t0 = tstat_rows(w); te = tstat_rows(w-W_EQW[None, :])
        tr_rand_vs_eqw = tstat_rows(wr-W_EQW[None, :])
        # 全部30x1000配对周差t
        ac = w-w.mean(1, keepdims=True); rc = wr-wr.mean(1, keepdims=True)
        cov = ac@rc.T/(w.shape[1]-1)
        var_d = w.var(1, ddof=1)[:, None]+wr.var(1, ddof=1)[None, :]-2*cov
        t_pairs = (w.mean(1)[:, None]-wr.mean(1)[None, :])/(np.sqrt(np.maximum(var_d, 1e-18))/np.sqrt(w.shape[1]))
        segs, yrs_out = seg_fn(cost)
        rsegs, ryrs = rand_seg_fn(cost, ci)
        med = float(np.median(fin))
        pctile = float((rfin < med).mean()*100)
        ge_share = float((rfin >= med).mean()*100)
        rec = dict(
            med=med, p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs, yrs=yrs_out,
            wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
            wk_t_vsEQW_p10=float(np.percentile(te, 10)), wk_t_vsEQW_p90=float(np.percentile(te, 90)),
            diff_vs_eqw=float(med-eqw[-1]), ratio_vs_eqw=float(med/eqw[-1]),
            rand_n=int(len(rfin)),
            rand_p5=float(np.percentile(rfin, 5)), rand_p25=float(np.percentile(rfin, 25)),
            rand_p50=float(np.percentile(rfin, 50)), rand_p75=float(np.percentile(rfin, 75)),
            rand_p95=float(np.percentile(rfin, 95)),
            rand_p10=float(np.percentile(rfin, 10)), rand_p90=float(np.percentile(rfin, 90)),
            rand_mean=float(rfin.mean()), rand_max=float(rfin.max()),
            rand_mdd_med=float(np.median(rmdd)),
            rand_segs=rsegs, rand_yrs=ryrs,
            actual_med_percentile=pctile, rand_ge_actual_share_pct=ge_share,
            rand_inc=float(med-np.median(rfin)),
            wk_t_vsRAND_allpairs_med=float(np.median(t_pairs)),
            wk_t_vsRAND_allpairs_p10=float(np.percentile(t_pairs, 10)),
            wk_t_vsRAND_allpairs_p90=float(np.percentile(t_pairs, 90)),
            rand_wk_t_vsEQW_med=float(np.median(tr_rand_vs_eqw)),
        )
        out["costs"][str(float(cost))] = rec
        log(f"{name} cost={float(cost)} actual_med={med:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
        log(f"{name}_RAND1000 cost={float(cost)} p5={rec['rand_p5']:.4f} p25={rec['rand_p25']:.4f} "
            f"p50={rec['rand_p50']:.4f} p75={rec['rand_p75']:.4f} p95={rec['rand_p95']:.4f} "
            f"p10={rec['rand_p10']:.4f} p90={rec['rand_p90']:.4f} mean={rec['rand_mean']:.4f} "
            f"max={rec['rand_max']:.4f} mdd_med={rec['rand_mdd_med']:.4f} "
            f"seg21-23={rsegs[0]:.4f} seg24-26={rsegs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(ryrs)) +
            f" rand_wk_t_vsEQW_med={rec['rand_wk_t_vsEQW_med']:.3f}")
        log(f"{name}_PERCENTILE cost={float(cost)} actual_med={med:.4f} "
            f"percentile_in_rand1000={pctile:.2f} rand_ge_actual_share_pct={ge_share:.2f} "
            f"rand_inc_med_minus_randp50={rec['rand_inc']:+.4f} "
            f"wk_t_vsRAND_allpairs_med={rec['wk_t_vsRAND_allpairs_med']:.3f} "
            f"p10={rec['wk_t_vsRAND_allpairs_p10']:.3f} p90={rec['wk_t_vsRAND_allpairs_p90']:.3f}")
    return out

cold_by = {float(c): cold_curves[:, :, i] for i, c in enumerate(COSTS)}
cold_rand_by = {float(c): cold_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
cold = summarize("COLD62", cold_by, cold_rand_by,
                 lambda c: seg_year_curve(cold_by[c]),
                 lambda c, ci: seg_year_curve(cold_rand_by[c]))
w4_by = {float(c): basket_curves(w4_runs, float(c)) for c in COSTS}
w4_rand_by = {float(c): w4_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
def w4_rand_seg(cost, ci):
    yl = w4_rand_year_log[:, :, ci]
    segs = [float(np.median(np.exp(yl[:, :3].sum(1)))), float(np.median(np.exp(yl[:, 3:].sum(1))))]
    yrs_out = [float(np.median(np.exp(yl[:, k]))) for k in range(6)]
    return segs, yrs_out
w4 = summarize("W4", w4_by, w4_rand_by,
               lambda c: seg_year_trades(w4_runs, c), w4_rand_seg,
               rand_term_override=w4_rand_term)
log(f"EQW_REF terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} nweeks={len(GROUPS)} cost=none")
log("CHECK actual_med_0.5pct cold=%.4f (2384:2.8759) W4=%.4f (2384:3.7996)" %
    (cold["costs"]["0.005"]["med"], w4["costs"]["0.005"]["med"]))
log("ROLLING_OOS 未核实（本项未做滚动选参）")
log("CONCLUSION_INPUT cold_pctile_0.5=%.2f cold_rand_ge=%.2f%% W4_pctile_0.5=%.2f W4_rand_ge=%.2f%%" %
    (cold["costs"]["0.005"]["actual_med_percentile"], cold["costs"]["0.005"]["rand_ge_actual_share_pct"],
     w4["costs"]["0.005"]["actual_med_percentile"], w4["costs"]["0.005"]["rand_ge_actual_share_pct"]))

results = dict(
    task="2391 随机对照组1000次分位 (主线候选, 正式过线=0)",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               nav_start=days[s0], nav_end=days[e0]),
    costs=[float(c) for c in COSTS], random_sims=NSIM,
    trials="actual cold30+W4 30 seeds; random cold1000+W4 1000 sims; 3 costs same trades; no param search",
    cold=dict(actual_trades_med=float(np.median([x["ntr"] for x in cold_stats])),
              rand_trades_med=float(np.median(cold_rand_ntr)),
              rand_trades_p5=float(np.percentile(cold_rand_ntr, 5)),
              rand_trades_p95=float(np.percentile(cold_rand_ntr, 95)), **cold),
    w4=dict(signals=int(sum(len(v) for v in w4sig.values())), signal_days=len(w4sig),
            actual_trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
            rand_trades_med=float(np.median(w4_rand_ntr)),
            rand_trades_p5=float(np.percentile(w4_rand_ntr, 5)),
            rand_trades_p95=float(np.percentile(w4_rand_ntr, 95)), **w4),
    eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd, years={str(y): eqw_year[y] for y in eqw_year}),
    nweeks=len(GROUPS), rolling_oos="未核实（本项未做）",
)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
