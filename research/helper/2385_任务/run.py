#!/usr/bin/env python3
"""2385 换手率与成本拆解。正式过线候选=0,两策略均只作观察/纸面,本项不称过线。

策略A 冷门池canonical版: 复用 helper2374/run.py 定义(8槽固定分区各1/8,信号s收盘
候选 r20分位>0.6 & amt_raw分位<=0.2 & off60分位<=0.2,大盘门above[s],t=s+1开盘
入场可成交过滤后rng((seed,t))抽,持10日收盘卖顺延,截尾累乘价P收益,先入场后退出)。
策略B W4原格: 复用 helper2380/run.py W4定义(信号日t-1涨停且t-2未涨停,rp60<=0.5,
main/valid/非ST/Cf>=3;en=t开盘 O/Cf[t-1] in [0.96,0.97];卖en+1收盘顺延;单票,
1万100股整手lot比例f,两遍式lot0剔除)。
数据 cache_full5_v2.npz + bs_aligned_v2.npz(18w-work根目录),净值窗2021-01-04..2026-11-30。

换手口径(写清): 毛路径(cost=0)逐笔记账。冷门买入名义=入场时该槽毛资金(整槽投入),
卖出名义=买入名义*(1+毛收益r);W4买入名义=入场前毛净值*f,卖出名义=买入名义*(1+r)。
年换手=(买入名义合计+卖出名义合计)/年数/日均毛净值,年数=净值窗日历天数/365.25,
日均毛净值=净值窗内每日收盘毛净值均值(含闲置现金)。买/卖两侧分开报。
逐年换手: 买入名义记入场年、卖出名义记出场年,除以该年日均毛净值,再按
243/该年窗内交易日数年化(2026只到11-30)。
成本口径: 往返成本c在卖出时按入场资金扣(冷门 cap*=(1+r-c);W4 因子1+f*(r-c)),
与2374/2380一致;c in {0,0.25%,0.5%,1%}四档并行,选股与c无关。
成本拖累=(毛终值-净终值);成本/毛收益=(毛终值-净终值)/(毛终值-1)(含复利机会成本);
另报现金口径: 毛路径逐笔成本现金合计(买入名义*c求和)/(毛终值-1)。
盈亏平衡往返成本c*: 净终值(c*)=1,二分求解(终值对c单调递减)。
无参数搜索。试验数: 2策略 x 30种子 x 4档成本并行记账。
"""
import hashlib, json, os, warnings, datetime
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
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
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0, 0.0025, 0.005, 0.01)
SPAN_YEARS = ((datetime.date.fromisoformat(days[e0]) - datetime.date.fromisoformat(days[s0])).days + 1) / 365.25
YEARS = list(range(2021, 2027))
yidx = {y: [t for t in range(s0, e0+1) if int(days[t][:4]) == y] for y in YEARS}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} "
    f"ndays={e0-s0+1} span_years={SPAN_YEARS:.4f} year_days=" + ",".join(f"{y}:{len(yidx[y])}" for y in YEARS))
log("TRIALS strategies=2 seeds=30 costs=4_parallel(incl gross) param_search=0 formal_pass=0")

def med(x): return float(np.median(x))
def p10(x): return float(np.percentile(x, 10))
def p90(x): return float(np.percentile(x, 90))
def summ3(x): return dict(med=med(x), p10=p10(x), p90=p90(x))

# ================= 策略A 冷门池 canonical (2374) =================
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
m_eq = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & tradable_entry[t])[0]
    if len(idx): cands[t] = idx

def run_cold(seed, K=8, Hd=10):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
    ent_adj = [0.0]*K; exd = [0]*K; cap_ent_gross = [0.0]*K
    eq = np.zeros((e0-s0+1, nc)); invested = np.zeros(e0-s0+1); occupied = np.zeros(e0-s0+1)
    trades = []
    for t in range(s0, e0+1):
        if t < e0 and cands[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands[t] if int(i) not in held]
                rng = np.random.default_rng((seed, t)); rng.shuffle(cl)
                for j, i in zip(free, cl):
                    hold[j] = i; ent[j] = t; exd[j] = t+Hd
                    ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                    cap_ent_gross[j] = cap[j, 0]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = P[t, i]/ent_adj[j]-1
                trades.append(dict(en=ent[j], ex=t, slot=j, i=i, r=float(r),
                                   buy=float(cap_ent_gross[j]),
                                   sell=float(cap_ent_gross[j]*(1+r))))
                cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
        v = cap.copy(); inv = 0.0; occ = 0
        for j in range(K):
            if hold[j] >= 0:
                mv = cap[j, 0]*P[t, hold[j]]/ent_adj[j]
                v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]; inv += mv; occ += 1
        eq[t-s0] = v.sum(0); invested[t-s0] = inv; occupied[t-s0] = occ
    return dict(eq=eq, trades=trades, invested=invested, occupied=occupied)

# ================= 策略B W4 原格 (2380) =================
LU = valid & (R >= 0.095)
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
w4_sig = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[en, cand]/Cf[t, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): w4_sig[en] = keep
log(f"W4_SIGNALS n={sum(len(v) for v in w4_sig.values())} signal_days={len(w4_sig)}")

def run_w4(seed, hold=1):
    rng = np.random.default_rng(seed)
    tl, free = [], s0
    for en in sorted(w4_sig):
        if en < free: continue
        idx = w4_sig[en][np.isfinite(O[en, w4_sig[en]])]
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
        taken.append(dict(en=en, ex=x, i=i, f=float(f), r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    # 毛路径逐笔名义 + 日净值(毛) + 暴露
    cap_gross = 1.0
    for tr in taken:
        tr["buy"] = cap_gross*tr["f"]; tr["sell"] = tr["buy"]*(1+tr["r"])
        cap_gross *= (1+tr["f"]*tr["r"])
    eq_gross = np.ones(e0-s0+1); invested = np.zeros(e0-s0+1); occupied = np.zeros(e0-s0+1)
    cap = 1.0; ti = 0; cur = None
    tr_sorted = sorted(taken, key=lambda z: z["en"])
    for tt in range(s0, e0+1):
        while ti < len(tr_sorted) and tr_sorted[ti]["en"] == tt:
            cur = (tr_sorted[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt < z["ex"]:
                mv = base*z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]
                eq_gross[tt-s0] = base*(1-z["f"]) + mv; invested[tt-s0] = mv; occupied[tt-s0] = 1
            elif tt == z["ex"]:
                cap = base*(1+z["f"]*z["r"]); eq_gross[tt-s0] = cap; cur = None
            else:
                eq_gross[tt-s0] = cap
        else:
            eq_gross[tt-s0] = cap
    terms = {}
    for c in COSTS:
        terms[c] = float(np.prod([1+tr["f"]*(tr["r"]-c) for tr in taken])) if taken else 1.0
    return dict(eq_gross=eq_gross, trades=taken, invested=invested, occupied=occupied, terms=terms)

# ================= 通用拆解 =================
def breakeven(term_fn):
    lo, hi = -0.5, 0.5
    if term_fn(lo) < 1: return float("nan")
    if term_fn(hi) > 1: return float("nan")
    for _ in range(80):
        mid = (lo+hi)/2
        if term_fn(mid) > 1: lo = mid
        else: hi = mid
    return (lo+hi)/2

def decompose(name, runs, term_fn_of_run):
    """runs: 每seed dict(eq_gross, invested, occupied, trades[en,ex,r,buy,sell], terms{cost})"""
    per = []
    for run in runs:
        tr = run["trades"]; eqg = run["eq_gross"]
        avg_nav = float(eqg.mean())
        buy = sum(x["buy"] for x in tr); sell = sum(x["sell"] for x in tr)
        gross = run["terms"][0.0]
        row = dict(
            n=len(tr), trades_per_year=len(tr)/SPAN_YEARS, avg_nav=avg_nav,
            buy_total=buy, sell_total=sell,
            turnover_total_ann=(buy+sell)/SPAN_YEARS/avg_nav,
            turnover_buy_ann=buy/SPAN_YEARS/avg_nav,
            turnover_sell_ann=sell/SPAN_YEARS/avg_nav,
            exposure=float(np.mean(run["invested"]/eqg)),
            occupied_mean=float(run["occupied"].mean()),
            gross_term=gross,
            per_trade_r_mean=float(np.mean([x["r"] for x in tr])) if tr else float("nan"),
            per_trade_r_med=float(np.median([x["r"] for x in tr])) if tr else float("nan"),
            win_gross=float(np.mean([x["r"] > 0 for x in tr])) if tr else float("nan"),
            hold_days_mean=float(np.mean([x["ex"]-x["en"] for x in tr])) if tr else float("nan"),
            breakeven_cost=breakeven(term_fn_of_run(run)),
            costs={},
        )
        for c in COSTS[1:]:
            net = run["terms"][c]
            row["costs"][str(c)] = dict(
                net_term=net, drag_abs=gross-net,
                drag_rel_terminal=1-net/gross if gross > 0 else float("nan"),
                cost_over_gross_profit=(gross-net)/(gross-1) if gross > 1 else float("nan"),
                cash_cost=sum(x["buy"] for x in tr)*c,
                cash_cost_over_gross_profit=(buy*c)/(gross-1) if gross > 1 else float("nan"),
                ann_log_drag=(np.log(gross)-np.log(net))/SPAN_YEARS if gross > 0 and net > 0 else float("nan"),
                ann_cost_pct_avg_nav=c*row["turnover_buy_ann"],
            )
        # 逐年
        row["yearly"] = {}
        for y in YEARS:
            buy_y = sum(x["buy"] for x in tr if int(days[x["en"]][:4]) == y)
            sell_y = sum(x["sell"] for x in tr if int(days[x["ex"]][:4]) == y)
            nav_y = float(eqg[[t-s0 for t in yidx[y]]].mean())
            n_y = sum(1 for x in tr if int(days[x["en"]][:4]) == y)
            row["yearly"][str(y)] = dict(
                n_entry=n_y, avg_nav=nav_y, buy=buy_y, sell=sell_y,
                turnover_ann=(buy_y+sell_y)/nav_y*243/len(yidx[y]),
                turnover_buy_ann=buy_y/nav_y*243/len(yidx[y]),
            )
        per.append(row)
    agg = {}
    for k in ("n","trades_per_year","avg_nav","buy_total","sell_total","turnover_total_ann",
              "turnover_buy_ann","turnover_sell_ann","exposure","occupied_mean","gross_term",
              "per_trade_r_mean","per_trade_r_med","win_gross","hold_days_mean","breakeven_cost"):
        agg[k] = summ3([r[k] for r in per])
    agg["costs"] = {}
    for c in COSTS[1:]:
        agg["costs"][str(c)] = {k: summ3([r["costs"][str(c)][k] for r in per])
                                for k in per[0]["costs"][str(c)]}
    agg["yearly"] = {}
    for y in YEARS:
        agg["yearly"][str(y)] = {k: summ3([r["yearly"][str(y)][k] for r in per])
                                 for k in per[0]["yearly"][str(y)]}
    agg["seed0"] = {k: per[0][k] for k in per[0] if k != "costs"}
    agg["seed0_costs"] = per[0]["costs"]
    log(f"== {name} ==")
    log(f"{name} trades med={agg['n']['med']:.0f} (p10={agg['n']['p10']:.0f} p90={agg['n']['p90']:.0f}) "
        f"trades_per_year_med={agg['trades_per_year']['med']:.2f} hold_days_mean_med={agg['hold_days_mean']['med']:.2f} "
        f"occupied_mean_med={agg['occupied_mean']['med']:.3f} exposure_med={agg['exposure']['med']:.4f}")
    log(f"{name} avg_nav_gross_med={agg['avg_nav']['med']:.4f} buy_total_med={agg['buy_total']['med']:.4f} "
        f"sell_total_med={agg['sell_total']['med']:.4f} turnover_ann_med={agg['turnover_total_ann']['med']:.4f} "
        f"(p10={agg['turnover_total_ann']['p10']:.4f} p90={agg['turnover_total_ann']['p90']:.4f}) "
        f"buy_side={agg['turnover_buy_ann']['med']:.4f} sell_side={agg['turnover_sell_ann']['med']:.4f}")
    log(f"{name} seed0 trades={per[0]['n']} buy_total={per[0]['buy_total']:.4f} sell_total={per[0]['sell_total']:.4f} "
        f"avg_nav={per[0]['avg_nav']:.4f} turnover_ann={per[0]['turnover_total_ann']:.4f} "
        f"buy_side={per[0]['turnover_buy_ann']:.4f} sell_side={per[0]['turnover_sell_ann']:.4f}")
    log(f"{name} gross_term med={agg['gross_term']['med']:.4f} p10={agg['gross_term']['p10']:.4f} p90={agg['gross_term']['p90']:.4f} "
        f"per_trade_r_mean_med={agg['per_trade_r_mean']['med']:.4f} per_trade_r_med_med={agg['per_trade_r_med']['med']:.4f} "
        f"win_gross_med={agg['win_gross']['med']:.4f} breakeven_cost med={agg['breakeven_cost']['med']:.4f} "
        f"p10={agg['breakeven_cost']['p10']:.4f} p90={agg['breakeven_cost']['p90']:.4f}")
    for c in COSTS[1:]:
        a = agg["costs"][str(c)]
        log(f"{name} cost={c} net_term_med={a['net_term']['med']:.4f} p10={a['net_term']['p10']:.4f} p90={a['net_term']['p90']:.4f} "
            f"drag_abs_med={a['drag_abs']['med']:.4f} drag_rel_terminal_med={a['drag_rel_terminal']['med']:.4f} "
            f"cost_over_gross_profit_med={a['cost_over_gross_profit']['med']:.4f} "
            f"cash_cost_med={a['cash_cost']['med']:.4f} cash_cost_over_gross_profit_med={a['cash_cost_over_gross_profit']['med']:.4f} "
            f"ann_log_drag_med={a['ann_log_drag']['med']:.4f} ann_cost_pct_avg_nav_med={a['ann_cost_pct_avg_nav']['med']:.4f}")
    for y in YEARS:
        a = agg["yearly"][str(y)]
        log(f"{name} YEAR {y} n_entry_med={a['n_entry']['med']:.0f} avg_nav_med={a['avg_nav']['med']:.4f} "
            f"turnover_ann_med={a['turnover_ann']['med']:.4f} turnover_buy_ann_med={a['turnover_buy_ann']['med']:.4f} "
            f"seed0_n={per[0]['yearly'][str(y)]['n_entry']} seed0_turnover_ann={per[0]['yearly'][str(y)]['turnover_ann']:.4f}")
    return agg

cold_runs_raw = [run_cold(sd) for sd in range(30)]
cold_runs = []
for run in cold_runs_raw:
    terms = {c: float(run["eq"][-1, COSTS.index(c)]) for c in COSTS}
    cold_runs.append(dict(eq_gross=run["eq"][:, 0], invested=run["invested"],
                          occupied=run["occupied"], trades=run["trades"], terms=terms))
def cold_term_fn(run):
    by_slot = {}
    for x in run["trades"]: by_slot.setdefault(x["slot"], []).append(x["r"])
    def fn(c):
        return float(sum((1/8)*np.prod([1+r-c for r in rs]) for rs in by_slot.values())
                     + (8-len(by_slot))/8)
    return fn
cold = decompose("COLD62_canonical", cold_runs, cold_term_fn)
# 校验2374终值
log(f"CHECK2374 cold net med 0.25%={cold['costs']['0.0025']['net_term']['med']:.4f}(expect3.5119) "
    f"0.5%={cold['costs']['0.005']['net_term']['med']:.4f}(expect2.8759) "
    f"1%={cold['costs']['0.01']['net_term']['med']:.4f}(expect1.9273) trades_med={cold['n']['med']:.0f}(expect623)")

w4_runs = [run_w4(sd) for sd in range(30)]
def w4_term_fn(run):
    tr = run["trades"]
    return lambda c: float(np.prod([1+x["f"]*(x["r"]-c) for x in tr])) if tr else 1.0
w4 = decompose("W4_original", w4_runs, w4_term_fn)
log(f"CHECK2380 w4 net med 0.25%={w4['costs']['0.0025']['net_term']['med']:.4f}(expect5.3617) "
    f"0.5%={w4['costs']['0.005']['net_term']['med']:.4f}(expect3.7996) "
    f"1%={w4['costs']['0.01']['net_term']['med']:.4f}(expect1.9034) trades_med={w4['n']['med']:.0f}(expect150) "
    f"mean_f_med={med([np.mean([x['f'] for x in r['trades']]) for r in w4_runs]):.4f}")
log("NOTE formal_pass=0; W4已衰减/分半未过(2380)只观察,冷门canonical未称过线;本项只拆换手成本,不作过线判定")
log("NOTE turnover denominator=日均毛净值(含闲置现金);成本基数=入场资金(2374/2380原式),非卖出名义")

results = dict(
    panel=dict(T=T, N=N, first=days[0], last=days[-1], nav_start=days[s0], nav_end=days[e0],
               ndays=int(e0-s0+1), span_years=SPAN_YEARS),
    definitions=dict(
        turnover="年换手=(买入名义+卖出名义)/年数/日均毛净值;冷门买入=入场槽毛资金,W4买入=入场前毛净值*f;卖出=买入*(1+毛收益);年数=日历天数/365.25",
        cost="往返c卖出时按入场资金扣: 冷门cap*=(1+r-c), W4因子1+f*(r-c)",
        cost_over_gross_profit="(毛终值-净终值)/(毛终值-1),含复利机会成本;cash版=逐笔买入名义*c合计/(毛终值-1)",
        breakeven="净终值(c*)=1二分求解",
        yearly="买入记入场年/卖出记出场年,除以该年日均毛净值,243/该年交易日数年化",
    ),
    trials="2 strategies x 30 seeds x 4 costs parallel, no param search, formal pass=0",
    cold62_canonical=cold, w4_original=w4,
)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
