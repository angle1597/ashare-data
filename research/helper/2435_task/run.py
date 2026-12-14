#!/usr/bin/env python3
"""2435 成交额分层对W4中心格收益的影响 + 容量上限估算(单笔占当日成交额1%)。
定义事前写定(跑数前固定, 不选档不改规则):
 W4中心格同helper2397: t=en-1涨停(R>=9.5%,valid)且t-1未涨停、rp60[t]<=0.5、
 main/valid/非ST/Cf>=3、en开盘O/Cf[t] in [0.96,0.97]、en+1收盘卖顺延(缺失/跌停)、
 单票1万整手lot、同时1只、30种子rng(seed)抽1只。基线0.5%中位须=3.7996(assert)。
 分层变量: 信号股近20日日均成交额 amt20 = mean(amt[t-20:t]) 即信号日t之前20个面板交易日
 (不含涨停信号日t, PIT: en开盘前已知), amt为bs_aligned_v2的amt字段(元);
 仅计 finite & >0 & traded(C有限&V>0) 的日子, 分母=有效天数; 有效天数<10记缺失剔出分层(报计数)。
 五档: 事件池(全部W4信号事件)内 amt20 的 20/40/60/80 分位边, tier=digitize(<=边入低档)。
 每档: 事件数/信号日数、单笔净(毛-成本)均值/中位/胜率(0.5%主报,0.25/1%均值附)、
 只取该档信号同引擎30种子终值中位(p10/p90)/回撤/两段/逐年/周t(vs0,vsEQW)、事件层两段。
 容量: 每档 amt20中位x1%=单笔上限(元); 对应整手股数=floor(上限/(入场价中位*100))*100及实际金额;
 资金档=上限/1万倍数; 另报信号日(涨停日)amt中位、入场日amt中位、逐事件0.01*amt20/入场日amt中位。
 涨停日口径: 信号日为涨停日, 其成交额受封板/放量扭曲且非入场日可成交量, 故窗口剔除t;
 1%为对20日均额的乐观上限, 入场为en开盘竞价, 竞价量占比未核实, 全日额1%不等于竞价可成交。
随机对照: 基线同信号日历随机1只1000模拟(seed2392同2397)填P2表; 分档不做随机(只判别)。
不选档、不因某档更好就改规则; W4降级观察, 不称过线, 正式过线=0; 未分半。
试验数: (1基线+5档)x30种子 + 基线随机1000, 3档成本同交易集, 无参数搜索。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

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
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
T, N = C.shape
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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("DEF amt20=mean(amt[t-20:t]) t=en-1信号日(涨停日)之前20面板日, 有效日=finite&amt>0&traded, 分母=有效天数, 有效<10缺失; 五档=事件池amt20的20/40/60/80分位边")
log("TRIALS (1baseline+5tiers)x30seeds + baseline_random1000(seed2392) costs=3_same_trades param_search=0 tier_selection=0")
log("NOTE W4降级观察/纸面, 正式过线=0; 不选档不改规则; 未分半不称过线; 容量1%为乐观上限, 竞价量占比未核实")

m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_year = {y: float(np.prod(1+mret[[i for i in range(s0,e0+1) if yrs[i]==y][0]:
                                     [i for i in range(s0,e0+1) if yrs[i]==y][-1]+1]))
            for y in range(2021, 2027)}
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
    " ".join(f"{y}={eqw_year[y]:.4f}" for y in eqw_year))

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

# amt20[t,i]: t之前20日 [t-20,t) 有效均额; 累计和实现
amt_ok = traded & np.isfinite(AMT) & (AMT > 0)
amt_val = np.where(amt_ok, AMT, 0.0)
cs = np.vstack([np.zeros((1, N)), np.cumsum(amt_val, axis=0)])
cn = np.vstack([np.zeros((1, N)), np.cumsum(amt_ok.astype(float), axis=0)])
def amt20(t, i):
    lo = max(0, t-20); n = cn[t, i]-cn[lo, i]
    if n < 10: return np.nan, int(n)
    return (cs[t, i]-cs[lo, i])/n, int(n)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

preband = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand): preband[en] = cand
sig = {}
for en, cand in preband.items():
    op = O[en, cand]/Cf[en-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[en] = keep
log(f"FUNNEL preband_candidates={sum(len(v) for v in preband.values())} preband_days={len(preband)} "
    f"signals={sum(len(v) for v in sig.values())} signal_days={len(sig)}")

# 事件层 + amt20
events = []
for en in sorted(sig):
    for i in sig[en]:
        i = int(i)
        if not np.isfinite(O[en, i]): continue
        x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        a20, nvalid = amt20(en-1, i)
        events.append(dict(en=en, ex=x, i=i, yr=int(yrs[en]), r=float(C[x, i]/O[en, i]-1),
                           amt20=float(a20), nvalid=nvalid, entry_px=float(O[en, i]),
                           amt_sig=float(AMT[en-1, i]), amt_entry=float(AMT[en, i])))
ev_ok = [e for e in events if np.isfinite(e["amt20"])]
edges = np.percentile([e["amt20"] for e in ev_ok], [20, 40, 60, 80])
for e in ev_ok:
    e["tier"] = int(np.searchsorted(edges, e["amt20"], side="left"))  # <=边入低档
log(f"FUNNEL events={len(events)} amt20_ok={len(ev_ok)} amt20_missing={len(events)-len(ev_ok)} "
    f"nvalid_min={min(e['nvalid'] for e in events)} nvalid_med={np.median([e['nvalid'] for e in events]):.0f}")
log("EDGES yuan " + " ".join(f"p{p}={edges[k]:.0f}" for k, p in enumerate([20,40,60,80])) +
    " edges_wan=" + ",".join(f"{v/1e4:.1f}" for v in edges))

def run_basket_actual(sig_, seeds=range(30)):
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

def run_random1000(pool, S=NSIM, seed=2392):
    rng = np.random.default_rng(seed)
    pool_fin = {en: pool[en][np.isfinite(O[en, pool[en]])] for en in pool}
    free = np.full(S, s0, dtype=int); cap = np.ones((S, len(COSTS)))
    ntr = np.zeros(S, dtype=int); year_log = np.zeros((S, 6, len(COSTS)))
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
        free[sub[valid_ex]] = exs[valid_ex]+1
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

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
W_EQW = weekly(eqw[None, :])[0]
def tstat_rows(w):
    return w.mean(1)/(w.std(1, ddof=1)/np.sqrt(w.shape[1]))

def seg_year_trades(runs, cost):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

def summarize(name, sig_, ev_list, with_random=False):
    runs = run_basket_actual(sig_)
    ntr_med = float(np.median([len(r["trades"]) for r in runs]))
    ev_r = np.array([e["r"] for e in ev_list]); ev_yr = np.array([e["yr"] for e in ev_list])
    out = dict(signals=int(sum(len(v) for v in sig_.values())), signal_days=len(sig_),
               actual_trades_med=ntr_med,
               event=dict(n=int(len(ev_r)),
                          gross_mean=float(ev_r.mean()) if len(ev_r) else None,
                          gross_med=float(np.median(ev_r)) if len(ev_r) else None,
                          win_gross=float((ev_r > 0).mean()) if len(ev_r) else None,
                          net_mean={str(float(c)): float(ev_r.mean()-c) for c in COSTS},
                          net_med_05pct=float(np.median(ev_r-0.005)) if len(ev_r) else None,
                          win_net_05pct=float((ev_r-0.005 > 0).mean()) if len(ev_r) else None,
                          seg_n=[int(((ev_yr>=2021)&(ev_yr<=2023)).sum()),
                                 int(((ev_yr>=2024)&(ev_yr<=2026)).sum())],
                          seg_net_mean_05pct=[
                              float(ev_r[(ev_yr>=2021)&(ev_yr<=2023)].mean()-0.005) if ((ev_yr>=2021)&(ev_yr<=2023)).any() else None,
                              float(ev_r[(ev_yr>=2024)&(ev_yr<=2026)].mean()-0.005) if ((ev_yr>=2024)&(ev_yr<=2026)).any() else None],
                          by_year_n={str(y): int((ev_yr==y).sum()) for y in range(2021,2027)}),
               costs={})
    log(f"FUNNEL {name} signals={out['signals']} signal_days={out['signal_days']} "
        f"actual_trades_med={ntr_med:.0f} events={len(ev_r)}")
    if len(ev_r):
        log(f"EVENT {name} n={len(ev_r)} gross_mean={ev_r.mean():+.4f} gross_med={np.median(ev_r):+.4f} "
            f"win_gross={(ev_r>0).mean():.4f} net_mean_0.25pct={ev_r.mean()-0.0025:+.4f} "
            f"net_mean_0.5pct={ev_r.mean()-0.005:+.4f} net_med_05pct={np.median(ev_r-0.005):+.4f} "
            f"win_net_05pct={(ev_r-0.005>0).mean():.4f} net_mean_1pct={ev_r.mean()-0.01:+.4f} "
            f"seg_n={out['event']['seg_n'][0]}/{out['event']['seg_n'][1]} "
            f"seg_net_mean_05pct={out["event"]["seg_net_mean_05pct"][0]:+.4f}/{out["event"]["seg_net_mean_05pct"][1]:+.4f} "
            f"by_year_n=" + ",".join(f"{y}:{int((ev_yr==y).sum())}" for y in range(2021,2027)))
    rcurves = rterm = rntr = ryear_log = None
    if with_random:
        pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig_}
        rcurves, rterm, rntr, ryear_log = run_random1000(pool, seed=2392)
        out["rand_trades_med"] = float(np.median(rntr))
        out["rand_pool_med"] = float(np.median([len(v) for v in pool.values()]))
        log(f"RANDPOOL {name} pool_med={out['rand_pool_med']:.0f} rand1000_trades_med={out['rand_trades_med']:.0f}")
    for ci, cost in enumerate(COSTS):
        cur = basket_curves(runs, float(cost)); fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = tstat_rows(w); te = tstat_rows(w-W_EQW[None, :])
        segs, yrs_out = seg_year_trades(runs, float(cost))
        med = float(np.median(fin))
        rec = dict(med=med, p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                   diff_vs_eqw=float(med-eqw[-1]), ratio_vs_eqw=float(med/eqw[-1]))
        if with_random:
            rc = rcurves[:, :, ci]; rfin = rterm[:, ci]
            rext = np.hstack([np.ones((len(rc), 1)), rc])
            rmdd = (rext/np.maximum.accumulate(rext, 1)-1).min(1)
            wr = weekly(rc)
            ac = w-w.mean(1, keepdims=True); rcc = wr-wr.mean(1, keepdims=True)
            cov = ac@rcc.T/(w.shape[1]-1)
            var_d = w.var(1, ddof=1)[:, None]+wr.var(1, ddof=1)[None, :]-2*cov
            t_pairs = (w.mean(1)[:, None]-wr.mean(1)[None, :])/(np.sqrt(np.maximum(var_d, 1e-18))/np.sqrt(w.shape[1]))
            yl = ryear_log[:, :, ci]
            rec.update(rand_p5=float(np.percentile(rfin, 5)), rand_p50=float(np.percentile(rfin, 50)),
                       rand_p95=float(np.percentile(rfin, 95)), rand_max=float(rfin.max()),
                       rand_mdd_med=float(np.median(rmdd)),
                       rand_segs=[float(np.median(np.exp(yl[:, :3].sum(1)))),
                                  float(np.median(np.exp(yl[:, 3:].sum(1))))],
                       actual_med_percentile=float((rfin < med).mean()*100),
                       rand_ge_actual_share_pct=float((rfin >= med).mean()*100),
                       wk_t_vsRAND_med=float(np.median(t_pairs)),
                       wk_t_vsRAND_p10=float(np.percentile(t_pairs, 10)),
                       wk_t_vsRAND_p90=float(np.percentile(t_pairs, 90)))
        out["costs"][str(float(cost))] = rec
        log(f"{name} cost={float(cost)} actual_med={med:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
        if with_random:
            log(f"{name}_RAND1000 cost={float(cost)} p5={rec['rand_p5']:.4f} p50={rec['rand_p50']:.4f} "
                f"p95={rec['rand_p95']:.4f} max={rec['rand_max']:.4f} mdd_med={rec['rand_mdd_med']:.4f} "
                f"seg21-23={rec['rand_segs'][0]:.4f} seg24-26={rec['rand_segs'][1]:.4f} "
                f"percentile={rec['actual_med_percentile']:.2f} rand_ge_pct={rec['rand_ge_actual_share_pct']:.2f} "
                f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} p10={rec['wk_t_vsRAND_p10']:.3f} p90={rec['wk_t_vsRAND_p90']:.3f}")
    return out

results = dict(task="2435 成交额分层(amt20五档)对W4中心格 + 容量1%上限 (不选档, W4降级观察, 正式过线=0, 未分半)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=[float(c) for c in COSTS],
               trials="(1 baseline + 5 tiers) x 30 seeds + baseline random1000; 3 costs same trades; no param search; no tier selection",
               edges_yuan=[float(v) for v in edges],
               eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd,
                        years={str(y): eqw_year[y] for y in eqw_year}),
               nweeks=len(GROUPS), rolling_oos="未核实（本项未做）", tiers={})

results["baseline"] = summarize("baseline", sig, events, with_random=True)
base_med = results["baseline"]["costs"]["0.005"]["med"]
log(f"CHECK baseline_med_0.5pct={base_med:.4f} (2397:3.7996)")
assert round(base_med, 4) == 3.7996, base_med

for tier in range(5):
    ev_t = [e for e in ev_ok if e["tier"] == tier]
    sig_t = {}
    for e in ev_t: sig_t.setdefault(e["en"], []).append(e["i"])
    sig_t = {en: np.array(sorted(set(v))) for en, v in sig_t.items()}
    name = f"tier{tier+1}"
    out = summarize(name, sig_t, ev_t, with_random=False)
    a20 = np.array([e["amt20"] for e in ev_t])
    px_med = float(np.median([e["entry_px"] for e in ev_t]))
    amt20_med = float(np.median(a20)); cap1 = amt20_med*0.01
    shares = int(cap1//(px_med*100))*100
    ratio_entry = np.array([0.01*e["amt20"]/e["amt_entry"] for e in ev_t
                            if np.isfinite(e["amt_entry"]) and e["amt_entry"] > 0])
    cap = dict(amt20_med_yuan=amt20_med, amt20_p10_yuan=float(np.percentile(a20, 10)),
               amt20_p90_yuan=float(np.percentile(a20, 90)),
               amt20_min_yuan=float(a20.min()), amt20_max_yuan=float(a20.max()),
               cap1pct_yuan=cap1, entry_px_med=px_med, lot_shares=shares,
               lot_amount_yuan=float(shares*px_med), cap_vs_1wan=cap1/10000,
               amt_sig_med_yuan=float(np.nanmedian([e["amt_sig"] for e in ev_t])),
               amt_entry_med_yuan=float(np.nanmedian([e["amt_entry"] for e in ev_t])),
               cap_ratio_entry_amt_med=float(np.median(ratio_entry)) if len(ratio_entry) else None,
               nvalid_med=float(np.median([e["nvalid"] for e in ev_t])))
    out["capacity"] = cap
    results["tiers"][name] = out
    log(f"CAP {name} amt20_med_wan={amt20_med/1e4:.1f} amt20_p10_wan={cap['amt20_p10_yuan']/1e4:.1f} "
        f"amt20_p90_wan={cap['amt20_p90_yuan']/1e4:.1f} amt20_range_wan={cap['amt20_min_yuan']/1e4:.1f}-{cap['amt20_max_yuan']/1e4:.1f} "
        f"cap1pct_wan={cap1/1e4:.2f} cap_vs_1wan={cap['cap_vs_1wan']:.2f}x entry_px_med={px_med:.2f} "
        f"lot_shares={shares} lot_amount_wan={cap['lot_amount_yuan']/1e4:.2f} "
        f"amt_sig_med_wan={cap['amt_sig_med_yuan']/1e4:.1f} amt_entry_med_wan={cap['amt_entry_med_yuan']/1e4:.1f} "
        f"cap_ratio_entry_amt_med={cap['cap_ratio_entry_amt_med']:.4f} nvalid_med={cap['nvalid_med']:.0f}")

log("ROLLING_OOS 未核实（本项未做滚动选参） SPLIT_HALF 未做")
tm = [results["tiers"][f"tier{k+1}"]["costs"]["0.005"]["med"] for k in range(5)]
tn = [results["tiers"][f"tier{k+1}"]["event"]["net_mean"]["0.005"] for k in range(5)]
log("CONCLUSION_INPUT baseline_med_0.5pct=%.4f tier_med_0.5pct=%s tier_event_net_mean_0.5pct=%s" % (
    base_med, ",".join(f"{v:.4f}" for v in tm), ",".join(f"{v:+.4f}" for v in tn)))
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
