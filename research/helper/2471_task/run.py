#!/usr/bin/env python3
"""2455 冷门只amt版奇偶五线逐线判定 (2452只amt奇1.7629/偶1.8667@0.5%).
复用2452引擎与口径: elig内 amt_raw分位<=0.2 单因子, 8槽各1/8持10日,
信号s收盘->t=s+1开盘入场, 大盘门above[s], 候选先过滤可成交再rng((seed,t))抽,
30种子, 截尾累乘价P, 成本卖出cap*=(1+r-cost), T+1可执行; 分位各宇宙elig内重算.
五线(2394/2380定义, 0.5%主判): 终值中位>1.44 / 两段2021-23与2024-26均>1 /
p10>1 / 随机增量(策略中位-随机elig中位)>0.2 / bootstrap重抽p10>1
(中位种子槽内重抽500次保各槽笔数, rng20261211, 终值=8槽终值均值,
期末未平仓盯市因子固定乘入, 2394 boot_cold原样).
报告门槛: 任一半不过只写文件降级观察; 两半都过才称候选带注记;
不换分半方式、不扫阈值、不选新组合. 全宇宙只作参照不作判定.
复现assert@0.5%: 只amt全1.6415/奇1.7629/偶1.8667 (2452, 4位小数).
试验数: 1变体x3宇宙x30种子(3档并行)+随机3宇宙x30种子+bootstrap3x500; 参数搜索=0.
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
VARIANTS = ["only_amt"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS fullperiod 1variant(only_amt)x3univx30seeds(3costs_parallel)+rand_elig3univx30seeds+bootstrap3x500 ; yearly_LOYO 3univx6yearsx30seeds(3costs_parallel, yearly independent) param_search=0 threshold_scan=0 split=code_last_digit_only loyo_method=yearly_independent_median_product_only")
log("CRITERION pre-registered: 0.5% drop any year, either half LOYO<=1 or LOYO<=same-half-same-drop EQW => single-year-supported label; 1.44 descriptive only; label only, no upgrade, formal pass=0")
log("NOTE 只amt候选带注记(2455, 选择偏差未消除); 本项只标注单年集中度, 不升级; 正式过线=0; 全宇宙只作参照")
log("FIVE_LINES cost=0.5% med>1.44 seg21-23>1&seg24-26>1 p10>1 rand_inc>0.2 boot_p10>1")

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
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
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
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, a, b, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    ci05 = COSTS.index(0.005)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; slot_fac = [[] for _ in range(K)]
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
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                    slot_fac[j].append(1+r-COSTS[ci05])
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        open_mark = [float(P[b, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, nent=nent, slot_fac=slot_fac, open_mark=open_mark,
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

def boot_cold(curves05, stats_l):
    # 2394 boot_cold原样: 中位种子槽内重抽500次 rng20261211
    terms = curves05[:, -1]
    mrun = stats_l[int(np.argsort(terms)[len(terms)//2])]
    rng = np.random.default_rng(20261211)
    slot_terms = []
    for j, fac in enumerate(mrun["slot_fac"]):
        fac = np.array(fac)
        if len(fac) == 0:
            slot_terms.append(np.full(500, mrun["open_mark"][j])); continue
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        slot_terms.append(np.prod(fac[idx], axis=1)*mrun["open_mark"][j])
    boot = np.mean(np.array(slot_terms), axis=0)
    return float(np.percentile(boot, 10)), mrun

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

results = dict(task="2471 只amt留一年法奇偶逐年剔除拼接终值两半判单年撑起",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="fullperiod only_amt x3univ x30seeds 3costs parallel + rand 3univ x30seeds + bootstrap 3x500; yearly LOYO 3univ x6years x30seeds 3costs parallel; no param search; no threshold scan",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               variants={}, loyo={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
EXPECT = {"full": 1.6415, "odd": 1.7629, "even": 1.8667}  # 2455只amt@0.5%基线assert
STORE = {}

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
    rcands = cands_by_entry(elig)
    rcurves, rst = run_cold(rcands, s0, e0)
    for vname in VARIANTS:
        mask = masks[vname]
        cand_sd = int(sum(mask[s].sum() for s in sig_days))
        trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        log(f"FUNNEL {vname} {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
            f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand_sd} "
            f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
            f"tradable_stockdays={trad_sd} rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
        cands = cands_by_entry(mask)
        curves, st = run_cold(cands, s0, e0)
        STORE[uname] = dict(cands=cands, curves05=curves[:, :, COSTS.index(0.005)])
        log(f"SELECTED {vname} {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
            f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
            f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f}")
        res = summarize(vname, uname, curves, rcurves)
        bp, mrun = boot_cold(curves[:, :, COSTS.index(0.005)], st)
        r05 = res["costs"]["0.005"]
        lines = dict(med=r05["med"] > 1.44,
                     seg=(r05["segs"][0] > 1 and r05["segs"][1] > 1),
                     p10=r05["p10"] > 1, rand=r05["rand_inc"] > 0.2,
                     boot=bp > 1)
        res["boot_p10"] = bp; res["five_lines"] = lines
        res["five_pass"] = int(sum(lines.values()))
        res["boot_median_seed_trades"] = int(mrun["ntr"])
        res["boot_median_seed_open_slots"] = int(mrun["n_open"])
        log(f"FIVE {vname} {uname} med={r05['med']:.4f}(>1.44:{lines['med']}) "
            f"seg21-23={r05['segs'][0]:.4f} seg24-26={r05['segs'][1]:.4f}(both>1:{lines['seg']}) "
            f"p10={r05['p10']:.4f}(>1:{lines['p10']}) rand_inc={r05['rand_inc']:+.4f}(>0.2:{lines['rand']}) "
            f"boot_p10={bp:.4f}(>1:{lines['boot']}) pass={res['five_pass']}/5 "
            f"boot_median_seed_trades={mrun['ntr']} boot_median_seed_open_slots={mrun['n_open']}")
        res.update(trades_med=float(np.median([x["ntr"] for x in st])),
                   trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
                   rand_trades_med=float(np.median([x["ntr"] for x in rst])),
                   cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                   elig_stockdays=int(sum(elig[s].sum() for s in sig_days)))
        results["variants"].setdefault(vname, {})[uname] = res
        med05 = res["costs"]["0.005"]["med"]
        log(f"BASELINE_ASSERT only_amt {uname} med05={med05:.4f} expect2455={EXPECT[uname]:.4f}")
        assert round(med05, 4) == EXPECT[uname], f"2455 baseline mismatch {uname} {med05} STOP"

o = results["variants"]["only_amt"]["odd"]["five_pass"]
e = results["variants"]["only_amt"]["even"]["five_pass"]
f = results["variants"]["only_amt"]["full"]["five_pass"]
verdict = ("两半五线都过=2455候选带注记背景复算, 本项不升级正式过线仍0" if (o == 5 and e == 5)
           else "任一半五线不过=降级观察只写文件")
results["verdict"] = dict(odd_pass=o, even_pass=e, full_pass_ref=f, verdict=verdict)
log(f"VERDICT only_amt odd={o}/5 even={e}/5 full_ref={f}/5 {verdict}")
# ---------- 留一年法(2456/2405主判: 逐年独立中位连乘剔一年) ----------
YEARS = list(range(2021, 2027))
seg = {}
for y in YEARS:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")
results["years"] = YEARS
verdicts = {}
for uname, par in UNIV:
    st_ = STORE[uname]
    mr = EQW[uname]["mret"]
    eqw_y = {y: float(np.prod(1+mr[seg[y][0]:seg[y][1]+1])) for y in YEARS}
    eqw_prod6 = float(np.prod(list(eqw_y.values())))
    assert abs(eqw_prod6 - EQW[uname]["terminal"]) < 1e-9
    log(f"EQW_YEARLY {uname} prod6={eqw_prod6:.4f} years=" +
        " ".join(f"{y}={eqw_y[y]:.4f}" for y in YEARS) +
        " loyo=" + " ".join(f"drop{y}={eqw_prod6/eqw_y[y]:.4f}" for y in YEARS))
    cur05 = st_["curves05"]; contrast = {}
    for y in YEARS:
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        contrast[y] = float(np.median(cur05[:, -1]/(cur05[:, idx[-1]]/base)))
    log(f"CONTRAST_CURVE_LOYO {uname} cost=0.005 " +
        " ".join(f"drop{y}={contrast[y]:.4f}" for y in YEARS) +
        " (full-curve segment-ratio removal, not main judge)")
    yearly = {}
    for y in YEARS:
        a, b = seg[y]
        ycurves, yst = run_cold(st_["cands"], a, b, nsim=30)
        rec_y = dict(ndays=b-a+1, eqw=eqw_y[y], costs={})
        for ci, c in enumerate(COSTS):
            cur = ycurves[:, :, ci]; fin = cur[:, -1]
            ext = np.hstack([np.ones((len(cur), 1)), cur])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            rec_y["costs"][str(c)] = dict(
                med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                trades_med=float(np.median([x["ntr"] for x in yst])),
                entries_med=float(np.median([x["nent"] for x in yst])),
                fin_by_seed=[float(x) for x in fin])
        yearly[y] = rec_y
        r05 = rec_y["costs"]["0.005"]
        log(f"YEARLY {uname} {y} ndays={b-a+1} med_0.25={rec_y['costs']['0.0025']['med']:.4f} "
            f"med_0.5={r05['med']:.4f} p10_0.5={r05['p10']:.4f} p90_0.5={r05['p90']:.4f} "
            f"mdd_med_0.5={r05['mdd_med']:.4f} med_1={rec_y['costs']['0.01']['med']:.4f} "
            f"eqw={eqw_y[y]:.4f} trades_med={r05['trades_med']:.0f} entries_med={r05['entries_med']:.0f}")
    loyo = {}
    for c in COSTS:
        meds = {y: yearly[y]["costs"][str(c)]["med"] for y in YEARS}
        prod6 = float(np.prod(list(meds.values())))
        fin_mat = np.array([yearly[y]["costs"][str(c)]["fin_by_seed"] for y in YEARS])
        rows = {}
        for y in YEARS:
            ly = prod6/meds[y]; eqw_ly = eqw_prod6/eqw_y[y]
            rows[y] = dict(year_med=meds[y], loyo=float(ly),
                           drop_pct=float(1-ly/prod6), gt_1=bool(ly > 1),
                           gt_144=bool(ly > 1.44), eqw_loyo=float(eqw_ly),
                           gt_eqw=bool(ly > eqw_ly),
                           ratio_vs_eqw_loyo=float(ly/eqw_ly),
                           log_contrib=float(np.log(meds[y])/np.log(prod6)) if prod6 > 0 and prod6 != 1 else float("nan"),
                           excess_log_contrib=float(np.log(meds[y]/eqw_y[y]) /
                                                    np.log(prod6/eqw_prod6)) if prod6 != eqw_prod6 else float("nan"),
                           per_seed_loyo_med=float(np.median(np.prod(
                               np.delete(fin_mat, YEARS.index(y), axis=0), axis=0))))
            log(f"LOYO {uname} cost={c} drop={y} year_med={meds[y]:.4f} loyo={ly:.4f} "
                f"drop_pct={rows[y]['drop_pct']*100:.2f}% gt1={rows[y]['gt_1']} "
                f"gt1.44={rows[y]['gt_144']} eqw_loyo={eqw_ly:.4f} gt_eqw={rows[y]['gt_eqw']} "
                f"ratio_vs_eqw={rows[y]['ratio_vs_eqw_loyo']:.4f} "
                f"log_contrib={rows[y]['log_contrib']*100:.2f}% "
                f"excess_log_contrib={rows[y]['excess_log_contrib']*100:.2f}% "
                f"per_seed_loyo_med={rows[y]['per_seed_loyo_med']:.4f}")
        max_y = max(YEARS, key=lambda y: rows[y]["log_contrib"])
        max_ex_y = max(YEARS, key=lambda y: rows[y]["excess_log_contrib"])
        worst_y = min(YEARS, key=lambda y: rows[y]["loyo"])
        loyo[str(c)] = dict(prod6=prod6,
                            per_seed_prod6_med=float(np.median(np.prod(fin_mat, axis=0))),
                            eqw_prod6=eqw_prod6,
                            ratio_vs_eqw_prod6=float(prod6/eqw_prod6),
                            max_log_contrib_year=max_y,
                            max_log_contrib=rows[max_y]["log_contrib"],
                            max_excess_year=max_ex_y,
                            max_excess_contrib=rows[max_ex_y]["excess_log_contrib"],
                            min_loyo_year=worst_y, min_loyo=rows[worst_y]["loyo"],
                            rows={str(y): rows[y] for y in YEARS})
        log(f"LOYO_SUM {uname} cost={c} prod6={prod6:.4f} "
            f"per_seed_prod6_med={loyo[str(c)]['per_seed_prod6_med']:.4f} "
            f"eqw_prod6={eqw_prod6:.4f} ratio_vs_eqw={prod6/eqw_prod6:.4f} "
            f"max_log_contrib={max_y}:{rows[max_y]['log_contrib']*100:.2f}% "
            f"max_excess_contrib={max_ex_y}:{rows[max_ex_y]['excess_log_contrib']*100:.2f}% "
            f"min_loyo=drop{worst_y}:{rows[worst_y]['loyo']:.4f}")
    rows05 = loyo["0.005"]["rows"]
    fails = [y for y in YEARS if not rows05[str(y)]["gt_1"] or not rows05[str(y)]["gt_eqw"]]
    verdicts[uname] = fails
    log(f"CRITERION_CHECK {uname} cost=0.005 fail_drop_years={fails} "
        f"(LOYO<=1 or <=eqw_loyo) min_loyo={loyo['0.005']['min_loyo']:.4f} "
        f"at drop{loyo['0.005']['min_loyo_year']}")
    results["loyo"][uname] = dict(
        eqw_years={str(y): eqw_y[y] for y in YEARS}, eqw_prod6=eqw_prod6,
        contrast_curve_loyo_05={str(y): contrast[y] for y in YEARS},
        yearly={str(y): yearly[y] for y in YEARS}, loyo=loyo,
        criterion_fail_drop_years_05=fails)
half_fails = {u: verdicts[u] for u in ("odd", "even")}
label = any(half_fails.values())
log(f"VERDICT_LOYO halves_fail={half_fails} single_year_supported_label={label} "
    f"(label only; only_amt candidate not upgraded/revoked; formal pass=0)")
results["verdict_loyo"] = dict(halves_fail=half_fails,
                               single_year_supported_label=bool(label),
                               note="label only, no upgrade; formal pass=0")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
