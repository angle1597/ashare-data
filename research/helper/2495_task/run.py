#!/usr/bin/env python3
"""2495 门开低amt成本滑点压力奇偶: 三档成本+买入滑点0.1/0.2/0.3%两半终值vs等权找共同平衡.
open_low同2492: elig内 r20分位>0.6 且 off60分位<=0.2 的B池内低amt(amt_raw分位<=0.2),
大盘门above[s]门开才开仓(817/1430信号日), 8槽各1/8持10日, 信号s收盘->t=s+1开盘入
(可成交先过滤再rng((seed,t))抽、不重复), 30种子, 截尾累乘价P, T+1可执行;
分位各宇宙(全参照/奇/偶,代码末位)elig内重算. 只压力不改规则.
买入滑点定义(仿2400预先写死): 仅买入滑点、无卖出滑点; 入场价上浮s(ent_adj*=(1+s)),
每笔因子=g/(1+s)-cost, g=P_exit/ent_adj毛因子, cost为往返成本比例;
期末未平仓盯市同样/(1+s)不扣cost; s=0逐数退化2492 cap*=(1+r-cost).
网格cost{0.25,0.5,1%} x 买入滑点{0,0.1,0.2,0.3%}共12格并行同一批交易.
平衡点(二分60次,因子分解先assert与12格直接记账逐种子一致): 每宇宙
(a)买入滑点平衡s*(cost各档固定)中位=同宇宙等权/1.44/1.0 (b)成本平衡c*(slip=0)同三目标;
共同平衡=奇偶较小者(主口径cost=0.5% vs等权); s*<0表示该成本档滑点0已破目标.
五线只沿2492在0.5%滑点0参照复述, 滑点>0不重判五线; 带选择偏差注记, 正式过线=0;
不换分半、不扫阈值选档、不改规则. 全宇宙只作参照不作判定. 纸面不动真钱.
复现assert滑点0三档(2492): 全3.5119/2.8759/1.9273 奇2.1297/1.8033/1.2971 偶2.5594/2.2007/1.6375;
候选8289/4368/3954; 门开可成交5744/2940/2822.
试验数: 1变体x3宇宙x30种子(12格并行)+随机elig同门开3宇宙x30种子(同12格)
+bootstrap3x500(仅0.5%滑点0)+二分3宇宙x(3cost档+1)x3目标=36根;
参数搜索=0 阈值扫描选档=0 规则改动=0 分半=代码末位1种.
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
COMBOS = [(c, sl) for c in BASE_COSTS for sl in SLIPS]
COST_V = np.array([c for c, sl in COMBOS]); SLIP_V = np.array([sl for c, sl in COMBOS])
def combo_idx(c, sl): return COMBOS.index((c, sl))
UNIV = [("full", None), ("odd", 1), ("even", 0)]
VARIANTS = ["open_low"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS 1variant(open_low)x3univx30seeds(12cells=3costx4buyslip_parallel_same_trades,P2) + rand_elig_gate_open 3univx30seeds(same12cells) + bootstrap3x500(cost0.5pct_slip0_only) + bisection36roots param_search=0 threshold_scan_for_selection=0 band_select=0 rule_change=0 split=code_last_digit_only")
log("NOTE 只压力不改规则; 带选择偏差注记(2492); 正式过线=0; 全宇宙只作参照; 纸面不动真钱")
log("SLIP_DEF buy_only entry_price*=(1+slip) no_sell_slip factor=g/(1+slip)-cost open_mark/(1+slip)_no_cost slip0=2492_exact")
log("BREAKEVEN bisection60 median_terminal=target; slip_star at each base cost + cost_star slip0; targets=eqw/1.44/1.0; common=min(odd,even); slip_star<0 means already below target at slip0")
log("FIVE_LINES_REF2492 cost=0.5% slip0 med>1.44 seg21-23>1&seg24-26>1 p10>1 rand_inc>0.2 boot_p10>1; slip>0 no re-judge")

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
    nc = len(COMBOS); curves = []; stats_l = []
    ci05 = combo_idx(0.005, 0.0)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; occ = 0; slot_fac = [[] for _ in range(K)]; slot_g = [[] for _ in range(K)]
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
                    g = P[t, i]/ent_adj[j]
                    cap[j] *= (g/(1+SLIP_V)-COST_V); ntr += 1; hold[j] = -1
                    slot_fac[j].append(g-0.005); slot_g[j].append(g)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/ent_adj[j])/(1+SLIP_V)
            occ += sum(1 for h in hold if h >= 0)
            eq[t-s0] = v.sum(0)
        open_g = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else None for j in range(K)]
        open_mark = [float(open_g[j]) if open_g[j] is not None else 1.0 for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, occ_frac=occ/((e0-s0+1)*K), slot_fac=slot_fac, slot_g=[np.array(x) for x in slot_g], open_g=open_g, open_mark=open_mark,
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

def terminal_from_factors(stats_l, cost, slip):
    out = []
    for st in stats_l:
        tot = 0.0
        for j in range(8):
            fac = st["slot_g"][j]/(1+slip)-cost
            v = float(np.prod(fac)) if len(fac) else 1.0
            if st["open_g"][j] is not None: v *= st["open_g"][j]/(1+slip)
            tot += v/8
        out.append(tot)
    return np.array(out)

def bisect_root(stats_l, target, var, fixed):
    lo, hi = (-0.01, 0.05) if var == "slip" else (0.0, 0.03)
    def med(x):
        c, sl = (fixed, x) if var == "slip" else (x, fixed)
        return float(np.median(terminal_from_factors(stats_l, c, sl)))
    gmin = min((float(np.min(st["slot_g"][j])) for st in stats_l for j in range(8) if len(st["slot_g"][j])), default=1.0)
    c_hi, s_hi = (fixed, hi) if var == "slip" else (hi, fixed)
    assert gmin/(1+s_hi)-c_hi > 0, f"factor<=0 in bracket gmin={gmin}"
    flo, fhi = med(lo), med(hi)
    assert flo > target > fhi, f"bracket fail var={var} fixed={fixed} target={target} flo={flo} fhi={fhi}"
    for _ in range(60):
        mid = (lo+hi)/2
        if med(mid) > target: lo = mid
        else: hi = mid
    root = (lo+hi)/2
    return root, med(root), gmin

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
    for ci, (cost, slip) in enumerate(COMBOS):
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
        rec.update(base=cost, slip=slip); out["costs"][f"cost{cost}_slip{slip}"] = rec
        log(f"{name} {uname} cost={cost} buyslip={slip} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out

results = dict(task="2495 门开低amt成本滑点压力奇偶 三档成本+买入滑点0.1/0.2/0.3%两半终值vs等权共同平衡 只压力不改规则 带选择偏差注记 正式过线=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               base_costs=list(BASE_COSTS), buy_slips=list(SLIPS), combos=[dict(cost=c, buy_slip=sl) for c, sl in COMBOS], slip_def='buy_only entry*(1+slip), no sell slip, factor=g/(1+slip)-cost', nweeks=len(GROUPS),
               trials="1variant(open_low) x3univ x30seeds 12cells(3cost x4buy_slip) parallel same trades(P2) + rand_elig_gate_open 3univ x30seeds same12cells + bootstrap 3x500(cost0.5 slip0) + bisection 36 roots; param_search=0 threshold_scan_for_selection=0 band_select=0 rule_change=0 split=code_last_digit",
               formal_pass=0,
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               variants={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
EXPECT = {"full": {0.0025:3.5119, 0.005:2.8759, 0.01:1.9273},
          "odd": {0.0025:2.1297, 0.005:1.8033, 0.01:1.2971},
          "even": {0.0025:2.5594, 0.005:2.2007, 0.01:1.6375}}  # 2492滑点0三档复现assert
EXPECT_CAND = {"full": 8289, "odd": 4368, "even": 3954}
EXPECT_TRAD = {"full": 5744, "odd": 2940, "even": 2822}  # 门开可成交

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    cond = {"r20": pr > 0.6, "amt": pa <= 0.2, "off60": po <= 0.2}
    masks = {"open_low": elig & cond["r20"] & cond["amt"] & cond["off60"]}  # B池低amt=原三因子候选
    rcurves, rst = run_cold(cands_by_entry(elig))
    for vname in VARIANTS:
        mask = masks[vname]
        cand_sd = int(sum(mask[s].sum() for s in sig_days))
        trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        assert cand_sd == EXPECT_CAND[uname], f"cand mismatch {uname} {cand_sd}"
        assert trad_sd == EXPECT_TRAD[uname], f"trad mismatch {uname} {trad_sd}"
        log(f"FUNNEL {vname} {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
            f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand_sd} "
            f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
            f"tradable_stockdays={trad_sd} rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
        curves, st = run_cold(cands_by_entry(mask))
        log(f"SELECTED {vname} {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
            f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
            f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
            f"occ_frac_med={np.median([x['occ_frac'] for x in st]):.4f} "
            f"rand_occ_frac_med={np.median([x['occ_frac'] for x in rst]):.4f}")
        res = summarize(vname, uname, curves, rcurves)
        bp, mrun = boot_cold(curves[:, :, combo_idx(0.005, 0.0)], st)
        r05 = res["costs"]["cost0.005_slip0.0"]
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
                   occ_frac_med=float(np.median([x["occ_frac"] for x in st])),
                   rand_occ_frac_med=float(np.median([x["occ_frac"] for x in rst])),
                   signal_days=len(sig_days), gate_open_days=gate_open,
                   cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                   elig_stockdays=int(sum(elig[s].sum() for s in sig_days)))
        results["variants"].setdefault(vname, {})[uname] = res
        for b in BASE_COSTS:
            mb = res["costs"][f"cost{b}_slip0.0"]["med"]
            log(f"REPRO_ASSERT open_low {uname} cost={b} buyslip=0 med={mb:.4f} expect2492={EXPECT[uname][b]:.4f}")
            assert round(mb, 4) == EXPECT[uname][b], f"2492 repro mismatch {uname} {b} {mb}"
        maxdiff = 0.0
        for ci, (c, sl) in enumerate(COMBOS):
            maxdiff = max(maxdiff, float(np.max(np.abs(terminal_from_factors(st, c, sl)-curves[:, -1, ci]))))
        log(f"FACTOR_ASSERT open_low {uname} maxdiff_12cells={maxdiff:.3e}")
        assert maxdiff < 1e-9, "factor decomposition mismatch STOP"
        be = {"slip_star": {}, "cost_star_slip0": {}}
        for c in BASE_COSTS:
            be["slip_star"][str(c)] = {}
            for label, target in (("vs_eqw", EQW[uname]["terminal"]), ("vs_1.44", 1.44), ("vs_1.0", 1.0)):
                root, med_at, gmin = bisect_root(st, target, "slip", c)
                be["slip_star"][str(c)][label] = dict(target=target, root=root, med_at_root=med_at)
                log(f"BREAKEVEN {uname} slip_star cost={c} {label} target={target:.4f} root={root:.6f} root_pct={root*100:.4f}% med_at_root={med_at:.4f}")
        for label, target in (("vs_eqw", EQW[uname]["terminal"]), ("vs_1.44", 1.44), ("vs_1.0", 1.0)):
            root, med_at, gmin = bisect_root(st, target, "cost", 0.0)
            be["cost_star_slip0"][label] = dict(target=target, root=root, med_at_root=med_at)
            log(f"BREAKEVEN {uname} cost_star slip=0 {label} target={target:.4f} root={root:.6f} root_pct={root*100:.4f}% med_at_root={med_at:.4f}")
        res["breakeven"] = be

o = results["variants"]["open_low"]["odd"]["five_pass"]
e = results["variants"]["open_low"]["even"]["five_pass"]
f = results["variants"]["open_low"]["full"]["five_pass"]
def be_root(uname, cost, label="vs_eqw"):
    return results["variants"]["open_low"][uname]["breakeven"]["slip_star"][str(cost)][label]["root"]
common = {}
for c in BASE_COSTS:
    for label in ("vs_eqw", "vs_1.44", "vs_1.0"):
        ro, re_ = be_root("odd", c, label), be_root("even", c, label)
        common[f"cost{c}_{label}"] = dict(odd=ro, even=re_, common=min(ro, re_),
                                          binding="odd" if ro <= re_ else "even")
        log(f"COMMON_SLIP_STAR cost={c} {label} odd={ro:.6f}({ro*100:.4f}%) even={re_:.6f}({re_*100:.4f}%) common={min(ro,re_):.6f}({min(ro,re_)*100:.4f}%) binding={'odd' if ro<=re_ else 'even'}")
co = results["variants"]["open_low"]["odd"]["breakeven"]["cost_star_slip0"]["vs_eqw"]["root"]
ce = results["variants"]["open_low"]["even"]["breakeven"]["cost_star_slip0"]["vs_eqw"]["root"]
log(f"COMMON_COST_STAR slip=0 vs_eqw odd={co:.6f}({co*100:.4f}%) even={ce:.6f}({ce*100:.4f}%) common={min(co,ce):.6f}({min(co,ce)*100:.4f}%)")
results["verdict"] = dict(odd_pass_ref2492=o, even_pass_ref2492=e, full_pass_ref=f,
                          common_slip_star=common,
                          common_cost_star_slip0_vs_eqw=dict(odd=co, even=ce, common=min(co, ce)),
                          verdict="只压力不改规则, 带选择偏差注记, 正式过线=0", formal_pass=0)
log(f"VERDICT open_low five_ref2492 odd={o}/5 even={e}/5 full_ref={f}/5 只压力不改规则 带选择偏差注记 正式过线=0")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
