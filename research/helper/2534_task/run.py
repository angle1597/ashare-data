#!/usr/bin/env python3
"""2534 门开低amt年度收益分布奇偶: 2531口径open_low年收益/最差年/年胜率与等权对照, 只描述.

策略同2492/2499/2505/2516/2521 open_low(原三因子冷门): elig内r20分位>0.6且off60分位<=0.2
的B池内amt_raw分位<=0.2, 分位各半elig内重算; 大盘门above[s]才开仓; 8槽各1/8
持10日, 信号s收盘->t=s+1开盘入, 截尾累乘价P, 成本卖出cap*=(1+r-cost), T+1.
年口径(主, 2531口径/2521季口径改日历年): 全期2021-01-04..2026-11-30, 30种子逐日净值逐日
取中位得中位曲线, 按日历年YYYY分组年收益(nyears=6, 年收益=年末净值/上年末净值-1,
首年2021以1为基且自01-04起为残年, 末年2026仅1-11月至11-30亦为残年, 中间2022-2025整年),
报p5/p10/p25/p50/p75/p90/p95、均值/标准差、最差年/最好年(年标签+年收益+同年等权)、
年胜率(年收益>0占比)、负/零年占比、跑赢等权年占比; 三档成本0.25/0.5/1%, 0.5%为主.
对照同半等权同一日历年口径(未扣成本). 敏感性: 逐种子年收益30x6合并(同年种子相关非独立)
及各种子年胜率/最差年/中位年中位(p10/p90); 另报2022-2025整年子集. n=6极小, 分位仅描述.
只描述: 不立规则、不扫阈值、不换分半、不选档、不升级; 选择偏差注记(2492, 看过全期后挑出,
非独立确认), 正式过线=0, 纸面不动真钱. assert奇1.8033/偶2.2007@0.5%、等权奇1.3569/偶1.3691、
五线5/5(仅复现不重判升级)、boot_p10奇1.4346/偶1.6897、漏斗同2492/2521. 滚动样本外未核实. sha256 assert.
试验数: 1变体x2半x全期30种子+随机2半x30+boot2x500, 3档并行; 参数搜索=0.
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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS 1variant(open_low_2492)x2halvesxfull30seeds + rand_elig 2halvesx30 + boot2x500 3costs_parallel param_search=0 threshold_scan=0 selection=0 split=code_last_digit_only yearly_descriptive_only=1")
log("NOTE yearly description only; open_low formed after seeing full period (2492 selection-bias note); no new rule/threshold/split; no upgrade; formal_pass=0")
log("YEAR_DEF primary=median-curve(30seeds daily median) calendar-year returns nyears=6 first=2021(partial from 01-04, base1) 2022-2025 full last=2026(partial Jan-Nov to 11-30); quantiles p5/p10/p25/p50/p75/p90/p95 linear interp (n=6 coarse); win_share=ret>0; worst_year/best_year; eqw same half/years; sensitivity=pooled seed-years 30x6 correlated; full-years 2022-2025 subset")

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
# 门: 全主板 (原定义, 分半不改)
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
    """2404原样: entries a<=t<b open before close exits, curve a..b."""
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

years = list(range(2021, 2027))
seg = {}
for y in years:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")
tests = [(2024, [2021, 2022, 2023]), (2025, [2022, 2023, 2024]), (2026, [2023, 2024, 2025])]
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL gate_above_s_days={gate_open}/{len(sig_days)} signal_window={days[sig_days[0]]}..{days[sig_days[-1]]}")

def summ(curves, ntrs, nents, *extra):
    fin_ = curves[:, -1, CI]
    ext = np.hstack([np.ones((len(curves), 1)), curves[:, :, CI]])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    med_curve = np.median(curves[:, :, CI], axis=0)
    extm = np.concatenate([[1.0], med_curve])
    return dict(med=float(np.median(fin_)), p10=float(np.percentile(fin_, 10)),
                p90=float(np.percentile(fin_, 90)),
                med_by_cost=[float(np.median(curves[:, -1, c])) for c in range(3)],
                p10_by_cost=[float(np.percentile(curves[:, -1, c], 10)) for c in range(3)],
                p90_by_cost=[float(np.percentile(curves[:, -1, c], 90)) for c in range(3)],
                mdd_seed_med=float(np.median(mdd)),
                mdd_med_curve=float((extm/np.maximum.accumulate(extm)-1).min()),
                mdd_worst=float(mdd.min()),
                mdd_by_cost=[float(np.median((np.hstack([np.ones((len(curves),1)), curves[:,:,c]]) /
                              np.maximum.accumulate(np.hstack([np.ones((len(curves),1)), curves[:,:,c]]),1)-1).min(1)))
                             for c in range(3)],
                trades_med=float(np.median(ntrs)), trades_min=int(ntrs.min()), trades_max=int(ntrs.max()),
                entries_med=float(np.median(nents)),
                fin=fin_, fin_by_cost=curves[:, -1, :], med_curve=med_curve)

def weekly(curve, a, b):
    """ISO年-周分组 (2447修正); assert周连乘=终值."""
    dts = pd.to_datetime(days[a:b+1])
    iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9, "weekly product != terminal"
    return wr

def weekly_labels(a, b):
    dts = pd.to_datetime(days[a:b+1]); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    return list(dict.fromkeys(wk.values))

def tail_stats(wr):
    qs = {f"p{q}": float(np.percentile(wr, q)) for q in (5,10,25,50,75,90,95)}
    return dict(n=int(len(wr)), mean=float(wr.mean()), std=float(wr.std(ddof=1)),
                min=float(wr.min()), max=float(wr.max()),
                win_share=float((wr>0).mean()), neg_share=float((wr<0).mean()),
                zero_share=float((wr==0).mean()), **qs,
                worst4_mean=float(np.sort(wr)[:4].mean()),
                best4_mean=float(np.sort(wr)[-4:].mean()),
                worst2_mean=float(np.sort(wr)[:2].mean()),
                best2_mean=float(np.sort(wr)[-2:].mean()))

def yearly(curve, a, b):
    """日历年分组(2531口径); assert年连乘=终值."""
    labs = [x[:4] for x in days[a:b+1]]
    groups = {}
    for i, l in enumerate(labs): groups.setdefault(l, []).append(i)
    keys = list(groups.keys()); ext = np.concatenate([[1.0], curve])
    mr = np.array([ext[groups[k][-1]+1]/ext[groups[k][0]]-1 for k in keys])
    assert abs(np.prod(1+mr) - curve[-1]) < 1e-9, "yearly product != terminal"
    return mr, keys

def tt(x, y):
    r = stats.ttest_rel(x, y)
    return float(r.statistic), float(r.pvalue), float(np.mean(x-y))

EXPECT = {"odd": dict(med=1.8033, eqw=1.3569, elig=1999421, cand=4368, trad=2940,
                      splice=1.4982, rand_splice=1.1220, eqw_prod=1.1152, boot_p10=1.4346),
          "even": dict(med=2.2007, eqw=1.3691, elig=1913930, cand=3954, trad=2822,
                       splice=1.5288, rand_splice=1.1339, eqw_prod=1.1252, boot_p10=1.6897)}
results = dict(task="2534 open_low(2492/2521) yearly-return distribution odd/even worst-year/win-rate vs EQW (2531 caliber), descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="1variant(open_low) x2halves xfull30 + rand 2halves x30 + boot2x500, 3costs parallel; param_search=0 threshold_scan=0 selection=0 split=code_last_digit; yearly descriptive only",
               year_def="primary median-curve calendar-year returns nyears=6 (2021 partial base1 from 01-04, 2022-2025 full, 2026 partial Jan-Nov to 11-30); quantiles p5..p95 n=6 coarse; win ret>0; worst_year/best_year; eqw same half/years; pooled seed-year sensitivity correlated; full-years 2022-2025 subset; no rule/threshold/split change; no upgrade; selection-bias note 2492",
               cited_2499_splice=dict(odd=dict(splice=1.4982, eqw_prod=1.1152, rand_splice=1.1220, wk_t_vs_eqw=0.756, p=0.4507), even=dict(splice=1.5288, eqw_prod=1.1252, rand_splice=1.1339, wk_t_vs_eqw=0.720, p=0.4726), note="cited from 2499, not rerun"),
               halves={})

for hname, par in [("odd", 1), ("even", 0)]:
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(off60, elig) <= 0.2) & (pct_within(amt_raw, elig) <= 0.2)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    rand_trad_sd = int(sum((elig[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={trad_sd} rand_tradable_stockdays={rand_trad_sd}")
    exp = EXPECT[hname]
    assert (elig_sd, cand_sd, trad_sd) == (exp["elig"], exp["cand"], exp["trad"]), "2492 funnel mismatch STOP"

    hmret = half_mret(par)
    eqw_year = {y: float(np.prod(1+hmret[seg[y][0]:seg[y][1]+1])) for y in years}
    eqw_curve_full = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve_full])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    log(f"EQW {hname} terminal={eqw_curve_full[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
        " ".join(f"{y}={eqw_year[y]:.4f}" for y in years) + f" expect2492={exp['eqw']}")
    assert round(float(eqw_curve_full[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"

    cands = cand_lists(mask); rand_cands = cand_lists(elig)
    # 全期 30种子 (验收2492 + P2表)
    curves, ntrs, nents, slot_all, open_all = run_segment(cands, 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents, _, _ = run_segment(rand_cands, 10, s0, e0, nsim=30)
    full = summ(curves, ntrs, nents); rfull = summ(rcurves, rntrs, rnents)
    dts_full = days[s0:e0+1]
    we = weekly(eqw_curve_full, s0, e0)
    wr_seeds = [weekly(rcurves[k, :, CI], s0, e0) for k in range(30)]
    t_seed_eq, t_seed_ra, t_seed_0 = [], [], []
    for k in range(30):
        wk_ = weekly(curves[k, :, CI], s0, e0)
        t_seed_eq.append(stats.ttest_rel(wk_, we).statistic)
        t_seed_ra.append(stats.ttest_rel(wk_, wr_seeds[k]).statistic)
        t_seed_0.append(stats.ttest_1samp(wk_, 0).statistic)
    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    full_by_cost = []
    for c, cost in enumerate(COSTS):
        cur = curves[:, :, c]; rcur = rcurves[:, :, c]
        rec = dict(cost=cost, med=float(np.median(cur[:, -1])),
                   p10=float(np.percentile(cur[:, -1], 10)), p90=float(np.percentile(cur[:, -1], 90)),
                   mdd_seed_med=full["mdd_by_cost"][c],
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years],
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_p10=float(np.percentile(rcur[:, -1], 10)),
                   rand_p90=float(np.percentile(rcur[:, -1], 90)))
        rec["rand_inc"] = rec["med"] - rec["rand_med"]
        rec["diff_vs_eqw"] = rec["med"] - float(eqw_curve_full[-1])
        rec["ratio_vs_eqw"] = rec["med"] / float(eqw_curve_full[-1])
        full_by_cost.append(rec)
        log(f"FULL {hname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_seed_med={rec['mdd_seed_med']:.4f} seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
            f" eqw={eqw_curve_full[-1]:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} trades_med={full['trades_med']:g} "
            f"trades_range={full['trades_min']}..{full['trades_max']} rand_trades_med={rfull['trades_med']:g}")
    log(f"FULL_WEEKLY {hname} nweeks={len(we)} wk_t_vs0_seed_med={np.median(t_seed_0):.3f} "
        f"wk_t_vsEQW_seed_med={np.median(t_seed_eq):.3f} wk_t_vsEQW_seed_p10={np.percentile(t_seed_eq,10):.3f} "
        f"wk_t_vsEQW_seed_p90={np.percentile(t_seed_eq,90):.3f} wk_t_vsRAND_seed_med={np.median(t_seed_ra):.3f} "
        f"(ISO year-week; ISO year-week grouping)")
    log(f"REPRO_ASSERT {hname} full_med05={full['med']:.4f} expect2492={exp['med']} "
        f"mdd_worst={full['mdd_worst']:.4f}")
    assert round(full["med"], 4) == exp["med"], "2492 repro mismatch STOP"
    # bootstrap 2492/2394原样: 中位种子槽内重抽500 rng20261211
    terms05 = curves[:, -1, CI]; midx = int(np.argsort(terms05)[len(terms05)//2])
    rngb = np.random.default_rng(20261211); slot_terms=[]
    for j, fac in enumerate(slot_all[midx]):
        fac=np.array(fac)
        if len(fac)==0: slot_terms.append(np.full(500, open_all[midx][j])); continue
        idxb=rngb.integers(0,len(fac),size=(500,len(fac)))
        slot_terms.append(np.prod(fac[idxb],axis=1)*open_all[midx][j])
    boot=np.mean(np.array(slot_terms),axis=0); boot_p10=float(np.percentile(boot,10))
    r05=full_by_cost[CI]
    five=dict(med=r05["med"]>1.44, seg=(r05["segs"][0]>1 and r05["segs"][1]>1),
              p10=r05["p10"]>1, rand=r05["rand_inc"]>0.2, boot=boot_p10>1)
    five_pass=int(sum(five.values()))
    log(f"FIVE {hname} med={r05['med']:.4f} seg={r05['segs'][0]:.4f}/{r05['segs'][1]:.4f} p10={r05['p10']:.4f} "
        f"rand_inc={r05['rand_inc']:+.4f} boot_p10={boot_p10:.4f} expect2492={exp['boot_p10']} pass={five_pass}/5 "
        f"boot_median_seed={midx} boot_open_slots={sum(1 for x in open_all[midx] if x!=1.0)}")
    assert round(boot_p10,4)==exp['boot_p10'] and five_pass==5, "2492 five/boot repro mismatch STOP"


    # ===== 年分布 (本项唯一新增, 只描述; 2531口径) =====
    me, labels = yearly(eqw_curve_full, s0, e0)
    assert len(labels) == 6 and labels[0] == "2021" and labels[-1] == "2026", "year labels mismatch STOP"
    for i, y in enumerate(years):
        assert abs((1+me[i]) - eqw_year[y]) < 1e-9, "eqw yearly vs eqw_year mismatch STOP"
    eqw_m = tail_stats(me)
    eqw_worst_idx = np.argsort(me)[:2]
    log(f"YEAR_EQW {hname} nyears={eqw_m['n']} mean={eqw_m['mean']:.5f} std={eqw_m['std']:.5f} "
        f"p5={eqw_m['p5']:.4f} p10={eqw_m['p10']:.4f} p25={eqw_m['p25']:.4f} p50={eqw_m['p50']:.4f} "
        f"p75={eqw_m['p75']:.4f} p90={eqw_m['p90']:.4f} p95={eqw_m['p95']:.4f} min={eqw_m['min']:.4f} max={eqw_m['max']:.4f} "
        f"win_share={eqw_m['win_share']:.4f} neg_share={eqw_m['neg_share']:.4f} zero_share={eqw_m['zero_share']:.4f} "
        f"worst2_mean={eqw_m['worst2_mean']:.4f} best2_mean={eqw_m['best2_mean']:.4f}")
    year_by_cost = []
    med_mr05 = None
    for c, cost in enumerate(COSTS):
        med_curve_c = np.median(curves[:, :, c], axis=0)
        mr, labs_c = yearly(med_curve_c, s0, e0)
        assert labs_c == labels
        if c == CI: med_mr05 = mr
        ms = tail_stats(mr)
        widx = np.argsort(mr)[:2]
        worst2 = [dict(year=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]),
                       diff=float(mr[i]-me[i])) for i in widx]
        bidx = np.argsort(mr)[-2:][::-1]
        best2 = [dict(year=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]),
                      diff=float(mr[i]-me[i])) for i in bidx]
        beat = float((mr > me).mean())
        year_by_cost.append(dict(cost=cost, **ms, worst_year=worst2[0], best_year=best2[0],
                                  worst2=worst2, best2=best2,
                                  yearly_rets={labels[i]: float(mr[i]) for i in range(6)},
                                  beat_eqw_share=beat,
                                  diff_vs_eqw_p5=float(ms["p5"]-eqw_m["p5"]),
                                  diff_vs_eqw_p50=float(ms["p50"]-eqw_m["p50"]),
                                  win_diff_vs_eqw=float(ms["win_share"]-eqw_m["win_share"])))
        log(f"YEAR_MEDCURVE {hname} cost={cost} nyears={ms['n']} mean={ms['mean']:.5f} std={ms['std']:.5f} "
            f"p5={ms['p5']:.4f} p10={ms['p10']:.4f} p25={ms['p25']:.4f} p50={ms['p50']:.4f} "
            f"p75={ms['p75']:.4f} p90={ms['p90']:.4f} p95={ms['p95']:.4f} min={ms['min']:.4f} max={ms['max']:.4f} "
            f"win_share={ms['win_share']:.4f} neg_share={ms['neg_share']:.4f} zero_share={ms['zero_share']:.4f} "
            f"beat_eqw_share={beat:.4f} worst2_mean={ms['worst2_mean']:.4f} best2_mean={ms['best2_mean']:.4f} "
            f"worst_year={worst2[0]['year']}:{worst2[0]['ret']:.4f} best_year={best2[0]['year']}:{best2[0]['ret']:.4f} "
            f"vsEQW p5diff={ms['p5']-eqw_m['p5']:+.4f} p50diff={ms['p50']-eqw_m['p50']:+.4f} "
            f"windiff={ms['win_share']-eqw_m['win_share']:+.4f}")
        if c == CI:
            for i in range(6):
                tag = "partial_from_01-04" if labels[i]=="2021" else ("partial_Jan-Nov_to_11-30" if labels[i]=="2026" else "full")
                log(f"YEAR_ROW {hname} year={labels[i]} {tag} open_low_ret={mr[i]:.4f} eqw_ret={me[i]:.4f} diff={mr[i]-me[i]:+.4f}")
            for rank, w_ in enumerate(worst2, 1):
                log(f"WORST2 {hname} rank={rank} year={w_['year']} ret={w_['ret']:.4f} "
                    f"eqw_same_year={w_['eqw_ret']:.4f} diff={w_['diff']:+.4f}")
            for rank, w_ in enumerate(best2, 1):
                log(f"BEST2 {hname} rank={rank} year={w_['year']} ret={w_['ret']:.4f} "
                    f"eqw_same_year={w_['eqw_ret']:.4f} diff={w_['diff']:+.4f}")
    eqw_worst2 = [dict(year=labels[i], ret=float(me[i]), open_low_same_year=float(med_mr05[i]),
                       diff=float(med_mr05[i]-me[i])) for i in eqw_worst_idx]
    for rank, w_ in enumerate(eqw_worst2, 1):
        log(f"WORST2_EQW {hname} rank={rank} year={w_['year']} eqw_ret={w_['ret']:.4f} "
            f"open_low_same_year={w_['open_low_same_year']:.4f} diff={w_['diff']:+.4f}")
    overlap = len(set(labels[i] for i in np.argsort(med_mr05)[:2]) & set(labels[i] for i in eqw_worst_idx))
    diff_mr = med_mr05 - me
    diff_m = tail_stats(diff_mr)
    log(f"YEAR_DIFF {hname} open_low_minus_eqw_yearly mean={diff_m['mean']:.5f} std={diff_m['std']:.5f} "
        f"p5={diff_m['p5']:.4f} p10={diff_m['p10']:.4f} p25={diff_m['p25']:.4f} p50={diff_m['p50']:.4f} "
        f"p75={diff_m['p75']:.4f} p90={diff_m['p90']:.4f} p95={diff_m['p95']:.4f} min={diff_m['min']:.4f} max={diff_m['max']:.4f} "
        f"beat_share={diff_m['win_share']:.4f} neg_share={diff_m['neg_share']:.4f} worst2_overlap_years={overlap}/2")
    seg_m = {}
    for seg_name, sel in (("2021-2023", [i for i,l in enumerate(labels) if int(l)<=2023]),
                          ("2024-2026", [i for i,l in enumerate(labels) if int(l)>=2024])):
        a_ = tail_stats(med_mr05[sel]); b_ = tail_stats(me[sel])
        seg_m[seg_name] = dict(open_low=dict(**a_, beat_eqw_share=float((med_mr05[sel]>me[sel]).mean())), eqw=b_)
        log(f"YEAR_SEG {hname} {seg_name} nyears={a_['n']} open_low mean={a_['mean']:.5f} p5={a_['p5']:.4f} "
            f"p50={a_['p50']:.4f} p95={a_['p95']:.4f} min={a_['min']:.4f} win={a_['win_share']:.4f} "
            f"zero={a_['zero_share']:.4f} beat_eqw={float((med_mr05[sel]>me[sel]).mean()):.4f} | eqw mean={b_['mean']:.5f} p5={b_['p5']:.4f} "
            f"p50={b_['p50']:.4f} p95={b_['p95']:.4f} min={b_['min']:.4f} win={b_['win_share']:.4f}")
    sel_full=[i for i,l in enumerate(labels) if l in ("2022","2023","2024","2025")]
    full_m=dict(nyears=4, open_low=tail_stats(med_mr05[sel_full]), eqw=tail_stats(me[sel_full]),
                beat_eqw_share=float((med_mr05[sel_full]>me[sel_full]).mean()))
    log(f"YEAR_FULLONLY {hname} 2022-2025 nyears=4 open_low win={full_m['open_low']['win_share']:.4f} "
        f"worst={full_m['open_low']['min']:.4f} mean={full_m['open_low']['mean']:.5f} p50={full_m['open_low']['p50']:.4f} "
        f"beat_eqw={full_m['beat_eqw_share']:.4f} | eqw win={full_m['eqw']['win_share']:.4f} "
        f"worst={full_m['eqw']['min']:.4f} mean={full_m['eqw']['mean']:.5f} p50={full_m['eqw']['p50']:.4f}")
    seed_mr = np.array([yearly(curves[k, :, CI], s0, e0)[0] for k in range(30)])
    pooled = tail_stats(seed_mr.ravel())
    per_seed = [tail_stats(seed_mr[k]) for k in range(30)]
    def seed_agg(key):
        v = np.array([d[key] for d in per_seed])
        return dict(med=float(np.median(v)), p10=float(np.percentile(v,10)), p90=float(np.percentile(v,90)))
    beat_seed = np.array([float((seed_mr[k]>me).mean()) for k in range(30)])
    pooled_rec = dict(cost=COSTS[CI], n_seed_years=int(seed_mr.size), **pooled,
                      per_seed_win_share=seed_agg("win_share"), per_seed_min=seed_agg("min"),
                      per_seed_p50=seed_agg("p50"), per_seed_p5=seed_agg("p5"),
                      per_seed_zero_share=seed_agg("zero_share"),
                      per_seed_beat_eqw=dict(med=float(np.median(beat_seed)),
                                             p10=float(np.percentile(beat_seed,10)),
                                             p90=float(np.percentile(beat_seed,90))),
                      note="30 seeds x 6 years pooled; same-year seeds correlated, not independent")
    log(f"YEAR_POOLED_SEEDYEAR {hname} cost=0.005 n={seed_mr.size} mean={pooled['mean']:.5f} std={pooled['std']:.5f} "
        f"p5={pooled['p5']:.4f} p10={pooled['p10']:.4f} p25={pooled['p25']:.4f} p50={pooled['p50']:.4f} "
        f"p75={pooled['p75']:.4f} p90={pooled['p90']:.4f} p95={pooled['p95']:.4f} min={pooled['min']:.4f} max={pooled['max']:.4f} "
        f"win_share={pooled['win_share']:.4f} neg_share={pooled['neg_share']:.4f} zero_share={pooled['zero_share']:.4f} "
        f"(correlated seed-years, sensitivity only)")
    log(f"YEAR_PERSEED {hname} win_share med={pooled_rec['per_seed_win_share']['med']:.4f} "
        f"p10={pooled_rec['per_seed_win_share']['p10']:.4f} p90={pooled_rec['per_seed_win_share']['p90']:.4f} | "
        f"beat_eqw med={pooled_rec['per_seed_beat_eqw']['med']:.4f} p10={pooled_rec['per_seed_beat_eqw']['p10']:.4f} "
        f"p90={pooled_rec['per_seed_beat_eqw']['p90']:.4f} | worst_year med={pooled_rec['per_seed_min']['med']:.4f} "
        f"p10={pooled_rec['per_seed_min']['p10']:.4f} p90={pooled_rec['per_seed_min']['p90']:.4f} | "
        f"p50 med={pooled_rec['per_seed_p50']['med']:.4f} p5 med={pooled_rec['per_seed_p5']['med']:.4f} "
        f"zero_share med={pooled_rec['per_seed_zero_share']['med']:.4f}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd,
                    cand_per_signalday=cand_sd/len(sig_days), gate_open_days=gate_open,
                    signal_days=len(sig_days), tradable_stockdays=trad_sd,
                    rand_tradable_stockdays=rand_trad_sd),
        eqw_yearly={str(y): eqw_year[y] for y in years},
        year_median_curve_by_cost=year_by_cost,
        year_eqw=dict(**eqw_m, worst2=eqw_worst2, yearly_rets={labels[i]: float(me[i]) for i in range(6)}),
        year_diff_vs_eqw=dict(**diff_m, worst2_overlap_years=int(overlap)),
        year_segments=seg_m, year_fullonly_2022_2025=full_m,
        year_pooled_seedyear=pooled_rec,
        boot_p10=boot_p10, five_lines=five, five_pass=five_pass, formal_pass=0,
        full=dict(seeds="0-29", by_cost=full_by_cost, med=full["med"], p10=full["p10"],
                  p90=full["p90"], mdd_seed_med=full["mdd_seed_med"], mdd_worst=full["mdd_worst"],
                  trades_med=full["trades_med"], trades_min=full["trades_min"],
                  trades_max=full["trades_max"], entries_med=full["entries_med"],
                  rand_med=rfull["med"], rand_p10=rfull["p10"], rand_p90=rfull["p90"],
                  rand_trades_med=rfull["trades_med"],
                  weekly_nweeks=int(len(we)),
                  wk_t_vs0_seed_med=float(np.median(t_seed_0)),
                  wk_t_vsEQW_seed_med=float(np.median(t_seed_eq)),
                  wk_t_vsEQW_seed_p10=float(np.percentile(t_seed_eq, 10)),
                  wk_t_vsEQW_seed_p90=float(np.percentile(t_seed_eq, 90)),
                  wk_t_vsRAND_seed_med=float(np.median(t_seed_ra)),
                  expect2492=exp["med"]),
        eqw_full=dict(terminal=float(eqw_curve_full[-1]), mdd=eqw_mdd, expect2492=exp["eqw"]),
    )

log("NOTE descriptive yearly only; no new rule/threshold/split; open_low only with selection-bias note (2492/2499); formal_pass=0")
log("DONE")
results["formal_pass"]=0
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
