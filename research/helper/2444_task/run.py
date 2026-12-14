#!/usr/bin/env python3
"""2444 冷门候选入场开盘跳空分档诊断（事前写定，只诊断不做过滤规则、不选档）。
跳空 gap = 入场日开盘 O[t]/信号日收盘 Cf[t-1]-1（入场时可知）。
候选池 = 大盘门 above[s] 开、冷门mask[s]、次日可成交(traded,O>0,gap<9.5%) 的候选股票日；
五档 = 该池 gap 的秩五分位（方法事前写定，全/奇/偶各宇宙池内分别排秩，
档1=最低跳空(低开最深)..档5=最高跳空，每档约20%）。注: gap恰为0者约两成,
纯切点分档会使中档退化(全池40/60分位切点夹住0质量),故用秩分档、并列(gap=0)
按(入场日,代码序)确定性拆入相邻档——档2/档3之差含并列拆分噪声,不可读作跳空效应,
报告须披露gap=0占比与各档gap实际范围。
每档: 候选事件数、单笔净收益(假想每候选都入场、持10日同引擎退出顺延、
净=r-成本,主报0.5%)均值/中位/胜率/log贡献(sum log(1+r-cost)占全池份额及均值)、
两段(入场年2021-23/2024-26)净均值; 只取该档候选喂同一8槽持10日引擎30种子终值/周t/两段。
单笔事件大量重叠(同日多候选、持有期重叠),非独立样本,只作边际分布诊断。
冷门62 canonical同2394: 8槽各1/8持10日,信号s收盘候选->t=s+1开盘入场,大盘门above[s],
候选先过滤次日开盘可成交再rng((seed,t))抽,30种子,截尾累乘价P,成本cap*=(1+r-cost)。
基线断言 0.5%终值中位 全2.8759/奇1.8033/偶2.2007 (2394)。
成本0.25/0.5/1%三档并行。数据 cache_full5_v2+bs_aligned_v2 sha256断言同2394,
净值2021-01-04..2026-11-30,主板含退市,逐日真实isST(point-in-time)。
试验数: 3宇宙x(基线+5档)x30种子x3成本并行 + 候选事件单笔统计; 参数搜索=0,不选档。
不报新过线: 分档只诊断边际是否集中在低开入场,不构成过滤规则,正式过线仍0。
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
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
BASE = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS 3univ x (baseline+5gap_bins) x30seeds x3costs_parallel + candidate_event_stats param_search=0 bin_selection=none")
log("NOTE gap=O[t]/Cf[t-1]-1 pool=gate_open_tradable_candidates quintiles_within_pool_per_universe diagnostic_only no_filter_rule formal_pass=0")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr, ec = eqw_curve(par)
    ext = np.concatenate([[1.0], ec])
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()), years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years=" +
        " ".join(f"{y}={ey[y]:.4f}" for y in ey))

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

def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; ntrs = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None and len(cands_[t]):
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
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), ntrs

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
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

def summarize(name, uname, curves, ntrs):
    """curves: (30, ndays, 3costs)"""
    out = {"costs": {}, "trades_med": float(np.median(ntrs)),
           "trades_min": int(min(ntrs)), "trades_max": int(max(ntrs))}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]))
        out["costs"][str(cost)] = rec
        log(f"{name} {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
            f"trades_med={out['trades_med']:.0f} trades_range={out['trades_min']}..{out['trades_max']}")
    return out

def event_return(t, i, Hd=10):
    """假想入场单笔毛收益: 同引擎退出(t+10收盘,跌停封死/停牌顺延,期末e0强制)。"""
    ent = P[t-1, i]*O[t, i]/Cf[t-1, i]
    x = t+Hd
    while x < e0 and not (traded[x, i] and not dnS[x, i]):
        x += 1
    x = min(x, e0)
    return P[x, i]/ent-1

results = dict(task="2444 冷门候选入场开盘跳空五档诊断(只诊断不选档)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], nweeks=len(GROUPS)),
               costs=list(COSTS),
               trials="3univ x (baseline+5bins) x30seeds x3costs parallel; candidate events; no param search",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）", univ={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    # 候选池(门开+可成交)逐入场日
    pool = {}   # t -> idx array
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & tradable_entry[t])[0]
        if len(idx): pool[t] = idx
    gaps_all = np.concatenate([open_gap[t, idx] for t, idx in pool.items()])
    cuts = np.quantile(gaps_all, [0.2, 0.4, 0.6, 0.8])
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"pool_events={len(gaps_all)} pool_entry_days={len(pool)} "
        f"gap_min={gaps_all.min():.4f} gap_med={np.median(gaps_all):.4f} gap_max={gaps_all.max():.4f} "
        f"cuts20/40/60/80=" + "/".join(f"{c:.4f}" for c in cuts))
    # 事件级: 秩五分位档(gap并列按(t,i)拆) + 单笔毛收益
    raw_ev = [(t, int(ii), float(open_gap[t, ii])) for t, idx in pool.items() for ii in idx]
    order = sorted(range(len(raw_ev)), key=lambda k: (raw_ev[k][2], raw_ev[k][0], raw_ev[k][1]))
    bin_of = {}
    for rank, k in enumerate(order):
        bin_of[(raw_ev[k][0], raw_ev[k][1])] = min(4, rank*5//len(raw_ev))
    n_zero = int(np.sum(gaps_all == 0)); n_neg = int(np.sum(gaps_all < 0)); n_pos = int(np.sum(gaps_all > 0))
    log(f"GAP_MASS {uname} gap<0 n={n_neg} share={n_neg/len(gaps_all):.4f} gap==0 n={n_zero} "
        f"share={n_zero/len(gaps_all):.4f} gap>0 n={n_pos} share={n_pos/len(gaps_all):.4f} "
        f"rank_quintile_tie_split=by_entry_day_then_code")
    ev = [(t, i, g, bin_of[(t, i)], float(event_return(t, i))) for t, i, g in raw_ev]
    ev_t = np.array([e[0] for e in ev]); ev_b = np.array([e[3] for e in ev])
    ev_g = np.array([e[2] for e in ev]); ev_r = np.array([e[4] for e in ev])
    ev_yr = yrs[ev_t]
    # 基线
    cands_base = [pool.get(t) for t in range(T)]
    curves, ntrs = run_cold(cands_base)
    base = summarize("BASE", uname, curves, ntrs)
    med05 = base["costs"]["0.005"]["med"]
    log(f"ASSERT_BASE {uname} med05={med05:.4f} expected={BASE[uname]:.4f}")
    assert abs(round(med05, 4) - BASE[uname]) < 0.00015, f"baseline mismatch {uname}"
    urec = dict(cuts=[float(c) for c in cuts], gap_zero_n=n_zero, gap_neg_n=n_neg, gap_pos_n=n_pos, pool_events=int(len(gaps_all)),
                pool_entry_days=len(pool), baseline=base, bins={})
    total_log05 = float(np.sum(np.log(np.maximum(1+ev_r-0.005, 1e-9))))
    log(f"POOL {uname} events={len(ev)} net05_mean={np.mean(ev_r-0.005):.4f} "
        f"net05_med={np.median(ev_r-0.005):.4f} win05={np.mean(ev_r-0.005>0):.4f} "
        f"sum_log05={total_log05:.4f} mean_log05={total_log05/len(ev):.5f}")
    for b in range(5):
        sel = ev_b == b
        r = ev_r[sel]; g = ev_g[sel]; yr = ev_yr[sel]
        net05 = r - 0.005
        slog = float(np.sum(np.log(np.maximum(1+net05, 1e-9))))
        seg_means = []
        for lo, hi in [(2021, 2023), (2024, 2026)]:
            ss = (yr >= lo) & (yr <= hi)
            seg_means.append(float(np.mean(net05[ss])) if ss.any() else float("nan"))
        yr_means = {str(y): (float(np.mean(net05[yr == y])) if (yr == y).any() else None)
                    for y in range(2021, 2027)}
        log(f"BIN_EVENT {uname} bin{b+1} n={int(sel.sum())} share={sel.mean():.4f} "
            f"gap_range={g.min():.4f}..{g.max():.4f} gap_mean={g.mean():.4f} gap_med={np.median(g):.4f} "
            f"net05_mean={net05.mean():.4f} net05_med={np.median(net05):.4f} "
            f"win05={np.mean(net05>0):.4f} sum_log05={slog:.4f} "
            f"log_share={slog/total_log05 if total_log05!=0 else float('nan'):.4f} "
            f"mean_log05={slog/len(r):.5f} "
            f"seg21-23_mean={seg_means[0]:.4f} seg24-26_mean={seg_means[1]:.4f} "
            f"n21-23={int(((yr>=2021)&(yr<=2023)).sum())} n24-26={int(((yr>=2024)&(yr<=2026)).sum())} "
            f"yr_mean=" + ",".join(f"{y}:{yr_means[str(y)]:.4f}" if yr_means[str(y)] is not None else f"{y}:NA"
                                   for y in range(2021, 2027)) +
            f" net025_mean={np.mean(r-0.0025):.4f} net1_mean={np.mean(r-0.01):.4f}")
        # 只取该档八槽
        cands_b = [None]*T
        for t, idx in pool.items():
            keep = np.array([ii for ii in idx if bin_of[(t, int(ii))] == b])
            if len(keep): cands_b[t] = keep
        ndays_b = sum(1 for c in cands_b if c is not None)
        curves_b, ntrs_b = run_cold(cands_b)
        rec_b = summarize(f"BIN{b+1}_ONLY", uname, curves_b, ntrs_b)
        urec["bins"][str(b+1)] = dict(
            n=int(sel.sum()), share=float(sel.mean()),
            gap_min=float(g.min()), gap_max=float(g.max()),
            gap_mean=float(g.mean()), gap_med=float(np.median(g)),
            net05_mean=float(net05.mean()), net05_med=float(np.median(net05)),
            win05=float(np.mean(net05 > 0)), sum_log05=slog,
            log_share=float(slog/total_log05) if total_log05 != 0 else None,
            mean_log05=float(slog/len(r)), seg_means=seg_means, yr_means=yr_means,
            entry_days_with_bin=int(ndays_b), only=rec_b)
    results["univ"][uname] = urec

log(f"EQW_REF full_terminal={EQW['full']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("VERDICT diagnostic_only no_bin_selected no_filter_rule formal_pass=0")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
