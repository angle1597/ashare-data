#!/usr/bin/env python3
"""2549 市值分层: det冷门袖持仓按信号日流通市值五档分层收益与t值, 主板含退市.
事前写定: 复用2546确定性合并引擎(冷门det amt_raw升序8槽单路径 x W4 seed0..29,
50/50日再平衡, 代码末位奇偶分半), assert复现基线合并中位奇2.1381/偶2.0583@0.5%,
det冷门奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691后才分层.
流通市值字段盘点: 核心面板 cache_full5_v2(OCHLV)/bs_aligned_v2(isST/amt/close_bs)
均无流通市值/流通股本列; turn_aligned_v2 有换手率turn(%). 流通市值由恒等式还原:
FM = amt/(turn/100) 元 (amt=成交额元, turn=成交股数/流通股数*100), 信号日收盘已知量,
次日开盘入场前可得, PIT口径; 交叉核对 FM vs RAW*V*10000/turn (V单位手).
五档=候选池内五分位: 每半以该半全部候选股票日(门开信号日+次日可交易)的信号日FM
20/40/60/80分位为切点(全样本切点, 事后分层诊断口径, 非可交易过滤规则), det持仓
按信号日FM落档; 另附每笔FM在当日全主板(两半合并, 有限FM)中的分位位置.
每档报: det持仓笔数/单笔净收益(@0.5%主, 另0.25/1%均值)均值/中位/胜率, 按入场周
等权(周内均值序列对0)t, FM中位/全主板分位中位; 档内八槽终值=候选池限该档重跑
det八槽(Hd=10/amt_raw升序/同门同成本, 切点全样本同上)三档成本终值+回撤+笔数.
2546已证det选票无增量收益来自池: 本项只作池内结构诊断, 不立市值过滤/不挑档升级/
不扫切点; 即使某档终值高也不报过线(选择偏差+切点事后), 正式过线=0.
先例: 405冷门流通市值Q1终值2.454>基线1.965 t=1.21不显著; 24市值分档未救活证伪项.
执行口径/真实滑点/滚动样本外未核实; 纸面不动真钱.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"; F3 = f"{W}/turn_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (F3, "43e4695b4dceeec8d3c37cf305648aac585d636d52299904c5605fa40f403eec")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True); tn = np.load(F3, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
assert list(tn["days"]) == days and list(tn["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); TURN = tn["turn"].astype(float); T, N = C.shape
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
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("FIELDS cache_full5_v2=[O,C,H,L,V] bs_aligned_v2=[isST,amt,close_bs] turn_aligned_v2=[turn]; 无流通市值/流通股本直列")
# ---- 流通市值还原 FM = amt/(turn/100) 元 ----
with np.errstate(invalid="ignore", divide="ignore"):
    FM = np.where(np.isfinite(AMTBS) & (AMTBS > 0) & np.isfinite(TURN) & (TURN > 0),
                  AMTBS/(TURN/100.0), np.nan)
    FM2 = np.where(np.isfinite(RAW) & (RAW > 0) & np.isfinite(V) & (V > 0)
                   & np.isfinite(TURN) & (TURN > 0), RAW*V*10000.0/TURN, np.nan)
chk = np.isfinite(FM) & np.isfinite(FM2) & main[None, :]
ratio = (FM/FM2)[chk]
fm_fin = FM[np.isfinite(FM) & main[None, :]]
# 流通股本平滑性: 隐含流通股本(手)=V/(turn/100) 日环比
with np.errstate(invalid="ignore", divide="ignore"):
    FS = np.where(np.isfinite(V) & (V > 0) & np.isfinite(TURN) & (TURN > 0),
                  V/(TURN/100.0), np.nan)
fs_r = (FS[1:]/FS[:-1]); fs_r = fs_r[np.isfinite(fs_r)]
log(f"FM float_mktcap=amt/(turn/100) yuan main_finite={len(fm_fin)}/{int(main.sum())*T} "
    f"p1={np.percentile(fm_fin,1)/1e8:.2f}yi p25={np.percentile(fm_fin,25)/1e8:.2f}yi "
    f"p50={np.percentile(fm_fin,50)/1e8:.2f}yi p75={np.percentile(fm_fin,75)/1e8:.2f}yi p99={np.percentile(fm_fin,99)/1e8:.1f}yi")
log(f"FM_XCHECK FM/(RAW*V*10000/turn) n={int(chk.sum())} p1={np.percentile(ratio,1):.4f} "
    f"p50={np.percentile(ratio,50):.4f} p99={np.percentile(ratio,99):.4f} | "
    f"implied_float_shares_day_ratio p1={np.percentile(fs_r,1):.5f} p50={np.percentile(fs_r,50):.5f} "
    f"p99={np.percentile(fs_r,99):.5f} frac_|log|<0.01={float((np.abs(np.log(fs_r))<0.01).mean()):.4f}")
log("FM_PIT 信号日收盘amt/turn已知, 次日开盘入场前可得; 五档切点为全样本候选池分位(事后诊断, 非可交易规则)")
log("PARAMS_DET_COLD Hd=10d K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 amt_raw=20d均 gate=MA20above nhist>=120")
log("NOTE 池内结构诊断, 不立市值过滤/不挑档升级; 正式过线=0; 执行口径/真实滑点/滚动样本外未核实")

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

def run_cold_det(cands_, a, b, K=8, Hd=10, record=False):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K; ent_t = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; trades = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; ent_t[j] = t; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                if record:
                    trades.append(dict(en=int(ent_t[j]), ex=int(t), i=int(i), gross=float(r),
                                       fm=float(FM[ent_t[j]-1, i]) if np.isfinite(FM[ent_t[j]-1, i]) else None))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    return eq, dict(ntr=ntr, nent=nent, trades=trades)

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
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan")
def mdd_of(curve):
    ext = np.concatenate([[1.0], np.asarray(curve, float)])
    return float((ext/np.maximum.accumulate(ext)-1).min())

# 全主板 FM 分位位置 (信号日, 两半合并主板有限FM)
_day_sorted = {}
def main_pct(s, fm):
    if s not in _day_sorted:
        v = FM[s, main & np.isfinite(FM[s])]
        _day_sorted[s] = np.sort(v)
    arr = _day_sorted[s]
    if len(arr) == 0 or not np.isfinite(fm): return float("nan")
    lo = np.searchsorted(arr, fm, side="left"); hi = np.searchsorted(arr, fm, side="right")
    return float((lo + 0.5*(hi-lo))/len(arr))

def spearman(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y); x, y = x[m], y[m]
    if len(x) < 3: return float("nan"), int(len(x))
    rx = pd.Series(x).rank().values; ry = pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0, 1]), int(len(x))

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

results = dict(task="2549 float-mktcap quintile stratification of det cold holdings (pool-internal quintiles, main board incl delisted), diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS),
 fm_field=dict(source="turn_aligned_v2.turn(%) + bs_aligned_v2.amt(yuan); core panels have no float mktcap/shares column",
   formula="FM=amt/(turn/100) yuan, signal-day close known, PIT before next-open entry",
   main_finite=int(len(fm_fin)), main_stockdays=int(int(main.sum())*T),
   pct_yi={f"p{q}": float(np.percentile(fm_fin, q)/1e8) for q in (1, 25, 50, 75, 99)},
   xcheck_ratio_p1_p50_p99=[float(np.percentile(ratio, q)) for q in (1, 50, 99)],
   implied_float_shares_day_ratio_p1_p50_p99=[float(np.percentile(fs_r, q)) for q in (1, 50, 99)],
   frac_abslog_lt_001=float((np.abs(np.log(fs_r)) < 0.01).mean())),
 quintile_rule="每半候选池全部候选股票日(门开信号日+次日可交易)信号日FM 20/40/60/80分位切点(全样本, 事后诊断); det持仓按信号日FM落档Q1最小..Q5最大; 附当日全主板FM分位位置中位",
 restricted_rule="档内八槽=候选池限该档(FM缺失剔除)重跑det八槽 Hd=10 amt_raw升序 同门同成本三档; 切点全样本同上, 非可交易规则",
 weekly_t_rule="det持仓按入场ISO周分组, 周内单笔净收益(@0.5%)等权均值为周序列(仅有持仓周), t=mean/(sd/sqrt(n_weeks)) 对0; 持仓10日跨周重叠, t为诊断口径",
 trials="2halves x (det1 + 5 restricted-quintile 8slot + W4_30seeds); no threshold rescue; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")
pooled_trades = []  # (half, quintile, en, net05, fm, main_pct)

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    cands = cands_by_entry(mask)
    pool_sizes = [len(cands[t]) for t in range(s0, e0) if cands[t] is not None]
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd} entry_days_with_pool={len(pool_sizes)} pool_size_mean={np.mean(pool_sizes):.2f} pool_size_med={np.median(pool_sizes):.0f} pool_size_max={max(pool_sizes)}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    w4_r = {}; w4_fin = {}; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10, record=True)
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
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK -> stratify")
    # ---- 候选池 FM 五分位切点 ----
    pool_fm = []
    for t in range(s0, e0):
        if cands[t] is None: continue
        pool_fm.extend(FM[t-1, cands[t]].tolist())
    pool_fm = np.array(pool_fm, float)
    pool_finite = pool_fm[np.isfinite(pool_fm)]
    cuts = np.percentile(pool_finite, [20, 40, 60, 80])
    log(f"POOL_FM {uname} pool_stockdays={len(pool_fm)} fm_finite={len(pool_finite)} "
        f"coverage={len(pool_finite)/max(len(pool_fm),1):.4f} "
        f"cuts_yi=" + ",".join(f"{x/1e8:.2f}" for x in cuts) +
        f" pool_fm_p10={np.percentile(pool_finite,10)/1e8:.2f}yi p50={np.percentile(pool_finite,50)/1e8:.2f}yi p90={np.percentile(pool_finite,90)/1e8:.2f}yi")
    def quintile_of(fm):
        if fm is None or not np.isfinite(fm): return -1
        return int(np.searchsorted(cuts, fm, side="left"))  # fm<=c20->Q1 ... fm>c80->Q5
    trades = det_st["trades"]
    for tr in trades:
        tr["q"] = quintile_of(tr["fm"])
        tr["net"] = {str(c): tr["gross"]-c for c in COSTS}
        tr["main_pct"] = main_pct(tr["en"]-1, tr["fm"]) if tr["fm"] is not None else float("nan")
        iso = pd.Timestamp(days[tr["en"]]).isocalendar()
        tr["week"] = f"{iso[0]}-{iso[1]:02d}"
        pooled_trades.append((uname, tr))
    n_missing = sum(1 for tr in trades if tr["q"] < 0)
    log(f"DET_TRADES {uname} n={len(trades)} fm_missing={n_missing} "
        f"per_quintile=" + ",".join(str(sum(1 for tr in trades if tr['q']==q)) for q in range(5)))
    rho, rho_n = spearman([tr["fm"] if tr["fm"] is not None else np.nan for tr in trades],
                          [tr["net"]["0.005"] for tr in trades])
    log(f"SPEARMAN {uname} fm_vs_net05 rho={rho:.4f} n={rho_n}")
    # ---- 每档 det 持仓统计 + 档内八槽重跑 ----
    strata = {}
    wk_series = {}
    for q in range(5):
        sub = [tr for tr in trades if tr["q"] == q]
        net05 = np.array([tr["net"]["0.005"] for tr in sub], float)
        by_week = {}
        for tr in sub: by_week.setdefault(tr["week"], []).append(tr["net"]["0.005"])
        wk_means = np.array([np.mean(v) for _, v in sorted(by_week.items())], float)
        wk_series[q] = {k: float(np.mean(v)) for k, v in by_week.items()}
        # restricted 8-slot
        rcands = [None]*T
        for t in range(s0, e0):
            if cands[t] is None: continue
            idx = [int(i) for i in cands[t] if quintile_of(FM[t-1, i]) == q]
            if idx: rcands[t] = np.array(idx)
        req, rst = run_cold_det(rcands, s0, e0, Hd=10)
        st = dict(quintile=q+1, n_trades=len(sub),
            fm_median_yi=float(np.median([tr["fm"] for tr in sub])/1e8) if sub else None,
            fm_min_yi=float(np.min([tr["fm"] for tr in sub])/1e8) if sub else None,
            fm_max_yi=float(np.max([tr["fm"] for tr in sub])/1e8) if sub else None,
            main_pct_median=float(np.median([tr["main_pct"] for tr in sub])) if sub else None,
            net_mean={str(c): float(np.mean([tr["net"][str(c)] for tr in sub])) if sub else None for c in COSTS},
            net_median05=float(np.median(net05)) if len(net05) else None,
            win_rate05=float((net05 > 0).mean()) if len(net05) else None,
            weekly=dict(n_weeks=int(len(wk_means)),
                        wk_mean=float(wk_means.mean()) if len(wk_means) else None,
                        wk_t_vs0=wk_t(wk_means)),
            restricted_8slot=dict(
                terminal={str(c): float(req[-1, k]) for k, c in enumerate(COSTS)},
                mdd05=mdd_of(req[:, CI]), n_trades=int(rst["ntr"]), n_entries=int(rst["nent"])))
        strata[f"Q{q+1}"] = st
        log(f"STRATUM {uname} Q{q+1} n={len(sub)} fm_med={st['fm_median_yi']:.2f}yi "
            f"fm_range=[{st['fm_min_yi']:.2f},{st['fm_max_yi']:.2f}]yi main_pct_med={st['main_pct_median']:.3f} "
            f"net05_mean={st['net_mean']['0.005']:+.4f} net05_med={st['net_median05']:+.4f} win={st['win_rate05']:.3f} "
            f"net025_mean={st['net_mean']['0.0025']:+.4f} net1_mean={st['net_mean']['0.01']:+.4f} "
            f"wk_n={st['weekly']['n_weeks']} wk_mean={st['weekly']['wk_mean']:+.4f} wk_t={st['weekly']['wk_t_vs0']:.3f} "
            f"restr8_term025={req[-1,0]:.4f} term05={req[-1,1]:.4f} term1={req[-1,2]:.4f} "
            f"restr8_mdd05={st['restricted_8slot']['mdd05']:.4f} restr8_ntr={rst['ntr']}")
    # Q5-Q1 周配对差
    common = sorted(set(wk_series[0]) & set(wk_series[4]))
    diff = np.array([wk_series[4][k]-wk_series[0][k] for k in common], float)
    q51 = dict(n_common_weeks=int(len(common)),
               wk_diff_mean=float(diff.mean()) if len(diff) else None,
               wk_diff_t=wk_t(diff))
    log(f"Q5_MINUS_Q1 {uname} common_weeks={len(common)} wk_diff_mean={q51['wk_diff_mean']:+.4f} wk_diff_t={q51['wk_diff_t']:.3f}")
    # det 全体单笔参照
    allnet = np.array([tr["net"]["0.005"] for tr in trades], float)
    log(f"DET_ALL {uname} n={len(trades)} net05_mean={allnet.mean():+.4f} net05_med={np.median(allnet):+.4f} win={float((allnet>0).mean()):.3f}")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        pool=dict(entry_days=len(pool_sizes), size_mean=float(np.mean(pool_sizes)),
                  size_median=float(np.median(pool_sizes)), size_max=int(max(pool_sizes)),
                  fm_stockdays=int(len(pool_fm)), fm_finite=int(len(pool_finite)),
                  fm_coverage=float(len(pool_finite)/max(len(pool_fm), 1)),
                  cuts_yi=[float(x/1e8) for x in cuts],
                  fm_p10_yi=float(np.percentile(pool_finite, 10)/1e8),
                  fm_p50_yi=float(np.percentile(pool_finite, 50)/1e8),
                  fm_p90_yi=float(np.percentile(pool_finite, 90)/1e8)),
        cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
        det_fm_missing=int(n_missing),
        det_all_net05=dict(mean=float(allnet.mean()), median=float(np.median(allnet)),
                           win_rate=float((allnet > 0).mean())),
        spearman_fm_net05=dict(rho=rho, n=rho_n),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline, strata=strata, q5_minus_q1=q51)

# ---- 两半合并分层 (各半用各自切点落档后合并持仓) ----
pooled = {}
for q in range(5):
    sub = [tr for _, tr in pooled_trades if tr["q"] == q]
    net05 = np.array([tr["net"]["0.005"] for tr in sub], float)
    by_week = {}
    for half, tr in pooled_trades:
        if tr["q"] == q: by_week.setdefault(tr["week"], []).append(tr["net"]["0.005"])
    wk_means = np.array([np.mean(v) for _, v in sorted(by_week.items())], float)
    pooled[f"Q{q+1}"] = dict(quintile=q+1, n_trades=len(sub),
        n_odd=sum(1 for h, tr in pooled_trades if tr["q"] == q and h == "odd"),
        n_even=sum(1 for h, tr in pooled_trades if tr["q"] == q and h == "even"),
        fm_median_yi=float(np.median([tr["fm"] for tr in sub])/1e8) if sub else None,
        main_pct_median=float(np.median([tr["main_pct"] for tr in sub])) if sub else None,
        net_mean05=float(net05.mean()) if len(net05) else None,
        net_median05=float(np.median(net05)) if len(net05) else None,
        win_rate05=float((net05 > 0).mean()) if len(net05) else None,
        weekly=dict(n_weeks=int(len(wk_means)),
                    wk_mean=float(wk_means.mean()) if len(wk_means) else None,
                    wk_t_vs0=wk_t(wk_means)))
    p = pooled[f"Q{q+1}"]
    log(f"POOLED Q{q+1} n={p['n_trades']} (odd{p['n_odd']}/even{p['n_even']}) fm_med={p['fm_median_yi']:.2f}yi "
        f"main_pct_med={p['main_pct_median']:.3f} net05_mean={p['net_mean05']:+.4f} net05_med={p['net_median05']:+.4f} "
        f"win={p['win_rate05']:.3f} wk_n={p['weekly']['n_weeks']} wk_mean={p['weekly']['wk_mean']:+.4f} wk_t={p['weekly']['wk_t_vs0']:.3f}")
results["pooled_strata"] = pooled
log("NOTE stratification diagnostic only; no mktcap filter/no quintile promotion; formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
