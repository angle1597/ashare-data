#!/usr/bin/env python3
"""2524 W4袖季度收益分布奇偶: 2521口径W4单袖季分位/最差4季/季胜率与等权对照, 只描述.

W4袖构造同2517/2519逐字: 首板(LU[t]&~LU[t-1])+rp60<=0.5+主板+valid+~isST[t]+Cf[t]>=3,
en=t+1开盘落带[0.96,0.97]入场(en>s0), en+1收盘卖(停牌/跌停顺延exit_defer),
单票1万整手lot_f, 现金残差, 同日多信号rng(seed)抽1只, 单仓串行free=x+1,
成本退出cap=base*(1+f*(r-cost)); 代码末位奇偶分半原样.
季口径同2521(2516/2519月口径改日历季): 全期2021-01-04..2026-11-30, 30种子逐日
净值逐日取中位得中位曲线, 按日历季YYYY-Qn分组季收益(nquarters=24, 季收益=
季末净值/上季末净值-1, 首季2021-Q1以1为基且自01-04起为残季, 末季2026-Q4仅
10-11月至11-30亦为残季), p5/p10/p25/p50/p75/p90/p95、均值/标准差、最差4季
(标签+同季等权)、季胜率、负/零季占比、跑赢等权季占比; 三档成本0.25/0.5/1%,
0.5%为主. 对照同半等权同一日历季口径(未扣成本). 敏感性: 逐种子季收益30x24
合并(同季相关非独立)及各种子季胜率/最差季/中位季中位(p10/p90).
只描述: 不立规则、不扫阈值、不换分半、不升级; 无独立随机组合对照(未核实,同2512/2519);
正式过线=0, 纸面不动真钱. assert W4终值中位@0.5%奇2.1283/偶1.6787(2517/2519)、
等权奇1.3569/偶1.3691、信号奇124/偶123. 滚动样本外未核实. sha256 assert.
试验数: 1袖x2半x3档x30种子, 参数搜索=0.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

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
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS W4_single_sleeve x2halves x3costs x30seeds; param_search=0 threshold_scan=0 split=code_last_digit_only quarterly_descriptive_only=1")
log("NOTE quarterly description only; W4 construction verbatim 2517; no rule/threshold/split change; no upgrade; formal_pass=0; no independent random control (unverified, as 2512); rolling_oos unverified")
log("QUARTER_DEF primary=median-curve(30seeds daily median) calendar-quarter returns nquarters=24 first=2021-Q1(partial from 01-04, base1) last=2026-Q4(partial to 11-30, Oct-Nov only); quantiles p5/p10/p25/p50/p75/p90/p95 linear interp; win_share=ret>0; eqw same half/quarters; sensitivity=pooled seed-quarters 30x24 correlated")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

# ---------- W4 (2517逐字) ----------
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

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30)):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en])))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
                         n_open_end=int(sum(1 for z in taken if not z["realized"]))))
    return runs

# ---------- 2516/2521季/周统计工具 ----------
years = list(range(2021, 2027))
dts_full = days[s0:e0+1]

def weekly(curve, a, b):
    dts = pd.to_datetime(days[a:b+1])
    iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9, "weekly product != terminal"
    return wr

def tail_stats(wr):
    qs = {f"p{q}": float(np.percentile(wr, q)) for q in (5,10,25,50,75,90,95)}
    return dict(n=int(len(wr)), mean=float(wr.mean()), std=float(wr.std(ddof=1)),
                min=float(wr.min()), max=float(wr.max()),
                win_share=float((wr>0).mean()), neg_share=float((wr<0).mean()),
                zero_share=float((wr==0).mean()), **qs,
                worst4_mean=float(np.sort(wr)[:4].mean()),
                best4_mean=float(np.sort(wr)[-4:].mean()))

def quarterly(curve, a, b):
    labs = [f"{x[:4]}-Q{(int(x[5:7])-1)//3+1}" for x in days[a:b+1]]
    groups = {}
    for i, l in enumerate(labs): groups.setdefault(l, []).append(i)
    keys = list(groups.keys()); ext = np.concatenate([[1.0], curve])
    mr = np.array([ext[groups[k][-1]+1]/ext[groups[k][0]]-1 for k in keys])
    assert abs(np.prod(1+mr) - curve[-1]) < 1e-9, "quarterly product != terminal"
    return mr, keys

EXPECT = {"odd": dict(w4_med05=2.1283, eqw=1.3569, signals=124, sig_days=106, trades_med=97),
          "even": dict(w4_med05=1.6787, eqw=1.3691, signals=123, sig_days=103, trades_med=85)}
results = dict(task="2524 W4 single-sleeve quarterly-return distribution odd/even quantiles/worst4/win-rate vs EQW, descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="W4 single sleeve x2halves x3costs x30seeds; param_search=0 threshold_scan=0 split=code_last_digit; quarterly descriptive only",
               quarter_def="primary median-curve calendar-quarter returns nquarters=24 (2021-Q1 partial base1 .. 2026-Q4 partial to 11-30); quantiles p5..p95; win ret>0; worst4; eqw same half/quarters; pooled seed-quarter sensitivity correlated; no rule/threshold/split change; no upgrade",
               random_control="no independent random control, unverified (as 2512)",
               rolling_oos="unverified (not run in this item)",
               halves={})

for hname, par in [("odd", 1), ("even", 0)]:
    exp = EXPECT[hname]
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    n_sig = int(sum(len(v) for v in sig.values()))
    log(f"FUNNEL W4 {hname} univ_main={int((main&(parity==par)).sum())} signals={n_sig} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    assert (n_sig, len(sig)) == (exp["signals"], exp["sig_days"]), "2517 funnel mismatch STOP"

    hmret = eqw_mret(par)
    eqw_curve_full = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve_full])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    eqw_year = {}
    for y in years:
        idx = [i for i, x in enumerate(dts_full) if int(x[:4]) == y]
        base = eqw_curve_full[idx[0]-1] if idx[0] > 0 else 1.0
        eqw_year[y] = float(eqw_curve_full[idx[-1]]/base)
    log(f"EQW {hname} terminal={eqw_curve_full[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
        " ".join(f"{y}={eqw_year[y]:.4f}" for y in years) + f" expect2517={exp['eqw']}")
    assert round(float(eqw_curve_full[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"

    curves_by_cost = []
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        curves_by_cost.append(np.array([r["curve"] for r in runs]))
        if cost == COSTS[CI]:
            trades_med = float(np.median([len(r["trades"]) for r in runs]))
            trades_min = int(min(len(r["trades"]) for r in runs))
            trades_max = int(max(len(r["trades"]) for r in runs))
            open_end_med = float(np.median([r["n_open_end"] for r in runs]))
    curves05 = curves_by_cost[CI]
    assert round(float(np.median(curves05[:, -1])), 4) == exp["w4_med05"], "2517 W4 med mismatch STOP"
    assert trades_med == exp["trades_med"], "2517 trades mismatch STOP"
    log(f"REPRO_ASSERT {hname} w4_med05={np.median(curves05[:, -1]):.4f} expect2517={exp['w4_med05']} "
        f"trades_med={trades_med:g} trades_range={trades_min}..{trades_max} open_end_med={open_end_med:g}")

    we = weekly(eqw_curve_full, s0, e0)
    t_seed_eq, t_seed_0 = [], []
    for k in range(30):
        wk_ = weekly(curves05[k], s0, e0)
        t_seed_eq.append(stats.ttest_rel(wk_, we).statistic)
        t_seed_0.append(stats.ttest_1samp(wk_, 0).statistic)
    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    full_by_cost = []
    for c, cost in enumerate(COSTS):
        cur = curves_by_cost[c]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rec = dict(cost=cost, med=float(np.median(cur[:, -1])),
                   p10=float(np.percentile(cur[:, -1], 10)), p90=float(np.percentile(cur[:, -1], 90)),
                   mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years])
        rec["diff_vs_eqw"] = rec["med"] - float(eqw_curve_full[-1])
        rec["ratio_vs_eqw"] = rec["med"] / float(eqw_curve_full[-1])
        full_by_cost.append(rec)
        log(f"FULL {hname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_seed_med={rec['mdd_seed_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
            f" eqw={eqw_curve_full[-1]:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"trades_med={trades_med:g} trades_range={trades_min}..{trades_max}")
    log(f"FULL_WEEKLY {hname} nweeks={len(we)} wk_t_vs0_seed_med={np.median(t_seed_0):.3f} "
        f"wk_t_vsEQW_seed_med={np.median(t_seed_eq):.3f} wk_t_vsEQW_seed_p10={np.percentile(t_seed_eq,10):.3f} "
        f"wk_t_vsEQW_seed_p90={np.percentile(t_seed_eq,90):.3f} (ISO year-week)")

    # ===== 季分布 (本项唯一新增, 只描述) =====
    me, labels = quarterly(eqw_curve_full, s0, e0)
    assert len(labels) == 24 and labels[0] == "2021-Q1" and labels[-1] == "2026-Q4", "quarter labels mismatch STOP"
    eqw_m = tail_stats(me)
    eqw_worst_idx = np.argsort(me)[:4]
    log(f"QUARTER_EQW {hname} nquarters={eqw_m['n']} mean={eqw_m['mean']:.5f} std={eqw_m['std']:.5f} "
        f"p5={eqw_m['p5']:.4f} p10={eqw_m['p10']:.4f} p25={eqw_m['p25']:.4f} p50={eqw_m['p50']:.4f} "
        f"p75={eqw_m['p75']:.4f} p90={eqw_m['p90']:.4f} p95={eqw_m['p95']:.4f} min={eqw_m['min']:.4f} max={eqw_m['max']:.4f} "
        f"win_share={eqw_m['win_share']:.4f} neg_share={eqw_m['neg_share']:.4f} zero_share={eqw_m['zero_share']:.4f} "
        f"worst4_mean={eqw_m['worst4_mean']:.4f} best4_mean={eqw_m['best4_mean']:.4f}")
    quarter_by_cost = []
    med_mr05 = None
    for c, cost in enumerate(COSTS):
        med_curve_c = np.median(curves_by_cost[c], axis=0)
        mr, labs_c = quarterly(med_curve_c, s0, e0)
        assert labs_c == labels
        if c == CI: med_mr05 = mr
        ms = tail_stats(mr)
        widx = np.argsort(mr)[:4]
        worst4 = [dict(quarter=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]),
                       diff=float(mr[i]-me[i])) for i in widx]
        bidx = np.argsort(mr)[-4:][::-1]
        best4 = [dict(quarter=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]),
                      diff=float(mr[i]-me[i])) for i in bidx]
        beat = float((mr > me).mean())
        quarter_by_cost.append(dict(cost=cost, **ms, worst4=worst4, best4=best4,
                                  beat_eqw_share=beat,
                                  diff_vs_eqw_p5=float(ms["p5"]-eqw_m["p5"]),
                                  diff_vs_eqw_p50=float(ms["p50"]-eqw_m["p50"]),
                                  win_diff_vs_eqw=float(ms["win_share"]-eqw_m["win_share"])))
        log(f"QUARTER_MEDCURVE {hname} cost={cost} nquarters={ms['n']} mean={ms['mean']:.5f} std={ms['std']:.5f} "
            f"p5={ms['p5']:.4f} p10={ms['p10']:.4f} p25={ms['p25']:.4f} p50={ms['p50']:.4f} "
            f"p75={ms['p75']:.4f} p90={ms['p90']:.4f} p95={ms['p95']:.4f} min={ms['min']:.4f} max={ms['max']:.4f} "
            f"win_share={ms['win_share']:.4f} neg_share={ms['neg_share']:.4f} zero_share={ms['zero_share']:.4f} "
            f"beat_eqw_share={beat:.4f} worst4_mean={ms['worst4_mean']:.4f} best4_mean={ms['best4_mean']:.4f} "
            f"vsEQW p5diff={ms['p5']-eqw_m['p5']:+.4f} p50diff={ms['p50']-eqw_m['p50']:+.4f} "
            f"windiff={ms['win_share']-eqw_m['win_share']:+.4f}")
        if c == CI:
            for rank, w_ in enumerate(worst4, 1):
                log(f"WORST4 {hname} rank={rank} quarter={w_['quarter']} ret={w_['ret']:.4f} "
                    f"eqw_same_quarter={w_['eqw_ret']:.4f} diff={w_['diff']:+.4f}")
            for rank, w_ in enumerate(best4, 1):
                log(f"BEST4 {hname} rank={rank} quarter={w_['quarter']} ret={w_['ret']:.4f} "
                    f"eqw_same_quarter={w_['eqw_ret']:.4f} diff={w_['diff']:+.4f}")
    eqw_worst4 = [dict(quarter=labels[i], ret=float(me[i]), w4_same_quarter=float(med_mr05[i]),
                       diff=float(med_mr05[i]-me[i])) for i in eqw_worst_idx]
    for rank, w_ in enumerate(eqw_worst4, 1):
        log(f"WORST4_EQW {hname} rank={rank} quarter={w_['quarter']} eqw_ret={w_['ret']:.4f} "
            f"w4_same_quarter={w_['w4_same_quarter']:.4f} diff={w_['diff']:+.4f}")
    overlap = len(set(labels[i] for i in np.argsort(med_mr05)[:4]) & set(labels[i] for i in eqw_worst_idx))
    diff_mr = med_mr05 - me
    diff_m = tail_stats(diff_mr)
    log(f"QUARTER_DIFF {hname} w4_minus_eqw_quarterly mean={diff_m['mean']:.5f} std={diff_m['std']:.5f} "
        f"p5={diff_m['p5']:.4f} p10={diff_m['p10']:.4f} p25={diff_m['p25']:.4f} p50={diff_m['p50']:.4f} "
        f"p75={diff_m['p75']:.4f} p90={diff_m['p90']:.4f} p95={diff_m['p95']:.4f} min={diff_m['min']:.4f} max={diff_m['max']:.4f} "
        f"beat_share={diff_m['win_share']:.4f} neg_share={diff_m['neg_share']:.4f} worst4_overlap_quarters={overlap}/4")
    seg_m = {}
    for seg_name, sel in (("2021-2023", [i for i,l in enumerate(labels) if int(l[:4])<=2023]),
                          ("2024-2026", [i for i,l in enumerate(labels) if int(l[:4])>=2024])):
        a_ = tail_stats(med_mr05[sel]); b_ = tail_stats(me[sel])
        seg_m[seg_name] = dict(w4=dict(**a_, beat_eqw_share=float((med_mr05[sel]>me[sel]).mean())), eqw=b_)
        log(f"QUARTER_SEG {hname} {seg_name} nquarters={a_['n']} w4 mean={a_['mean']:.5f} p5={a_['p5']:.4f} "
            f"p50={a_['p50']:.4f} p95={a_['p95']:.4f} min={a_['min']:.4f} win={a_['win_share']:.4f} "
            f"zero={a_['zero_share']:.4f} beat_eqw={float((med_mr05[sel]>me[sel]).mean()):.4f} | eqw mean={b_['mean']:.5f} p5={b_['p5']:.4f} "
            f"p50={b_['p50']:.4f} p95={b_['p95']:.4f} min={b_['min']:.4f} win={b_['win_share']:.4f}")
    yr_m = {}
    for y in years:
        sel=[i for i,l in enumerate(labels) if int(l[:4])==y]
        a_=tail_stats(med_mr05[sel]); b_=tail_stats(me[sel])
        yr_m[str(y)]=dict(nquarters=len(sel), w4_win=a_["win_share"], eqw_win=b_["win_share"],
                          beat_eqw_share=float((med_mr05[sel]>me[sel]).mean()),
                          w4_p50=a_["p50"], eqw_p50=b_["p50"], w4_zero=a_["zero_share"])
        log(f"QUARTER_YEAR {hname} {y} nquarters={len(sel)} w4_win={a_['win_share']:.4f} eqw_win={b_['win_share']:.4f} "
            f"beat_eqw={float((med_mr05[sel]>me[sel]).mean()):.4f} w4_p50={a_['p50']:.4f} eqw_p50={b_['p50']:.4f} w4_zero={a_['zero_share']:.4f}")
    seed_mr = np.array([quarterly(curves05[k], s0, e0)[0] for k in range(30)])
    pooled = tail_stats(seed_mr.ravel())
    per_seed = [tail_stats(seed_mr[k]) for k in range(30)]
    def seed_agg(key):
        v = np.array([d[key] for d in per_seed])
        return dict(med=float(np.median(v)), p10=float(np.percentile(v,10)), p90=float(np.percentile(v,90)))
    beat_seed = np.array([float((seed_mr[k]>me).mean()) for k in range(30)])
    pooled_rec = dict(cost=COSTS[CI], n_seed_quarters=int(seed_mr.size), **pooled,
                      per_seed_win_share=seed_agg("win_share"), per_seed_min=seed_agg("min"),
                      per_seed_p50=seed_agg("p50"), per_seed_p5=seed_agg("p5"),
                      per_seed_zero_share=seed_agg("zero_share"),
                      per_seed_beat_eqw=dict(med=float(np.median(beat_seed)),
                                             p10=float(np.percentile(beat_seed,10)),
                                             p90=float(np.percentile(beat_seed,90))),
                      note="30 seeds x 24 quarters pooled; same-quarter seeds correlated, not independent")
    log(f"QUARTER_POOLED_SEEDQUARTER {hname} cost=0.005 n={seed_mr.size} mean={pooled['mean']:.5f} std={pooled['std']:.5f} "
        f"p5={pooled['p5']:.4f} p10={pooled['p10']:.4f} p25={pooled['p25']:.4f} p50={pooled['p50']:.4f} "
        f"p75={pooled['p75']:.4f} p90={pooled['p90']:.4f} p95={pooled['p95']:.4f} min={pooled['min']:.4f} max={pooled['max']:.4f} "
        f"win_share={pooled['win_share']:.4f} neg_share={pooled['neg_share']:.4f} zero_share={pooled['zero_share']:.4f} "
        f"(correlated seed-quarters, sensitivity only)")
    log(f"QUARTER_PERSEED {hname} win_share med={pooled_rec['per_seed_win_share']['med']:.4f} "
        f"p10={pooled_rec['per_seed_win_share']['p10']:.4f} p90={pooled_rec['per_seed_win_share']['p90']:.4f} | "
        f"beat_eqw med={pooled_rec['per_seed_beat_eqw']['med']:.4f} p10={pooled_rec['per_seed_beat_eqw']['p10']:.4f} "
        f"p90={pooled_rec['per_seed_beat_eqw']['p90']:.4f} | worst_quarter med={pooled_rec['per_seed_min']['med']:.4f} "
        f"p10={pooled_rec['per_seed_min']['p10']:.4f} p90={pooled_rec['per_seed_min']['p90']:.4f} | "
        f"p50 med={pooled_rec['per_seed_p50']['med']:.4f} p5 med={pooled_rec['per_seed_p5']['med']:.4f} "
        f"zero_share med={pooled_rec['per_seed_zero_share']['med']:.4f}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(signals=n_sig, signal_entry_days=len(sig),
                    trades_med=trades_med, trades_min=trades_min, trades_max=trades_max,
                    open_end_med=open_end_med),
        eqw_yearly={str(y): eqw_year[y] for y in years},
        quarter_median_curve_by_cost=quarter_by_cost,
        quarter_eqw=dict(**eqw_m, worst4=eqw_worst4),
        quarter_diff_vs_eqw=dict(**diff_m, worst4_overlap_quarters=int(overlap)),
        quarter_segments=seg_m, quarter_yearly=yr_m,
        quarter_pooled_seedquarter=pooled_rec,
        formal_pass=0,
        full=dict(seeds="0-29", by_cost=full_by_cost,
                  trades_med=trades_med, trades_min=trades_min, trades_max=trades_max,
                  weekly_nweeks=int(len(we)),
                  wk_t_vs0_seed_med=float(np.median(t_seed_0)),
                  wk_t_vsEQW_seed_med=float(np.median(t_seed_eq)),
                  wk_t_vsEQW_seed_p10=float(np.percentile(t_seed_eq, 10)),
                  wk_t_vsEQW_seed_p90=float(np.percentile(t_seed_eq, 90)),
                  expect2517_w4_med05=exp["w4_med05"]),
        eqw_full=dict(terminal=float(eqw_curve_full[-1]), mdd=eqw_mdd, expect2517=exp["eqw"]),
    )

log("NOTE descriptive quarterly only; no new rule/threshold/split; W4 single sleeve only; formal_pass=0; rolling_oos unverified")
log("DONE")
results["formal_pass"]=0
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
