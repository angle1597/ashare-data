#!/usr/bin/env python3
"""2405 冷门八槽留一年法 (leave-one-year-out, LOYO)。

事前定义 (跑前写定, 不事后改判据):
主判口径 = 逐年独立模拟终值中位连乘剔一年 (与2378逐年独立口径一致):
  每年独立模拟: 年初现金1, 入场日在该年内 a<=t<b (a/b=该年首/末交易日,
  2021 a=2021-01-04, 2026 b=2026-11-30部分年), 信号s=t-1可为上年末,
  年末b到期/逾期强制平仓扣成本, 未到期按P[b]/ent_adj估值不扣成本
  (与全期终点同口径)。seeds 0-29 (与2394全期同种子数; 2378逐年为0-19,
  故全宇宙逐年中位与2378不逐数相等, 只应接近)。
  六年连乘 prod6 = prod_y med_y (逐年终值中位, 每成本档/每宇宙分别算);
  剔年Y终值 LOYO_Y = prod_{y!=Y} med_y = prod6/med_Y;
  相对降幅 = 1-LOYO_Y/prod6。
  理由: 逐年独立使每一年是可分离的模拟单元, 剔一年不牵动其余年份的
  持仓/槽位路径; 全期曲线分段比剔除则把跨年持仓与复利路径混在年因子里,
  故只作对照 (见下), 不作主判。
等权同步剔年: 等权逐年因子 eqw_y=prod(1+日均Rc) (同宇宙main&traded&~bad,
  未扣成本), LOYO等权=prod_{y!=Y} eqw_y; 六年连乘应等于2394等权终值
  (全1.3631/奇1.3569/偶1.3691, 脚本assert四舍五入一致)。
单年贡献 (log分解): contrib_y = ln(med_y)/ln(prod6) (med_y<1为负);
  超额贡献 excess_y = ln(med_y/eqw_y)/ln(prod6/eqw_prod6)。
判据 (事前): 0.5%成本主判。若剔任一年后, 任一半 (奇/偶) LOYO终值<=1
  或 <=同半同剔年等权, 则标「靠单年撑起」降级标注。1.44为六年五线终值线,
  五年连乘只作描述性对照, 不作降级触发 (期限已缩短一年)。
  只标注, 不撤销/升级2394过线候选结论; 不换剔年方式、不扫阈值救活。
对照口径 (不作主判): 全期曲线分段比剔除 = 各种子 全期终值/(年终净值/
  年首前日净值) 后取中位 (0.5% only)。
引擎口径不改 (2394/2378 canonical): 分位在半宇宙elig内 (全宇宙即全主板),
  门above[s]全主板等权水平>20日均线, 8槽各1/8持10日, t=s+1开盘入场
  (先入场后退出, 候选先过滤开盘可成交再rng((seed,t))shuffle, 不重复持有),
  截尾累乘价P, 成本往返卖出cap*=(P/ent_adj-cost), 跌停封死/停牌顺延,
  T+1可执行。验收: 全期终值中位须复现2394 全2.8759/奇1.8033/偶2.2007@0.5%。
成本0.25/0.5/1%三档并行, 主判0.5%。参数搜索=0。
数据 cache_full5_v2 + bs_aligned_v2 sha256 assert (同2394)。纸面, 不下单。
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
yrs_arr = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = COSTS.index(0.005)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
YEARS = list(range(2021, 2027))
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
EQW_EXPECT = {"full": 1.3631, "odd": 1.3569, "even": 1.3691}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} main_odd={int((main&(parity==1)).sum())} "
    f"main_even={int((main&(parity==0)).sum())}")
log("METHOD main=yearly_independent_median_product_LOYO seeds=0-29 costs=0.25/0.5/1% judge=0.5%")
log("CRITERION pre-registered: drop any year, if either half LOYO<=1 or LOYO<=same-half-same-drop EQW "
    "then label single-year-supported downgrade-note; 1.44 descriptive only for 5yr product; "
    "label only, do not revoke/upgrade 2394 candidate")
log("TRIALS 3univ x (1 full + 6 yearly) segments x 30seeds x 3costs_parallel; param_search=0 threshold_scan=0")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权 + 大盘门 (全市场原定义)
def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma

seg = {}
for y in YEARS:
    idx = [i for i in range(s0, e0+1) if yrs_arr[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")

EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par)
    ey = {y: float(np.prod(1+mr[seg[y][0]:seg[y][1]+1])) for y in YEARS}
    prod6 = float(np.prod(list(ey.values())))
    curve = np.cumprod(1+mr[s0:e0+1])
    assert abs(prod6 - float(curve[-1])) < 1e-9
    assert round(prod6, 4) == EQW_EXPECT[uname], (uname, prod6)
    EQW[uname] = dict(mret=mr, years=ey, prod6=prod6, curve=curve)
    log(f"EQW {uname} prod6={prod6:.4f} years=" + " ".join(f"{y}={ey[y]:.4f}" for y in YEARS) +
        " loyo=" + " ".join(f"drop{y}={prod6/ey[y]:.4f}" for y in YEARS))

# 冷门池特征 (2394原样)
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

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_segment(cands_, a, b, K=8, Hd=10, nsim=30):
    """2378 run_segment原样: entries a<=t<b, curve a..b, seeds 0..nsim-1,
    b到期/逾期强制平仓扣成本, 未到期盯市不扣成本。"""
    nc = len(COSTS); curves = []; ntrs = []; nents = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
        for t in range(a, b+1):
            if t < b and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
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

# 周t工具 (全期曲线)
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])

results = dict(task="2405 冷门八槽留一年法 LOYO",
               method="yearly independent (2378) median product, drop one year; seeds 0-29; "
                      "eqw dropped synchronously; full-curve segment-ratio removal as contrast only",
               criterion="0.5%: drop any year, either half LOYO<=1 or <=same-half same-drop EQW "
                         "=> single-year-supported downgrade label; label only",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), years=YEARS, nweeks=len(GROUPS),
               trials="3univ x (1full+6yearly) x30seeds x3costs parallel; param_search=0",
               eqw={u: dict(prod6=EQW[u]["prod6"],
                            years={str(y): EQW[u]["years"][y] for y in YEARS},
                            loyo={str(y): EQW[u]["prod6"]/EQW[u]["years"][y] for y in YEARS})
                    for u, _ in UNIV},
               univ={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
verdicts = {}

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    funnel = dict(univ_main=int((main & pm).sum()), signal_days=len(sig_days),
                  elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                  cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                  gate_open_days=gate_open,
                  tradable_stockdays=int(sum((mask[s] & tradable_entry[s+1]).sum()
                                             for s in sig_days if above[s])))
    log(f"FUNNEL {uname} univ_main={funnel['univ_main']} signal_days={len(sig_days)} "
        f"elig_stockdays={funnel['elig_stockdays']} cand_stockdays={funnel['cand_stockdays']} "
        f"gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={funnel['tradable_stockdays']}")
    cands = cands_by_entry(mask)

    # 全期 (验收2394)
    curves, ntrs, nents = run_segment(cands, s0, e0)
    full = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs, yratio = [], []
        for y0, y1 in [(2021, 2023), (2024, 2026)]:
            idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
            segs.append(float(np.median(cur[:, idx[-1]]/base)))
        for y in YEARS:
            idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
            yratio.append(float(np.median(cur[:, idx[-1]]/base)))
        full[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                               p90=float(np.percentile(fin, 90)),
                               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                               segs=segs, year_ratio_med=yratio)
        log(f"FULL {uname} cost={cost} med={full[str(cost)]['med']:.4f} "
            f"p10={full[str(cost)]['p10']:.4f} p90={full[str(cost)]['p90']:.4f} "
            f"mdd_med={full[str(cost)]['mdd_med']:.4f} mdd_worst={full[str(cost)]['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"year_ratio=" + ",".join(f"{y}:{r:.4f}" for y, r in zip(YEARS, yratio)) +
            f" trades_med={np.median(ntrs):.0f} entries_med={np.median(nents):.0f}")
    assert round(full["0.005"]["med"], 4) == EXPECT[uname], (uname, full["0.005"]["med"])
    log(f"ACCEPT {uname} full_med_0.5={full['0.005']['med']:.4f} == 2394 {EXPECT[uname]} OK")
    # 周t @0.5%
    w = weekly(curves[:, :, CI]); w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(w))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(w))]
    wk_t = dict(vs0_med=float(np.median(t0)), vsEQW_med=float(np.median(te)),
                vsEQW_p10=float(np.percentile(te, 10)), vsEQW_p90=float(np.percentile(te, 90)))
    log(f"WKT {uname} cost=0.005 nweeks={len(GROUPS)} vs0_med={wk_t['vs0_med']:.3f} "
        f"vsEQW_med={wk_t['vsEQW_med']:.3f} vsEQW_p10={wk_t['vsEQW_p10']:.3f} vsEQW_p90={wk_t['vsEQW_p90']:.3f}")

    # 对照: 全期曲线分段比剔除 @0.5% (各种子终值/年因子, 中位)
    cur05 = curves[:, :, CI]
    contrast = {}
    for y in YEARS:
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        factor_k = cur05[:, idx[-1]]/base
        contrast[y] = float(np.median(cur05[:, -1]/factor_k))
    log(f"CONTRAST_CURVE_LOYO {uname} cost=0.005 " +
        " ".join(f"drop{y}={contrast[y]:.4f}" for y in YEARS) +
        " (full-curve segment-ratio removal, not main judge)")

    # 逐年独立
    yearly = {}
    for y in YEARS:
        a, b = seg[y]
        yc, yntr, ynent = run_segment(cands, a, b)
        rec = dict(trades_med=float(np.median(yntr)), entries_med=float(np.median(ynent)),
                   costs={})
        for ci, cost in enumerate(COSTS):
            fin = yc[:, -1, ci]
            ext = np.hstack([np.ones((len(yc), 1)), yc[:, :, ci]])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            rec["costs"][str(cost)] = dict(
                med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                fin_by_seed=[float(x) for x in fin])
        yearly[y] = rec
        log(f"YEARLY {uname} {y} med_0.25={rec['costs']['0.0025']['med']:.4f} "
            f"med_0.5={rec['costs']['0.005']['med']:.4f} p10_0.5={rec['costs']['0.005']['p10']:.4f} "
            f"p90_0.5={rec['costs']['0.005']['p90']:.4f} mdd_med_0.5={rec['costs']['0.005']['mdd_med']:.4f} "
            f"med_1={rec['costs']['0.01']['med']:.4f} eqw={EQW[uname]['years'][y]:.4f} "
            f"trades_med={rec['trades_med']:.0f} entries_med={rec['entries_med']:.0f}")

    # LOYO 主判表 (三档)
    loyo = {}
    for cost in COSTS:
        meds = {y: yearly[y]["costs"][str(cost)]["med"] for y in YEARS}
        prod6 = float(np.prod(list(meds.values())))
        # 逐seed连乘中位 (敏感性, 非主判)
        fin_mat = np.array([yearly[y]["costs"][str(cost)]["fin_by_seed"] for y in YEARS])
        per_seed_prod6_med = float(np.median(np.prod(fin_mat, axis=0)))
        rows = {}
        for y in YEARS:
            ly = prod6/meds[y]
            eqw_ly = EQW[uname]["prod6"]/EQW[uname]["years"][y]
            rows[y] = dict(year_med=meds[y], loyo=ly, drop_pct=float(1-ly/prod6),
                           gt_1=bool(ly > 1), gt_144=bool(ly > 1.44),
                           eqw_loyo=float(eqw_ly), gt_eqw=bool(ly > eqw_ly),
                           ratio_vs_eqw_loyo=float(ly/eqw_ly),
                           log_contrib=float(np.log(meds[y])/np.log(prod6)) if prod6 > 0 and prod6 != 1 else float("nan"),
                           excess_log_contrib=float(np.log(meds[y]/EQW[uname]["years"][y]) /
                                                    np.log(prod6/EQW[uname]["prod6"]))
                           if prod6/EQW[uname]["prod6"] > 0 and prod6 != EQW[uname]["prod6"] else float("nan"),
                           per_seed_loyo_med=float(np.median(np.prod(
                               np.delete(fin_mat, YEARS.index(y), axis=0), axis=0))))
            log(f"LOYO {uname} cost={cost} drop={y} year_med={meds[y]:.4f} loyo={ly:.4f} "
                f"drop_pct={rows[y]['drop_pct']*100:.2f}% gt1={rows[y]['gt_1']} gt1.44={rows[y]['gt_144']} "
                f"eqw_loyo={eqw_ly:.4f} gt_eqw={rows[y]['gt_eqw']} ratio_vs_eqw={rows[y]['ratio_vs_eqw_loyo']:.4f} "
                f"log_contrib={rows[y]['log_contrib']*100:.2f}% "
                f"excess_log_contrib={rows[y]['excess_log_contrib']*100:.2f}% "
                f"per_seed_loyo_med={rows[y]['per_seed_loyo_med']:.4f}")
        max_y = max(YEARS, key=lambda y: rows[y]["log_contrib"])
        max_ex_y = max(YEARS, key=lambda y: rows[y]["excess_log_contrib"])
        worst_y = min(YEARS, key=lambda y: rows[y]["loyo"])
        loyo[str(cost)] = dict(prod6=prod6, per_seed_prod6_med=per_seed_prod6_med,
                               eqw_prod6=EQW[uname]["prod6"],
                               ratio_vs_eqw_prod6=float(prod6/EQW[uname]["prod6"]),
                               max_log_contrib_year=max_y,
                               max_log_contrib=rows[max_y]["log_contrib"],
                               max_excess_year=max_ex_y,
                               max_excess_contrib=rows[max_ex_y]["excess_log_contrib"],
                               min_loyo_year=worst_y, min_loyo=rows[worst_y]["loyo"],
                               rows={str(y): rows[y] for y in YEARS})
        log(f"LOYO_SUM {uname} cost={cost} prod6={prod6:.4f} per_seed_prod6_med={per_seed_prod6_med:.4f} "
            f"eqw_prod6={EQW[uname]['prod6']:.4f} ratio_vs_eqw={prod6/EQW[uname]['prod6']:.4f} "
            f"max_log_contrib={max_y}:{rows[max_y]['log_contrib']*100:.2f}% "
            f"max_excess_contrib={max_ex_y}:{rows[max_ex_y]['excess_log_contrib']*100:.2f}% "
            f"min_loyo=drop{worst_y}:{rows[worst_y]['loyo']:.4f}")

    # 判据 @0.5% (半宇宙才触发标注; full只报)
    rows05 = loyo["0.005"]["rows"]
    fails = [int(y) for y in YEARS
             if not rows05[str(y)]["gt_1"] or not rows05[str(y)]["gt_eqw"]]
    verdicts[uname] = fails
    log(f"CRITERION_CHECK {uname} cost=0.005 fail_drop_years={fails} "
        f"(LOYO<=1 or <=eqw_loyo) min_loyo={loyo['0.005']['min_loyo']:.4f} "
        f"at drop{loyo['0.005']['min_loyo_year']}")
    results["univ"][uname] = dict(funnel=funnel, full=full, wk_t_05=wk_t,
                                  contrast_curve_loyo_05={str(y): contrast[y] for y in YEARS},
                                  yearly={str(y): {k: v for k, v in yearly[y].items()} for y in YEARS},
                                  loyo=loyo, criterion_fail_drop_years_05=fails)

half_fails = {u: verdicts[u] for u in ("odd", "even")}
label = any(half_fails.values())
log(f"VERDICT halves_fail={half_fails} single_year_supported_label={label} "
    f"(label only; 2394 candidate not revoked/upgraded)")
results["verdict"] = dict(halves_fail=half_fails, single_year_supported_label=bool(label),
                          note="label only, do not revoke/upgrade 2394 candidate; "
                               "rolling OOS not done in this item (未核实)")
log("ROLLING_OOS 未核实（本项未做滚动样本外, 见2378）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
