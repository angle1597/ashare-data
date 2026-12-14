#!/usr/bin/env python3
"""2511 门开低amt水下深度与后续收益奇偶: 2506水下深度分档后10/20日收益分布, 只描述.

策略同2492/2499/2506 open_low(原三因子冷门): elig(主板/逐日真实isST剔除/含退市,
traded,nhist>=120,bad60==0,r20/off60有限,raw close>=3,amt_raw>0)内 r20分位>0.6
且 off60分位<=0.2 的B池内 amt_raw分位<=0.2, 分位各半elig内重算; 大盘门above[s]
(全主板等权>MA20,门开817/1430)才开仓; 8槽各1/8持10日,信号s收盘->t=s+1开盘入
(可成交先过滤剔已持仓再rng((seed,t))抽),截尾累乘价P,成本卖出cap*=(1+r-cost),T+1.

本项唯一新增=水下深度分档的后续收益描述(0.5%主判, 三档成本并报):
策略曲线=30种子日净值逐日中位曲线(种子中位曲线, 同2506; 末日值=终值中位,
整条路径是合成曲线、非任一种子实际路径, 逐种子参照另报); 等权=同半单条曲线.
逐日深度 depth[t]=1-curve[t]/peak[t], peak[t]=max(1.0, curve[0..t])(含初始峰1.0,
只用t及以前信息, 分档无前视). 分档(预定义, 不扫不选): 0(depth==0, 在峰上)/
(0,5%]/(5,10%]/(10,15%]/>15%. 后续收益 fwd_h[t]=curve[t+h]/curve[t]-1, h=10/20
个交易日; t取净值期内且t+h不越期末者(尾部h日剔除, 合格日数1431-h).
每档报样本日数/占比/连续段数(同档相邻日合并计一段, 示聚集程度)/中位/均值/
胜率(fwd>0占比)/零收益占比(种子中位曲线平坦日多, 中位常恰为0, 须并看)/p10/p90,
另报全样本(无条件)同口径作锚.
重叠样本警告: 相邻t的fwd窗口重叠h-1日, 且深度档本身高度持续(深档集中于少数
长水下段), 样本日数远大于独立信息量; 只描述分布, 不作显著性检验、不立择时
规则、不扫阈值选档、不换分半、不升级; 正式过线=0(2492五线只称带选择偏差
注记, 滚动引2499不重跑). 验收assert: 奇1.8033/偶2.2007@0.5%(2492),
漏斗/等权/boot_p10同2492/2499/2506. 试验数: 1变体x2半x30种子+随机2半x30+
boot2x500, 3档成本并行, 深度分档5档x2期限为预定义描述格(非搜索);
参数搜索=0. sha256 assert. 纸面不动真钱.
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
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
nav_days = days[s0:e0+1]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} init_peak_date={days[s0-1]}")
log("TRIALS 1variant(open_low_2492)x2halvesx30seeds + rand_elig 2halvesx30seeds + boot2x500, 3costs_parallel; depth_grid=5predefined_binsx2horizons_descriptive_not_search; param_search=0 threshold_scan=0 bin_selection=0 split=code_last_digit_only; descriptive_only=1")
log("DEF strategy_curve=daily median across 30 seed NAVs (seed-median curve, 0.5% main); eqw=single same-half curve; ext=[1.0]+curve, init peak=1.0 at day before nav start")
log("DEF underwater episode: starts first day ext<running peak after peak day, ends at first day ext>=that peak (recovery day not underwater); unrecovered at end=censored; durations in trading days")
log("NOTE descriptive only, no rule/threshold/split change, no upgrade; open_low only with selection-bias note (2492); formal_pass=0")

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
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def half_mret(par):
    m = main & (parity == par)[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

def cand_lists(mask):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & exec_ok[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_segment(cands, Hd, a, b, nsim):
    """2499原样: entries a<=t<b open before close exits, curve a..b."""
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []; slot_all = []; open_all = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; slot_fac=[[] for _ in range(K)]
        for t in range(a, b+1):
            if t < b and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd; nent += 1
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    r_ = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r_-costs)
                    slot_fac[j].append(1+r_-COSTS[CI])
                    hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
        slot_all.append(slot_fac)
        open_all.append([float(P[b, hold[j]]/ent_adj[j]) if hold[j]>=0 else 1.0 for j in range(K)])
    return np.array(curves), np.array(ntrs), np.array(nents), slot_all, open_all

def weekly(curve, a, b):
    dts = pd.to_datetime(days[a:b+1]); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9
    return wr

def dist(vals):
    v = np.array([x for x in vals if x is not None], dtype=float)
    if len(v) == 0: return dict(n=0, med=None, p90=None, max=None, mean=None)
    return dict(n=int(len(v)), med=float(np.median(v)), p90=float(np.percentile(v, 90)),
                max=float(v.max()), mean=float(v.mean()))

BIN_LABELS = ["0", "0-5", "5-10", "10-15", ">15"]
BIN_EDGES = [0.0, 0.05, 0.10, 0.15]  # depth==0 / (0,.05] / (.05,.10] / (.10,.15] / >.15

def depth_series(curve):
    curve = np.asarray(curve, dtype=float)
    peak = np.maximum.accumulate(np.concatenate([[1.0], curve]))[1:]
    depth = 1.0 - curve/peak
    bi = np.where(depth <= 1e-12, 0,
          np.where(depth <= 0.05, 1,
          np.where(depth <= 0.10, 2,
          np.where(depth <= 0.15, 3, 4))))
    return depth, bi

def _stats(vals):
    v = np.asarray(vals, dtype=float)
    if len(v) == 0:
        return dict(n=0, med=None, mean=None, win=None, zero=None, p10=None, p90=None, min=None, max=None)
    return dict(n=int(len(v)), med=float(np.median(v)), mean=float(v.mean()),
                win=float((v > 0).mean()), zero=float((v == 0).mean()), p10=float(np.percentile(v, 10)),
                p90=float(np.percentile(v, 90)), min=float(v.min()), max=float(v.max()))

def _runs(mask):
    m = np.asarray(mask, dtype=bool)
    return int((m & ~np.concatenate([[False], m[:-1]])).sum()) if len(m) else 0

def depth_fwd(curve, h):
    """深度分档后h日收益分布. 返回dict; 校验分档日数合计=合格日数."""
    curve = np.asarray(curve, dtype=float)
    depth, bi = depth_series(curve)
    fwd = curve[h:]/curve[:-h] - 1.0          # t=0..len-h-1
    bi_e, dep_e = bi[:len(fwd)], depth[:len(fwd)]
    bins = []
    for b in range(5):
        m = bi_e == b
        st = _stats(fwd[m])
        st.update(bin=BIN_LABELS[b], share=float(m.mean()), runs=_runs(m),
                  depth_med=float(np.median(dep_e[m])) if m.any() else None,
                  depth_max=float(dep_e[m].max()) if m.any() else None)
        bins.append(st)
    assert sum(x["n"] for x in bins) == len(fwd), "bin n sum != eligible"
    unc = _stats(fwd); unc.update(bin="ALL", share=1.0, runs=1,
                                  depth_med=float(np.median(dep_e)),
                                  depth_max=float(dep_e.max()))
    full_counts = [int((bi == b).sum()) for b in range(5)]
    assert sum(full_counts) == len(curve)
    return dict(horizon=h, eligible_days=int(len(fwd)), excluded_tail=int(h),
                ndays=int(len(curve)), terminal=float(curve[-1]),
                depth_max_full=float(depth.max()),
                bin_days_full=full_counts, unconditional=unc, bins=bins)

def _fmt_st(st):
    if st["n"] == 0: return f"n=0 share={st['share']:.4f} runs=0"
    return (f"n={st['n']} share={st['share']:.4f} runs={st['runs']} "
            f"med={st['med']:+.4f} mean={st['mean']:+.4f} win={st['win']:.4f} zero={st['zero']:.4f} "
            f"p10={st['p10']:+.4f} p90={st['p90']:+.4f} depth_med={st['depth_med']:.4f}")

def log_depth(tag, curve):
    out = {}
    for h in (10, 20):
        r = depth_fwd(curve, h); out[str(h)] = r
        log(f"DEPTH_FWD {tag} h={h} eligible={r['eligible_days']} excluded_tail={r['excluded_tail']} "
            f"bin_days_full1431={r['bin_days_full']} depth_max={r['depth_max_full']:.4f} "
            f"ALL {_fmt_st(r['unconditional'])}")
        for st in r["bins"]:
            log(f"DEPTH_FWD {tag} h={h} bin={st['bin']} {_fmt_st(st)}")
    return out

EXPECT = {"odd": dict(med=1.8033, eqw=1.3569, elig=1999421, cand=4368, trad=2940, boot_p10=1.4346),
          "even": dict(med=2.2007, eqw=1.3691, elig=1913930, cand=3954, trad=2822, boot_p10=1.6897)}
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL gate_above_s_days={gate_open}/{len(sig_days)} signal_window={days[sig_days[0]]}..{days[sig_days[-1]]}")
results = dict(task="2511 open_low underwater-depth bins vs forward 10/20d returns odd/even + same-half EQW, descriptive only, no timing rule, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          init_peak_date=days[s0-1],
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               definitions=dict(
                   strategy_curve="daily median across 30 seed NAVs (seed-median curve, 2506 caliber); last-day value equals median terminal by construction; path is synthetic, not any single seed",
                   eqw_curve="same-half equal-weight single curve, same depth caliber",
                   depth="depth[t]=1-curve[t]/peak[t], peak[t]=max(1.0,curve[0..t]); point-in-time binning, no lookahead",
                   bins="predefined: 0 (depth==0) / (0,5%] / (5,10%] / (10,15%] / >15%; not scanned, no bin selected",
                   forward="fwd_h[t]=curve[t+h]/curve[t]-1, h=10/20 trading days; t+h<=end, tail h days excluded; overlapping windows, descriptive only, no significance test, no timing rule"),
               trials="1variant(open_low) x2halves x30seeds + rand 2halves x30 + boot2x500, 3costs parallel; depth grid 5 predefined bins x2 horizons descriptive (not a search); param_search=0 threshold_scan=0 bin_selection=0 split=code_last_digit; descriptive only",
               halves={}, formal_pass=0)
years = list(range(2021, 2027))

for hname, par in [("odd", 1), ("even", 0)]:
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(off60, elig) <= 0.2) & (pct_within(amt_raw, elig) <= 0.2)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    exp = EXPECT[hname]
    assert (elig_sd, cand_sd, trad_sd) == (exp["elig"], exp["cand"], exp["trad"]), "2492 funnel mismatch STOP"

    hmret = half_mret(par)
    eqw_curve = np.cumprod(1+hmret[s0:e0+1])
    assert round(float(eqw_curve[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"

    cands = cand_lists(mask); rand_cands = cand_lists(elig)
    curves, ntrs, nents, slot_all, open_all = run_segment(cands, 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents, _, _ = run_segment(rand_cands, 10, s0, e0, nsim=30)

    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(nav_days) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    we = weekly(eqw_curve, s0, e0)
    wr_seeds = [weekly(rcurves[k, :, CI], s0, e0) for k in range(30)]
    t_eq, t_ra, t_0 = [], [], []
    for k in range(30):
        wk_ = weekly(curves[k, :, CI], s0, e0)
        t_eq.append(stats.ttest_rel(wk_, we).statistic)
        t_ra.append(stats.ttest_rel(wk_, wr_seeds[k]).statistic)
        t_0.append(stats.ttest_1samp(wk_, 0).statistic)
    by_cost = []
    for c, cost in enumerate(COSTS):
        cur = curves[:, :, c]; rcur = rcurves[:, :, c]
        ext_all = np.hstack([np.ones((30, 1)), cur])
        mdd_seeds = (ext_all/np.maximum.accumulate(ext_all, 1)-1).min(1)
        rec = dict(cost=cost, med=float(np.median(cur[:, -1])),
                   p10=float(np.percentile(cur[:, -1], 10)), p90=float(np.percentile(cur[:, -1], 90)),
                   mdd_seed_med=float(np.median(mdd_seeds)), mdd_worst=float(mdd_seeds.min()),
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years],
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_p10=float(np.percentile(rcur[:, -1], 10)),
                   rand_p90=float(np.percentile(rcur[:, -1], 90)),
                   med_curve_terminal=float(np.median(cur, axis=0)[-1]))
        rec["rand_inc"] = rec["med"] - rec["rand_med"]
        rec["diff_vs_eqw"] = rec["med"] - float(eqw_curve[-1])
        rec["ratio_vs_eqw"] = rec["med"] / float(eqw_curve[-1])
        by_cost.append(rec)
        log(f"FULL {hname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"med_curve_terminal={rec['med_curve_terminal']:.4f} "
            f"mdd_seed_med={rec['mdd_seed_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
            f" eqw={eqw_curve[-1]:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} trades_med={np.median(ntrs):g} "
            f"trades_range={ntrs.min()}..{ntrs.max()} rand_trades_med={np.median(rntrs):g}")
    log(f"FULL_WEEKLY {hname} nweeks={len(we)} wk_t_vs0_seed_med={np.median(t_0):.3f} "
        f"wk_t_vsEQW_seed_med={np.median(t_eq):.3f} wk_t_vsEQW_seed_p10={np.percentile(t_eq,10):.3f} "
        f"wk_t_vsEQW_seed_p90={np.percentile(t_eq,90):.3f} wk_t_vsRAND_seed_med={np.median(t_ra):.3f} "
        f"(ISO year-week, 2499 caliber)")
    assert round(by_cost[CI]["med"], 4) == exp["med"], "2492 repro mismatch STOP"
    log(f"REPRO_ASSERT {hname} full_med05={by_cost[CI]['med']:.4f} expect2492={exp['med']} OK")

    # bootstrap 五线复现 (2492原样, 只注记不重判升级)
    terms05 = curves[:, -1, CI]; midx = int(np.argsort(terms05)[len(terms05)//2])
    rngb = np.random.default_rng(20261211); slot_terms = []
    for j, fac in enumerate(slot_all[midx]):
        fac = np.array(fac)
        if len(fac) == 0: slot_terms.append(np.full(500, open_all[midx][j])); continue
        idxb = rngb.integers(0, len(fac), size=(500, len(fac)))
        slot_terms.append(np.prod(fac[idxb], axis=1)*open_all[midx][j])
    boot_p10 = float(np.percentile(np.mean(np.array(slot_terms), axis=0), 10))
    r05 = by_cost[CI]
    five = dict(med=r05["med"] > 1.44, seg=(r05["segs"][0] > 1 and r05["segs"][1] > 1),
                p10=r05["p10"] > 1, rand=r05["rand_inc"] > 0.2, boot=boot_p10 > 1)
    log(f"FIVE_REPRO {hname} med={r05['med']:.4f} seg={r05['segs'][0]:.4f}/{r05['segs'][1]:.4f} "
        f"p10={r05['p10']:.4f} rand_inc={r05['rand_inc']:+.4f} boot_p10={boot_p10:.4f} "
        f"expect2492={exp['boot_p10']} pass={int(sum(five.values()))}/5 (note only, formal_pass=0)")
    assert round(boot_p10, 4) == exp["boot_p10"] and sum(five.values()) == 5

    # 本项: 水下深度分档后10/20日收益 (0.5%主判; 三档中位曲线+等权同口径)
    depth_by_cost = {}
    for c, cost in enumerate(COSTS):
        med_curve = np.median(curves[:, :, c], axis=0)
        assert abs(float(med_curve[-1]) - by_cost[c]["med"]) < 1e-12
        depth_by_cost[str(cost)] = log_depth(f"{hname}_open_low_seedmed_cost{cost}", med_curve)
    depth_eqw = log_depth(f"{hname}_eqw", eqw_curve)
    # 对照差值 (描述): 策略-等权 同档同期限 中位/胜率差; 及策略档-策略无条件
    for h in (10, 20):
        for b in range(5):
            a = depth_by_cost[str(COSTS[CI])][str(h)]["bins"][b]
            e = depth_eqw[str(h)]["bins"][b]
            u = depth_by_cost[str(COSTS[CI])][str(h)]["unconditional"]
            if a["n"] and e["n"]:
                log(f"DEPTH_DIFF {hname} h={h} bin={a['bin']} med_minus_eqw={a['med']-e['med']:+.4f} "
                    f"win_minus_eqw={a['win']-e['win']:+.4f} med_minus_uncond={a['med']-u['med']:+.4f} "
                    f"(descriptive, overlapping, no test)")
    # 逐种子参照 (防中位曲线平滑误读): 深两档后10/20日中位收益的种子间中位
    perseed = {}
    for h in (10, 20):
        for b in (3, 4):
            meds, wins, ns = [], [], []
            for k in range(30):
                st = depth_fwd(curves[k, :, CI], h)["bins"][b]
                if st["n"]:
                    meds.append(st["med"]); wins.append(st["win"]); ns.append(st["n"])
            perseed[f"h{h}_bin{BIN_LABELS[b]}"] = dict(
                seeds_with_days=len(meds),
                med_of_seed_meds=float(np.median(meds)) if meds else None,
                med_of_seed_wins=float(np.median(wins)) if wins else None,
                med_n_days=float(np.median(ns)) if ns else None)
            log(f"DEPTH_PERSEED {hname} 0.5pct h={h} bin={BIN_LABELS[b]} seeds_with_days={len(meds)} "
                f"med_of_seed_meds={perseed[f'h{h}_bin{BIN_LABELS[b]}']['med_of_seed_meds']} "
                f"med_of_seed_wins={perseed[f'h{h}_bin{BIN_LABELS[b]}']['med_of_seed_wins']} "
                f"med_n_days={perseed[f'h{h}_bin{BIN_LABELS[b]}']['med_n_days']}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd, gate_open_days=gate_open,
                    signal_days=len(sig_days), tradable_stockdays=trad_sd),
        full=dict(seeds="0-29", by_cost=by_cost, trades_med=float(np.median(ntrs)),
                  trades_min=int(ntrs.min()), trades_max=int(ntrs.max()),
                  rand_trades_med=float(np.median(rntrs)), weekly_nweeks=int(len(we)),
                  wk_t_vs0_seed_med=float(np.median(t_0)),
                  wk_t_vsEQW_seed_med=float(np.median(t_eq)),
                  wk_t_vsEQW_seed_p10=float(np.percentile(t_eq, 10)),
                  wk_t_vsEQW_seed_p90=float(np.percentile(t_eq, 90)),
                  wk_t_vsRAND_seed_med=float(np.median(t_ra)), expect2492=exp["med"]),
        eqw_full=dict(terminal=float(eqw_curve[-1]), expect2492=exp["eqw"]),
        boot_p10=boot_p10, five_lines=five, five_pass=int(sum(five.values())), formal_pass=0,
        depth_fwd_open_low_seedmed_by_cost=depth_by_cost,
        depth_fwd_eqw=depth_eqw,
        depth_fwd_perseed_05=perseed)

log("NOTE descriptive only; no timing rule/threshold scan/bin selection/split change; overlapping samples; formal_pass=0; rolling OOS cited from 2499 not rerun")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
