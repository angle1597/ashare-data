#!/usr/bin/env python3
"""2584 W4增量来源拆解(只诊断, 正式过线=0): 2580对照大亏(涨停池终值中位@0.5%奇0.3040/偶0.3812,
随机主板奇0.7122/偶0.9920, W4奇2.1283/偶1.7028), 把W4对随机主板增量(奇+1.4161/偶+0.7108)
拆为低开带筛选/前日涨停后效/对照池弱三部分, 代码末位奇偶分半, 只诊断不包装策略.
引擎/W4信号/奇偶/税后分红口径全同2574/2580原样; 先assert复现2580三臂中位@0.5%
(W4奇2.1283/偶1.7028, 涨停池奇0.3040/偶0.3812, 随机主板奇0.7122/偶0.9920)后才看新臂.
五臂事前写定(不扫阈值, 不换分半, 入场日集合全部=W4信号入场日原样, 同序贯不重叠/1万整手/
开盘入次日收盘出跌停顺延/同成本/税后分红div_factor=0.8/seed0..29均匀抽1只):
 (0) randmain_2574: 同半主板&前日valid&非ST&Cf>=3&tradable_entry (2574/2580原样)
 (1) limitup_pool: 同半主板&前日涨停LU&前日valid&非ST&Cf>=3&tradable_entry (2580(a)原样, 无三过滤)
 (2) lu_band: (1)池再加低开带96-97%(O[en]/Cf[t] in [0.96,0.97]), 不加~LU[t-1]/rp60<=0.5
 (3) lu_other_noband: (1)池再加~LU[t-1]&rp60[t]<=0.5, 不加低开带
 (4) w4: (1)+低开带+~LU[t-1]+rp60<=0.5 全过滤 (原样)
拆解恒等式(终值中位差, 三档成本全报主判0.5%; 另报log中位差恒等式):
 W4-randmain = 对照池弱(1-randmain) + 前日涨停后效(limitup_pool-1)
   + 低开带 + 其余过滤(~LU[t-1]&rp60)   [现金1.0为锚]
 低开带/其余过滤两顺序都报: 顺序A先带 (lu_band-limitup_pool, w4-lu_band);
 顺序B先其余 (lu_other_noband-limitup_pool, w4-lu_other_noband); 另报两顺序Shapley平均.
注: 入场日固定=W4日, 故低开带只测同日池内筛选, 不含"带决定哪些日入场"的日选择成分;
终值中位差含复利与各臂交易笔数差异(逐臂报trades_med), 不是逐笔期望的线性分解.
只诊断不判五线不报过线候选; 执行/真实滑点/滚动样本外未核实.
需pyarrow读daily_bs.parquet: 见report复跑命令.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"; F3 = f"{W}/data/daily_bs.parquet"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (F3, "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc")):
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
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("NOTE 2584只诊断: 五臂固定W4入场日拆解(随机主板/涨停池/涨停+低开带/涨停+其余过滤无带/W4) "
    "事前写定见docstring; 不判五线不报过线候选, 正式过线=0; 执行/真实滑点/滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权(同2574 eqw_mret, 未调整)
EQW = {}
for uname, par in UNIV:
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    EQW[uname] = np.cumprod(1+mr[s0:e0+1])
    log(f"EQW {uname} terminal={EQW[uname][-1]:.4f}")

Hf = np.where(np.isfinite(H), H, Cf)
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
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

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

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30), div_factor=0.0):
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
            ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]
            div_cum = {}
            if div_factor:
                acc = 0.0
                for tt in range(en+1, min(x, b)+1):
                    if YDIV[tt, i] > 0:
                        acc += div_factor*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
                    div_cum[tt] = acc
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en]),
                              div_frac=(div_cum.get(min(x, b), 0.0) if div_factor else 0.0),
                              div_cum=div_cum,
                              div_ev=int(sum(1 for tt in range(en+1, min(x, b)+1) if YDIV[tt, i] > 0))))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]
                                     + z["f"]*z["div_cum"].get(tt, 0.0))
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"]+z["div_frac"])); eq[tt-a] = cap; cur = None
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
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")
def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[idx[0]-1] if idx[0] > 0 else 1.0
        segs.append(float(cur[idx[-1]]/base))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[idx[0]-1] if idx[0] > 0 else 1.0
        yrs_out.append(float(cur[idx[-1]]/base))
    return segs, yrs_out

# ---- 除息识别: daily_bs preclose 参考价 (同2574) ----
try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("需要 pyarrow 读 daily_bs.parquet: python3 -m venv --system-site-packages /tmp/v2564 && "
                     "/tmp/v2564/bin/pip install -q pyarrow==16.1.0 && /tmp/v2564/bin/python run.py")
df = pq.read_table(F3, columns=["date", "code", "preclose", "close"]).to_pandas()
dayidx = {x: i for i, x in enumerate(days)}; symidx = {s: i for i, s in enumerate(syms)}
ti = df["date"].astype(str).str[:10].map(dayidx); ii = df["code"].str.replace(".", "", regex=False).map(symidx)
ok = ti.notna() & ii.notna()
PRE = np.full((T, N), np.nan); CL = np.full((T, N), np.nan)
PRE[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "preclose"].astype(float)
CL[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "close"].astype(float)
ratio = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/np.where(RAW > 0, RAW, np.nan), np.nan)
prev_raw = pd.DataFrame(CL).ffill().shift(1).values
prev_ratio = pd.DataFrame(ratio).ffill().shift(1).values
with np.errstate(invalid="ignore", divide="ignore"):
    Jm = np.where(np.isfinite(ratio) & np.isfinite(prev_ratio) & (prev_ratio > 0), ratio/prev_ratio, 1.0)
    DIV = prev_raw - PRE*Jm
    Yall = DIV/prev_raw
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
win = np.zeros(T, bool); win[s0:e0+1] = True
sel = win[:, None] & main[None, :] & np.isfinite(PRE/prev_raw)
ev = sel & (Yall > 0.0005); cash = ev & (Jm <= 1.001)
log(f"DIV_FUNNEL window_main_stockdays={int(sel.sum())} events_y_gt_0.0005={int(ev.sum())} "
    f"cash_only={int(cash.sum())} payer_stocks={int((ev.sum(0) > 0).sum())} of main={int(main.sum())}")
Rraw = np.full_like(C, np.nan); Rraw[1:] = Cf[1:]/Cf[:-1]-1
log(f"DIV_VALIDATE cash_exdiv_close_ret mean={np.nanmean(Rraw[cash]):.4f} mean_y={Yall[cash].mean():.4f} "
    f"ret_plus_y_mean={np.nanmean(Rraw[cash]+Yall[cash]):.4f}")
assert abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP"

EXP_W4_MED = {"odd": 2.1283, "even": 1.7028}
EXP_RANDMAIN_MED = {"odd": 0.7122, "even": 0.9920}
EXP_INC_RANDMAIN = {"odd": 1.4161, "even": 0.7108}
EXP_LU_MED = {"odd": 0.3040, "even": 0.3812}

results = dict(
    task="2584 W4 increment source decomposition (diagnostic only, formal_pass=0): split W4 vs "
         "random-mainboard inc odd+1.4161/even+0.7108 (@0.5% tax20) into control-pool weakness "
         "(1-randmain) + prior-day limit-up aftereffect (limitup_pool-1) + low-open band screening "
         "+ other filters (~LU[t-1]&rp60<=0.5), both orderings + Shapley average, median-terminal "
         "and log-median identities, 5 arms fixed W4 entry days, 30 seeds/half, costs 0.25/0.5/1% "
         "(main 0.5%), code-last-digit parity",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
    costs=list(COSTS), div_factor=0.8,
    constructions=dict(
        randmain_2574="entry days=W4 signal days; main&parity & valid[t] & ~isST[t] & Cf[t]>=3 & tradable_entry[en]",
        limitup_pool="entry days=W4 days; main&parity & LU[t] & valid[t] & ~isST[t] & Cf[t]>=3 & tradable_entry[en]; no band/~LU/rp60",
        lu_band="limitup_pool + low-open band O[en]/Cf[t] in [0.96,0.97]; no ~LU[t-1]/rp60",
        lu_other_noband="limitup_pool + ~LU[t-1] & rp60[t]<=0.5; no low-open band",
        w4="limitup_pool + band + ~LU[t-1] + rp60<=0.5 (original W4 candidate pool)",
        common="uniform 1/day, open entry, next close exit (limit-down defer), sequential non-overlap, "
               "10k lot, same cost, tax20 div, seeds0..29; entry days fixed to W4 days for all arms so "
               "band term is within-day screening only, excludes day-selection"),
    trials="2 halves x 5 arms x 30 seeds x 3 costs; constructions/orderings pre-stated in docstring, "
           "both orderings reported, no threshold scan, split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})

for uname, par in UNIV:
    pm = pmask(par)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    elig = make_elig_base(3.0) & pm[None, :]
    pools = {"randmain_2574": None, "limitup_pool": None, "lu_band": None,
             "lu_other_noband": None, "w4": sig}
    for name in ("randmain_2574", "limitup_pool", "lu_band", "lu_other_noband"):
        sp = {}
        for en in sig:
            t = en - 1
            if name == "randmain_2574":
                idx = np.where(main & pm & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                               & tradable_entry[en])[0]
            else:
                idx = np.where(main & pm & LU[t] & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                               & tradable_entry[en])[0]
                if name == "lu_band" and len(idx):
                    op = O[en, idx]/Cf[t, idx]
                    idx = idx[(op >= 0.96) & (op <= 0.97)]
                elif name == "lu_other_noband" and len(idx):
                    idx = idx[(~LU[t-1, idx]) & np.isfinite(rp60[t, idx]) & (rp60[t, idx] <= 0.5)]
            if len(idx): sp[en] = idx
        pools[name] = sp
    log(f"FUNNEL {uname} univ_main={int((main & pm).sum())} w4_signals={sum(len(v) for v in sig.values())} "
        f"w4_signal_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    for name, sp in pools.items():
        sz = np.array([len(v) for v in sp.values()], float)
        log(f"POOL {uname} {name} days={len(sp)}/{len(sig)} pool_sz med={np.median(sz):.0f} "
            f"min={sz.min():.0f} max={sz.max():.0f} mean={sz.mean():.1f}")
    # W4候选在两新池中的包含核对(构造事实, 非挑选)
    for name in ("limitup_pool", "lu_band", "lu_other_noband"):
        inside = sum(len(set(sig[en].tolist()) & set(pools[name][en].tolist()))
                     for en in sig if en in pools[name])
        log(f"POOL_OVERLAP {uname} w4_cands_inside_{name}={inside}/{sum(len(v) for v in sig.values())}")

    arms = {}
    for name, sp in pools.items():
        by_cost = {}
        for cost in COSTS:
            runs = run_w4_segment(sp, s0, e0, cost=cost, seeds=range(30), div_factor=0.8)
            terms = np.array([r["terminal"] for r in runs])
            curves = np.array([r["curve"] for r in runs])
            med_curve = np.median(curves, axis=0)
            rec = dict(cost=cost, med=float(np.median(terms)),
                       p10=float(np.percentile(terms, 10)), p90=float(np.percentile(terms, 90)),
                       mean=float(terms.mean()), terms=[float(x) for x in terms],
                       trades_med=float(np.median([len(r["trades"]) for r in runs])),
                       lot_f_med=float(np.median([z["f"] for r in runs for z in r["trades"]])),
                       div_trades_med=float(np.median(
                           [sum(1 for z in r["trades"] if z["div_ev"] > 0) for r in runs])))
            if cost == 0.005:
                segs, yrs_ = seg_year_curve(med_curve)
                wk = weekly_curves(med_curve[None, :])[0]
                wk_ew = weekly_curves(EQW[uname][None, :])[0]
                rec.update(mdd_medcurve=mdd_of(med_curve), segs=segs, yearly=yrs_,
                           wk_t_vs0=wk_t(wk), wk_t_diff_vs_eqw=wk_t(wk - wk_ew))
                arms.setdefault(name, {})["_med_curve"] = med_curve
                arms[name]["_wk"] = wk
            by_cost[str(cost)] = rec
            log(f"ARM {uname} {name} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} "
                f"p90={rec['p90']:.4f} mean={rec['mean']:.4f} trades_med={rec['trades_med']:.0f} "
                f"lot_f_med={rec['lot_f_med']:.4f} div_trades_med={rec['div_trades_med']:.0f} seeds=30 tax20")
        arms.setdefault(name, {})["by_cost"] = by_cost
        sz = np.array([len(v) for v in sp.values()], float)
        arms[name].update(pool_days=int(len(sp)), pool_sz_med=float(np.median(sz)),
                          pool_sz_min=float(sz.min()), pool_sz_max=float(sz.max()),
                          pool_sz_mean=float(sz.mean()))
        r05 = by_cost["0.005"]
        log(f"ARM05 {uname} {name} mdd_medcurve={r05['mdd_medcurve']:.4f} "
            f"seg21-23={r05['segs'][0]:.4f} seg24-26={r05['segs'][1]:.4f} yrs=" +
            ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), r05['yearly'])) +
            f" wk_t_vs0={r05['wk_t_vs0']:.3f} wk_t_diff_vs_eqw={r05['wk_t_diff_vs_eqw']:.3f} "
            f"eqw_term={EQW[uname][-1]:.4f}")

    # 基线assert: 2574 W4与随机主板@0.5%
    w4_05 = arms["w4"]["by_cost"]["0.005"]; rm_05 = arms["randmain_2574"]["by_cost"]["0.005"]
    assert round(w4_05["med"], 4) == EXP_W4_MED[uname], f"W4 med vs 2574 mismatch {uname} STOP"
    assert round(rm_05["med"], 4) == EXP_RANDMAIN_MED[uname], f"randmain med vs 2574 mismatch {uname} STOP"
    assert round(w4_05["med"] - rm_05["med"], 4) == EXP_INC_RANDMAIN[uname], "randmain inc vs 2574 STOP"
    lu_05 = arms["limitup_pool"]["by_cost"]["0.005"]
    assert round(lu_05["med"], 4) == EXP_LU_MED[uname], f"limitup med vs 2580 mismatch {uname} STOP"
    log(f"REPRO2580 {uname} limitup_med05={lu_05['med']:.4f} expect={EXP_LU_MED[uname]} OK")
    log(f"REPRO2574 {uname} w4_med05={w4_05['med']:.4f} expect={EXP_W4_MED[uname]} "
        f"randmain_med05={rm_05['med']:.4f} expect={EXP_RANDMAIN_MED[uname]} "
        f"inc={w4_05['med']-rm_05['med']:+.4f} expect=+{EXP_INC_RANDMAIN[uname]} OK")

    incs = {}
    for name in ("randmain_2574", "limitup_pool", "lu_band", "lu_other_noband"):
        by_cost_inc = {}
        for cost in COSTS:
            w = arms["w4"]["by_cost"][str(cost)]; c = arms[name]["by_cost"][str(cost)]
            wt = np.array(w["terms"]); ct = np.array(c["terms"])
            by_cost_inc[str(cost)] = dict(
                inc_med_diff=float(w["med"] - c["med"]),
                pair_frac_w4_gt_ctrl=float(np.mean(wt[:, None] > ct[None, :])),
                paired_seed_inc_med=float(np.median(wt - ct)),
                paired_seed_inc_mean=float(np.mean(wt - ct)),
                paired_seed_frac_pos=float(np.mean(wt > ct)))
            log(f"INC {uname} w4_vs_{name} cost={cost} inc_med_diff={w['med']-c['med']:+.4f} "
                f"(w4_med={w['med']:.4f} ctrl_med={c['med']:.4f} ctrl_p10={c['p10']:.4f} ctrl_p90={c['p90']:.4f}) "
                f"pair_frac30x30={np.mean(wt[:, None] > ct[None, :]):.4f} "
                f"paired_seed_inc_med={np.median(wt-ct):+.4f} mean={np.mean(wt-ct):+.4f} "
                f"frac_pos={np.mean(wt > ct):.4f}")
        wk_diff = arms["w4"]["_wk"] - arms[name]["_wk"]
        incs[name] = dict(by_cost=by_cost_inc, wk_t_w4med_vs_ctrlmed_05=float(wk_t(wk_diff)))
        log(f"INC_WK {uname} w4_vs_{name} wk_t_medcurve_diff@0.5={wk_t(wk_diff):.3f} nweeks={len(GROUPS)}")

    # ---- 2584拆解恒等式(终值中位差 + log中位差, 三档成本) ----
    decomp = {}
    for cost in COSTS:
        med = {n: arms[n]["by_cost"][str(cost)]["med"] for n in pools}
        inc = med["w4"] - med["randmain_2574"]
        ctrl_weak = 1.0 - med["randmain_2574"]
        lu_after = med["limitup_pool"] - 1.0
        band_A = med["lu_band"] - med["limitup_pool"]; other_A = med["w4"] - med["lu_band"]
        other_B = med["lu_other_noband"] - med["limitup_pool"]; band_B = med["w4"] - med["lu_other_noband"]
        band_sh = (band_A + band_B)/2; other_sh = (other_A + other_B)/2
        assert abs(ctrl_weak + lu_after + band_sh + other_sh - inc) < 1e-9
        lg = {n: float(np.log(med[n])) for n in pools}
        linc = lg["w4"] - lg["randmain_2574"]
        l_ctrl = -lg["randmain_2574"]; l_lu = lg["limitup_pool"]
        l_band = ((lg["lu_band"]-lg["limitup_pool"]) + (lg["w4"]-lg["lu_other_noband"]))/2
        l_other = ((lg["w4"]-lg["lu_band"]) + (lg["lu_other_noband"]-lg["limitup_pool"]))/2
        assert abs(l_ctrl + l_lu + l_band + l_other - linc) < 1e-9
        decomp[str(cost)] = dict(
            med=med, inc_vs_randmain=inc, control_weak=ctrl_weak, lu_aftereffect=lu_after,
            band_orderA=band_A, other_orderA=other_A, other_orderB=other_B, band_orderB=band_B,
            band_shapley=band_sh, other_shapley=other_sh,
            shares_of_inc=dict(control_weak=ctrl_weak/inc, lu_aftereffect=lu_after/inc,
                               band_shapley=band_sh/inc, other_shapley=other_sh/inc),
            log=dict(inc=linc, control_weak=l_ctrl, lu_aftereffect=l_lu,
                     band_shapley=l_band, other_shapley=l_other,
                     shares=dict(control_weak=l_ctrl/linc, lu_aftereffect=l_lu/linc,
                                 band_shapley=l_band/linc, other_shapley=l_other/linc)))
        log(f"DECOMP {uname} cost={cost} inc={inc:+.4f} = ctrl_weak{ctrl_weak:+.4f} "
            f"+ lu_after{lu_after:+.4f} + band_shap{band_sh:+.4f} + other_shap{other_sh:+.4f} | "
            f"orderA band{band_A:+.4f}/other{other_A:+.4f} orderB other{other_B:+.4f}/band{band_B:+.4f} | "
            f"shares ctrl{ctrl_weak/inc:+.3f} lu{lu_after/inc:+.3f} band{band_sh/inc:+.3f} other{other_sh/inc:+.3f}")
        log(f"DECOMP_LOG {uname} cost={cost} log_inc={linc:+.4f} = ctrl{l_ctrl:+.4f} + lu{l_lu:+.4f} "
            f"+ band_shap{l_band:+.4f} + other_shap{l_other:+.4f} | shares ctrl{l_ctrl/linc:+.3f} "
            f"lu{l_lu/linc:+.3f} band{l_band/linc:+.3f} other{l_other/linc:+.3f}")
    # 关键对照周差t(中位曲线@0.5): band两顺序/涨停后效/对照弱
    wkc = {}
    for label, a_, b_ in (("band_A_luband_vs_lu", "lu_band", "limitup_pool"),
                          ("band_B_w4_vs_luother", "w4", "lu_other_noband"),
                          ("lu_vs_randmain", "limitup_pool", "randmain_2574"),
                          ("luother_vs_lu", "lu_other_noband", "limitup_pool")):
        wkc[label] = float(wk_t(arms[a_]["_wk"] - arms[b_]["_wk"]))
        log(f"CONTRAST_WK {uname} {label} wk_t_medcurve_diff@0.5={wkc[label]:.3f} nweeks={len(GROUPS)}")

    for name in arms:
        arms[name].pop("_med_curve", None); arms[name].pop("_wk", None)
    results["universes"][uname] = dict(
        univ_main=int((main & pm).sum()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        eqw_terminal=float(EQW[uname][-1]), arms=arms, increments=incs, decomposition=decomp, contrast_wk_t=wkc)

log("NOTE 2584 diagnostic only: five-arm fixed-entry-day decomposition, both orderings + Shapley, "
    "no threshold scan, no five-line verdict, no pass candidate, formal_pass=0; "
    "execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
