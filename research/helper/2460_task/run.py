#!/usr/bin/env python3
"""2460 只amt成本滑点压力: 奇偶(全参照) 三档成本0.25/0.5/1% + 滑点0/0.1/0.2/0.3%.
复用2455引擎与口径: elig内amt_raw分位<=0.2单因子, 8槽各1/8持10日, 信号s收盘->t=s+1开盘,
大盘门above[s], 候选先过滤可成交再rng((seed,t))抽, 30种子, 截尾累乘价P,
总摩擦=成本+滑点(滑点按往返附加计; 单边等值=滑点/2), 卖出cap*=(1+r-总摩擦), T+1可执行.
共同平衡点: 总摩擦扫描0..2%步长0.01%(201档, 与12组合并行同一批交易), 中位终值=同宇宙等权终值
的交点(相邻格线性插值); 共同=奇偶两半平衡点较小者(两半同时>=等权的总摩擦上限).
复现assert: 滑点0时0.25/0.5/1%中位与2455逐数一致(奇/偶/全).
试验数: 1变体x3宇宙x30种子(201+档总摩擦并行, 同一批交易)+随机3宇宙x30种子; 参数搜索=0.
不升级结论: 本项只测压力, 不重判五线(boot沿2455@0.5%滑点0), 不换分半、不扫阈值选组合.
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
BASE_COSTS = (0.0025, 0.005, 0.01); SLIPS = (0.0, 0.001, 0.002, 0.003)
COMBOS = [(b, sl, round(b+sl, 10)) for b in BASE_COSTS for sl in SLIPS]
SCAN = [round(i*0.0001, 10) for i in range(0, 201)]
COSTS = tuple(sorted(set([c[2] for c in COMBOS] + SCAN)))
UNIV = [("full", None), ("odd", 1), ("even", 0)]
VARIANTS = ["only_amt"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log(f"TRIALS 1variant(only_amt)x3univx30seeds(total_friction_grid={len(COSTS)}_parallel_same_trades: 12combos=3basex4slip + scan0..2%_step0.01%) + rand_elig 3univx30seeds param_search=0 threshold_scan_for_selection=0 split=code_last_digit_only")
log("NOTE 滑点按往返附加计(单边等值=滑点/2); 本项只测成本滑点压力与vs等权平衡点, 不升级2455结论; 全宇宙只作参照")
log("BREAKEVEN scan total 0..0.02 step0.0001, median terminal vs same-univ EQW terminal, linear interp between bracketing grid points; common=min(odd,even)")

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
    ci05 = COSTS.index(0.005)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; slot_fac = [[] for _ in range(K)]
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
                    slot_fac[j].append(1+r-COSTS[ci05])
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        open_mark = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, slot_fac=slot_fac, open_mark=open_mark,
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
    for base, slip, cost in COMBOS:
        ci = COSTS.index(cost)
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
        rec.update(base=base, slip=slip, total=cost)
        out["costs"][f"base{base}_slip{slip}"] = rec
        log(f"{name} {uname} base={base} slip={slip} total={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out

results = dict(task="2460 只amt成本滑点压力奇偶三档成本+滑点0.1/0.2/0.3%终值vs等权共同平衡",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               base_costs=list(BASE_COSTS), slips=list(SLIPS), combos=[dict(base=b,slip=sl,total=t) for b,sl,t in COMBOS], scan_totals=SCAN, nweeks=len(GROUPS),
               trials=f"1variant x3univ x30seeds, {len(COSTS)} total-friction levels parallel same trades (12 combos + scan 0..2% step 0.01%) + rand 3univ x30seeds; no param search; scan only locates breakeven, not selection",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               variants={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
EXPECT = {"full": {0.0025:2.0533,0.005:1.6415,0.01:1.0473},
          "odd": {0.0025:2.2048,0.005:1.7629,0.01:1.1252},
          "even": {0.0025:2.3340,0.005:1.8667,0.01:1.1919}}  # 2455滑点0复现assert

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
        bp, mrun = boot_cold(curves[:, :, COSTS.index(0.005)], st)
        r05 = res["costs"]["base0.005_slip0.0"]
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
        med05 = res["costs"]["base0.005_slip0.0"]["med"]
        for b in BASE_COSTS:
            mb = res["costs"][f"base{b}_slip0.0"]["med"]
            log(f"REPRO_ASSERT only_amt {uname} base={b} slip=0 med={mb:.4f} expect2455={EXPECT[uname][b]:.4f}")
            assert round(mb, 4) == EXPECT[uname][b], f"2455 repro mismatch {uname} {b} {mb}"
        # breakeven scan: median terminal per scan total
        scan_med = [float(np.median(curves[:, -1, COSTS.index(t)])) for t in SCAN]
        res["scan_median_terminal"] = scan_med
        def breakeven(target):
            for i in range(len(SCAN)-1):
                if scan_med[i] >= target > scan_med[i+1]:
                    frac = (scan_med[i]-target)/(scan_med[i]-scan_med[i+1])
                    return SCAN[i] + frac*(SCAN[i+1]-SCAN[i]), SCAN[i], scan_med[i], SCAN[i+1], scan_med[i+1]
            return None, None, None, None, None
        be = {}
        for label, target in (("vs_eqw", EQW[uname]["terminal"]), ("vs_1.44", 1.44), ("vs_1.0", 1.0)):
            x, x0, y0, x1, y1 = breakeven(target)
            be[label] = dict(target=target, breakeven_total=x, bracket=[x0, y0, x1, y1],
                             slip_headroom_at_base005=(x-0.005 if x is not None else None),
                             slip_headroom_onesided_at_base005=((x-0.005)/2 if x is not None else None))
            log(f"BREAKEVEN {uname} {label} target={target:.4f} total={x if x is None else round(x,6)} "
                f"bracket=({x0},{y0 if y0 is None else round(y0,4)})..({x1},{y1 if y1 is None else round(y1,4)}) "
                f"slip_headroom@base0.5%_roundtrip={be[label]['slip_headroom_at_base005'] if x is None else round(be[label]['slip_headroom_at_base005'],6)} "
                f"onesided={be[label]['slip_headroom_onesided_at_base005'] if x is None else round(be[label]['slip_headroom_onesided_at_base005'],6)}")
        res["breakeven"] = be

o = results["variants"]["only_amt"]["odd"]["five_pass"]
e = results["variants"]["only_amt"]["even"]["five_pass"]
f = results["variants"]["only_amt"]["full"]["five_pass"]
be_o = results["variants"]["only_amt"]["odd"]["breakeven"]["vs_eqw"]["breakeven_total"]
be_e = results["variants"]["only_amt"]["even"]["breakeven"]["vs_eqw"]["breakeven_total"]
common = min(be_o, be_e)
results["verdict"] = dict(odd_pass_ref2455=o, even_pass_ref2455=e, full_pass_ref=f,
                          breakeven_vs_eqw_odd=be_o, breakeven_vs_eqw_even=be_e,
                          common_breakeven_total=common,
                          common_slip_headroom_at_base005_roundtrip=common-0.005,
                          common_slip_headroom_at_base005_onesided=(common-0.005)/2,
                          note="本项只测压力, 不升级2455候选带注记结论")
log(f"COMMON_BREAKEVEN vs_eqw odd_total={be_o:.6f} even_total={be_e:.6f} common_total={common:.6f} "
    f"slip_headroom@base0.5% roundtrip={common-0.005:.6f} onesided={(common-0.005)/2:.6f} "
    f"five_ref2455 odd={o}/5 even={e}/5 full_ref={f}/5")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
