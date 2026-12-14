#!/usr/bin/env python3
"""2452 冷门单因子版: 只amt/只off60/只r20三版 (其余口径不变), 与2446消融互证.
复用2394冷门引擎: elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2,
8槽各1/8持10日, 信号s收盘->t=s+1开盘入场, 大盘门above[s](全主板等权>20日均线),
候选先过滤次日开盘可成交再rng((seed,t))抽, 30种子, 截尾累乘价P, 成本卖出cap*=(1+r-cost).
基线assert @0.5%: 全2.8759/奇1.8033/偶2.2007 (4位小数).
三版单因子: only_amt(amt_raw分位<=0.2)/only_off60(off60分位<=0.2)/only_r20(r20分位>0.6); 基线三因子同跑作assert与对照;
分位仍在各宇宙(full/odd/even)elig内重算, 候选池扩大后同门同八槽同种子.
报候选数/笔数/终值中位p10p90/周t vs等权/两段/三档成本(0.25/0.5/1%), 与基线差, 并与2446去一因子结果互证(2446数字引自其report, 本脚本不重算消融).
只判单因子独立强度与2446边际贡献是否同向, 不改规则、不选新组合、不扫分位阈值、不报新过线.
试验数: 4变体(基线+3单因子)x3宇宙x30种子(3档并行) + 随机elig 3宇宙x30种子; 参数搜索=0.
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
VARIANTS = ["baseline", "only_amt", "only_off60", "only_r20"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS 4variants(baseline+3single_factor)x3univx30seeds(3costs_parallel) + rand_elig 3univx30seeds param_search=0 threshold_scan=0 new_combo_selection=0")
log("NOTE 只判单因子独立强度并与2446消融互证; 不改规则不选新组合; 不报新过线; 正式过线口径不变")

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

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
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
        curves.append(eq); stats_l.append(dict(ntr=ntr))
    return np.array(curves), stats_l

dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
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

def summarize(name, uname, curves, rcurves):
    out = {"costs": {}}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rcur = rcurves[:, :, ci]; rfin = rcur[:, -1]; wr = weekly(rcur)
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                   ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                   rand_med=float(np.median(rfin)),
                   rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median(tr)))
        out["costs"][str(cost)] = rec
        log(f"{name} {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out

results = dict(task="2452 冷门单因子版 只amt/只off60/只r20 与2446消融互证",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="4variants x3univ x30seeds 3costs parallel + rand 3univ x30seeds; no param search; no threshold scan",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               variants={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    cond = {"r20": pr > 0.6, "amt": pa <= 0.2, "off60": po <= 0.2}
    masks = {
        "baseline":   elig & cond["r20"] & cond["amt"] & cond["off60"],
        "only_amt":   elig & cond["amt"],
        "only_off60": elig & cond["off60"],
        "only_r20":   elig & cond["r20"],
    }
    rcurves, rst = run_cold(cands_by_entry(elig))
    for vname in VARIANTS:
        mask = masks[vname]
        cand_sd = int(sum(mask[s].sum() for s in sig_days))
        trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        log(f"FUNNEL {vname} {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
            f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand_sd} "
            f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
            f"tradable_stockdays={trad_sd} rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
        curves, st = run_cold(cands_by_entry(mask))
        log(f"SELECTED {vname} {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
            f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
            f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f}")
        res = summarize(vname, uname, curves, rcurves)
        res.update(trades_med=float(np.median([x["ntr"] for x in st])),
                   trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
                   rand_trades_med=float(np.median([x["ntr"] for x in rst])),
                   cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                   elig_stockdays=int(sum(elig[s].sum() for s in sig_days)))
        results["variants"].setdefault(vname, {})[uname] = res
        if vname == "baseline":
            med05 = res["costs"]["0.005"]["med"]
            log(f"BASELINE_ASSERT {uname} med05={med05:.4f} expect={EXPECT[uname]:.4f}")
            assert round(med05, 4) == EXPECT[uname], f"baseline mismatch {uname} {med05}"

# 与基线差 (单因子-基线; 负=单因子弱于三因子基线, 含池扩大稀释+满槽成本, 非纯因子alpha)
for vname in VARIANTS[1:]:
    for uname, _ in UNIV:
        for cost in COSTS:
            a = results["variants"][vname][uname]["costs"][str(cost)]
            b = results["variants"]["baseline"][uname]["costs"][str(cost)]
            log(f"DELTA {vname}-baseline {uname} cost={cost} d_med={a['med']-b['med']:+.4f} "
                f"ratio_med={a['med']/b['med']:.4f} d_p10={a['p10']-b['p10']:+.4f} d_p90={a['p90']-b['p90']:+.4f} "
                f"d_seg21-23={a['segs'][0]-b['segs'][0]:+.4f} d_seg24-26={a['segs'][1]-b['segs'][1]:+.4f} "
                f"d_wk_t_vsEQW={a['wk_t_vsEQW_med']-b['wk_t_vsEQW_med']:+.3f} d_mdd_med={a['mdd_med']-b['mdd_med']:+.4f}")
        ca = results["variants"][vname][uname]; cb = results["variants"]["baseline"][uname]
        log(f"DELTA_CAND {vname}-baseline {uname} cand_stockdays {cb['cand_stockdays']}->{ca['cand_stockdays']} "
            f"x{ca['cand_stockdays']/cb['cand_stockdays']:.2f} trades_med {cb['trades_med']:.0f}->{ca['trades_med']:.0f}")
log(f"EQW_REF full_terminal={EQW['full']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
