#!/usr/bin/env python3
"""2515 确定性冷门袖(det单袖)水下持续期奇偶: 2506口径水下/恢复时长与open_low及等权对照, 只描述.

det=2504确定性冷门袖: 与open_low同一候选池(2504已assert两掩码全面板恒等, 本项同cands构造),
唯一差别选票=amt_raw[s]升序(同值代码序)单路径; open_low=rng((seed,t))随机抽30种子,
曲线=30种子日净值逐日中位曲线(合成路径, 非任一种子实际路径, 2506口径).
候选: elig(主板/逐日真实isST剔除/含退市,traded,nhist>=120,bad60==0,r20/off60有限,
raw close>=3,amt_raw>0,分位各半elig内重算)内 r20分位>0.6且off60分位<=0.2的B池内
amt_raw分位<=0.2; 大盘门above[s](全主板等权>MA20,门开817/1430)才开仓; 8槽各1/8持10日,
信号s收盘->t=s+1开盘入(可成交先过滤剔已持仓),t+10收盘卖跌停/停牌顺延,截尾累乘价P,
成本卖出cap*=(1+r-cost)三档0.25/0.5/1%(0.5%主判),T+1可执行.
水下期(2506原样): ext=[1.0]+日净值(初始峰1.0,日期标2020-12-31), 一段自峰后首个<峰日
起至首个>=该峰日(恢复日不算水下)止, 期末未恢复标censored右删失; 时长交易日:
below_days/peak_to_trough/trough_to_recovery/peak_to_recovery=below_days+1(已恢复),
depth=谷/峰-1. 分布分已恢复/含删失两口径; det vs open_low种子中位 vs同半等权三方对照,
另报open逐种子参照. 只描述: 不立规则、不扫阈值、不换分半、不选档、不升级; 同一赌注
不可互作独立确认(2504), 正式过线=0. 验收assert: det@0.5%奇1.8854(512笔)/偶2.2684
(495笔)(2504), open奇1.8033/偶2.2007(2492), 漏斗/等权/boot_p10同2506; 滚动引2499/2504
不重跑. 试验数: det1+open30+随机30 (x2半) +boot2x500, 3档并行; 参数搜索=0. 纸面不动真钱.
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
log("TRIALS det1path+open30seeds+rand_elig30seeds x2halves + boot2x500, 3costs_parallel; param_search=0 threshold_scan=0 selection=0 split=code_last_digit_only; descriptive_only=1")
log("DEF det_curve=single amt_raw-ascending path (2504); open_curve=daily median across 30 seed NAVs (synthetic); eqw=single same-half curve; ext=[1.0]+curve, init peak=1.0 at day before nav start")
log("DEF underwater episode: starts first day ext<running peak after peak day, ends at first day ext>=that peak (recovery day not underwater); unrecovered at end=censored; durations in trading days")
log("NOTE descriptive only, no rule/threshold/split change, no upgrade; det/open same candidate pool=same bet (2504), neither confirms the other; selection-bias note (2492); formal_pass=0")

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

def run_segment(cands, Hd, a, b, nsim, mode="rand"):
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
                        if mode == "det":
                            cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                        else:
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

def underwater(curve):
    """curve: nav_days长度日净值. ext含初始1.0. 返回段列表与汇总."""
    ext = np.concatenate([[1.0], np.asarray(curve, dtype=float)])
    ext_days = [days[s0-1]] + nav_days
    peak_i, peak_v = 0, ext[0]; ep = None; eps = []
    for i in range(1, len(ext)):
        if ep is None:
            if ext[i] >= peak_v:
                peak_i, peak_v = i, ext[i]
            else:
                ep = dict(peak_i=peak_i, peak_v=float(peak_v), start_i=i,
                          trough_i=i, trough_v=float(ext[i]))
        else:
            if ext[i] < ep["trough_v"]:
                ep["trough_i"], ep["trough_v"] = i, float(ext[i])
            if ext[i] >= ep["peak_v"]:
                ep["recovery_i"] = i; ep["censored"] = False; eps.append(ep); ep = None
                peak_i, peak_v = i, ext[i]
    if ep is not None:
        ep["recovery_i"] = None; ep["censored"] = True; eps.append(ep)
    out = []
    for e in eps:
        rec = e["recovery_i"]
        last_below = (rec - 1) if rec is not None else len(ext) - 1
        out.append(dict(
            peak_date=ext_days[e["peak_i"]], peak_val=e["peak_v"],
            start_date=ext_days[e["start_i"]],
            trough_date=ext_days[e["trough_i"]], trough_val=e["trough_v"],
            recovery_date=(ext_days[rec] if rec is not None else None),
            censored=bool(e["censored"]),
            below_days=int(last_below - e["peak_i"]),
            peak_to_trough=int(e["trough_i"] - e["peak_i"]),
            trough_to_recovery=(int(rec - e["trough_i"]) if rec is not None else None),
            peak_to_recovery=(int(rec - e["peak_i"]) if rec is not None else None),
            depth=float(e["trough_v"]/e["peak_v"] - 1)))
    # 校验: 水下天数合计 = ext[1:]<运行峰 的日数; 最深段depth=曲线最大回撤
    run_peak = np.maximum.accumulate(ext)
    below_total = int((ext[1:] < run_peak[1:]).sum())
    assert sum(e["below_days"] for e in out) == below_total, "below_days sum mismatch"
    mdd = float((ext/run_peak - 1).min())
    if out:
        assert abs(min(e["depth"] for e in out) - mdd) < 1e-12, "deepest != mdd"
    rec_eps = [e for e in out if not e["censored"]]
    summ = dict(
        terminal=float(curve[-1]), mdd=mdd, n_episodes=len(out),
        n_recovered=len(rec_eps), n_censored=len(out)-len(rec_eps),
        below_days_total=below_total, ndays=len(curve),
        underwater_share=below_total/len(curve),
        dist_below_recovered=dist([e["below_days"] for e in rec_eps]),
        dist_below_all=dist([e["below_days"] for e in out]),
        dist_peak_to_trough_recovered=dist([e["peak_to_trough"] for e in rec_eps]),
        dist_trough_to_recovery=dist([e["trough_to_recovery"] for e in rec_eps]),
        dist_peak_to_recovery=dist([e["peak_to_recovery"] for e in rec_eps]),
        dist_depth_recovered=dist([e["depth"] for e in rec_eps]),
        dist_depth_all=dist([e["depth"] for e in out]),
        deepest=min(out, key=lambda e: e["depth"]) if out else None,
        longest_recovered=(max(rec_eps, key=lambda e: e["below_days"]) if rec_eps else None),
        longest_all=(max(out, key=lambda e: e["below_days"]) if out else None),
        episodes=out)
    # 逐年水下天数占比
    below_mask = ext[1:] < run_peak[1:]
    summ["yearly_underwater"] = {
        str(y): dict(below_days=int(below_mask[[i for i, dd in enumerate(nav_days) if int(dd[:4]) == y]].sum()),
                     ndays=int(sum(1 for dd in nav_days if int(dd[:4]) == y)))
        for y in range(2021, 2027)}
    for y, v in summ["yearly_underwater"].items():
        v["share"] = v["below_days"]/v["ndays"]
    return summ

def fmt_dist(dd, dec=1):
    if dd["n"] == 0: return "n=0"
    return (f"n={dd['n']} med={dd['med']:.{dec}f} p90={dd['p90']:.{dec}f} "
            f"max={dd['max']:.{dec}f} mean={dd['mean']:.{dec}f}")

def fmt_ep(e):
    if e is None: return "none"
    return (f"peak={e['peak_date']}({e['peak_val']:.4f}) start={e['start_date']} "
            f"trough={e['trough_date']}({e['trough_val']:.4f}) depth={e['depth']:.4f} "
            f"recovery={e['recovery_date']} censored={e['censored']} "
            f"below_days={e['below_days']} peak_to_trough={e['peak_to_trough']} "
            f"trough_to_recovery={e['trough_to_recovery']} peak_to_recovery={e['peak_to_recovery']}")

def log_uw(tag, u):
    log(f"UW {tag} terminal={u['terminal']:.4f} mdd={u['mdd']:.4f} episodes={u['n_episodes']} "
        f"recovered={u['n_recovered']} censored={u['n_censored']} "
        f"below_days_total={u['below_days_total']}/{u['ndays']} underwater_share={u['underwater_share']:.4f}")
    log(f"UW_DIST {tag} below_days_recovered {fmt_dist(u['dist_below_recovered'])} | "
        f"below_days_all_incl_censored {fmt_dist(u['dist_below_all'])}")
    log(f"UW_DIST {tag} peak_to_trough_recovered {fmt_dist(u['dist_peak_to_trough_recovered'])} | "
        f"trough_to_recovery {fmt_dist(u['dist_trough_to_recovery'])} | "
        f"peak_to_recovery {fmt_dist(u['dist_peak_to_recovery'])}")
    log(f"UW_DIST {tag} depth_recovered {fmt_dist(u['dist_depth_recovered'],4)} | "
        f"depth_all {fmt_dist(u['dist_depth_all'],4)}")
    log(f"UW_DEEPEST {tag} {fmt_ep(u['deepest'])}")
    log(f"UW_LONGEST_RECOVERED {tag} {fmt_ep(u['longest_recovered'])}")
    log(f"UW_LONGEST_ALL {tag} {fmt_ep(u['longest_all'])}")
    log(f"UW_YEARLY {tag} " + " ".join(
        f"{y}:{v['below_days']}/{v['ndays']}={v['share']:.3f}"
        for y, v in u["yearly_underwater"].items()))
    for k, e in enumerate(u["episodes"]):
        log(f"UW_EP {tag} #{k+1} {fmt_ep(e)}")

EXPECT = {"odd": dict(med=1.8033, det=1.8854, det_trades=512, eqw=1.3569, elig=1999421, cand=4368, trad=2940, boot_p10=1.4346),
          "even": dict(med=2.2007, det=2.2684, det_trades=495, eqw=1.3691, elig=1913930, cand=3954, trad=2822, boot_p10=1.6897)}
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL gate_above_s_days={gate_open}/{len(sig_days)} signal_window={days[sig_days[0]]}..{days[sig_days[-1]]}")
results = dict(task="2515 deterministic cold sleeve (det single path) underwater duration odd/even, 2506 caliber, vs open_low seed-median curve and same-half EQW, descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          init_peak_date=days[s0-1],
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               definitions=dict(
                   det_curve="single deterministic path, amt_raw ascending selection on same candidate pool as open_low (2504 mask-identical)",
                   open_curve="daily median across 30 seed NAVs (seed-median curve); last-day value equals median terminal by construction; path is synthetic, not any single seed",
                   eqw_curve="same-half equal-weight single curve, same underwater caliber",
                   underwater="ext=[1.0]+curve; episode from first day below running peak to first day >= that peak (recovery day not underwater); unrecovered at end censored",
                   durations="trading days: below_days, peak_to_trough, trough_to_recovery, peak_to_recovery=below_days+1 (recovered only)"),
               trials="det1path+open30seeds+rand30seeds x2halves + boot2x500, 3costs parallel; param_search=0 threshold_scan=0 selection=0 split=code_last_digit; descriptive only",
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
    dcurves, dntrs, dnents, _, _ = run_segment(cands, 10, s0, e0, nsim=1, mode="det")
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


    # det单路径全期统计 (2504口径, P2表)
    det_by_cost = []
    for c, cost in enumerate(COSTS):
        cur = dcurves[:, :, c]; rcur = rcurves[:, :, c]
        ext_d = np.hstack([np.ones((1, 1)), cur])
        mdd_d = (ext_d/np.maximum.accumulate(ext_d, 1)-1).min(1)
        rec = dict(cost=cost, terminal=float(cur[0, -1]),
                   mdd=float(mdd_d[0]),
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years],
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_p10=float(np.percentile(rcur[:, -1], 10)),
                   rand_p90=float(np.percentile(rcur[:, -1], 90)))
        rec["rand_inc"] = rec["terminal"] - rec["rand_med"]
        rec["diff_vs_eqw"] = rec["terminal"] - float(eqw_curve[-1])
        rec["ratio_vs_eqw"] = rec["terminal"] / float(eqw_curve[-1])
        det_by_cost.append(rec)
        log(f"FULL_DET {hname} cost={cost} terminal={rec['terminal']:.4f} mdd={rec['mdd']:.4f} "
            f"seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
            f" eqw={eqw_curve[-1]:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_inc={rec['rand_inc']:+.4f} trades={int(dntrs[0])} entries={int(dnents[0])}")
    wk_det = weekly(dcurves[0, :, CI], s0, e0)
    wr_med_curve = np.median(rcurves[:, :, CI], axis=0)
    det_wk = dict(nweeks=int(len(wk_det)),
                  wk_t_vs0=float(stats.ttest_1samp(wk_det, 0).statistic),
                  wk_t_vsEQW=float(stats.ttest_rel(wk_det, we).statistic),
                  wk_t_vsRANDmedcurve=float(stats.ttest_rel(wk_det, weekly(wr_med_curve, s0, e0)).statistic),
                  frac_open_seeds_below_det=float((curves[:, -1, CI] < dcurves[0, -1, CI]).mean()))
    log(f"FULL_WEEKLY_DET {hname} nweeks={det_wk['nweeks']} wk_t_vs0={det_wk['wk_t_vs0']:.3f} "
        f"wk_t_vsEQW={det_wk['wk_t_vsEQW']:.3f} wk_t_vsRANDmedcurve={det_wk['wk_t_vsRANDmedcurve']:.3f} "
        f"frac_open_seeds_below_det={det_wk['frac_open_seeds_below_det']:.4f}")
    assert round(det_by_cost[CI]["terminal"], 4) == exp["det"], "2504 det repro mismatch STOP"
    assert int(dntrs[0]) == exp["det_trades"], "2504 det trades mismatch STOP"
    log(f"REPRO_ASSERT_DET {hname} det05={det_by_cost[CI]['terminal']:.4f} expect2504={exp['det']} trades={int(dntrs[0])} OK")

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

    # 本项: 水下/恢复时长 (0.5%主判; 三档中位曲线附报)
    uw_by_cost = {}
    for c, cost in enumerate(COSTS):
        med_curve = np.median(curves[:, :, c], axis=0)
        uw_by_cost[str(cost)] = underwater(med_curve)
    uw = uw_by_cost[str(COSTS[CI])]
    uw_eqw = underwater(eqw_curve)
    uw_det_by_cost = {str(cost): underwater(dcurves[0, :, c]) for c, cost in enumerate(COSTS)}
    uw_det = uw_det_by_cost[str(COSTS[CI])]
    log_uw(f"{hname}_det_0.5pct", uw_det)
    log_uw(f"{hname}_open_low_seedmed_0.5pct", uw)
    log_uw(f"{hname}_eqw", uw_eqw)
    for c, cost in enumerate(COSTS):
        if c == CI: continue
        u = uw_det_by_cost[str(cost)]
        log(f"UW_COST_DET {hname} cost={cost} terminal={u['terminal']:.4f} mdd={u['mdd']:.4f} "
            f"episodes={u['n_episodes']} recovered={u['n_recovered']} censored={u['n_censored']} "
            f"below_share={u['underwater_share']:.4f} below_rec_med={u['dist_below_recovered']['med']} "
            f"below_rec_p90={u['dist_below_recovered']['p90']} below_rec_max={u['dist_below_recovered']['max']} "
            f"deepest_depth={u['deepest']['depth']:.4f} deepest_peak={u['deepest']['peak_date']} "
            f"deepest_trough={u['deepest']['trough_date']} deepest_recovery={u['deepest']['recovery_date']}")
    for c, cost in enumerate(COSTS):
        if c == CI: continue
        u = uw_by_cost[str(cost)]
        log(f"UW_COST {hname} cost={cost} terminal_medcurve={u['terminal']:.4f} mdd={u['mdd']:.4f} "
            f"episodes={u['n_episodes']} recovered={u['n_recovered']} censored={u['n_censored']} "
            f"below_share={u['underwater_share']:.4f} below_rec_med={u['dist_below_recovered']['med']} "
            f"below_rec_p90={u['dist_below_recovered']['p90']} below_rec_max={u['dist_below_recovered']['max']} "
            f"deepest_depth={u['deepest']['depth']:.4f} deepest_peak={u['deepest']['peak_date']} "
            f"deepest_trough={u['deepest']['trough_date']} deepest_recovery={u['deepest']['recovery_date']}")
    # 对照差值 (描述)
    log(f"UW_DIFF {hname} open_low_minus_eqw episodes={uw['n_episodes']-uw_eqw['n_episodes']:+d} "
        f"below_share={uw['underwater_share']-uw_eqw['underwater_share']:+.4f} "
        f"below_rec_med={uw['dist_below_recovered']['med']-uw_eqw['dist_below_recovered']['med']:+.1f} "
        f"below_rec_p90={uw['dist_below_recovered']['p90']-uw_eqw['dist_below_recovered']['p90']:+.1f} "
        f"below_rec_max={uw['dist_below_recovered']['max']-uw_eqw['dist_below_recovered']['max']:+.1f} "
        f"trough_to_rec_med={uw['dist_trough_to_recovery']['med']-uw_eqw['dist_trough_to_recovery']['med']:+.1f} "
        f"mdd={uw['mdd']-uw_eqw['mdd']:+.4f} (descriptive, no test)")
    for nm, base in (("eqw", uw_eqw), ("open_low_seedmed", uw)):
        log(f"UW_DIFF_DET {hname} det_minus_{nm} episodes={uw_det['n_episodes']-base['n_episodes']:+d} "
            f"below_share={uw_det['underwater_share']-base['underwater_share']:+.4f} "
            f"below_rec_med={uw_det['dist_below_recovered']['med']-base['dist_below_recovered']['med']:+.1f} "
            f"below_rec_p90={uw_det['dist_below_recovered']['p90']-base['dist_below_recovered']['p90']:+.1f} "
            f"below_rec_max={uw_det['dist_below_recovered']['max']-base['dist_below_recovered']['max']:+.1f} "
            f"trough_to_rec_med={uw_det['dist_trough_to_recovery']['med']-base['dist_trough_to_recovery']['med']:+.1f} "
            f"mdd={uw_det['mdd']-base['mdd']:+.4f} (descriptive, no test)")
    # 逐种子参照 (平滑效应)
    seed_longest, seed_mdd, seed_share, seed_nep = [], [], [], []
    for k in range(30):
        u = underwater(curves[k, :, CI])
        seed_longest.append(u["longest_all"]["below_days"] if u["longest_all"] else 0)
        seed_mdd.append(u["mdd"]); seed_share.append(u["underwater_share"]); seed_nep.append(u["n_episodes"])
    log(f"UW_PERSEED {hname} 0.5pct longest_below_days med={np.median(seed_longest):.1f} "
        f"p10={np.percentile(seed_longest,10):.1f} p90={np.percentile(seed_longest,90):.1f} "
        f"mdd med={np.median(seed_mdd):.4f} underwater_share med={np.median(seed_share):.4f} "
        f"episodes med={np.median(seed_nep):.1f} (vs seed-median curve episodes={uw['n_episodes']} "
        f"longest_all={uw['longest_all']['below_days']} mdd={uw['mdd']:.4f} share={uw['underwater_share']:.4f})")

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
        det_full=dict(by_cost=det_by_cost, trades=int(dntrs[0]), entries=int(dnents[0]),
                      weekly=det_wk, expect2504=exp["det"]),
        underwater_det_by_cost=uw_det_by_cost,
        underwater_open_low_seedmed_by_cost=uw_by_cost,
        underwater_eqw=uw_eqw,
        underwater_perseed_05=dict(
            longest_below_days_med=float(np.median(seed_longest)),
            longest_below_days_p10=float(np.percentile(seed_longest, 10)),
            longest_below_days_p90=float(np.percentile(seed_longest, 90)),
            mdd_med=float(np.median(seed_mdd)),
            underwater_share_med=float(np.median(seed_share)),
            episodes_med=float(np.median(seed_nep))))

log("NOTE descriptive only; no rule/threshold/split change; formal_pass=0; rolling OOS cited from 2499(open)/2504(det) not rerun; det/open same bet (2504)")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
