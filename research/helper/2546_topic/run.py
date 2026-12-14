#!/usr/bin/env python3
"""2539 参数邻域: 合并冷门袖关键参数+-20%网格(持仓天数/价格门槛/成交额分位), 终值中位与热力表, 扣0.5%成本.
事前写定: 复用2525/2532确定性合并引擎(冷门det amt_raw升序8槽单路径 x W4 seed0..29,
50/50日再平衡, 代码末位奇偶分半). 先读引擎确认det冷门袖真实参数: 持仓Hd=10日(约2周,
非周数参数, 按日扰动), 价格门槛RAW>=3元, 成交额分位pct(amt_raw20日均)<=0.2;
另有r20分位>0.6/off60分位<=0.2/K=8/MA20门等本项按题面不扰动. 无"持仓周数"独立参数.
扰动五档-20/-10/0/+10/+20%: Hd=8/9/10/11/12日(整数恰落), 价格=2.4/2.7/3.0/3.3/3.6元
(<3档仅邻域诊断, 违反价>=3纪律不作候选), amt分位=0.16/0.18/0.20/0.22/0.24.
只扰冷门袖, W4袖原样(其价>=3/rp60<=0.5/低开带[0.96,0.97]不动). 价格扰动改elig后
分位在新elig内重算(原口径); amt分位扰动elig不变.
一参一变OAT每半13格(含基线)+全组合小网格{-20,0,+20}^3=27格, 去重每半33格, 两半66格,
每格冷门det1路径xW4 30种子合并@0.5%; 基线另三档成本0.25/0.5/1%齐全.
assert复现基线合并中位奇2.1381/偶2.0583@0.5%, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691后才跑网格.
判读只看平台vs孤峰/邻域中位最小/基线分位; 不扫阈值救活/不挑最优格升级/不改规则;
即使某格五线全过也不报过线(选择偏差, 本项不做五线判定), 降级观察, 正式过线=0.
执行口径/真实滑点/滚动样本外/同期随机对照未核实; 纸面不动真钱.
"""
import hashlib, itertools, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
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
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
import time as _time
NREP = int(os.environ.get("NREP", "1000"))
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("PARAMS_DET_COLD Hd=10d K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 amt_raw=20d均 gate=MA20above nhist>=120; 随机只换选票为同池均匀抽样")
log(f"RANDOM nrep={NREP}/半 seeds odd=25460000+rep even=25462000+rep 同池同槽同Hd同成本三档同路径; split=code_last_digit_only")
log("NOTE 分位高不等于过线(选择偏差/周t); 正式过线=0; 执行口径/真实滑点/滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
def make_elig_base(price):
    return (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= price) & (amt_raw > 0))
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

def run_cold_det(cands_, a, b, K=8, Hd=10):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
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
    return eq, dict(ntr=ntr, nent=nent)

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
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq))
    return runs

dts = days[s0:e0+1]
def wk_groups_for(a, b):
    dd = days[a:b+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_for(s0, e0)
def weekly_curves(curves, groups=GROUPS):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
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
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
COSTS_ARR = np.array(COSTS)
exit_ok = traded & ~dnS

def run_cold_random(cands_, a, b, rng, K=8, Hd=10):
    nc = len(COSTS)
    cap = [np.full(nc, 1.0/K) for _ in range(K)]
    hold = [-1]*K; ent_t = [0]*K; exd = [0]*K; ratios = [None]*K; ent_adj = [0.0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; contested = 0; draw_days = 0
    for t in range(a, b+1):
        if t < b and cands_[t]:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                pool = [i for i in cands_[t] if i not in held]
                if pool:
                    draw_days += 1
                    m = min(len(free), len(pool))
                    if len(pool) > m:
                        contested += 1
                        for k in range(m):
                            j = k + int(rng.integers(len(pool)-k))
                            pool[k], pool[j] = pool[j], pool[k]
                    for j, i in zip(free, pool[:m]):
                        hold[j] = i; exd[j] = t+Hd; ent_t[j] = t; nent += 1
                        ea = P[t-1, i]*O[t, i]/Cf[t-1, i]; ent_adj[j] = ea
                        ratios[j] = (P[t:min(T, t+Hd+90), i]/ea).tolist()
        v = np.zeros(nc)
        for j in range(K):
            i = hold[j]
            if i < 0:
                v += cap[j]; continue
            age = t-ent_t[j]
            if age >= len(ratios[j]):
                ratios[j].append(float(P[t, i]/ent_adj[j]))
            if t >= exd[j] and (exit_ok[t, i] or t == b):
                cap[j] = cap[j]*(ratios[j][age]-COSTS_ARR); ntr += 1
                hold[j] = -1; v += cap[j]
            else:
                v += cap[j]*ratios[j][age]
        eq[t-a] = v
    return eq, dict(ntr=ntr, nent=nent, contested=contested, draw_days=draw_days)

def pctile_of(x, arr):
    arr = np.asarray(arr, float); n = len(arr)
    p = float((arr < x).mean() + 0.5*(arr == x).mean())
    return dict(pctile=p*100, se_pp=float(np.sqrt(p*(1-p)/n)*100),
                p_ge=float((1+(arr >= x).sum())/(n+1)), n=int(n),
                n_ge=int((arr >= x).sum()))

def dist(arr):
    arr = np.asarray(arr, float)
    q = np.percentile(arr, [0, 5, 10, 25, 50, 75, 90, 95, 99, 100])
    return dict(mean=float(arr.mean()), sd=float(arr.std(ddof=1)),
                min=float(q[0]), p5=float(q[1]), p10=float(q[2]), p25=float(q[3]),
                median=float(q[4]), p75=float(q[5]), p90=float(q[6]), p95=float(q[7]),
                p99=float(q[8]), max=float(q[9]),
                frac_gt_1=float((arr > 1).mean()))

results = dict(task="2546 random control: same cold candidate pool/slots/Hd/cost, uniform draw 1000 reps/half, det terminal percentile, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS), nrep_per_half=NREP,
 seeds="odd=25460000+rep even=25462000+rep rep=0..nrep-1",
 draw_rule="每开仓日(门开次日)空槽数free, 候选池剔已持仓后均匀无放回抽min(free,len(pool))只填槽; 与det相同填槽规则/只数上限/Hd=10/K=8/成本; det为amt_raw升序取前free只",
 merged_rule="冷门随机袖日收益与W4 30种子中位曲线日收益50/50日再平衡; 对照为det冷门+同一W4中位曲线终值(W4方差不入零分布); 基线合并中位2.1381/2.0583为det x W4逐种子合并中位, 口径不同分开报",
 trials=f"2halves x {NREP} random cold paths (3 costs same path) + det1 + W4_30seeds; no threshold rescue; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)} nrep={NREP}")
seg_idx = {}
for nm, (y0, y1) in [("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))]:
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    seg_idx[nm] = (idx[0], idx[-1])
yr_idx = {y: ([i for i, x in enumerate(dts) if int(x[:4]) == y][0],
              [i for i, x in enumerate(dts) if int(x[:4]) == y][-1]) for y in range(2021, 2027)}

def seg_mults(curves):
    curves = np.atleast_2d(curves); out = {}
    for nm, (i0, i1) in seg_idx.items():
        base = curves[:, i0-1] if i0 > 0 else np.ones(len(curves))
        out[nm] = curves[:, i1]/base
    return out

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    cands = cands_by_entry(mask)
    cand_lists = [([int(i) for i in cands[t]] if cands[t] is not None else []) for t in range(T)]
    pool_sizes = [len(cand_lists[t]) for t in range(s0, e0) if cand_lists[t]]
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd} entry_days_with_pool={len(pool_sizes)} pool_size_mean={np.mean(pool_sizes):.2f} pool_size_med={np.median(pool_sizes):.0f} pool_size_max={max(pool_sizes)}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    w4_r = {}; w4_fin = {}; w4_curves = {}; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]; w4_curves[cost] = cur
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10)
    baseline = {}
    for c, cost in enumerate(COSTS):
        r_cold = daily_ret(det_eq[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(eqw_curve[None, :])[0]
        baseline[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
            w4_med=float(np.median(w4_fin[cost])),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) + f" det_cold={det_eq[-1,c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} cold_trades={det_st['ntr']} cold_entries={det_st['nent']} w4_trades_med={w4_trades_med:.0f} wk_n={len(wk_m)} wk_t_vs0_medcurve={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK -> run random nrep={NREP}")
    # ---- random cold paths ----
    seed_base = 25460000 if uname == "odd" else 25462000
    t_start = _time.time()
    rand_curves = np.zeros((NREP, ND))          # @0.5% daily curve
    rand_fin = np.zeros((NREP, len(COSTS)))     # terminal 3 costs
    rand_ntr = np.zeros(NREP); rand_nent = np.zeros(NREP)
    rand_contested = np.zeros(NREP); rand_drawdays = np.zeros(NREP)
    for rep in range(NREP):
        rng = np.random.default_rng(seed_base+rep)
        eq, st = run_cold_random(cand_lists, s0, e0, rng)
        rand_curves[rep] = eq[:, CI]; rand_fin[rep] = eq[-1]
        rand_ntr[rep] = st["ntr"]; rand_nent[rep] = st["nent"]
        rand_contested[rep] = st["contested"]; rand_drawdays[rep] = st["draw_days"]
        if rep == 19:
            el = _time.time()-t_start
            log(f"TIMING {uname} first20={el:.1f}s est_total_{NREP}={el/20*NREP:.0f}s")
    elapsed = _time.time()-t_start
    log(f"RANDOM_DONE {uname} nrep={NREP} elapsed={elapsed:.1f}s trades_med={np.median(rand_ntr):.0f} entries_med={np.median(rand_nent):.0f} contested_days_med={np.median(rand_contested):.0f} draw_days_med={np.median(rand_drawdays):.0f} det_trades={det_st['ntr']} det_entries={det_st['nent']}")
    det_curve = det_eq[:, CI]
    cold_out = {}
    for c, cost in enumerate(COSTS):
        d = dist(rand_fin[:, c]); pc = pctile_of(det_eq[-1, c], rand_fin[:, c])
        d["frac_gt_eqw"] = float((rand_fin[:, c] > eqw_curve[-1]).mean())
        cold_out[str(cost)] = dict(cost=cost, det=float(det_eq[-1, c]), dist=d, det_pctile=pc)
        log(f"RAND_COLD {uname} cost={cost} det={det_eq[-1,c]:.4f} rand_mean={d['mean']:.4f} sd={d['sd']:.4f} min={d['min']:.4f} p5={d['p5']:.4f} p10={d['p10']:.4f} p25={d['p25']:.4f} median={d['median']:.4f} p75={d['p75']:.4f} p90={d['p90']:.4f} p95={d['p95']:.4f} p99={d['p99']:.4f} max={d['max']:.4f} frac_gt1={d['frac_gt_1']:.4f} frac_gt_eqw={d['frac_gt_eqw']:.4f} det_pctile={pc['pctile']:.2f} se_pp={pc['se_pp']:.2f} n_ge={pc['n_ge']}/{pc['n']} p_ge={pc['p_ge']:.4f}")
    # segments @0.5%
    rsegs = seg_mults(rand_curves); dsegs = seg_mults(det_curve[None, :])
    seg_out = {}
    for nm in ["2021-23", "2024-26"]:
        d = dist(rsegs[nm]); pc = pctile_of(float(dsegs[nm][0]), rsegs[nm])
        seg_out[nm] = dict(det=float(dsegs[nm][0]), dist=d, det_pctile=pc)
        log(f"RAND_SEG {uname} seg={nm} det_mult={dsegs[nm][0]:.4f} rand_median={d['median']:.4f} p10={d['p10']:.4f} p90={d['p90']:.4f} det_pctile={pc['pctile']:.2f} se_pp={pc['se_pp']:.2f} n_ge={pc['n_ge']}/{pc['n']}")
    yr_out = {}
    for y, (i0, i1) in yr_idx.items():
        base_r = rand_curves[:, i0-1] if i0 > 0 else np.ones(NREP)
        base_d = det_curve[i0-1] if i0 > 0 else 1.0
        rm = rand_curves[:, i1]/base_r; dm = float(det_curve[i1]/base_d)
        pc = pctile_of(dm, rm)
        yr_out[str(y)] = dict(det=dm, rand_median=float(np.median(rm)), det_pctile=pc)
        log(f"RAND_YEAR {uname} year={y} det_mult={dm:.4f} rand_median={np.median(rm):.4f} det_pctile={pc['pctile']:.2f} n_ge={pc['n_ge']}/{pc['n']}")
    # mdd random vs det
    ext_r = np.hstack([np.ones((NREP, 1)), rand_curves])
    mdd_r = (ext_r/np.maximum.accumulate(ext_r, 1)-1).min(1)
    ext_d = np.concatenate([[1.0], det_curve])
    mdd_d = float((ext_d/np.maximum.accumulate(ext_d)-1).min())
    log(f"RAND_MDD {uname} det_mdd={mdd_d:.4f} rand_mdd_median={np.median(mdd_r):.4f} rand_mdd_p10={np.percentile(mdd_r,10):.4f} rand_mdd_p90={np.percentile(mdd_r,90):.4f}")
    # weekly t: det cold vs eqw, vs random median curve
    wk_det = weekly_curves(det_curve[None, :])[0]
    wk_eqw = weekly_curves(eqw_curve[None, :])[0]
    rand_med_curve = np.median(rand_curves, axis=0)
    wk_randmed = weekly_curves(rand_med_curve[None, :])[0]
    wk_out = dict(n=int(len(wk_det)), det_t_vs0=wk_t(wk_det),
                  det_t_diff_vs_eqw=wk_t(wk_det-wk_eqw),
                  det_t_diff_vs_randmed=wk_t(wk_det-wk_randmed),
                  randmed_terminal=float(rand_med_curve[-1]))
    log(f"WK_T {uname} n={wk_out['n']} det_cold_t_vs0={wk_out['det_t_vs0']:.3f} det_diff_vs_eqw_t={wk_out['det_t_diff_vs_eqw']:.3f} det_diff_vs_randmed_t={wk_out['det_t_diff_vs_randmed']:.3f} rand_med_curve_terminal={rand_med_curve[-1]:.4f}")
    # ---- merged layer: random cold + W4 median curve 50/50 ----
    merged_out = {}
    for c, cost in enumerate(COSTS):
        w4_med_curve = np.median(w4_curves[cost], axis=0)
        r_w4med = daily_ret(w4_med_curve[None, :])[0]
        if cost == 0.005:
            r_rand = daily_ret(rand_curves)
            merged_rand = np.cumprod(1 + 0.5*r_rand + 0.5*r_w4med[None, :], axis=1)
            r_det = daily_ret(det_curve[None, :])[0]
            merged_det_curve = np.cumprod(1 + 0.5*r_det + 0.5*r_w4med)
            fin_r = merged_rand[:, -1]; fin_d = float(merged_det_curve[-1])
            d = dist(fin_r); pc = pctile_of(fin_d, fin_r)
            d["frac_gt_eqw"] = float((fin_r > eqw_curve[-1]).mean())
            msegs_r = seg_mults(merged_rand); msegs_d = seg_mults(merged_det_curve[None, :])
            mseg_out = {}
            for nm in ["2021-23", "2024-26"]:
                pc_s = pctile_of(float(msegs_d[nm][0]), msegs_r[nm])
                mseg_out[nm] = dict(det=float(msegs_d[nm][0]),
                                    rand_median=float(np.median(msegs_r[nm])), det_pctile=pc_s)
                log(f"RAND_MERGED_SEG {uname} seg={nm} det_mult={msegs_d[nm][0]:.4f} rand_median={np.median(msegs_r[nm]):.4f} det_pctile={pc_s['pctile']:.2f} n_ge={pc_s['n_ge']}/{pc_s['n']}")
            merged_out[str(cost)] = dict(cost=cost, det_merged_medw4=fin_d,
                w4_med_curve_terminal=float(w4_med_curve[-1]), dist=d, det_pctile=pc,
                segs=mseg_out)
            log(f"RAND_MERGED {uname} cost={cost} det_merged_medw4={fin_d:.4f} (基线逐种子合并中位={baseline[str(cost)]['merge_med']:.4f}口径不同) w4_med_curve_term={w4_med_curve[-1]:.4f} rand_mean={d['mean']:.4f} sd={d['sd']:.4f} p10={d['p10']:.4f} median={d['median']:.4f} p90={d['p90']:.4f} p95={d['p95']:.4f} max={d['max']:.4f} frac_gt_eqw={d['frac_gt_eqw']:.4f} det_pctile={pc['pctile']:.2f} se_pp={pc['se_pp']:.2f} n_ge={pc['n_ge']}/{pc['n']} p_ge={pc['p_ge']:.4f}")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        pool=dict(entry_days=len(pool_sizes), size_mean=float(np.mean(pool_sizes)),
                  size_median=float(np.median(pool_sizes)), size_max=int(max(pool_sizes))),
        cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
        rand_trades_median=float(np.median(rand_ntr)), rand_entries_median=float(np.median(rand_nent)),
        rand_contested_days_median=float(np.median(rand_contested)),
        rand_draw_days_median=float(np.median(rand_drawdays)),
        random_elapsed_sec=elapsed,
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline, rand_cold_by_cost=cold_out, rand_segs=seg_out,
        rand_years=yr_out, det_cold_mdd=mdd_d,
        rand_mdd=dict(median=float(np.median(mdd_r)), p10=float(np.percentile(mdd_r, 10)),
                      p90=float(np.percentile(mdd_r, 90))),
        weekly=wk_out, rand_merged=merged_out)

log("NOTE percentile high != pass (selection bias/weekly t); no five-line judgement here; formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
