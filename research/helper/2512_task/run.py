#!/usr/bin/env python3
"""2512 确定性合并滑点平衡点奇偶: 2507滑点情景外推求总成本平衡点
(合并终值中位=同半等权终值)两半二分求解, 真实滑点未核实只标注距离。

事前写定口径:
- 复用2507/2501/2486/2462确定性合并引擎逐字(冷门amt_raw升序8槽持10日单路径
  x W4 seed0..29, 50/50日再平衡, 代码末位奇偶分半); 选票/入场/离场/权重/
  种子全部不变, 只变两袖每笔退出一次扣除的往返总成本c。
- 先以2507七档(滑点往返0/0.05/0.10/0.20%叠显性中值0.1270%=总
  0.1270/0.1770/0.2270/0.3270% + P2对照0.25/0.50/1.00%)assert复现2507:
  滑点四档奇2.8542/2.7457/2.6413/2.4444、偶2.6411/2.5542/2.4702/2.3105;
  0.5%基线奇2.1381/偶2.0583; 冷门@0.5%奇1.8854/偶2.2684; 等权奇1.3569/偶1.3691。
- 平衡点: 每半二分求c*使合并终值中位(30种子)=同半等权终值(等权未扣成本,
  对照偏保守)。括区lo=1.00%(2507该档两半仍>等权, assert)起, hi=1.50%起
  若仍>等权则hi加倍外扩(上限5%); 二分至括区宽<1e-9。另以log终值对c的
  线性插值(0.50%-1.00%两点外推、1.00%-hi两点)作交叉核对, 不作主读。
  平衡点在2507情景档(总<=0.3270%)与P2最高档1.00%之外, 属情景外推。
- 报c*距显性中值0.1270%的距离(pp与倍数)=隐含往返滑点预算; 真实滑点/
  冲击/实际成交未核实, 只标注距离, 不读作真实总成本落点、不升级。
- 不扫阈值改规则、不换分半、不重判五线, 正式过线=0。滚动样本外未核实。
  纸面不动真钱。数据sha256 assert同2507; 净值2021-01-04..2026-11-30。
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
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.005, 0.00127, 0.00177, 0.00227, 0.00327, 0.0025, 0.01)  # 基线0.5%先行(复现assert)+滑点四档+P2对照0.25/1%
DELTAS = tuple(c-0.005 for c in COSTS)  # vs原0.5%假设, pp为负=成本假设下调
TIER_LABEL = {0.005:'P2_0.5000pct_base',0.00127:'slipRT0_total0.1270pct',0.00177:'slipRT0.05_total0.1770pct',0.00227:'slipRT0.10_total0.2270pct',0.00327:'slipRT0.20_total0.3270pct',0.0025:'P2_0.2500pct',0.01:'P2_1.0000pct'}
DELTA_OF = dict(zip(COSTS, DELTAS))
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS odd/even: cold_det_1path(7total-costs parallel slipRT0/0.05/0.10/0.20 totals0.127/0.177/0.227/0.327% + P2 0.25/0.5/1%, holdings@0.5% recorded) "
    "+ W4_30seedsx7costs + merged_2halvesx7tiersx30seeds "
    "+ turnover_approx_2halvesx6tiers + holdings_layer_2halvesx30seeds(cost0.5%) "
    "+ breakeven_bisection_2halves(lo=1.00% hi=1.50%起外扩, tol=1e-9, 每步全引擎重跑) + loginterp_crosscheck_2halves ; "
    "param_search=0 weight_search=0 tier_scan=0(2507事前档+P2三档; 二分仅求平衡点非扫阈值改规则) other_sorts=0 split_method=code_last_digit_only")
log("NOTE 2507情景外推求平衡点只标注距离不升级不改规则; 平衡点=合并终值中位=同半等权(未扣成本)的总往返成本c*, 距显性中值0.1270%距离=隐含滑点预算; 真实滑点/冲击/实际成交未核实, 情景非测量; 执行口径未核实; 正式过线=0不称过线; 滚动样本外未核实")
log("TIERS explicit_median=0.1270%(2501: comm_mid_wan3.75 0.0750+stamp0.0500+transfer0.0020) + slipRT 0/0.05/0.10/0.20% = totals 0.1270/0.1770/0.2270/0.3270%; P2对照 0.25/0.50/1.00%")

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

# ---------- 冷门(2462引擎 + 持仓记录) ----------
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

def run_cold_det(cands_, a, b, K=8, Hd=10, costs=COSTS):
    """2462确定性引擎逐字 + 每日收盘持仓权重记录(0.5%成本列, 股票dict+现金权重)。costs可传单档供二分。"""
    nc = len(costs); ci = list(costs).index(0.005) if 0.005 in costs else 0
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; holds = []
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
                cap[j] *= (1+r-np.array(costs)); ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
        nav = v[:, ci].sum(); hw = {}; cash = 0.0
        for j in range(K):
            if hold[j] >= 0: hw[hold[j]] = hw.get(hold[j], 0.0) + v[j, ci]/nav
            else: cash += v[j, ci]/nav
        holds.append((hw, cash))
    return eq, dict(ntr=ntr, nent=nent), holds

# ---------- W4(2462引擎 + 持仓记录) ----------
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
        holds = []
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            hw = {}; cash = 1.0
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    pos = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                    eq[tt-a] = pos
                    wstock = base*z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]/pos
                    hw = {z["i"]: float(wstock)}; cash = 1.0-float(wstock)
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
            holds.append((hw, cash))
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
                         holds=holds,
                         n_open_end=int(sum(1 for z in taken if not z["realized"]))))
    return runs

# ---------- 统计工具 ----------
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
def dist(x):
    x = np.asarray(x, float)
    return dict(mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                p99=float(np.percentile(x, 99)), max=float(x.max()),
                frac_pos=float((x > 1e-12).mean()))

# 2479各半/共同平衡点(%/日, 原样引用, 本项assert合并中位复现后使用)
FBE_HALF_PCT = {("odd", 0.005): 0.0318, ("even", 0.005): 0.0285}  # 2479, 0.5%档
FBE_COMMON_PCT = {0.005: 0.0285}
# 2462合并中位/确定性冷门终值/等权 基线
EXP_MERGE_MED = {("odd", 0.005): 2.1381, ("even", 0.005): 2.0583}
EXP_2501_MED = {"odd": 2.8542, "even": 2.6411}  # 2501显性中值0.1270%档
EXP_2507_MED = {("odd",0.00127):2.8542,("odd",0.00177):2.7457,("odd",0.00227):2.6413,("odd",0.00327):2.4444,
                ("odd",0.0025):2.5947,("odd",0.005):2.1381,("odd",0.01):1.4534,
                ("even",0.00127):2.6411,("even",0.00177):2.5542,("even",0.00227):2.4702,("even",0.00327):2.3105,
                ("even",0.0025):2.4325,("even",0.005):2.0583,("even",0.01):1.4745}  # 2507七档全复现
EXPLICIT_MEDIAN_PCT = 0.1270  # 2501显性中值%
EXP_INTERNAL_MEAN_PCT = {"odd": 10.3573, "even": 9.3542}   # 2486袖内换手合并口径均值
EXP_DELTA_MAX_PCT = {"odd": 0.6141, "even": 0.6094}        # 2486均值近似平衡Delta
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

results = dict(task="2512 确定性合并滑点平衡点奇偶(2507情景外推: 二分求总成本平衡点终值中位=同半等权, 两半, 真实滑点未核实只标注距离)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND),
               costs=list(COSTS), deltas_pp=[d*100 for d in DELTAS], nweeks=len(GROUPS),
               stress_definition="主读: 每半二分求总往返成本平衡点c*(合并终值中位30种子=同半等权终值, 等权未扣成本), 括区lo=1.00% hi=1.50%起外扩上限5%, tol=1e-9, 每步全引擎精确重跑规则/选票/种子不变; 先assert复现2507七档(滑点总0.127/0.177/0.227/0.327%+P2 0.25/0.5/1%); log终值线性插值交叉核对; 副读换手近似internal_t*Delta/2(vs0.5%基线); c*距显性中值0.1270%距离=隐含滑点预算, 真实滑点未核实只标注",
               tier_labels={str(c):TIER_LABEL[c] for c in COSTS},
               tier_source="2507滑点情景往返0/0.05/0.10/0.20% + 2501显性中值0.1270%(佣金中点万3.75双边0.0750+印花税0.0500+过户0.0020); P2三档0.25/0.5/1%; 平衡点为情景外推二分求解",
               real_internal_cost="未核实(真实滑点/冲击/实际成交/账户佣金/最低佣金未实测; 滑点四档为情景假设非测量)",
               execution="未核实(T+1/整手/停牌涨跌停/现金净额未实测, 同2486)",
               trials="odd/even cold_det 1path(7costs) + W4 30seedsx7costs + merged 2halvesx7tiersx30seeds "
                      "+ turnover_approx 2halvesx6tiers + holdings 2halvesx30seeds@0.5% "
                      "+ breakeven bisection 2halves(全引擎重跑/步) + loginterp crosscheck; "
                      "param/weight/threshold-scan/other-sort search=0(二分仅定位平衡点)",
               rolling_oos="未核实（本项未做滚动样本外）",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               fbe_half_pct={f"{u}_{c}": v for (u, c), v in FBE_HALF_PCT.items()},
               fbe_common_pct={str(c): v for c, v in FBE_COMMON_PCT.items()},
               universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_eq, det_st, cold_holds = run_cold_det(cands, s0, e0)
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    log(f"SELECTED {uname} cold_det_trades={det_st['ntr']} cold_det_entries={det_st['nent']} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f}")
    urec = dict(univ_main=int((main&pm).sum()),
                cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                merged={}, turnover_approx={}, holdings={}, breakeven={})
    base_med = None; base_merged = None
    for ci_, c in enumerate(COSTS):
        cold_cur = det_eq[:, ci_]
        w4_cur = np.array([r["curve"] for r in w4_runs[c]])
        r_cold = daily_ret(cold_cur[None, :])[0]
        r_w4 = daily_ret(w4_cur)
        r_merge = 0.5*r_cold[None, :] + 0.5*r_w4
        merged = np.cumprod(1+r_merge, axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly_curves(merged); w_eqw = weekly_curves(EQW[uname]["curve"])[0]
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(merged))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(merged))]
        segs, yrs_out = seg_year_curve(merged)
        mrec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                    p90=float(np.percentile(fin, 90)),
                    mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                    segs=segs, yrs=yrs_out,
                    wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                    eqw_terminal=EQW[uname]["terminal"],
                    ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                    diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                    above_eqw_med=bool(np.median(fin) > EQW[uname]["terminal"]),
                    frac_seeds_above_eqw=float((fin > EQW[uname]["terminal"]).mean()),
                    delta_pp=DELTA_OF[c]*100, total_cost_pct=c*100, tier=TIER_LABEL[c],
                    w4_terminal_med=float(np.median([r["terminal"] for r in w4_runs[c]])),
                    det_cold_terminal=float(cold_cur[-1]))
        urec["merged"][str(c)] = mrec
        log(f"TIER {uname} tier={TIER_LABEL[c]} delta_pp={DELTA_OF[c]*100:+.4f} total_cost={c*100:.4f}% med={mrec['med']:.4f} p10={mrec['p10']:.4f} "
            f"p90={mrec['p90']:.4f} mdd_med={mrec['mdd_med']:.4f} mdd_worst={mrec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={mrec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={mrec['wk_t_vsEQW_med']:.3f} "
            f"eqw={mrec['eqw_terminal']:.4f} ratio_vs_eqw={mrec['ratio_vs_eqw']:.4f} "
            f"diff_vs_eqw={mrec['diff_vs_eqw']:+.4f} above_eqw={mrec['above_eqw_med']} "
            f"frac_seeds_above_eqw={mrec['frac_seeds_above_eqw']:.4f} "
            f"w4_terminal_med={mrec['w4_terminal_med']:.4f} "
            f"det_cold_terminal={mrec['det_cold_terminal']:.4f}")
        if c == 0.005:
            assert round(mrec["med"], 4) == EXP_MERGE_MED[(uname, c)], f"2462 merge med mismatch {uname} {c} STOP"
            base_med = mrec["med"]; base_merged = merged.copy()
            mrec["ratio_to_base_med"] = 1.0; mrec["f_eq_pct_per_day"] = 0.0
        else:
            if c == 0.00127:
                assert round(mrec["med"], 4) == EXP_2501_MED[uname], f"2501 median mismatch {uname} STOP"
            mrec["ratio_to_base_med"] = float(mrec["med"]/base_med)
            mrec["f_eq_pct_per_day"] = float((1.0-(mrec["med"]/base_med)**(1.0/ND))*100)
        assert round(mrec["med"], 4) == EXP_2507_MED[(uname, c)], f"2507 median mismatch {uname} {c} STOP"
        log(f"DRAG {uname} tier={TIER_LABEL[c]} delta_pp={DELTA_OF[c]*100:+.4f} total_cost={c*100:.4f}% "
            f"med={mrec['med']:.4f} ratio_to_base={mrec['ratio_to_base_med']:.4f} "
            f"f_eq={mrec['f_eq_pct_per_day']:.4f}%/day fbe_half2479={FBE_HALF_PCT[(uname,0.005)]:.4f}%/day "
            f"fbe_common2479={FBE_COMMON_PCT[0.005]:.4f}%/day "
            f"f_eq_over_fbe_half={mrec['f_eq_pct_per_day']/FBE_HALF_PCT[(uname,0.005)]:.4f}")
    assert round(urec["merged"]["0.005"]["det_cold_terminal"], 4) == EXP_DET_COLD05[uname], "2406 det cold mismatch STOP"
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
    log(f"BASELINE {uname} merge_med_0.5%={urec['merged']['0.005']['med']:.4f} target2462={EXP_MERGE_MED[(uname,0.005)]} "
        f"det_cold_0.5%={urec['merged']['0.005']['det_cold_terminal']:.4f} target2406={EXP_DET_COLD05[uname]} "
        f"eqw={EQW[uname]['terminal']:.4f} target={EXP_EQW[uname]} fbe_half_0.5%={FBE_HALF_PCT[(uname,0.005)]:.4f}%/day(2479)")

    # ---------- 持仓层分解 (0.5%成本) ----------
    # 股票日收益(收盘漂移): P比-1, 现金0; 首日无昨收持仓, 从第2日计
    def drift_weights(prev_hw, prev_cash, t):
        g = {i: w*(P[t, i]/P[t-1, i]) for i, w in prev_hw.items()}
        tot = sum(g.values()) + prev_cash
        return {i: w/tot for i, w in g.items()}, prev_cash/tot
    def oneway(hw_t, cash_t, hw_d, cash_d):
        keys = set(hw_t) | set(hw_d)
        return 0.5*(sum(abs(hw_t.get(i, 0.0)-hw_d.get(i, 0.0)) for i in keys)
                    + abs(cash_t-cash_d))
    cold_tau_int = np.zeros(ND)
    for i in range(1, ND):
        t = s0+i
        dhw, dcash = drift_weights(*cold_holds[i-1], t)
        cold_tau_int[i] = oneway(*cold_holds[i], dhw, dcash)
    tau_hold = np.zeros((30, ND)); tau_w4_int = np.zeros((30, ND))
    overlap = np.zeros((30, ND), bool)
    for k in range(30):
        wh = w4_runs[0.005][k]["holds"]
        for i in range(1, ND):
            t = s0+i
            dhw_w, dcash_w = drift_weights(*wh[i-1], t)
            tau_w4_int[k, i] = oneway(*wh[i], dhw_w, dcash_w)
            chw, ccash = cold_holds[i]; wwh, wcash = wh[i]
            mhw = {j: 0.5*chw.get(j, 0.0)+0.5*wwh.get(j, 0.0)
                   for j in set(chw) | set(wwh)}
            mcash = 0.5*ccash+0.5*wcash
            pchw, pccash = cold_holds[i-1]; pwwh, pwcash = wh[i-1]
            pmhw = {j: 0.5*pchw.get(j, 0.0)+0.5*pwwh.get(j, 0.0)
                    for j in set(pchw) | set(pwwh)}
            dmhw, dmcash = drift_weights(pmhw, 0.5*pccash+0.5*pwcash, t)
            tau_hold[k, i] = oneway(mhw, mcash, dmhw, dmcash)
            overlap[k, i] = len(set(chw) & set(wwh)) > 0
    incr_net = tau_hold[:, 1:] - 0.5*cold_tau_int[None, 1:] - 0.5*tau_w4_int[:, 1:]
    cold_cash = np.array([h[1] for h in cold_holds])
    w4_cash = np.array([[h[1] for h in w4_runs[0.005][k]["holds"]] for k in range(30)])
    hrec = dict(
        tau_hold_total=dist(tau_hold[:, 1:].ravel()),
        tau_cold_internal=dist(cold_tau_int[1:]),
        tau_w4_internal=dist(tau_w4_int[:, 1:].ravel()),
        internal_scaled_mean=float(0.5*cold_tau_int[1:].mean()+0.5*tau_w4_int[:, 1:].mean()),
        incr_net=dist(incr_net.ravel()),
        incr_net_seed_mean_med=float(np.median(incr_net.mean(1))),
        cold_cash_mean=float(cold_cash.mean()), cold_cash_med=float(np.median(cold_cash)),
        w4_cash_mean=float(w4_cash.mean()), w4_cash_med=float(np.median(w4_cash)),
        merged_cash_mean=float(0.5*cold_cash.mean()+0.5*w4_cash.mean()),
        overlap_frac=float(overlap[:, 1:].mean()),
        ndays_hold=int(ND-1))
    urec["holdings"] = hrec
    log(f"HOLDINGS {uname} cost=0.005 ndays={ND-1} "
        f"tau_hold_total_mean={hrec['tau_hold_total']['mean']*100:.4f}%/day "
        f"med={hrec['tau_hold_total']['med']*100:.4f}% p90={hrec['tau_hold_total']['p90']*100:.4f}% "
        f"tau_cold_internal_mean={hrec['tau_cold_internal']['mean']*100:.4f}%/day "
        f"med={hrec['tau_cold_internal']['med']*100:.4f}% "
        f"tau_w4_internal_mean={hrec['tau_w4_internal']['mean']*100:.4f}%/day "
        f"med={hrec['tau_w4_internal']['med']*100:.4f}% "
        f"internal_scaled_mean={hrec['internal_scaled_mean']*100:.4f}%/day "
        f"incr_net_mean={hrec['incr_net']['mean']*100:.4f}%/day "
        f"med={hrec['incr_net']['med']*100:.4f}% p10={hrec['incr_net']['p10']*100:.4f}% "
        f"p90={hrec['incr_net']['p90']*100:.4f}% seed_mean_med={hrec['incr_net_seed_mean_med']*100:.4f}%/day")
    incr_pos_mean=float(np.maximum(incr_net,0).mean())
    hrec["incr_pos_mean"]=incr_pos_mean
    # 敏感度: 袖内往返成本若比假设档高delta, 额外日拖累≈internal_scaled_mean*delta/2
    # (每往返两腿单向换手合计=2x仓位); delta_max=2*f_be/internal_scaled_mean
    fbe05=FBE_HALF_PCT[(uname,0.005)]/100.0
    delta_max=2*fbe05/hrec["internal_scaled_mean"]
    hrec["internal_delta_max_roundtrip_pct"]=float(delta_max*100)
    log(f"SENSITIVITY {uname} cost=0.005 incr_pos_mean={incr_pos_mean*100:.4f}%/day "
        f"internal_scaled_mean={hrec['internal_scaled_mean']*100:.4f}%/day fbe_half={FBE_HALF_PCT[(uname,0.005)]:.4f}%/day "
        f"internal_delta_max_roundtrip={delta_max*100:.4f}% (袖内往返成本超假设档此数即吃掉平衡余量, 均值近似)")
    log(f"CASH {uname} cost=0.005 cold_cash_mean={cold_cash.mean()*100:.2f}% med={np.median(cold_cash)*100:.2f}% "
        f"w4_cash_mean={w4_cash.mean()*100:.2f}% med={np.median(w4_cash)*100:.2f}% "
        f"merged_cash_mean={hrec['merged_cash_mean']*100:.2f}% overlap_frac={hrec['overlap_frac']:.4f}")
    assert round(hrec["internal_scaled_mean"]*100, 4) == EXP_INTERNAL_MEAN_PCT[uname], "2486 internal turnover mismatch STOP"
    assert round(delta_max*100, 4) == EXP_DELTA_MAX_PCT[uname], "2486 delta_max mismatch STOP"
    # ---------- 副读: 换手近似拖累 internal_t*Delta/2 叠加基线曲线 ----------
    internal_t = 0.5*cold_tau_int[None, :] + 0.5*tau_w4_int  # 30种子 x 1431日, 首日0
    for c in COSTS[1:]:
        dl = DELTA_OF[c]
        approx = base_merged*np.cumprod(1.0-internal_t*dl/2.0, axis=1)
        afin = approx[:, -1]; exact_med = urec["merged"][str(c)]["med"]
        arec = dict(delta_pp=dl*100, total_cost_pct=c*100,
                    med=float(np.median(afin)), p10=float(np.percentile(afin, 10)),
                    p90=float(np.percentile(afin, 90)),
                    ratio_vs_eqw=float(np.median(afin)/EQW[uname]["terminal"]),
                    exact_med=exact_med,
                    approx_minus_exact=float(np.median(afin)-exact_med),
                    approx_over_exact=float(np.median(afin)/exact_med),
                    implied_drag_pct_per_day=float(hrec["internal_scaled_mean"]*dl/2*100),
                    exact_f_eq_pct_per_day=urec["merged"][str(c)]["f_eq_pct_per_day"])
        urec["turnover_approx"][str(c)] = arec
        log(f"TURNOVER_APPROX {uname} tier={TIER_LABEL[c]} delta_pp={dl*100:+.4f} approx_med={arec['med']:.4f} "
            f"p10={arec['p10']:.4f} p90={arec['p90']:.4f} ratio_vs_eqw={arec['ratio_vs_eqw']:.4f} "
            f"exact_med={exact_med:.4f} approx_minus_exact={arec['approx_minus_exact']:+.4f} "
            f"approx_over_exact={arec['approx_over_exact']:.4f} "
            f"implied_drag={arec['implied_drag_pct_per_day']:.4f}%/day "
            f"exact_f_eq={arec['exact_f_eq_pct_per_day']:.4f}%/day internal_mean={hrec['internal_scaled_mean']*100:.4f}%/day")
    # ---------- 平衡点二分: 合并终值中位(c) = 同半等权终值 ----------
    eqw_term = EQW[uname]["terminal"]
    def merged_curves_at(c):
        det_c, _, _ = run_cold_det(cands, s0, e0, costs=(c,))
        w4_c = np.array([r["curve"] for r in run_w4_segment(sig, s0, e0, cost=c, seeds=range(30))])
        r_m = 0.5*daily_ret(det_c[:, 0][None, :])[0][None, :] + 0.5*daily_ret(w4_c)
        return np.cumprod(1+r_m, axis=1), float(det_c[-1, 0]), float(np.median(w4_c[:, -1]))
    def med_at(c):
        cur, _, _ = merged_curves_at(c); return float(np.median(cur[:, -1]))
    lo, hi = 0.01, 0.015
    med_lo = urec["merged"]["0.01"]["med"]  # 已assert复现2507
    assert med_lo > eqw_term, "lo=1%已低于等权, 括区前提不成立 STOP"
    med_hi = med_at(hi); n_expand = 0
    log(f"BREAKEVEN_BRACKET {uname} lo={lo*100:.4f}% med_lo={med_lo:.4f} eqw={eqw_term:.4f} hi={hi*100:.4f}% med_hi={med_hi:.4f}")
    while med_hi > eqw_term:
        lo, med_lo = hi, med_hi; hi = min(hi*2, 0.05); n_expand += 1
        assert hi > lo, "括区外扩至5%仍未跨等权 STOP"
        med_hi = med_at(hi)
        log(f"BREAKEVEN_EXPAND {uname} n={n_expand} lo={lo*100:.4f}% med_lo={med_lo:.4f} hi={hi*100:.4f}% med_hi={med_hi:.4f} eqw={eqw_term:.4f}")
    bracket_lo, bracket_hi, bracket_med_lo, bracket_med_hi = lo, hi, med_lo, med_hi
    # log终值线性插值交叉核对(不作主读): 0.5%-1%外推 与 括区两点
    import math as _math
    def loginterp(c1, m1, c2, m2):
        return c1 + (_math.log(eqw_term)-_math.log(m1))*(c2-c1)/(_math.log(m2)-_math.log(m1))
    interp_extrap = loginterp(0.005, urec["merged"]["0.005"]["med"], 0.01, urec["merged"]["0.01"]["med"])
    interp_bracket = loginterp(bracket_lo, bracket_med_lo, bracket_hi, bracket_med_hi)
    n_iter = 0
    while hi-lo > 1e-9 and n_iter < 60:
        mid = 0.5*(lo+hi); med_mid = med_at(mid); n_iter += 1
        log(f"BISECT {uname} iter={n_iter} lo={lo*100:.6f}% hi={hi*100:.6f}% mid={mid*100:.6f}% med_mid={med_mid:.6f} eqw={eqw_term:.6f} diff={med_mid-eqw_term:+.6f}")
        if med_mid > eqw_term: lo, med_lo = mid, med_mid
        else: hi, med_hi = mid, med_mid
    c_star = 0.5*(lo+hi)
    cur_star, det_star, w4med_star = merged_curves_at(c_star)
    fin_star = cur_star[:, -1]; med_star = float(np.median(fin_star))
    ext_star = np.hstack([np.ones((len(cur_star), 1)), cur_star])
    mdd_star = (ext_star/np.maximum.accumulate(ext_star, 1)-1).min(1)
    w_star = weekly_curves(cur_star); w_eqw_star = weekly_curves(EQW[uname]["curve"])[0]
    segs_star, yrs_star = seg_year_curve(cur_star)
    assert abs(med_star-eqw_term) < 0.001, "平衡点终值未贴合等权 STOP"
    # 换手近似在c*的副读
    dl_star = c_star-0.005
    approx_star = base_merged*np.cumprod(1.0-internal_t*dl_star/2.0, axis=1)
    arec_star = dict(delta_pp=dl_star*100, total_cost_pct=c_star*100,
                     med=float(np.median(approx_star[:, -1])),
                     p10=float(np.percentile(approx_star[:, -1], 10)),
                     p90=float(np.percentile(approx_star[:, -1], 90)),
                     ratio_vs_eqw=float(np.median(approx_star[:, -1])/eqw_term),
                     exact_med=med_star,
                     approx_minus_exact=float(np.median(approx_star[:, -1])-med_star),
                     approx_over_exact=float(np.median(approx_star[:, -1])/med_star),
                     implied_drag_pct_per_day=float(hrec["internal_scaled_mean"]*dl_star/2*100),
                     exact_f_eq_pct_per_day=float((1.0-(med_star/base_med)**(1.0/ND))*100))
    urec["turnover_approx"]["breakeven"] = arec_star
    log(f"TURNOVER_APPROX {uname} tier=breakeven delta_pp={dl_star*100:+.4f} approx_med={arec_star['med']:.4f} "
        f"ratio_vs_eqw={arec_star['ratio_vs_eqw']:.4f} exact_med={med_star:.4f} "
        f"approx_over_exact={arec_star['approx_over_exact']:.4f}")
    brec = dict(c_star=c_star, c_star_pct=c_star*100, med_at_c_star=med_star,
                p10=float(np.percentile(fin_star, 10)), p90=float(np.percentile(fin_star, 90)),
                mdd_med=float(np.median(mdd_star)), mdd_worst=float(mdd_star.min()),
                segs=segs_star, yrs=yrs_star,
                wk_t_vs0_med=float(np.median([stats.ttest_1samp(w_star[k], 0).statistic for k in range(len(cur_star))])),
                wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w_star[k], w_eqw_star).statistic for k in range(len(cur_star))])),
                eqw_terminal=eqw_term, ratio_vs_eqw=float(med_star/eqw_term),
                diff_vs_eqw=float(med_star-eqw_term),
                frac_seeds_above_eqw=float((fin_star > eqw_term).mean()),
                det_cold_terminal=det_star, w4_terminal_med=w4med_star,
                bracket_lo_pct=bracket_lo*100, bracket_hi_pct=bracket_hi*100,
                bracket_med_lo=bracket_med_lo, bracket_med_hi=bracket_med_hi,
                n_expand=n_expand, n_bisect_iter=n_iter, final_bracket_width=hi-lo,
                interp_extrap_0p5_1p0_pct=interp_extrap*100,
                interp_bracket_pct=interp_bracket*100,
                dist_from_explicit_pp=c_star*100-EXPLICIT_MEDIAN_PCT,
                multiple_of_explicit=c_star*100/EXPLICIT_MEDIAN_PCT,
                implied_slip_budget_pp=c_star*100-EXPLICIT_MEDIAN_PCT,
                dist_from_max_scenario_pp=c_star*100-0.3270,
                dist_from_p2_1pct_pp=c_star*100-1.0,
                f_eq_pct_per_day=float((1.0-(med_star/base_med)**(1.0/ND))*100),
                ratio_to_base_med=float(med_star/base_med))
    urec["breakeven"] = brec
    log(f"BREAKEVEN {uname} c_star={c_star*100:.4f}% med_at_c_star={med_star:.4f} eqw={eqw_term:.4f} "
        f"ratio={brec['ratio_vs_eqw']:.4f} p10={brec['p10']:.4f} p90={brec['p90']:.4f} "
        f"mdd_med={brec['mdd_med']:.4f} frac_seeds_above_eqw={brec['frac_seeds_above_eqw']:.4f} "
        f"bracket=[{bracket_lo*100:.4f}%,{bracket_hi*100:.4f}%] n_iter={n_iter} "
        f"interp_extrap_0.5-1%={interp_extrap*100:.4f}% interp_bracket={interp_bracket*100:.4f}% "
        f"dist_from_explicit0.1270pp={brec['dist_from_explicit_pp']:+.4f}pp multiple_of_explicit={brec['multiple_of_explicit']:.4f} "
        f"implied_slip_budget={brec['implied_slip_budget_pp']:.4f}pp dist_from_max_scenario0.3270pp={brec['dist_from_max_scenario_pp']:+.4f}pp "
        f"dist_from_P2_1pct={brec['dist_from_p2_1pct_pp']:+.4f}pp 真实滑点未核实只标注距离")
    # 各档vs等权(只报事前档, 不扫档)
    bracket = "; ".join(f"{TIER_LABEL[c]} med={urec['merged'][str(c)]['med']:.4f} ratio={urec['merged'][str(c)]['ratio_vs_eqw']:.4f} above_eqw={urec['merged'][str(c)]['above_eqw_med']}" for c in COSTS)
    urec["eqw_cross_bracket"] = bracket
    log(f"BRACKET {uname} eqw={EQW[uname]['terminal']:.4f} {bracket}")
    results["universes"][uname] = urec

# 共同对照: 每Delta两半中位是否同时>各半等权
for c in COSTS:
    o = results["universes"]["odd"]["merged"][str(c)]
    e = results["universes"]["even"]["merged"][str(c)]
    log(f"COMMON_TIER tier={TIER_LABEL[c]} delta_pp={DELTA_OF[c]*100:+.4f} total_cost={c*100:.4f}% "
        f"odd_med={o['med']:.4f} odd_ratio_vs_eqw={o['ratio_vs_eqw']:.4f} "
        f"even_med={e['med']:.4f} even_ratio_vs_eqw={e['ratio_vs_eqw']:.4f} "
        f"min_ratio={min(o['ratio_vs_eqw'], e['ratio_vs_eqw']):.4f} "
        f"both_above_eqw={o['above_eqw_med'] and e['above_eqw_med']}")
_bo = results["universes"]["odd"]["breakeven"]; _be = results["universes"]["even"]["breakeven"]
results["breakeven_common"] = dict(
    binding_half="odd" if _bo["c_star"] <= _be["c_star"] else "even",
    c_star_min_pct=min(_bo["c_star_pct"], _be["c_star_pct"]),
    c_star_max_pct=max(_bo["c_star_pct"], _be["c_star_pct"]),
    dist_from_explicit_min_pp=min(_bo["dist_from_explicit_pp"], _be["dist_from_explicit_pp"]),
    note="共同总成本<=min(两半c*)时两半中位均>=各半等权(等权未扣成本); 真实滑点未核实只标注距离不升级")
log(f"BREAKEVEN_COMMON odd_c_star={_bo['c_star_pct']:.4f}% even_c_star={_be['c_star_pct']:.4f}% "
    f"binding={results['breakeven_common']['binding_half']} c_star_min={results['breakeven_common']['c_star_min_pct']:.4f}% "
    f"dist_from_explicit_min={results['breakeven_common']['dist_from_explicit_min_pp']:+.4f}pp 真实滑点未核实只标注")
log("VERDICT 平衡点两半见BREAKEVEN/BREAKEVEN_COMMON(2507情景外推二分, 终值中位=同半等权); 距显性中值0.1270%距离=隐含滑点预算; 只标注距离不升级不改规则 真实滑点/实际成交未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
