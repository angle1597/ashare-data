#!/usr/bin/env python3
"""2560 池收益来源分解: 冷门池随机袖收益对小市值等权代理/主板等权的周回归alpha/beta奇偶.
事前写定: 背景2546 det选票无增量、收益来自池(随机中位终值奇1.8933/偶2.1432@0.5%),
2555合并对小市值代理周差t≈0(代理终值奇1.8803/偶1.9216). 本项问: 池收益是否纯小市值beta?
池随机袖沿2546口径原样(同候选池/同槽/同Hd=10/同成本, 均匀无放回抽样), 种子不降次:
1000次/半(奇25460000+rep/偶25462000+rep, 题面允许减至100, 实跑1000以精确复现2546中位);
det袖(amt_raw升序)同回归对照. 小市值代理沿2555构造原样(月调仓, 滞后20日amt/turn推流通
市值最小500只/半日等权不扣成本, 非中证1000, 成分PIT未核实); 主板等权半内日等权不扣成本.
回归: 303周(ISO周, 与先例同)袖周收益 y 对基准周收益 x 分别单因子OLS y=alpha+beta*x+e,
报alpha(周)/t_alpha(经典OLS SE)/beta/t_{beta=1}/R2/残差sd; 随机袖报1000次分布(中位/p10/p90,
|t_alpha|>=2占比, alpha>0占比), det报单值. 主成本0.5%, 三档成本附表; 两段2021-23/2024-26附表.
判读事前写定: 对小市值代理alpha不显著(|t|中位<2且显著占比低)+beta≈1+R2高 => 纯小市值beta;
alpha显著为正且两半一致才算池有代理外增量. 基准不扣成本/袖扣成本, alpha被成本压低约
周均成本拖累, 判读时注明. assert复现: 合并中位奇2.1381/偶2.0583, det奇1.8854/偶2.2684,
等权奇1.3569/偶1.3691, 代理奇1.8803/偶1.9216, 随机中位奇1.8933/偶2.1432(@0.5%, NREP=1000时).
稳健附检: Newey-West(lag=4, 约持仓期) t_alpha 与槽位占用率(解释beta<1的现金/门暴露). 只诊断不升级/不改规则/不扫阈值; 正式过线=0. 执行口径/真实滑点/滚动样本外未核实; 纸面不动真钱.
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
log("NOTE alpha不显著+beta~1即纯beta(事前判读); 只诊断不升级; 正式过线=0; 执行口径/真实滑点/滚动样本外未核实")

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
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; occ = 0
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
        eq[t-a] = v.sum(0); occ += sum(1 for j in range(K) if hold[j] >= 0)
    return eq, dict(ntr=ntr, nent=nent, occ_frac=occ/((b-a+1)*K))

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
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; contested = 0; draw_days = 0; occ = 0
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
        eq[t-a] = v; occ += sum(1 for j in range(K) if hold[j] >= 0)
    return eq, dict(ntr=ntr, nent=nent, contested=contested, draw_days=draw_days, occ_frac=occ/((b-a+1)*K))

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

# ---- 小市值等权代理(2555构造原样, 非中证1000) ----
EXP_PROXY = {"odd": 1.8803, "even": 1.9216}
EXP_RAND_MED05 = {"odd": 1.8933, "even": 2.1432}
F3 = f"{W}/turn_aligned_v2.npz"
h = hashlib.sha256()
with open(F3, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
log(f"INPUT {F3} sha256={h.hexdigest()} bytes={os.path.getsize(F3)}")
assert h.hexdigest() == "43e4695b4dceeec8d3c37cf305648aac585d636d52299904c5605fa40f403eec", "SHA mismatch STOP"
tu = np.load(F3, allow_pickle=True)
assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN = tu["turn"].astype(float)
log("PROXY_DEF 主板小市值等权代理(非中证1000, 本体本地不可得未核实): 月调仓, 滞后20日amt/turn推流通市值cap=amt20/(turn20/100), elig主板&半&调仓前日非ST&RAW>=3&有效天数>=10, 取cap最小500只/半, 日等权不扣成本; 成分PIT未核实")

def smallcap_proxy(par, k=500):
    pm = pmask(par)
    amt_ok = traded & np.isfinite(AMTBS) & (AMTBS > 0)
    turn_ok = traded & np.isfinite(TURN) & (TURN > 0)
    amt20 = rsum(np.where(amt_ok, AMTBS, 0.0), 20); amt_n = rsum(amt_ok.astype(float), 20)
    turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20); turn_n = rsum(turn_ok.astype(float), 20)
    with np.errstate(invalid="ignore", divide="ignore"):
        cap = np.where((amt_n >= 10) & (turn_n >= 10) & (turn20 > 0),
                       (amt20/np.maximum(amt_n, 1)) / ((turn20/np.maximum(turn_n, 1))/100.0), np.nan)
    months = {}
    for i, dd in enumerate(dts): months.setdefault(dd[:7], []).append(i)
    mr = np.zeros(ND); sel_info = []
    for ym in sorted(months):
        i0 = months[ym][0]; tsel = s0 + i0 - 1
        elig = main & pm & ~ISST[tsel] & np.isfinite(RAW[tsel]) & (RAW[tsel] >= 3) & np.isfinite(cap[tsel]) & (cap[tsel] > 0)
        idx = np.where(elig)[0]
        idx = idx[np.argsort(cap[tsel, idx])][:k]
        sel_info.append(dict(month=ym, elig=int(elig.sum()), selected=int(len(idx)),
                             cap_med_yi=float(np.median(cap[tsel, idx])/1e8),
                             cap_max_yi=float(cap[tsel, idx].max()/1e8)))
        for i in months[ym]:
            t = s0 + i
            m = traded[t, idx] & ~bad[t, idx]
            mr[i] = Rc[t, idx[m]].mean() if m.any() else 0.0
    curve = np.cumprod(1+mr)
    ext = np.concatenate([[1.0], curve])
    return dict(curve=curve, terminal=float(curve[-1]),
                mdd=float((ext/np.maximum.accumulate(ext)-1).min()), sel=sel_info)

PROXY = {}
for uname, par in UNIV:
    PROXY[uname] = smallcap_proxy(par)
    sels = PROXY[uname]["sel"]
    assert round(PROXY[uname]["terminal"], 4) == EXP_PROXY[uname], f"proxy mismatch {uname} STOP"
    log(f"PROXY_SMALLCAP {uname} rebalances={len(sels)} elig_med={int(np.median([s['elig'] for s in sels]))} "
        f"selected={sels[0]['selected']}..{sels[-1]['selected']} cap_med_yi_first={sels[0]['cap_med_yi']:.2f} "
        f"cap_med_yi_last={sels[-1]['cap_med_yi']:.2f} terminal={PROXY[uname]['terminal']:.4f} "
        f"expect={EXP_PROXY[uname]} mdd={PROXY[uname]['mdd']:.4f} (非中证1000) OK")

# ---- 周收益与 OLS ----
WK_START = np.array([g[0] for g in GROUPS]); WK_END = np.array([g[-1] for g in GROUPS])
WK_YEAR = np.array([int(dts[g[-1]][:4]) for g in GROUPS])
def wk_ret_curves(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, WK_END+1]/ext[:, WK_START]-1

def ols_many(Y, x):
    """Y:(m,n) 袖周收益, x:(n,) 基准周收益 -> 每行 alpha/beta/t/R2 (经典OLS SE)."""
    Y = np.atleast_2d(Y); n = len(x)
    xm = x.mean(); xc = x-xm; sxx = float((xc**2).sum())
    ym = Y.mean(1); beta = (Y-ym[:, None]) @ xc / sxx
    alpha = ym - beta*xm
    resid = Y - alpha[:, None] - np.outer(beta, x)
    s2 = (resid**2).sum(1)/(n-2)
    se_a = np.sqrt(s2*(1.0/n + xm**2/sxx)); se_b = np.sqrt(s2/sxx)
    tss = ((Y-ym[:, None])**2).sum(1)
    return dict(n=n, alpha=alpha, beta=beta, se_alpha=se_a, se_beta=se_b,
                t_alpha=alpha/se_a, t_beta=beta/se_b, t_beta_eq1=(beta-1)/se_b,
                r2=1-(resid**2).sum(1)/tss, resid_sd=np.sqrt(s2),
                y_mean=ym, y_sd=Y.std(1, ddof=1), x_mean=float(xm), x_sd=float(x.std(ddof=1)))

def ols_one(y, x):
    r = ols_many(np.atleast_2d(y), x)
    return {k: (float(v[0]) if isinstance(v, np.ndarray) else v) for k, v in r.items()}

def reg_dist(r):
    out = {}
    for k in ("alpha", "beta", "t_alpha", "t_beta_eq1", "r2", "resid_sd", "y_mean", "y_sd"):
        out[k] = dist(r[k])
    out["frac_abs_t_alpha_ge2"] = float((np.abs(r["t_alpha"]) >= 2).mean())
    out["frac_t_alpha_ge2"] = float((r["t_alpha"] >= 2).mean())
    out["frac_t_alpha_le_2"] = float((r["t_alpha"] <= -2).mean())
    out["frac_alpha_pos"] = float((r["alpha"] > 0).mean())
    out["frac_abs_beta_minus1_le_0p1"] = float((np.abs(r["beta"]-1) <= 0.1).mean())
    out["frac_abs_t_beta_eq1_ge2"] = float((np.abs(r["t_beta_eq1"]) >= 2).mean())
    out["n_weeks"] = int(r["n"]); out["x_mean"] = r["x_mean"]; out["x_sd"] = r["x_sd"]
    return out


def nw_t_alpha_many(Y, x, lag=4):
    """Newey-West(Bartlett, lag=4) t_alpha, 每行一条袖周收益序列."""
    Y = np.atleast_2d(Y); n = len(x)
    X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    beta_all = Y @ X @ XtX_inv.T  # (m,2) [alpha,beta]
    resid = Y - beta_all @ X.T
    U = resid[:, :, None] * X[None, :, :]  # (m,n,2) scores
    S = np.einsum("mti,mtj->mij", U, U)
    for l in range(1, lag+1):
        w = 1 - l/(lag+1)
        G = np.einsum("mti,mtj->mij", U[:, l:], U[:, :-l])
        S = S + w*(G + np.transpose(G, (0, 2, 1)))
    V = XtX_inv[None] @ S @ XtX_inv[None]
    se_a = np.sqrt(np.maximum(V[:, 0, 0], 0))
    return beta_all[:, 0]/se_a, se_a

def fmt_reg_rand(uname, sleeve, bname, cost, rd):
    a, b, ta, tb1, r2 = rd["alpha"], rd["beta"], rd["t_alpha"], rd["t_beta_eq1"], rd["r2"]
    log(f"REG_RAND {uname} sleeve={sleeve} bench={bname} cost={cost} nrep={NREP} nwk={rd['n_weeks']} "
        f"alpha_med={a['median']:+.5f} alpha_p10={a['p10']:+.5f} alpha_p90={a['p90']:+.5f} alpha_mean={a['mean']:+.5f} "
        f"t_alpha_med={ta['median']:+.3f} t_alpha_p10={ta['p10']:+.3f} t_alpha_p90={ta['p90']:+.3f} "
        f"frac_abs_ta_ge2={rd['frac_abs_t_alpha_ge2']:.4f} frac_ta_ge2={rd['frac_t_alpha_ge2']:.4f} frac_ta_le_2={rd['frac_t_alpha_le_2']:.4f} frac_alpha_pos={rd['frac_alpha_pos']:.4f} "
        f"beta_med={b['median']:.4f} beta_p10={b['p10']:.4f} beta_p90={b['p90']:.4f} frac_abs_beta_m1_le0p1={rd['frac_abs_beta_minus1_le_0p1']:.4f} "
        f"t_beta_eq1_med={tb1['median']:+.3f} frac_abs_tb1_ge2={rd['frac_abs_t_beta_eq1_ge2']:.4f} "
        f"r2_med={r2['median']:.4f} r2_p10={r2['p10']:.4f} r2_p90={r2['p90']:.4f} resid_sd_med={rd['resid_sd']['median']:.5f} "
        f"y_wk_mean_med={rd['y_mean']['median']:+.5f} y_wk_sd_med={rd['y_sd']['median']:.5f} x_wk_mean={rd['x_mean']:+.5f} x_wk_sd={rd['x_sd']:.5f}")

def fmt_reg_one(uname, sleeve, bname, cost, r):
    log(f"REG_ONE {uname} sleeve={sleeve} bench={bname} cost={cost} nwk={r['n']} "
        f"alpha={r['alpha']:+.5f} se_alpha={r['se_alpha']:.5f} t_alpha={r['t_alpha']:+.3f} "
        f"beta={r['beta']:.4f} se_beta={r['se_beta']:.4f} t_beta={r['t_beta']:+.3f} t_beta_eq1={r['t_beta_eq1']:+.3f} "
        f"r2={r['r2']:.4f} resid_sd={r['resid_sd']:.5f} y_wk_mean={r['y_mean']:+.5f} y_wk_sd={r['y_sd']:.5f} "
        f"x_wk_mean={r['x_mean']:+.5f} x_wk_sd={r['x_sd']:.5f}")

results = dict(task="2560 pool return decomposition: cold-pool random sleeve (2546 caliber, 1000 reps/half not reduced) and det sleeve weekly OLS alpha/beta vs smallcap EW proxy (2555 construction, NOT CSI1000) and mainboard EW, odd/even halves, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
 costs=list(COSTS), nrep_per_half=NREP,
 seeds="odd=25460000+rep even=25462000+rep rep=0..nrep-1 (2546同种子, 题面允许减至100/半, 实跑1000未降次)",
 pool_rule="2546口径原样: 同候选池掩码/同开仓日/同8槽填槽(空槽free, 候选池剔已持仓后均匀无放回抽min(free,池大小))/同Hd=10/同成本; det为amt_raw升序",
 proxy="主板小市值等权代理（非中证1000，本体未核实）：2555构造原样，月调仓，滞后20日 amt/turn 推流通市值，elig主板&半&非ST&RAW>=3&有效天数>=10，取最小500只/半，日等权，基准不扣成本；成分PIT未核实",
 regression="303周ISO周收益, y=alpha+beta*x+e 单因子OLS分别对小市值代理/主板等权, 经典OLS SE; 随机袖报1000次分布, det报单值; 主成本0.5%, 三档与两段附表; 袖扣成本基准不扣, alpha含成本拖累",
 judgement_rule="事前写定: 对小市值代理alpha不显著+beta≈1+R2高 => 纯小市值beta; alpha显著为正且两半一致才算池有代理外增量",
 trials=f"2 halves x {NREP} random cold paths (3 costs same path) + det1 + W4 30 seeds (仅基线assert) x 2 benches OLS; no new rules/thresholds; split=code_last_digit_only",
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
WK_SEG = {"2021-23": WK_YEAR <= 2023, "2024-26": WK_YEAR >= 2024}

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
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3 (仅基线assert用)")
    w4_r = {}; w4_fin = {}; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]; proxy_curve = PROXY[uname]["curve"]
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
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) + f" det_cold={det_eq[-1,c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} proxy={proxy_curve[-1]:.4f} cold_trades={det_st['ntr']} cold_entries={det_st['nent']} w4_trades_med={w4_trades_med:.0f} wk_n={len(wk_m)} wk_t_vs0_medcurve={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} expect={EXP_EQW[uname]} proxy={proxy_curve[-1]:.4f} expect={EXP_PROXY[uname]} OK -> run random nrep={NREP}")
    # ---- 池随机袖 1000 次/半 (2546同种子同口径) ----
    seed_base = 25460000 if uname == "odd" else 25462000
    t_start = _time.time()
    rand_curves = np.zeros((NREP, ND, len(COSTS)))
    rand_ntr = np.zeros(NREP); rand_contested = np.zeros(NREP); rand_occ = np.zeros(NREP)
    for rep in range(NREP):
        rng = np.random.default_rng(seed_base+rep)
        eq, st = run_cold_random(cand_lists, s0, e0, rng)
        rand_curves[rep] = eq
        rand_ntr[rep] = st["ntr"]; rand_contested[rep] = st["contested"]; rand_occ[rep] = st["occ_frac"]
        if rep == 19:
            el = _time.time()-t_start
            log(f"TIMING {uname} first20={el:.1f}s est_total_{NREP}={el/20*NREP:.0f}s")
    elapsed = _time.time()-t_start
    rand_fin = rand_curves[:, -1, :]
    rand_med05 = float(np.median(rand_fin[:, CI]))
    if NREP == 1000:
        assert round(rand_med05, 4) == EXP_RAND_MED05[uname], f"rand median mismatch {uname} STOP"
    log(f"RANDOM_DONE {uname} nrep={NREP} elapsed={elapsed:.1f}s trades_med={np.median(rand_ntr):.0f} contested_days_med={np.median(rand_contested):.0f} det_trades={det_st['ntr']} det_occ_frac={det_st['occ_frac']:.4f} rand_occ_frac_med={np.median(rand_occ):.4f} rand_occ_frac_p10={np.percentile(rand_occ,10):.4f} rand_occ_frac_p90={np.percentile(rand_occ,90):.4f} gate_open_frac={gate_open/len(sig_days):.4f} rand_terminal_med05={rand_med05:.4f} expect2546={EXP_RAND_MED05[uname]} rand_terminal_p10_05={np.percentile(rand_fin[:,CI],10):.4f} rand_terminal_p90_05={np.percentile(rand_fin[:,CI],90):.4f} det_terminal05={det_eq[-1,CI]:.4f} det_pctile05={pctile_of(det_eq[-1,CI], rand_fin[:,CI])['pctile']:.2f}")
    # ---- 基准周收益 ----
    benches = dict(smallcap_proxy=proxy_curve, mainboard_ew=eqw_curve)
    bench_wk = {b: wk_ret_curves(bc[None, :])[0] for b, bc in benches.items()}
    bench_info = {}
    for bname, bc in benches.items():
        bw = bench_wk[bname]
        bench_info[bname] = dict(terminal=float(bc[-1]),
            mdd=float((np.concatenate([[1.0], bc])/np.maximum.accumulate(np.concatenate([[1.0], bc]))-1).min()),
            wk_mean=float(bw.mean()), wk_sd=float(bw.std(ddof=1)), wk_t_vs0=wk_t(bw))
        log(f"BENCH {uname} {bname} terminal={bc[-1]:.4f} mdd={bench_info[bname]['mdd']:.4f} wk_mean={bw.mean():+.5f} wk_sd={bw.std(ddof=1):.5f} wk_t_vs0={wk_t(bw):.3f} nwk={len(bw)}")
    corr_b = float(np.corrcoef(bench_wk["smallcap_proxy"], bench_wk["mainboard_ew"])[0, 1])
    log(f"BENCH_CORR {uname} corr_wk_smallcap_proxy_vs_mainboard_ew={corr_b:.4f}")
    # ---- 回归: 主成本0.5% 随机分布 + det; 三档附表; 两段附表 ----
    reg = {}
    for c, cost in enumerate(COSTS):
        Y = wk_ret_curves(rand_curves[:, :, c])
        y_det = wk_ret_curves(det_eq[:, c][None, :])[0]
        reg[str(cost)] = {}
        for bname in benches:
            rd = reg_dist(ols_many(Y, bench_wk[bname]))
            rdet = ols_one(y_det, bench_wk[bname])
            reg[str(cost)][bname] = dict(random=rd, det=rdet)
            fmt_reg_rand(uname, "pool_random", bname, cost, rd)
            fmt_reg_one(uname, "det", bname, cost, rdet)
    seg_reg = {}
    Y05 = wk_ret_curves(rand_curves[:, :, CI])
    y_det05 = wk_ret_curves(det_eq[:, CI][None, :])[0]
    for sname, smask in WK_SEG.items():
        seg_reg[sname] = {}
        for bname in benches:
            rd = reg_dist(ols_many(Y05[:, smask], bench_wk[bname][smask]))
            rdet = ols_one(y_det05[smask], bench_wk[bname][smask])
            seg_reg[sname][bname] = dict(random=rd, det=rdet)
            log(f"REG_SEG {uname} seg={sname} bench={bname} cost=0.005 nwk={rd['n_weeks']} "
                f"rand_alpha_med={rd['alpha']['median']:+.5f} rand_t_alpha_med={rd['t_alpha']['median']:+.3f} frac_abs_ta_ge2={rd['frac_abs_t_alpha_ge2']:.4f} "
                f"rand_beta_med={rd['beta']['median']:.4f} rand_r2_med={rd['r2']['median']:.4f} "
                f"det_alpha={rdet['alpha']:+.5f} det_t_alpha={rdet['t_alpha']:+.3f} det_beta={rdet['beta']:.4f} det_r2={rdet['r2']:.4f}")
    # 随机中位曲线回归(单曲线, 与分布口径分开标注) + 周差t对照(2555口径)
    rand_med_curve = np.median(rand_curves[:, :, CI], axis=0)
    y_rm = wk_ret_curves(rand_med_curve[None, :])[0]
    medcurve_reg = {}
    for bname in benches:
        r = ols_one(y_rm, bench_wk[bname]); medcurve_reg[bname] = r
        fmt_reg_one(uname, "pool_random_medcurve", bname, 0.005, r)
        log(f"WK_DIFF_T {uname} pool_random_medcurve_vs_{bname} diff_wk_mean={float((y_rm-bench_wk[bname]).mean()):+.5f} diff_t={wk_t(y_rm-bench_wk[bname]):.3f} det_vs_{bname} diff_wk_mean={float((y_det05-bench_wk[bname]).mean()):+.5f} diff_t={wk_t(y_det05-bench_wk[bname]):.3f}")
    # alpha 年化粗算(周alpha*52, 仅量级) 主表日志
    for bname in benches:
        rd = reg["0.005"][bname]["random"]; rdet = reg["0.005"][bname]["det"]
        log(f"ALPHA_ANN {uname} bench={bname} rand_alpha_wk_med={rd['alpha']['median']:+.5f} ann_x52={rd['alpha']['median']*52:+.4f} det_alpha_wk={rdet['alpha']:+.5f} ann_x52={rdet['alpha']*52:+.4f} (粗算量级, 非复利)")
    nw_out = {}
    for bname in benches:
        t_nw, _ = nw_t_alpha_many(Y05, bench_wk[bname], lag=4)
        t_nw_det, se_nw_det = nw_t_alpha_many(y_det05[None, :], bench_wk[bname], lag=4)
        nw_out[bname] = dict(lag=4, rand_t_alpha_nw=dist(t_nw),
                             frac_abs_t_nw_ge2=float((np.abs(t_nw) >= 2).mean()),
                             det_t_alpha_nw=float(t_nw_det[0]), det_se_alpha_nw=float(se_nw_det[0]))
        log(f"REG_NW {uname} bench={bname} cost=0.005 lag=4 rand_t_alpha_nw_med={np.median(t_nw):+.3f} "
            f"rand_t_alpha_nw_p10={np.percentile(t_nw,10):+.3f} rand_t_alpha_nw_p90={np.percentile(t_nw,90):+.3f} "
            f"frac_abs_t_nw_ge2={nw_out[bname]['frac_abs_t_nw_ge2']:.4f} det_t_alpha_nw={t_nw_det[0]:+.3f} det_se_alpha_nw={se_nw_det[0]:.5f}")
    log(f"EXPOSURE {uname} det_occ_frac={det_st['occ_frac']:.4f} rand_occ_frac_med={np.median(rand_occ):.4f} gate_open_frac={gate_open/len(sig_days):.4f} (槽位占用率=估值时持仓槽/8槽均值, 现金暴露解释beta<1)")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        pool=dict(entry_days=len(pool_sizes), size_mean=float(np.mean(pool_sizes)),
                  size_median=float(np.median(pool_sizes)), size_max=int(max(pool_sizes))),
        cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
        rand_trades_median=float(np.median(rand_ntr)),
        rand_contested_days_median=float(np.median(rand_contested)),
        random_elapsed_sec=elapsed, w4_trades_med=w4_trades_med,
        baseline_by_cost=baseline, benchmarks=bench_info, bench_wk_corr=corr_b,
        rand_terminal_by_cost={str(cost): dist(rand_fin[:, c]) for c, cost in enumerate(COSTS)},
        det_terminal_by_cost={str(cost): float(det_eq[-1, c]) for c, cost in enumerate(COSTS)},
        det_pctile05=pctile_of(det_eq[-1, CI], rand_fin[:, CI]),
        regression_by_cost=reg, regression_segments_05=seg_reg,
        regression_rand_medcurve_05=medcurve_reg, regression_nw_05=nw_out,
        det_occ_frac=float(det_st['occ_frac']), rand_occ_frac=dist(rand_occ))

log("NOTE 只诊断不升级; alpha不显著+beta~1即纯beta为事前判读; 袖扣成本基准不扣alpha含拖累; 代理非中证1000成分PIT未核实; 正式过线=0; 执行口径/真实滑点/滚动样本外未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
