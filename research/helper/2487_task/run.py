#!/usr/bin/env python3
"""2487 门关日低amt边际终值奇偶: 2481门关低amt优势只取门关信号八槽终值与门开对照. 只诊断不立门过滤.
复用2394/2481冷门引擎: elig内 r20分位>0.6 且 off60分位<=0.2 的B池内分低amt(amt_raw分位<=0.2,即原候选)
vs 高amt(>0.2); 大盘门above[s]=全主板等权水平>20日均线. 事前写定4变体x3宇宙(全/奇/偶,奇偶=代码末位):
open_low=门开低amt(基线,assert终值@0.5%全2.8759/奇1.8033/偶2.2007)、closed_low=只取门关信号低amt、
open_high=门开高amt(B池)、closed_high=只取门关信号高amt(B池). 其余全同: 8槽各1/8持10日、信号s收盘->
t=s+1开盘入(可成交先过滤再rng((seed,t))抽)、30种子、截尾累乘价P、成本卖出cap*=(1+r-cost), T+1可执行.
随机对照=同门状态elig随机抽(门开/门关各一份). 判读事前写定: 门关低amt边际终值=closed_low vs closed_high
(中位差/比+同种子配对log差+周t), 与门开边际open_low vs open_high对照, DiD_log=(开低-高)-(关低-高)配对中位;
closed_low vs open_low只作门状态水平对照(候选密度/槽占用不同,现金拖累混杂,明标). 只诊断不立门过滤
(不提议关门交易/开门过滤改动)、不选档、不扫阈值、不报新过线,正式过线=0. 纸面不动真钱.
试验数: 4变体x3宇宙x30种子(3档成本并行)+随机elig2门x3宇宙x30种子; 参数搜索=0 阈值扫描=0 选档=0
规则改动=0 分半=代码末位1种.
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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS 4variants(open_low/closed_low/open_high/closed_high)x3univx30seeds(3costs_parallel,P2) + rand_elig_samegate 2gatex3univx30seeds; param_search=0 threshold_scan=0 band_select=0 rule_change=0 split=code_last_digit")
log("NOTE 只诊断门关信号八槽终值与门开对照; 门关变体为假设计价非策略交易; 不立门过滤不改规则不选档不报新过线; 正式过线=0; 纸面不动真钱")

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

def cands_by_entry(mask_, gate="open"):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if gate == "open" and not above[s]: continue
        if gate == "closed" and above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; occ = 0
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
            occ += sum(1 for h in hold if h >= 0)
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr, occ_frac=occ/((e0-s0+1)*K)))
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



# ---- 2487 main: gate-closed-only low-amt 8-slot terminal vs gate-open, odd/even ----
results = dict(task="2487 门关日低amt边际终值奇偶 只取门关信号八槽终值与门开对照 只诊断不立门过滤",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="4variants(open_low/closed_low/open_high/closed_high)x3univx30seeds(3costs parallel,P2)+rand_elig_samegate 2gatex3univx30seeds; param_search=0 threshold_scan=0 band_select=0 rule_change=0 split=code_last_digit",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               universes={})
sig_days = list(range(s0 - 1, e0 - 1))
gate_days = {"open": [s for s in sig_days if above[s]],
             "closed": [s for s in sig_days if not above[s]]}
log(f"SIGDAYS {days[sig_days[0]]}..{days[sig_days[-1]]} n={len(sig_days)} gate_open={len(gate_days['open'])} gate_closed={len(gate_days['closed'])}")
assert len(sig_days) == 1430 and len(gate_days["open"]) == 817 and len(gate_days["closed"]) == 613
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
EXPECT_CAND = {"full": 8289, "odd": 4368, "even": 3954}
EXPECT_TRAD = {("full", "open"): 5744, ("odd", "open"): 2940, ("even", "open"): 2822,
               ("full", "closed"): 2509, ("odd", "closed"): 1410, ("even", "closed"): 1113}
VARIANTS = [("open_low", "open", "low"), ("closed_low", "closed", "low"),
            ("open_high", "open", "high"), ("closed_high", "closed", "high")]

def paired(cur_a, cur_b):
    """同种子配对: a vs b, 逐成本终值差/比/log差/胜率 + 周收益差t中位."""
    out = {}
    for ci, cost in enumerate(COSTS):
        fa, fb = cur_a[:, -1, ci], cur_b[:, -1, ci]
        ld = np.log(fa) - np.log(fb)
        wa, wb = weekly(cur_a[:, :, ci]), weekly(cur_b[:, :, ci])
        wt = [stats.ttest_rel(wa[k], wb[k]).statistic for k in range(len(fa))]
        out[str(cost)] = dict(
            med_a=float(np.median(fa)), med_b=float(np.median(fb)),
            med_diff=float(np.median(fa) - np.median(fb)),
            med_ratio=float(np.median(fa) / np.median(fb)),
            paired_diff_med=float(np.median(fa - fb)),
            paired_logdiff_med=float(np.median(ld)),
            paired_logdiff_p10=float(np.percentile(ld, 10)),
            paired_logdiff_p90=float(np.percentile(ld, 90)),
            paired_win=float((fa > fb).mean()),
            wk_t_paired_med=float(np.median(wt)))
    return out

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    pool_b = elig & (pr > 0.6) & (po <= 0.2)
    masks = {"low": pool_b & (pa <= 0.2), "high": pool_b & (pa > 0.2)}
    cand_sd = int(sum(masks["low"][s].sum() for s in sig_days))
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    log(f"FUNNEL {uname} univ_main={int((main & pm).sum())} signal_days={len(sig_days)} elig_stockdays={elig_sd} "
        f"cand_stockdays={cand_sd} gate_open={len(gate_days['open'])}/{len(sig_days)}")
    assert cand_sd == EXPECT_CAND[uname], f"cand mismatch {uname} {cand_sd}"
    for gname in ("open", "closed"):
        trad = int(sum((masks["low"][s] & tradable_entry[s + 1]).sum() for s in gate_days[gname]))
        assert trad == EXPECT_TRAD[(uname, gname)], f"trad mismatch {uname} {gname} {trad}"

    rand_curves = {}
    for gname in ("open", "closed"):
        rc, rst = run_cold(cands_by_entry(elig, gname))
        rand_curves[gname] = rc
        log(f"RAND {uname} gate={gname} trades_med={np.median([x['ntr'] for x in rst]):.0f} "
            f"occ_frac_med={np.median([x['occ_frac'] for x in rst]):.4f} "
            + " ".join(f"med@{c}={np.median(rc[:, -1, i]):.4f}" for i, c in enumerate(COSTS)))

    curves_by, urec = {}, {}
    for vname, gname, poolname in VARIANTS:
        mask_ = masks[poolname]
        gdays = gate_days[gname]
        pool_sd = int(sum(mask_[s].sum() for s in gdays))
        trad_sd = int(sum((mask_[s] & tradable_entry[s + 1]).sum() for s in gdays))
        per_day = np.array([mask_[s].sum() for s in gdays], float)
        log(f"FUNNEL_VARIANT {uname} {vname} gate_days={len(gdays)} pool_stockdays={pool_sd} "
            f"tradable_next={trad_sd} pool/day_mean={per_day.mean():.2f} med={np.median(per_day):.1f} "
            f"days_with_pool={int((per_day > 0).sum())}")
        curves, st = run_cold(cands_by_entry(mask_, gname))
        curves_by[vname] = curves
        log(f"SELECTED {vname} {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
            f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
            f"occ_frac_med={np.median([x['occ_frac'] for x in st]):.4f}")
        res = summarize(vname, uname, curves, rand_curves[gname])
        res.update(gate=gname, pool=poolname, pool_stockdays=pool_sd, tradable_stockdays=trad_sd,
                   pool_per_day_mean=float(per_day.mean()), pool_per_day_med=float(np.median(per_day)),
                   days_with_pool=int((per_day > 0).sum()), gate_days=len(gdays),
                   trades_med=float(np.median([x["ntr"] for x in st])),
                   trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
                   occ_frac_med=float(np.median([x["occ_frac"] for x in st])),
                   cand_stockdays=cand_sd, elig_stockdays=elig_sd, signal_days=len(sig_days))
        urec[vname] = res
    med05 = urec["open_low"]["costs"]["0.005"]["med"]
    log(f"BASELINE_ASSERT {uname} open_low med05={med05:.4f} expect={EXPECT[uname]:.4f}")
    assert round(med05, 4) == EXPECT[uname], f"baseline mismatch {uname} {med05}"

    pairs = {}
    for pname, a, b in [("open_low_minus_high", "open_low", "open_high"),
                        ("closed_low_minus_high", "closed_low", "closed_high"),
                        ("closed_low_vs_open_low", "closed_low", "open_low"),
                        ("closed_high_vs_open_high", "closed_high", "open_high")]:
        pr_ = paired(curves_by[a], curves_by[b])
        pairs[pname] = pr_
        for cost in COSTS:
            r = pr_[str(cost)]
            log(f"PAIR {uname} {pname} cost={cost} med_a={r['med_a']:.4f} med_b={r['med_b']:.4f} "
                f"med_diff={r['med_diff']:+.4f} med_ratio={r['med_ratio']:.4f} "
                f"paired_logdiff_med={r['paired_logdiff_med']:+.4f} p10={r['paired_logdiff_p10']:+.4f} "
                f"p90={r['paired_logdiff_p90']:+.4f} paired_win={r['paired_win']:.3f} "
                f"wk_t_paired_med={r['wk_t_paired_med']:+.3f}")
    did = {}
    for ci, cost in enumerate(COSTS):
        ld_open = np.log(curves_by["open_low"][:, -1, ci]) - np.log(curves_by["open_high"][:, -1, ci])
        ld_closed = np.log(curves_by["closed_low"][:, -1, ci]) - np.log(curves_by["closed_high"][:, -1, ci])
        d = ld_open - ld_closed
        did[str(cost)] = dict(did_log_paired_med=float(np.median(d)),
                              did_log_p10=float(np.percentile(d, 10)),
                              did_log_p90=float(np.percentile(d, 90)),
                              open_logdiff_med=float(np.median(ld_open)),
                              closed_logdiff_med=float(np.median(ld_closed)))
        log(f"DID {uname} cost={cost} open_logdiff_med={np.median(ld_open):+.4f} "
            f"closed_logdiff_med={np.median(ld_closed):+.4f} did_log_paired_med={np.median(d):+.4f} "
            f"p10={np.percentile(d, 10):+.4f} p90={np.percentile(d, 90):+.4f}")
    urec["pairs"] = pairs
    urec["did"] = did
    results["universes"][uname] = urec

log(f"EQW_REF full_terminal={EQW['full']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
