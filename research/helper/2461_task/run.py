#!/usr/bin/env python3
"""2461 只amt滚动样本外奇偶: 2404时间口径拼接终值+周t vs等权.

复用2455只amt规则与引擎口径: elig(主板/逐日真实isST剔除/含退市, traded,
nhist>=120, bad60==0, r20/off60有限, raw close>=3, amt_raw>0)内 amt_raw
分位<=0.2 单因子, 分位在各半elig内重算; 8槽各1/8持10日, 信号s收盘->
t=s+1开盘入场(先入场后退出), 大盘门above[s](全主板等权>MA20),
候选先过滤开盘可成交(traded/O>0/开盘涨幅<9.5%)剔已持仓再rng((seed,t))抽,
截尾累乘价P, 成本往返卖出cap*=(1+r-cost), T+1可执行.
复用2404滚动时间口径: 测试年2024(训2021-23)/2025(训2022-24)/2026(训
2023-25, 截2026-11-30)逐年独立(seeds0-19, 年初现金1, 入场日在该年内,
信号s=t-1可为上年末, 年末到期/逾期强制平仓, 未到期按P估值不扣成本),
拼接=逐年终值中位连乘(另报逐seed连乘中位/p10/p90), 按周t=逐年中位曲线
周收益拼接与同半等权/随机中位曲线配对t. 本规则无待选参数, 训练窗无选参
动作(2447先例); 只amt是2446消融+2452单因子看过全期后挑出的版, 故拼接
只是固定规则时间分段检验, 非规则发现意义真样本外, 不升级2455候选注记.
周分组用ISO年-周(2447修正; 2404/2455为日历年+ISO周号, 年末周1与同年
1月周1误合并, 本项周t与前项不可逐数比), assert周收益连乘=曲线终值.
预定义判定(2404): 每半成立=拼接中位连乘(0.5%)>同半等权连乘 且周t
vs等权>0; p<0.05另报为弱点. 不扫阈值、不换分半、不选新组合.
验收assert@0.5%: 全期30种子只amt奇1.7629/偶1.8667、等权奇1.3569/
偶1.3691、漏斗奇elig1999421/cand399864/trad228460、偶1913930/
382768/218604 (2455逐数). 随机mask:=同半elig同门同可成交同8槽持10日.
试验数: 1变体x2半x(全期30种子+逐年6年x20种子)+随机2半x(全期30+
逐年6x20), 3档成本并行; 参数搜索=0/阈值扫描=0/选参=0/分半方式=1.
数据cache_full5_v2.npz+bs_aligned_v2.npz sha256 assert. 纸面, 不动真钱.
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
log("TRIALS 1variant(only_amt)x2halvesx(full30seeds+yearly6x20seeds) + rand_elig 2halvesx(full30+yearly6x20) 3costs_parallel param_search=0 threshold_scan=0 selection=0 split=code_last_digit_only")
log("NOTE fixed rule no param selection in rolling (2447 precedent); only_amt chosen after seeing full period (2446/2452), splice is fixed-rule time-segment test not rule-discovery OOS; no upgrade")
log("VERDICT_DEF per half holds = splice_med_prod(0.5%)>eqw_prod AND weekly_t_vsEQW>0 (2404); p<0.05 reported as weakness")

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
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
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
                    cap[j] *= (P[t, i]/ent_adj[j] - costs)
                    hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
    return np.array(curves), np.array(ntrs), np.array(nents)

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

def summ(curves, ntrs, nents):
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

def tt(x, y):
    r = stats.ttest_rel(x, y)
    return float(r.statistic), float(r.pvalue), float(np.mean(x-y))

EXPECT = {"odd": dict(med=1.7629, eqw=1.3569, elig=1999421, cand=399864, trad=228460),
          "even": dict(med=1.8667, eqw=1.3691, elig=1913930, cand=382768, trad=218604)}
results = dict(task="2461 only_amt rolling OOS odd/even 2404-caliber splice + weekly t vs EQW",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="1variant x2halves x(full30+yearly6x20) + rand 2halves x(full30+yearly6x20), 3costs parallel; param_search=0 threshold_scan=0 selection=0",
               verdict_def="per half: splice_med_prod(0.5%)>eqw_prod and weekly_t_vsEQW>0; p<0.05 weakness only; no upgrade",
               halves={})
verdicts = {}

for hname, par in [("odd", 1), ("even", 0)]:
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    mask = elig & (pct_within(amt_raw, elig) <= 0.2)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    rand_trad_sd = int(sum((elig[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={trad_sd} rand_tradable_stockdays={rand_trad_sd}")
    exp = EXPECT[hname]
    assert (elig_sd, cand_sd, trad_sd) == (exp["elig"], exp["cand"], exp["trad"]), "2455 funnel mismatch STOP"

    hmret = half_mret(par)
    eqw_year = {y: float(np.prod(1+hmret[seg[y][0]:seg[y][1]+1])) for y in years}
    eqw_curve_full = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve_full])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    log(f"EQW {hname} terminal={eqw_curve_full[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
        " ".join(f"{y}={eqw_year[y]:.4f}" for y in years) + f" expect2455={exp['eqw']}")
    assert round(float(eqw_curve_full[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"

    cands = cand_lists(mask); rand_cands = cand_lists(elig)
    # 逐年独立 seeds0-19 (2404口径)
    yr, ryr = {}, {}
    for y in years:
        a, b = seg[y]
        yr[y] = summ(*run_segment(cands, 10, a, b, nsim=20))
        ryr[y] = summ(*run_segment(rand_cands, 10, a, b, nsim=20))
        s_, r_ = yr[y], ryr[y]
        log(f"YEAR {hname} {y} med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} "
            f"med_costs={[round(x,4) for x in s_['med_by_cost']]} mdd_seed_med={s_['mdd_seed_med']:.4f} "
            f"mdd_med_curve={s_['mdd_med_curve']:.4f} trades_med={s_['trades_med']:g} "
            f"entries_med={s_['entries_med']:g} eqw_half={eqw_year[y]:.4f} "
            f"rand_med={r_['med']:.4f} rand_p10={r_['p10']:.4f} rand_trades_med={r_['trades_med']:g}")
    # 训练窗连乘 (只报不选参)
    for ty, train in tests:
        log(f"TRAIN {hname} test={ty} train={train} only_amt_train_compound="
            f"{float(np.prod([yr[y]['med'] for y in train])):.4f} "
            f"eqw_train_compound={float(np.prod([eqw_year[y] for y in train])):.4f} (no selection)")

    med_prod = float(np.prod([yr[ty]["med"] for ty, _ in tests]))
    med_prod_costs = [float(np.prod([yr[ty]["med_by_cost"][c] for ty, _ in tests])) for c in range(3)]
    seed_prod = np.prod(np.array([yr[ty]["fin"] for ty, _ in tests]), axis=0)
    rand_med_prod = float(np.prod([ryr[ty]["med"] for ty, _ in tests]))
    rand_seed_prod = np.prod(np.array([ryr[ty]["fin"] for ty, _ in tests]), axis=0)
    eqw_prod = float(np.prod([eqw_year[ty] for ty, _ in tests]))
    log(f"SPLICE {hname} only_amt med_prod={med_prod:.4f} med_prod_costs={[round(x,4) for x in med_prod_costs]} "
        f"seed_prod_med={np.median(seed_prod):.4f} seed_prod_p10={np.percentile(seed_prod,10):.4f} "
        f"seed_prod_p90={np.percentile(seed_prod,90):.4f} "
        f"rand_med_prod={rand_med_prod:.4f} rand_seed_prod_med={np.median(rand_seed_prod):.4f} "
        f"rand_seed_prod_p10={np.percentile(rand_seed_prod,10):.4f} eqw_prod={eqw_prod:.4f} "
        f"diff_vs_eqw={med_prod-eqw_prod:+.4f} ratio_vs_eqw={med_prod/eqw_prod:.4f} "
        f"diff_vs_rand={med_prod-rand_med_prod:+.4f}")

    w_ch, w_eq, w_ra = [], [], []
    for ty, _ in tests:
        a, b = seg[ty]
        w_ch.append(weekly(yr[ty]["med_curve"], a, b))
        w_ra.append(weekly(ryr[ty]["med_curve"], a, b))
        w_eq.append(weekly(np.cumprod(1+hmret[a:b+1]), a, b))
    w_ch, w_eq, w_ra = [np.concatenate(x) for x in (w_ch, w_eq, w_ra)]
    t_eq, p_eq, d_eq = tt(w_ch, w_eq); t_ra, p_ra, d_ra = tt(w_ch, w_ra)
    r0 = stats.ttest_1samp(w_ch, 0)
    log(f"WEEKLY_TEST {hname} nweeks={len(w_ch)} only_amt_mean={w_ch.mean():.5f} eqw_mean={w_eq.mean():.5f} rand_mean={w_ra.mean():.5f}")
    log(f"WEEKLY_T {hname} vsEQW t={t_eq:.3f} p={p_eq:.4f} mean_diff={d_eq:.5f} | "
        f"vsRAND t={t_ra:.3f} p={p_ra:.4f} mean_diff={d_ra:.5f} | vs0 t={float(r0.statistic):.3f} p={float(r0.pvalue):.4f}")
    holds = bool(med_prod > eqw_prod and t_eq > 0)
    verdicts[hname] = holds
    log(f"VERDICT_HALF {hname} splice_gt_eqw={med_prod > eqw_prod} ({med_prod:.4f} vs {eqw_prod:.4f}) "
        f"wk_t_vsEQW_gt0={t_eq > 0} (t={t_eq:.3f} p={p_eq:.4f}) holds={holds} "
        f"splice_gt_rand={med_prod > rand_med_prod} splice_gt_1={med_prod > 1}")

    # 全期 30种子 (验收2455 + P2表)
    curves, ntrs, nents = run_segment(cands, 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents = run_segment(rand_cands, 10, s0, e0, nsim=30)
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
        f"(ISO year-week; differs from 2455 calendar+ISO grouping)")
    log(f"REPRO_ASSERT {hname} full_med05={full['med']:.4f} expect2455={exp['med']} "
        f"mdd_worst={full['mdd_worst']:.4f}")
    assert round(full["med"], 4) == exp["med"], "2455 repro mismatch STOP"

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd,
                    cand_per_signalday=cand_sd/len(sig_days), gate_open_days=gate_open,
                    signal_days=len(sig_days), tradable_stockdays=trad_sd,
                    rand_tradable_stockdays=rand_trad_sd),
        yearly={str(y): {k: yr[y][k] for k in ("med","p10","p90","med_by_cost","p10_by_cost",
                        "p90_by_cost","mdd_seed_med","mdd_med_curve","mdd_worst",
                        "trades_med","entries_med")} for y in years},
        rand_yearly={str(y): {k: ryr[y][k] for k in ("med","p10","p90","mdd_seed_med",
                              "trades_med","entries_med")} for y in years},
        eqw_yearly={str(y): eqw_year[y] for y in years},
        train_compounds={str(ty): dict(train_years=train,
                         only_amt=float(np.prod([yr[y]["med"] for y in train])),
                         eqw=float(np.prod([eqw_year[y] for y in train]))) for ty, train in tests},
        splice=dict(med_prod=med_prod, med_prod_by_cost=med_prod_costs,
                    seed_prod_med=float(np.median(seed_prod)),
                    seed_prod_p10=float(np.percentile(seed_prod, 10)),
                    seed_prod_p90=float(np.percentile(seed_prod, 90)),
                    rand_med_prod=rand_med_prod,
                    rand_seed_prod_med=float(np.median(rand_seed_prod)),
                    rand_seed_prod_p10=float(np.percentile(rand_seed_prod, 10)),
                    eqw_prod=eqw_prod, diff_vs_eqw=med_prod-eqw_prod,
                    ratio_vs_eqw=med_prod/eqw_prod, diff_vs_rand=med_prod-rand_med_prod),
        weekly_test=dict(nweeks=int(len(w_ch)), t_vs_eqw=t_eq, p_vs_eqw=p_eq, diff_vs_eqw=d_eq,
                         t_vs_rand=t_ra, p_vs_rand=p_ra, diff_vs_rand=d_ra,
                         t_vs0=float(r0.statistic), p_vs0=float(r0.pvalue),
                         only_amt_mean=float(w_ch.mean()), eqw_mean=float(w_eq.mean()),
                         rand_mean=float(w_ra.mean())),
        holds=holds,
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
                  expect2455=exp["med"]),
        eqw_full=dict(terminal=float(eqw_curve_full[-1]), mdd=eqw_mdd, expect2455=exp["eqw"]),
    )

both = bool(verdicts.get("odd") and verdicts.get("even"))
log(f"VERDICT_BOTH odd_holds={verdicts.get('odd')} even_holds={verdicts.get('even')} both_hold={both}")
log("NOTE no upgrade of 2455 candidate-with-notes; formal passing candidates unchanged by this item")
log("DONE")
results["both_hold"] = both
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
