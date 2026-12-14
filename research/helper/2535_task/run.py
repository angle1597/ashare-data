#!/usr/bin/env python3
"""2535 确定性冷门袖年度收益分布奇偶: det单袖年收益/最差年/年胜率与open_low及等权对照, 只描述.

det构造同2529(2462确定性引擎): elig内r20分位>0.6且off60<=0.2且amt_raw<=0.2
(分位各半elig内), 大盘门above[s], 8槽各1/8持10日, s收盘信号->t=s+1开盘入,
同日候选按amt_raw[t-1]升序(并列代码序)确定性填空槽, 截尾累乘价P,
成本卖出cap*=(1+r-cost), T+1. open_low同2521/2492: 同一候选池30种子
rng((k,t))shuffle随机填槽, 中位曲线对照(2504: 同一候选池两种选票方式,
同一赌注不可互作独立确认). 年口径同2531: 全期2021-01-04..2026-11-30,
日历年YYYY年收益(nyears=6, 年末/上年末-1, 2021残年自01-04以1为基,
2026残年1-11月至11-30), det单路径曲线/open中位曲线/同半等权(未扣成本)
同一口径; p5..p95/均值/标准差/最差年/最好年/年胜率/负零年/跑赢等权与
跑赢open占比; 三档成本0.25/0.5/1%, 0.5%为主. 敏感性: open逐种子年收益
30x6合并(同年相关非独立). n=6极小分位仅描述. 只描述不立规则/不扫阈值/
不换分半/不升级; 正式过线=0; 纸面不动真钱. assert det@0.5%奇1.8854/偶2.2684,
open_low中位奇1.8033/偶2.2007, 等权奇1.3569/偶1.3691. 滚动样本外未核实.
试验数: 2半x(det1路径+open30种子)x3档; 参数搜索=0.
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
COSTS = (0.0025, 0.005, 0.01); CI = 1; ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS 2halves x (det_1path + open_low_30seeds) x3costs; param_search=0 threshold_scan=0 split=code_last_digit_only yearly_descriptive_only=1")
log("NOTE yearly description only; det verbatim 2529, open_low verbatim 2521 same candidate pool (2504 same bet, no independent confirmation); no rule/threshold/split change; no upgrade; formal_pass=0; rolling_oos unverified")
log("YEAR_DEF det single-path curve / open_low median-curve(30seeds daily median) / eqw same half, calendar-year returns nyears=6 first=2021(partial from 01-04, base1) last=2026(partial Jan-Nov to 11-30); quantiles p5..p95 linear interp (n=6 coarse); win_share=ret>0; worst/best year; sensitivity=open pooled seed-years 30x6 correlated")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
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

def cand_lists(mask):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & exec_ok[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, a, b, mode, K=8, Hd=10):
    """mode=det: amt升序单路径; mode=open: 30种子shuffle. 返回curves[n,ndays,3cost],ntr,nent."""
    nc = len(COSTS); nsim = 1 if mode == "det" else 30
    curves = []; ntrs = []; nents = []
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
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
    return np.array(curves), np.array(ntrs), np.array(nents)

years = list(range(2021, 2027)); dts_full = days[s0:e0+1]
sig_days = list(range(s0-1, e0-1)); gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")

def weekly(curve):
    dts = pd.to_datetime(dts_full); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9
    return wr

def tail_stats(wr):
    qs = {f"p{q}": float(np.percentile(wr, q)) for q in (5,10,25,50,75,90,95)}
    return dict(n=int(len(wr)), mean=float(wr.mean()), std=float(wr.std(ddof=1)),
                min=float(wr.min()), max=float(wr.max()),
                win_share=float((wr>0).mean()), neg_share=float((wr<0).mean()),
                zero_share=float((wr==0).mean()), **qs,
                worst2_mean=float(np.sort(wr)[:2].mean()),
                best2_mean=float(np.sort(wr)[-2:].mean()))

def yearly(curve):
    labs = [x[:4] for x in dts_full]; groups = {}
    for i, l in enumerate(labs): groups.setdefault(l, []).append(i)
    keys = list(groups.keys()); ext = np.concatenate([[1.0], curve])
    mr = np.array([ext[groups[k][-1]+1]/ext[groups[k][0]]-1 for k in keys])
    assert abs(np.prod(1+mr) - curve[-1]) < 1e-9, "yearly product != terminal"
    return mr, keys

def ratio_med(cur, y0, y1):
    idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return float(np.median(cur[:, idx[-1]]/base))

EXPECT = {"odd": dict(det=1.8854, open=1.8033, eqw=1.3569, elig=1999421, cand=4368, trad=2940),
          "even": dict(det=2.2684, open=2.2007, eqw=1.3691, elig=1913930, cand=3954, trad=2822)}
results = dict(task="2535 deterministic cold sleeve yearly-return distribution odd/even worst-year/win-rate vs open_low and EQW, descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="2halves x (det1path + open30seeds) x3costs; param_search=0 threshold_scan=0 split=code_last_digit; yearly descriptive only",
               year_def="det single-path / open median-curve / eqw calendar-year returns nyears=6 (2021 partial base1 from 01-04 .. 2026 partial Jan-Nov to 11-30); quantiles p5..p95 n=6 coarse; win ret>0; worst/best year; open pooled seed-year sensitivity correlated; same candidate pool (2504); no rule/threshold/split change; no upgrade",
               rolling_oos="unverified (not run in this item)", formal_pass=0, halves={})

for hname, par in [("odd", 1), ("even", 0)]:
    exp = EXPECT[hname]
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(off60, elig) <= 0.2) & (pct_within(amt_raw, elig) <= 0.2)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    assert (elig_sd, cand_sd, trad_sd) == (exp["elig"], exp["cand"], exp["trad"]), "funnel mismatch STOP"
    cands = cand_lists(mask)
    det_cur, det_ntr, det_nent = run_cold(cands, s0, e0, "det")
    open_cur, open_ntr, open_nent = run_cold(cands, s0, e0, "open")
    m = main & (parity == par)[None, :] & traded & ~bad
    hmret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    eqw_curve = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    assert round(float(det_cur[0, -1, CI]), 4) == exp["det"], "det repro STOP"
    assert round(float(np.median(open_cur[:, -1, CI])), 4) == exp["open"], "open repro STOP"
    assert round(float(eqw_curve[-1]), 4) == exp["eqw"], "eqw repro STOP"
    log(f"REPRO_ASSERT {hname} det05={det_cur[0,-1,CI]:.4f} expect={exp['det']} open_med05={np.median(open_cur[:,-1,CI]):.4f} expect={exp['open']} eqw={eqw_curve[-1]:.4f} expect={exp['eqw']} det_trades={det_ntr[0]} det_entries={det_nent[0]} open_trades_med={np.median(open_ntr):g} OK")
    we = weekly(eqw_curve); wd = weekly(det_cur[0, :, CI])
    t_det_eq = float(stats.ttest_rel(wd, we).statistic); t_det_0 = float(stats.ttest_1samp(wd, 0).statistic)
    t_open_eq = [float(stats.ttest_rel(weekly(open_cur[k, :, CI]), we).statistic) for k in range(30)]
    log(f"FULL_WEEKLY {hname} nweeks={len(we)} det_wk_t_vs0={t_det_0:.3f} det_wk_t_vsEQW={t_det_eq:.3f} open_wk_t_vsEQW_seed_med={np.median(t_open_eq):.3f} p10={np.percentile(t_open_eq,10):.3f} p90={np.percentile(t_open_eq,90):.3f}")
    full_by_cost = []
    for c, cost in enumerate(COSTS):
        dc = det_cur[:, :, c]; oc = open_cur[:, :, c]
        def mdd_of(cur):
            ext = np.hstack([np.ones((len(cur), 1)), cur])
            return (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rec = dict(cost=cost, det_term=float(dc[0, -1]), det_mdd=float(mdd_of(dc)[0]),
                   det_segs=[ratio_med(dc, 2021, 2023), ratio_med(dc, 2024, 2026)],
                   det_yearly=[ratio_med(dc, y, y) for y in years],
                   open_med=float(np.median(oc[:, -1])), open_p10=float(np.percentile(oc[:, -1], 10)),
                   open_p90=float(np.percentile(oc[:, -1], 90)),
                   open_mdd_seed_med=float(np.median(mdd_of(oc))), open_mdd_worst=float(mdd_of(oc).min()),
                   open_segs=[ratio_med(oc, 2021, 2023), ratio_med(oc, 2024, 2026)],
                   open_yearly=[ratio_med(oc, y, y) for y in years],
                   eqw_term=float(eqw_curve[-1]))
        rec["det_diff_eqw"] = rec["det_term"] - rec["eqw_term"]
        rec["det_ratio_eqw"] = rec["det_term"] / rec["eqw_term"]
        rec["det_diff_open"] = rec["det_term"] - rec["open_med"]
        full_by_cost.append(rec)
        log(f"FULL {hname} cost={cost} det={rec['det_term']:.4f} det_mdd={rec['det_mdd']:.4f} det_seg={rec['det_segs'][0]:.4f}/{rec['det_segs'][1]:.4f} det_yrs=" +
            ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["det_yearly"])) +
            f" open_med={rec['open_med']:.4f} open_p10={rec['open_p10']:.4f} open_p90={rec['open_p90']:.4f} open_mdd_seed_med={rec['open_mdd_seed_med']:.4f} open_seg={rec['open_segs'][0]:.4f}/{rec['open_segs'][1]:.4f} open_yrs=" +
            ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["open_yearly"])) +
            f" eqw={rec['eqw_term']:.4f} det_diff_eqw={rec['det_diff_eqw']:+.4f} det_ratio_eqw={rec['det_ratio_eqw']:.4f} det_diff_open={rec['det_diff_open']:+.4f}")

    # ===== 年分布 =====
    me, labels = yearly(eqw_curve)
    assert len(labels) == 6 and labels[0] == "2021" and labels[-1] == "2026"
    eqw_m = tail_stats(me)
    log(f"YEAR_EQW {hname} nyears=6 mean={eqw_m['mean']:.5f} std={eqw_m['std']:.5f} p5={eqw_m['p5']:.4f} p10={eqw_m['p10']:.4f} p25={eqw_m['p25']:.4f} p50={eqw_m['p50']:.4f} p75={eqw_m['p75']:.4f} p90={eqw_m['p90']:.4f} p95={eqw_m['p95']:.4f} min={eqw_m['min']:.4f} max={eqw_m['max']:.4f} win={eqw_m['win_share']:.4f} neg={eqw_m['neg_share']:.4f} zero={eqw_m['zero_share']:.4f} worst2={eqw_m['worst2_mean']:.4f} best2={eqw_m['best2_mean']:.4f}")
    year_by_cost = []; det_mr05 = open_mr05 = None
    for c, cost in enumerate(COSTS):
        mr_d, _ = yearly(det_cur[0, :, c])
        mr_o, _ = yearly(np.median(open_cur[:, :, c], axis=0))
        if c == CI: det_mr05, open_mr05 = mr_d, mr_o
        entry = dict(cost=cost)
        for name, mr in (("det", mr_d), ("open", mr_o)):
            ms = tail_stats(mr); widx = np.argsort(mr)[:2]; bidx = np.argsort(mr)[-2:][::-1]
            entry[name] = dict(**ms,
                worst_year=dict(year=labels[widx[0]], ret=float(mr[widx[0]]), eqw_ret=float(me[widx[0]]), diff=float(mr[widx[0]]-me[widx[0]])),
                best_year=dict(year=labels[bidx[0]], ret=float(mr[bidx[0]]), eqw_ret=float(me[bidx[0]]), diff=float(mr[bidx[0]]-me[bidx[0]])),
                worst2=[dict(year=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]), diff=float(mr[i]-me[i])) for i in widx],
                best2=[dict(year=labels[i], ret=float(mr[i]), eqw_ret=float(me[i]), diff=float(mr[i]-me[i])) for i in bidx],
                yearly_rets={labels[i]: float(mr[i]) for i in range(6)},
                beat_eqw_share=float((mr > me).mean()))
            log(f"YEAR_{name.upper()} {hname} cost={cost} nyears=6 mean={ms['mean']:.5f} std={ms['std']:.5f} p5={ms['p5']:.4f} p10={ms['p10']:.4f} p25={ms['p25']:.4f} p50={ms['p50']:.4f} p75={ms['p75']:.4f} p90={ms['p90']:.4f} p95={ms['p95']:.4f} min={ms['min']:.4f} max={ms['max']:.4f} win={ms['win_share']:.4f} neg={ms['neg_share']:.4f} zero={ms['zero_share']:.4f} beat_eqw={float((mr>me).mean()):.4f} worst2={ms['worst2_mean']:.4f} best2={ms['best2_mean']:.4f} worst_year={labels[widx[0]]}:{mr[widx[0]]:.4f} best_year={labels[bidx[0]]}:{mr[bidx[0]]:.4f} vsEQW p5diff={ms['p5']-eqw_m['p5']:+.4f} p50diff={ms['p50']-eqw_m['p50']:+.4f} windiff={ms['win_share']-eqw_m['win_share']:+.4f}")
        entry["det_beat_open_share"] = float((mr_d > mr_o).mean())
        year_by_cost.append(entry)
    for i in range(6):
        tag = "partial_from_01-04" if labels[i] == "2021" else ("partial_Jan-Nov_to_11-30" if labels[i] == "2026" else "full")
        log(f"YEAR_ROW {hname} year={labels[i]} {tag} det={det_mr05[i]:.4f} open={open_mr05[i]:.4f} eqw={me[i]:.4f} det-eqw={det_mr05[i]-me[i]:+.4f} det-open={det_mr05[i]-open_mr05[i]:+.4f}")
    for name, mr in (("det", det_mr05), ("open", open_mr05)):
        for rank, i in enumerate(np.argsort(mr)[:2], 1):
            log(f"WORST2_{name.upper()} {hname} rank={rank} year={labels[i]} ret={mr[i]:.4f} eqw_same={me[i]:.4f} diff={mr[i]-me[i]:+.4f}")
        for rank, i in enumerate(np.argsort(mr)[-2:][::-1], 1):
            log(f"BEST2_{name.upper()} {hname} rank={rank} year={labels[i]} ret={mr[i]:.4f} eqw_same={me[i]:.4f} diff={mr[i]-me[i]:+.4f}")
    diffs = {}
    for name, dm in (("det-eqw", det_mr05-me), ("det-open", det_mr05-open_mr05), ("open-eqw", open_mr05-me)):
        ds = tail_stats(dm); diffs[name] = ds
        log(f"YEAR_DIFF {hname} {name} mean={ds['mean']:.5f} std={ds['std']:.5f} p5={ds['p5']:.4f} p25={ds['p25']:.4f} p50={ds['p50']:.4f} p75={ds['p75']:.4f} p95={ds['p95']:.4f} min={ds['min']:.4f} max={ds['max']:.4f} beat_share={ds['win_share']:.4f} neg_share={ds['neg_share']:.4f}")
    seg_m = {}
    for seg_name, sel in (("2021-2023", [0,1,2]), ("2024-2026", [3,4,5])):
        rec = {}
        for name, mr in (("det", det_mr05), ("open", open_mr05), ("eqw", me)):
            rec[name] = tail_stats(mr[sel])
        rec["det_beat_eqw"] = float((det_mr05[sel] > me[sel]).mean())
        rec["det_beat_open"] = float((det_mr05[sel] > open_mr05[sel]).mean())
        seg_m[seg_name] = rec
        log(f"YEAR_SEG {hname} {seg_name} nyears=3 det mean={rec['det']['mean']:.5f} p50={rec['det']['p50']:.4f} min={rec['det']['min']:.4f} win={rec['det']['win_share']:.4f} beat_eqw={rec['det_beat_eqw']:.4f} beat_open={rec['det_beat_open']:.4f} | open mean={rec['open']['mean']:.5f} p50={rec['open']['p50']:.4f} min={rec['open']['min']:.4f} win={rec['open']['win_share']:.4f} | eqw mean={rec['eqw']['mean']:.5f} p50={rec['eqw']['p50']:.4f} min={rec['eqw']['min']:.4f} win={rec['eqw']['win_share']:.4f}")
    seed_mr = np.array([yearly(open_cur[k, :, CI])[0] for k in range(30)])
    pooled = tail_stats(seed_mr.ravel()); per_seed = [tail_stats(seed_mr[k]) for k in range(30)]
    def seed_agg(key):
        v = np.array([x[key] for x in per_seed])
        return dict(med=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)))
    beat_seed = np.array([float((seed_mr[k] > me).mean()) for k in range(30)])
    pooled_rec = dict(cost=COSTS[CI], n_seed_years=int(seed_mr.size), **pooled,
                      per_seed_win_share=seed_agg("win_share"), per_seed_min=seed_agg("min"),
                      per_seed_p50=seed_agg("p50"),
                      per_seed_beat_eqw=dict(med=float(np.median(beat_seed)), p10=float(np.percentile(beat_seed,10)), p90=float(np.percentile(beat_seed,90))),
                      note="30 seeds x 6 years pooled; same-year seeds correlated, not independent")
    log(f"YEAR_POOLED_OPEN {hname} cost=0.005 n={seed_mr.size} mean={pooled['mean']:.5f} std={pooled['std']:.5f} p5={pooled['p5']:.4f} p25={pooled['p25']:.4f} p50={pooled['p50']:.4f} p75={pooled['p75']:.4f} p95={pooled['p95']:.4f} min={pooled['min']:.4f} max={pooled['max']:.4f} win={pooled['win_share']:.4f} neg={pooled['neg_share']:.4f} zero={pooled['zero_share']:.4f} (correlated, sensitivity only)")
    log(f"YEAR_PERSEED_OPEN {hname} win med={pooled_rec['per_seed_win_share']['med']:.4f} p10={pooled_rec['per_seed_win_share']['p10']:.4f} p90={pooled_rec['per_seed_win_share']['p90']:.4f} beat_eqw med={pooled_rec['per_seed_beat_eqw']['med']:.4f} worst_year med={pooled_rec['per_seed_min']['med']:.4f} p10={pooled_rec['per_seed_min']['p10']:.4f} p90={pooled_rec['per_seed_min']['p90']:.4f} p50 med={pooled_rec['per_seed_p50']['med']:.4f}")
    results["halves"][hname] = dict(parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                    gate_open_days=gate_open, signal_days=len(sig_days),
                    det_trades=int(det_ntr[0]), det_entries=int(det_nent[0]),
                    open_trades_med=float(np.median(open_ntr)),
                    open_trades_min=int(open_ntr.min()), open_trades_max=int(open_ntr.max())),
        full_by_cost=full_by_cost, eqw_mdd=eqw_mdd,
        weekly=dict(nweeks=int(len(we)), det_t_vs0=t_det_0, det_t_vs_eqw=t_det_eq,
                    open_t_vs_eqw_seed_med=float(np.median(t_open_eq))),
        year_by_cost=year_by_cost,
        year_eqw=dict(**eqw_m, yearly_rets={labels[i]: float(me[i]) for i in range(6)}),
        year_diffs=diffs, year_segments=seg_m, year_pooled_open=pooled_rec, formal_pass=0)

log("NOTE descriptive yearly only; det vs open same candidate pool same bet (2504), no independent confirmation; formal_pass=0; rolling_oos unverified")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh: json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
