#!/usr/bin/env python3
"""2548 牛熊分段: 按沪深300年线上/下分段报收益/胜率/回撤 (det/W4/合并+等权, 奇偶半).
事前写定: 本地无沪深300日线(面板cache_full5_v2只有3446只主板股OHLCV+days/syms,
无000300/指数序列; 本地盘点见report), 按23/297/321/398/1127先例用主板等权净值
年线作代理并明确标注非沪深300、沪深300原值未核实. 年线=250日均线: 代理水平
lvl=全主板等权日收益(同冷门MA20门mr_g)自面板首日累乘, MA250[t]=lvl[t-249..t]均值.
收益日t的分类用信号日t-1收盘: lvl[t-1]>MA250[t-1]为年线上, 否则年线下;
只用当日(t-1)及之前, 不用t日收盘分类t日收益, 无前视. MA250未满250日为预热未分类,
单列不并入任一段. 两半共用同一全主板代理状态(一个市场状态, 非奇偶各自状态).
引擎复用2539/2546确定性合并: 冷门det(amt_raw升序8槽单路径) x W4 seed0..29,
50/50日再平衡, 代码末位奇偶分半; assert复现合并中位奇2.1381/偶2.0583@0.5%,
det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691后才分段. 分段主口径0.5%成本
(等权未扣成本), 基线另报三档成本. 逐袖det/W4/合并+等权 x 奇偶半 x 线上/线下/预热:
段日数/占比, 段内日收益均值与年化(拼接终值^(252/段日数)-1), 累计拼接终值
(段日收益连乘, 非连续日历曲线), 日胜率/活跃日占比, 周胜率(段内日按时序切
不重叠5段日块, 余数舍弃, 块收益>0占比), 段内最大回撤(拼接曲线口径:
段日连乘曲线峰谷, 跳过段外日历间隔, 非日历回撤). W4/合并为30种子逐种子算后
报中位(p10/p90), det/等权单路径. 断言三段拼接连乘=全期终值(逐曲线).
只诊断不立择时门控(398 MA20门控已证伪不稳定, 1127年线差不显著先例);
不扫年线长度/阈值, 不换分半方式; 正式过线=0. 执行/真实滑点/滚动样本外未核实.
"""
import hashlib, json, os, warnings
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
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log(f"HS300_INVENTORY panel_keys={list(d.files)} bs_keys={list(bs.files)} "
    f"sym_has_000300={any('000300' in s for s in syms)} index_series_in_panel=False "
    f"-> 沪深300本地不可得, 用主板等权净值MA250代理, 非沪深300, 原值未核实")
log("REGIME proxy=全主板等权净值lvl(同MA20门mr_g累乘) MA=250日均线 收益日t按t-1收盘lvl>MA250分类, 未满250日=预热单列; 两半共用同一状态; 只诊断不立门控")
log("NOTE 398 MA20门控已证伪不稳定; 本项不立年线择时门控/不扫年线长度; 正式过线=0; 执行口径/真实滑点/滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20                      # 冷门MA20门(原引擎)
ma250 = pd.Series(lvl).rolling(250).mean().values
# 收益日t(s0..e0)状态: 用t-1收盘; t-1<249即MA250为NaN -> 预热
regime = []
for t in range(s0, e0+1):
    if not np.isfinite(ma250[t-1]):
        regime.append("warmup")
    elif lvl[t-1] > ma250[t-1]:
        regime.append("above")
    else:
        regime.append("below")
regime = np.array(regime)
dts = days[s0:e0+1]
REG = ["above", "below", "warmup"]
reg_counts = {r: int((regime == r).sum()) for r in REG}
n_class = reg_counts["above"] + reg_counts["below"]
# 连续段/切换(仅分类日时序, 预热在最前)
runs = []
for dt, r in zip(dts, regime):
    if runs and runs[-1][0] == r:
        runs[-1][2] = dt; runs[-1][3] += 1
    else:
        runs.append([r, dt, dt, 1])
switches = sum(1 for i in range(1, len(runs)) if runs[i][0] != "warmup" and runs[i-1][0] != "warmup")
first_class = next(dt for dt, r in zip(dts, regime) if r != "warmup")
log(f"REGIME_COUNTS above={reg_counts['above']} below={reg_counts['below']} warmup={reg_counts['warmup']} "
    f"total={ND} above_share_classified={reg_counts['above']/n_class:.4f} below_share_classified={reg_counts['below']/n_class:.4f} "
    f"above_share_all={reg_counts['above']/ND:.4f} below_share_all={reg_counts['below']/ND:.4f} warmup_share_all={reg_counts['warmup']/ND:.4f} "
    f"first_classified={first_class} switches={switches} runs={len(runs)}")
for r, a, b, n in runs:
    log(f"REGIME_RUN {r} {a}..{b} ndays={n}")
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    c = {r: int((regime[idx] == r).sum()) for r in REG}
    log(f"REGIME_YEAR {y} above={c['above']} below={c['below']} warmup={c['warmup']}")
log(f"REGIME_END signal_day={days[e0-1]} lvl={lvl[e0-1]:.4f} ma250={ma250[e0-1]:.4f} dist={lvl[e0-1]/ma250[e0-1]-1:.4f} "
    f"last_return_day={days[e0]} regime={regime[-1]}")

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

def seg_stats(curves):
    """curves: (n,ND) NAV; 返回每段逐曲线统计数组. 拼接=段日连乘; 周=5段日块; 回撤=拼接曲线."""
    curves = np.atleast_2d(curves); r = daily_ret(curves); out = {}
    for reg in REG:
        m = regime == reg; n = int(m.sum()); rs = r[:, m]
        spliced = np.prod(1+rs, axis=1)
        ann = spliced**(252.0/n)-1
        nb = n//5
        blocks = np.prod(1+rs[:, :nb*5].reshape(len(curves), nb, 5), axis=2)-1
        ext = np.hstack([np.ones((len(curves), 1)), np.cumprod(1+rs, axis=1)])
        mdd = (ext/np.maximum.accumulate(ext, axis=1)-1).min(axis=1)
        out[reg] = dict(ndays=n, share_classified=(n/n_class if reg != "warmup" else None),
                        share_all=n/ND, spliced=spliced, ann=ann,
                        daily_mean=rs.mean(axis=1), log_mean=np.log1p(rs).mean(axis=1),
                        daily_win=(rs > 0).mean(axis=1), active=(rs != 0).mean(axis=1),
                        weekly_blocks=nb, weekly_win=(blocks > 0).mean(axis=1),
                        weekly_mean=blocks.mean(axis=1), mdd_spliced=mdd)
    return out

def summ(arr):
    arr = np.asarray(arr, float)
    return dict(median=float(np.median(arr)), p10=float(np.percentile(arr, 10)),
                p90=float(np.percentile(arr, 90)), min=float(arr.min()), max=float(arr.max()))

def welch_t(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/np.sqrt(va+vb))

results = dict(task="2548 bull/bear split by annual line: HS300 unavailable locally, main-board eqw NAV MA250 proxy (not HS300, HS300 unverified), det/W4/merged+eqw x odd/even, diagnostic only no timing gate, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 hs300=dict(local_available=False, original_unverified="未核实",
            inventory="panel cache_full5_v2 keys O/C/H/L/V/days/syms only, 3446 main-board stocks, no 000300, no index series; workspace filename/grep inventory found only TODO/report mentions (see report.md)",
            proxy="主板等权净值lvl(全主板等权日收益mr_g累乘, 同冷门MA20门) 250日均线; 非沪深300"),
 regime=dict(ma_days=250, rule="收益日t按信号日t-1收盘 lvl[t-1]>MA250[t-1] 为above, 否则below; MA250未满=warmup单列; 两半共用同一全主板状态",
             counts=reg_counts, classified=n_class,
             above_share_classified=reg_counts["above"]/n_class,
             below_share_classified=reg_counts["below"]/n_class,
             first_classified=first_class, switches=switches,
             runs=[dict(regime=r, start=a, end=b, ndays=n) for r, a, b, n in runs],
             by_year={str(y): {r: int((regime[[i for i, x in enumerate(dts) if int(x[:4]) == y]] == r).sum()) for r in REG} for y in range(2021, 2027)},
             end=dict(signal_day=days[e0-1], lvl=float(lvl[e0-1]), ma250=float(ma250[e0-1]),
                      dist=float(lvl[e0-1]/ma250[e0-1]-1), last_return_day=days[e0], regime=str(regime[-1]))),
 seg_defs=dict(spliced="段日收益连乘(跳过段外日历间隔)", ann="spliced^(252/段日数)-1",
               weekly_win="段内日时序不重叠5段日块(余数舍弃)块收益>0占比",
               mdd="拼接曲线(段日连乘, 起点1)峰谷最大回撤, 非日历回撤",
               w4_merged="30种子逐种子算后中位/p10/p90; det/eqw单路径"),
 costs=list(COSTS), seg_cost=0.005,
 trials="1 regime definition (MA250 given, no scan) x 2 halves x 4 curves x 3 segments; no gate, no threshold rescue; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE_MA20 gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
           & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)}")
    cands = cands_by_entry(mask)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    w4_r = {}; w4_fin = {}; w4_curves = {}; w4_trades_med = None
    for cost in COSTS:
        runs_w = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs_w])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]; w4_curves[cost] = cur
        if cost == 0.005:
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs_w]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10)
    baseline = {}; merged_curves = {}
    for c, cost in enumerate(COSTS):
        r_cold = daily_ret(det_eq[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        merged_curves[cost] = merged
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
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK -> run regime split")
    # ---- regime split @0.5% ----
    curves_by_name = {
        "det": det_eq[:, CI][None, :],
        "w4": w4_curves[0.005],
        "merged": merged_curves[0.005],
        "eqw": eqw_curve[None, :],
    }
    seg_out = {}; diff_out = {}
    for name, curves in curves_by_name.items():
        st = seg_stats(curves)
        # 断言三段拼接连乘=终值(逐曲线)
        prod = st["above"]["spliced"]*st["below"]["spliced"]*st["warmup"]["spliced"]
        err = float(np.max(np.abs(prod - curves[:, -1])))
        assert err < 1e-9, f"spliced product mismatch {uname} {name} err={err}"
        seg_out[name] = {}
        for reg in REG:
            s = st[reg]
            entry = dict(ndays=s["ndays"], share_classified=s["share_classified"],
                         share_all=s["share_all"], weekly_blocks=s["weekly_blocks"],
                         spliced=summ(s["spliced"]), ann=summ(s["ann"]),
                         daily_mean=summ(s["daily_mean"]), log_mean=summ(s["log_mean"]),
                         daily_win=summ(s["daily_win"]), active=summ(s["active"]),
                         weekly_win=summ(s["weekly_win"]), weekly_mean=summ(s["weekly_mean"]),
                         mdd_spliced=summ(s["mdd_spliced"]))
            seg_out[name][reg] = entry
            log(f"SEG {uname} {name} {reg} ndays={s['ndays']} share_class={entry['share_classified'] if entry['share_classified'] is None else round(entry['share_classified'],4)} "
                f"spliced_med={entry['spliced']['median']:.4f} spliced_p10={entry['spliced']['p10']:.4f} spliced_p90={entry['spliced']['p90']:.4f} "
                f"ann_med={entry['ann']['median']:.4f} daily_mean_med={entry['daily_mean']['median']:.6f} log_mean_med={entry['log_mean']['median']:.6f} "
                f"daily_win_med={entry['daily_win']['median']:.4f} active_med={entry['active']['median']:.4f} "
                f"weekly_blocks={s['weekly_blocks']} weekly_win_med={entry['weekly_win']['median']:.4f} weekly_mean_med={entry['weekly_mean']['median']:.6f} "
                f"mdd_spliced_med={entry['mdd_spliced']['median']:.4f} mdd_spliced_min={entry['mdd_spliced']['min']:.4f}")
        log(f"SEG_ASSERT {uname} {name} spliced_product_vs_terminal_maxerr={err:.3e} terminal_med={np.median(curves[:,-1]):.4f} OK")
        # 线上-线下日对数均值差: det/eqw单路径, w4/merged用种子中位曲线(另报逐种子差中位)
        med_curve = np.median(curves, axis=0)
        r_med = daily_ret(med_curve[None, :])[0]
        la = np.log1p(r_med[regime == "above"]); lb = np.log1p(r_med[regime == "below"])
        r_all = daily_ret(curves)
        diffs = np.log1p(r_all[:, regime == "above"]).mean(axis=1) - np.log1p(r_all[:, regime == "below"]).mean(axis=1)
        diff_out[name] = dict(log_mean_above_medcurve=float(la.mean()), log_mean_below_medcurve=float(lb.mean()),
                              diff_medcurve=float(la.mean()-lb.mean()), welch_t_medcurve=welch_t(la, lb),
                              diff_per_curve=summ(diffs))
        log(f"SEG_DIFF {uname} {name} log_mean_above={la.mean():.6f} log_mean_below={lb.mean():.6f} diff={la.mean()-lb.mean():.6f} welch_t_medcurve={welch_t(la,lb):.3f} diff_per_curve_med={np.median(diffs):.6f} (自相关使t高估, 只作量级)")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        gate_open_days=gate_open, cold_det_trades=int(det_st["ntr"]), cold_det_entries=int(det_st["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline, regime_segments=seg_out, regime_diff=diff_out)

log("NOTE diagnostic only, no annual-line timing gate (398 falsified); HS300 original 未核实, proxy only; formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
