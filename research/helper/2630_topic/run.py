"""2630 W4 Q1后段聚集历年对照(只诊断, formal_pass=0, 不报过线).
任务: 2625判2026Q1后段聚集偶独有(奇偶对照内: 奇4事件跨度比0.8364两等分[2,2],
偶5事件0.4182/[0,5]); 本项拆2021-2025各年Q1同判据事件时序奇偶, 判聚集历年
常态还是2026偶独有, 只诊断. 2026Q1奇偶同跑作assert锚点(2625/2620复现).
口径全同2625/2620/2615/2610: 主板3446代码末位奇偶分半(不换分半), point-in-time
isST剔除含退市, 四臂同W4入场日/同序贯不重叠/1万整手/税后分红div_factor=0.8/
均匀抽1只/当日开盘入次日收盘出(跌停顺延,T+1可执行), cost每笔往返一次性扣除
三档0.25%/0.5%/1%(逐事件主判0.5%), 段初资本重置1.0, 段末日信号排除.
W4: 前日涨停、~LU[t-1]、rp60<=0.5、面板价>=3、次日开盘落前收96-97%.
bandA=log med(lu_band/limitup_pool), bandB=log med(w4/lu_other_noband);
逐事件diff=A-B=X-Y, driver判据同2610原样.
时序判据2620原样事前写定(不挑口径), 逐格(年x奇偶)套用: (1)首事件位置比>=0.5
且跨度比<=0.5->后段聚集, 跨度比>=2/3->全季散布, 否则中间型; (2)band非全连续
且band跨度>=全事件跨度一半且band间隔CV<=0.5->窗口内散布(等距), band全连续且
最大band间隔<=2个交易日->连发聚集, 否则中间型. 事件数<2的格维1记不可判、
band事件<2的格维2记不可判(事前写定, 防小样本硬判).
历年判定事前写定: 历史格=2021-2025各年Q1奇偶共10格, 记维1后段聚集格数k
(不可判格单独报, 分母仍10并另报可判格数): k=0->2026偶独有(限2021-2026Q1
奇偶格内); 1<=k<=4->非独有但非常态(偶发); k>=5(过半)->历年常态.
另报k的奇偶/年份分布与2026Q1锚点对照, 不外推其他季.
不扫阈值、不换分半、不挑事件、不立规则、不改判停.
试验计数: 中位格2半x6年Q1(2021-2026)x4臂x30种子x3档; 可加2半x6年Q1@0.5%
确定性事件. 执行/真实滑点/滚动样本外未核实. 需pyarrow.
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
log("NOTE 2630只诊断: W4 Q1后段聚集历年对照(2625判2026偶独有后拆2021-2025各年Q1奇偶同判据)事前判据见docstring; formal_pass=0不报过线; 执行/真实滑点/滚动样本外未核实")
log("NOTE 引擎原样复用2600/2602(源2594/2597/2584): 四臂固定W4入场日(涨停池/涨停+低开带/涨停+其余过滤无带/W4); 不判五线不报过线候选, 正式过线=0")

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

# ---- 2620 body (2615 engine, even 2026Q1 band event timing) ---- (2610 engine, cross-quarter band_extra_side) ----
ARMS4 = ("limitup_pool", "lu_band", "lu_other_noband", "w4")
def q_of(en):
    return int(days[en][:4]), (int(days[en][5:7])-1)//3+1
def build_pools(par):
    pm = pmask(par)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    pools = {"w4": sig}
    for name in ("limitup_pool", "lu_band", "lu_other_noband"):
        sp = {}
        for en in sig:
            t = en-1
            idx = np.where(main & pm & LU[t] & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                           & tradable_entry[en])[0]
            if name == "lu_band" and len(idx):
                op = O[en, idx]/Cf[t, idx]; idx = idx[(op >= 0.96) & (op <= 0.97)]
            elif name == "lu_other_noband" and len(idx):
                idx = idx[(~LU[t-1, idx]) & np.isfinite(rp60[t, idx]) & (rp60[t, idx] <= 0.5)]
            if len(idx): sp[en] = idx
        pools[name] = sp
    return sig, pools

def seg_bounds(y, q=None):
    idx = [i for i in range(s0, e0+1) if int(days[i][:4]) == y and (q is None or q_of(i)[1] == q)]
    return idx[0], idx[-1]

def median_cell(pools, a, b, cost):
    med = {}
    for name in ARMS4:
        sp = {en: v for en, v in pools[name].items() if a <= en < b}
        runs = run_w4_segment(sp, a, b, cost=cost, seeds=range(30), div_factor=0.8)
        med[name] = float(np.median([r["terminal"] for r in runs]))
    A = float(np.log(med["lu_band"]/med["limitup_pool"]))
    B = float(np.log(med["w4"]/med["lu_other_noband"]))
    return dict(med=med, bandA_log=A, bandB_log=B, shap_log=(A+B)/2, diff_AminusB=A-B)

def cand_rec(en, i, b_q, cost):
    x = exit_defer(en, int(i), en+1)
    if x is None or x <= en: return None
    f = lot_f(O[en, i])
    if f <= 0: return None
    r = (C[x, i]/O[en, i]-1) if x <= b_q else (Cf[b_q, i]/O[en, i]-1)
    ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]; acc = 0.0
    for tt in range(en+1, min(x, b_q)+1):
        if YDIV[tt, i] > 0: acc += 0.8*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
    factor = 1 + f*(r - cost + acc)
    return dict(code=syms[i], f=float(f), r=float(r), div_frac=float(acc),
                log_factor=float(np.log(factor)), exit_date=days[x], defer=int(x-(en+1)))

def pool_stat(en, idx, b_q, cost):
    idx = list(idx)
    recs_all = [cand_rec(en, i, b_q, cost) for i in idx]
    recs = [z for z in recs_all if z is not None]
    rs = np.array([z["r"] for z in recs]) if recs else np.array([])
    return dict(n_pool=len(idx), n_valid=len(recs),
                mean_log=float(np.mean([z["log_factor"] if z else 0.0 for z in recs_all])) if recs_all else 0.0,
                mean_r=float(rs.mean()) if len(rs) else None,
                codes=[syms[i] for i in idx])

def additive_quarter(sig, pools, y, q, cost):
    a, b = seg_bounds(y, q)
    ens = sorted(en for en in sig if a <= en < b)
    events = []
    for en in ens:
        arms = {n: pool_stat(en, pools[n].get(en, []), b, cost) for n in ARMS4}
        w4set = set(pools["w4"].get(en, []).tolist())
        bandset = set(pools["lu_band"].get(en, []).tolist())
        otherset = set(pools["lu_other_noband"].get(en, []).tolist())
        poolset = set(pools["limitup_pool"].get(en, []).tolist())
        band_extra_idx = sorted(bandset - w4set)
        pool_extra_idx = sorted(poolset - otherset)
        be = pool_stat(en, band_extra_idx, b, cost)
        pe = pool_stat(en, pool_extra_idx, b, cost)
        A = arms["lu_band"]["mean_log"] - arms["limitup_pool"]["mean_log"]
        B = arms["w4"]["mean_log"] - arms["lu_other_noband"]["mean_log"]
        X = arms["lu_band"]["mean_log"] - arms["w4"]["mean_log"]
        Y = arms["limitup_pool"]["mean_log"] - arms["lu_other_noband"]["mean_log"]
        diff = A - B
        # weighted extra-gap forms (exact iff subset relations hold that day)
        wb = arms["w4"]["n_pool"]/arms["lu_band"]["n_pool"] if arms["lu_band"]["n_pool"] else 1.0
        wp = arms["lu_other_noband"]["n_pool"]/arms["limitup_pool"]["n_pool"] if arms["limitup_pool"]["n_pool"] else 1.0
        X_extra = (1-wb)*(be["mean_log"] - arms["w4"]["mean_log"]) if be["n_pool"] else 0.0
        Y_extra = (1-wp)*(pe["mean_log"] - arms["lu_other_noband"]["mean_log"]) if pe["n_pool"] else 0.0
        if A < 0 and B < 0: concord = "both_neg"
        elif A > 0 and B > 0: concord = "both_pos"
        else: concord = "discordant"
        if diff == 0: driver = "zero_diff"
        elif abs(X) >= abs(Y) and np.sign(X) == np.sign(diff): driver = "band_extra_side"
        elif np.sign(-Y) == np.sign(diff): driver = "pool_extra_side"
        else: driver = "offsetting"
        events.append(dict(date=days[en], en=int(en),
                           arms={n: {k: v for k, v in arms[n].items() if k != "codes"} for n in ARMS4},
                           band_extra={k: v for k, v in be.items() if k != "codes"},
                           pool_extra={k: v for k, v in pe.items() if k != "codes"},
                           band_extra_codes=be["codes"], pool_extra_codes=pe["codes"],
                           w4_codes=arms["w4"]["codes"],
                           subset=dict(w4_in_band=len(w4set & bandset), w4_n=len(w4set),
                                       other_in_pool=len(otherset & poolset), other_n=len(otherset),
                                       w4_in_other=len(w4set & otherset)),
                           A_day=float(A), B_day=float(B), shap_day=float((A+B)/2),
                           diff_day=float(diff), X_day=float(X), Y_day=float(Y),
                           X_extra_form=float(X_extra), Y_extra_form=float(Y_extra),
                           concord=concord, driver=driver))
    def s(key): return float(sum(z[key] for z in events))
    gross_diff = float(sum(abs(z["diff_day"]) for z in events))
    ranked_diff = sorted(events, key=lambda z: -abs(z["diff_day"]))
    summ = dict(year=y, q=q, cost=cost, n_events=len(events),
                sum_A=s("A_day"), sum_B=s("B_day"), sum_shap=s("shap_day"),
                sum_diff=s("diff_day"), sum_X=s("X_day"), sum_Y=s("Y_day"),
                gross_abs_diff=gross_diff,
                gross_abs_X=float(sum(abs(z["X_day"]) for z in events)),
                gross_abs_Y=float(sum(abs(z["Y_day"]) for z in events)),
                top1_absdiff_date=ranked_diff[0]["date"] if events else None,
                top1_absdiff=float(abs(ranked_diff[0]["diff_day"])) if events else 0.0,
                top1_share_gross_diff=float(abs(ranked_diff[0]["diff_day"])/gross_diff) if gross_diff else 0.0,
                concord_counts={c: int(sum(1 for z in events if z["concord"] == c))
                                for c in ("both_neg", "both_pos", "discordant")},
                driver_counts={c: int(sum(1 for z in events if z["driver"] == c))
                               for c in ("band_extra_side", "pool_extra_side", "offsetting", "zero_diff")},
                sum_shap_both_neg=float(sum(z["shap_day"] for z in events if z["concord"] == "both_neg")),
                sum_diff_both_neg=float(sum(z["diff_day"] for z in events if z["concord"] == "both_neg")),
                sum_diff_discordant=float(sum(z["diff_day"] for z in events if z["concord"] == "discordant")),
                max_identity_err=float(max([abs(z["diff_day"]-(z["X_day"]-z["Y_day"])) for z in events], default=0.0)),
                max_Xextra_err=float(max([abs(z["X_day"]-z["X_extra_form"]) for z in events], default=0.0)),
                max_Yextra_err=float(max([abs(z["Y_day"]-z["Y_extra_form"]) for z in events], default=0.0)),
                subset_viol_w4_band=int(sum(z["subset"]["w4_n"]-z["subset"]["w4_in_band"] for z in events)),
                subset_viol_other_pool=int(sum(z["subset"]["other_n"]-z["subset"]["other_in_pool"] for z in events)))
    return a, b, events, summ


results = dict(
    task="2630 W4 Q1 late-quarter clustering historical contrast (diagnostic only, formal_pass=0): 2625 judged 2026Q1 late clustering even-only within parity pair; decompose 2021-2025 each Q1 odd/even same-criteria event timing, judge historical norm vs 2026-even-only, 2026Q1 as assert anchor, code-last-digit parity, 2625/2620/2615/2610 engine reused",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0]),
    definition=dict(
        bandA="log med(lu_band/limitup_pool), median segment, 30 seeds",
        bandB="log med(w4/lu_other_noband)",
        additive="per-event arm mean_log over pool candidates (invalid lot/no-exit = log0), A_day/B_day as 2615/2610",
        identity="diff=A-B=X-Y, X=mean_log(lu_band)-mean_log(w4), Y=mean_log(limitup_pool)-mean_log(lu_other_noband); band_extra=lu_band minus w4",
        driver="|X|>=|Y| and sign(X)=sign(diff) -> band_extra_side; elif sign(-Y)=sign(diff) -> pool_extra_side; else offsetting (2610 verbatim)",
        timing="events sorted by entry date; offset = en - quarter segment start index (trading days); gaps in trading-day index and calendar days (2620 verbatim)"),
    criteria="2620 two descriptive dimensions verbatim per year x parity Q1 cell (2021-2026): (1) first-event position ratio>=0.5 and span ratio<=0.5 -> late-quarter clustered; span ratio>=2/3 -> dispersed; else intermediate; n_events<2 -> dim1 unjudgeable. (2) band not all consecutive and band span>=half all-event span and band gap CV<=0.5 -> dispersed/evenly spaced within window; band all consecutive and max band gap<=2 -> burst; else intermediate; n_band<2 -> dim2 unjudgeable. Historical verdict pre-stated on 2021-2025 Q1 odd/even 10 cells, k=dim1 late-clustered cells: k=0 -> 2026-even-only (within 2021-2026 Q1 parity cells); 1<=k<=4 -> not unique but not norm (occasional); k>=5 -> historical norm. No threshold scan, no re-split.",
    trials="median cells 2 halves x 6 Q1 years (2021-2026) x4 arms x30 seeds x3 costs; additive 2 halves x 6 Q1 years @0.5% deterministic events; thresholds fixed from 2620, no scan, split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

from datetime import date
def dparse(s):
    y, m, dd = map(int, s.split("-")); return date(y, m, dd)
def stats(xs):
    if len(xs) == 0:
        return dict(n=0, values=[], mean=None, median=None, min=None, max=None, std=None, cv=None)
    x = np.array(xs, float)
    return dict(n=len(xs), values=[int(v) for v in xs], mean=float(x.mean()), median=float(np.median(x)),
                min=int(x.min()), max=int(x.max()), std=float(x.std(ddof=0)),
                cv=float(x.std(ddof=0)/x.mean()) if x.mean() else None)

def timing_of(a, b, events):
    ev = sorted(events, key=lambda z: z["en"])
    q_days = b - a + 1; q_span = b - a
    rows = []; cum_diff = 0.0; cum_band = 0.0
    for k, z in enumerate(ev):
        cum_diff += z["diff_day"]
        if z["driver"] == "band_extra_side": cum_band += z["diff_day"]
        rows.append(dict(order=k+1, date=z["date"], en=int(z["en"]), offset=int(z["en"]-a),
                         pos_ratio=float((z["en"]-a)/q_span), driver=z["driver"], concord=z["concord"],
                         diff=z["diff_day"], X=z["X_day"], Y=z["Y_day"], A=z["A_day"], B=z["B_day"],
                         gap_trading=None if k == 0 else int(z["en"]-ev[k-1]["en"]),
                         gap_calendar=None if k == 0 else int((dparse(z["date"])-dparse(ev[k-1]["date"])).days),
                         cum_diff=float(cum_diff), cum_band_diff=float(cum_band),
                         band_extra_n=z["band_extra"]["n_pool"],
                         band_extra_mean_r=z["band_extra"]["mean_r"],
                         w4_mean_r=z["arms"]["w4"]["mean_r"], w4_codes=z["w4_codes"]))
    band_rows = [r for r in rows if r["driver"] == "band_extra_side"]
    seq = "".join("B" if r["driver"] == "band_extra_side" else ("P" if r["driver"] == "pool_extra_side" else "?") for r in rows)
    runs = []
    for ch in seq:
        if runs and runs[-1][0] == ch: runs[-1][1] += 1
        else: runs.append([ch, 1])
    max_band_run = max([n for ch, n in runs if ch == "B"], default=0)
    span_t = int(rows[-1]["en"]-rows[0]["en"]); span_c = int((dparse(rows[-1]["date"])-dparse(rows[0]["date"])).days)
    band_span_t = int(band_rows[-1]["en"]-band_rows[0]["en"]) if len(band_rows) > 1 else 0
    band_span_c = int((dparse(band_rows[-1]["date"])-dparse(band_rows[0]["date"])).days) if len(band_rows) > 1 else 0
    band_gaps_t = [int(band_rows[i+1]["en"]-band_rows[i]["en"]) for i in range(len(band_rows)-1)]
    band_gaps_c = [int((dparse(band_rows[i+1]["date"])-dparse(band_rows[i]["date"])).days) for i in range(len(band_rows)-1)]
    months = {m: dict(n_events=int(sum(1 for r in rows if r["date"][5:7] == m)),
                      n_band=int(sum(1 for r in band_rows if r["date"][5:7] == m)),
                      q_trading_days=int(sum(1 for i in range(a, b+1) if days[i][5:7] == m)))
              for m in ("01", "02", "03")}
    thirds = [0, 0, 0]; thirds_band = [0, 0, 0]
    for r in rows:
        idx = min(2, int(r["offset"]/(q_days/3))); thirds[idx] += 1
        if r["driver"] == "band_extra_side": thirds_band[idx] += 1
    halves = [int(sum(1 for r in rows if r["offset"] < q_days/2)), int(sum(1 for r in rows if r["offset"] >= q_days/2))]
    t = dict(quarter=dict(seg_start=days[a], seg_end=days[b], trading_days=int(q_days), span_trading=int(q_span),
                          note="segment-end day signals excluded (en<b), as 2615/2620"),
             n_events=len(rows), n_band=len(band_rows), events=rows, sequence=seq,
             sequence_legend="B=band_extra_side P=pool_extra_side",
             transitions=int(sum(1 for i in range(1, len(seq)) if seq[i] != seq[i-1])),
             runs=[dict(driver=("band_extra_side" if ch == "B" else "pool_extra_side"), length=n) for ch, n in runs],
             max_band_run=int(max_band_run),
             first_date=rows[0]["date"], last_date=rows[-1]["date"],
             first_offset=int(rows[0]["offset"]), first_pos_ratio=float(rows[0]["pos_ratio"]),
             last_offset=int(rows[-1]["offset"]), last_pos_ratio=float(rows[-1]["pos_ratio"]),
             lead_in_trading=int(rows[0]["en"]-a), tail_trading=int(b-rows[-1]["en"]),
             span_trading=span_t, span_calendar=span_c, span_ratio=float(span_t/q_span),
             gaps_trading=stats([r["gap_trading"] for r in rows[1:]]),
             gaps_calendar=stats([r["gap_calendar"] for r in rows[1:]]),
             band=dict(dates=[r["date"] for r in band_rows], orders=[r["order"] for r in band_rows],
                       offsets=[r["offset"] for r in band_rows],
                       span_trading=band_span_t, span_calendar=band_span_c,
                       span_ratio_quarter=float(band_span_t/q_span),
                       span_share_all_span=float(band_span_t/span_t) if span_t else None,
                       gaps_trading=stats(band_gaps_t), gaps_calendar=stats(band_gaps_c),
                       sum_diff=float(sum(r["diff"] for r in band_rows)),
                       all_consecutive=bool(max_band_run == len(band_rows))),
             months=months, thirds_events=thirds, thirds_band=thirds_band, halves_events=halves,
             uniform_gap_trading_ref=float(q_days/len(rows)))
    if t["first_pos_ratio"] >= 0.5 and t["span_ratio"] <= 0.5: dim1 = "后段聚集"
    elif t["span_ratio"] >= 2/3: dim1 = "全季散布"
    else: dim1 = "中间型"
    bg = t["band"]["gaps_trading"]
    if len(band_rows) < 2:
        dim2 = "不可判(band<2)"
    elif (not t["band"]["all_consecutive"]) and (t["band"]["span_share_all_span"] or 0) >= 0.5 and bg["cv"] is not None and bg["cv"] <= 0.5:
        dim2 = "窗口内散布(等距)"
    elif t["band"]["all_consecutive"] and bg["max"] is not None and bg["max"] <= 2:
        dim2 = "连发聚集"
    else:
        dim2 = "中间型"
    t["judgement"] = dict(quarter_position=dim1, band_within_window=dim2, combined=f"{dim1}+band{dim2}")
    return t


EXP_ADD05_2026 = {"odd": (0.1281, 0.1383, 0.1332, -0.0103), "even": (-0.0662, 0.0969, 0.0153, -0.1630)}
EXP_SEQ_2026 = {"odd": [("2026-01-14", "band_extra_side"), ("2026-02-05", "pool_extra_side"),
                   ("2026-03-09", "band_extra_side"), ("2026-03-27", "band_extra_side")],
           "even": [("2026-02-24", "pool_extra_side"), ("2026-03-04", "band_extra_side"),
                    ("2026-03-16", "band_extra_side"), ("2026-03-23", "pool_extra_side"),
                    ("2026-03-27", "band_extra_side")]}
YEARS = (2021, 2022, 2023, 2024, 2025, 2026)
cells = {}  # (uname, year) -> timing
for uname, par in UNIV:
    sig, pools = build_pools(par)
    log(f"FUNNEL {uname} univ_main={int((main & pmask(par)).sum())} w4_signals={sum(len(v) for v in sig.values())} w4_signal_days={len(sig)}")
    urec = dict(median_cells={}, additive={})
    for y in YEARS:
        label = f"{y}Q1"
        a, b = seg_bounds(y, 1)
        ens = [en for en in sig if a <= en < b]
        urec["median_cells"][label] = dict(seg_start=days[a], seg_end=days[b], w4_days=len(ens),
                                           w4_signals=int(sum(len(sig[en]) for en in ens)), by_cost={})
        for cost in COSTS:
            cell = median_cell(pools, a, b, cost)
            urec["median_cells"][label]["by_cost"][str(cost)] = cell
            log(f"MEDCELL {uname} {label} cost={cost} days={len(ens)} signals={urec['median_cells'][label]['w4_signals']} "
                f"A={cell['bandA_log']:+.4f} B={cell['bandB_log']:+.4f} shap={cell['shap_log']:+.4f} diff={cell['diff_AminusB']:+.4f} "
                + " ".join(f"med_{n}={cell['med'][n]:.4f}" for n in ARMS4))
        a2, b2, events, summ = additive_quarter(sig, pools, y, 1, 0.005)
        assert (a2, b2) == (a, b)
        urec["additive"][label] = {"0.005": dict(summary=summ, events=events)}
        log(f"ADDQ {uname} {label} cost=0.005 n_ev={summ['n_events']} sum_A={summ['sum_A']:+.4f} sum_B={summ['sum_B']:+.4f} "
            f"sum_shap={summ['sum_shap']:+.4f} sum_diff={summ['sum_diff']:+.4f} sum_X={summ['sum_X']:+.4f} sum_Y={summ['sum_Y']:+.4f} "
            f"gross_abs_diff={summ['gross_abs_diff']:.4f} concord={summ['concord_counts']} driver={summ['driver_counts']} "
            f"id_err={summ['max_identity_err']:.2e} subset_viol_w4_band={summ['subset_viol_w4_band']} subset_viol_other_pool={summ['subset_viol_other_pool']}")
        chk(f"{uname}_{label}_identity", summ["max_identity_err"] < 1e-9)
        if len(events) >= 2:
            t = timing_of(a, b, events)
        else:
            t = dict(quarter=dict(seg_start=days[a], seg_end=days[b], trading_days=int(b-a+1), span_trading=int(b-a)),
                     n_events=len(events), n_band=int(sum(1 for z in events if z["driver"]=="band_extra_side")),
                     events=[dict(date=z["date"], driver=z["driver"], diff=z["diff_day"]) for z in events],
                     sequence="", halves_events=[0,0], thirds_events=[0,0,0],
                     judgement=dict(quarter_position="不可判(事件<2)", band_within_window="不可判(band<2)",
                                    combined="不可判(事件<2)"))
        cells[(uname, y)] = t
        if len(events) >= 2:
            for r in t["events"]:
                log(f"EVENT {uname} {label} {r['order']}/{t['n_events']} {r['date']} offset={r['offset']} pos_ratio={r['pos_ratio']:.4f} driver={r['driver']} "
                    f"diff={r['diff']:+.4f} X={r['X']:+.4f} Y={r['Y']:+.4f} gap_trading={r['gap_trading']} gap_calendar={r['gap_calendar']} "
                    f"cum_diff={r['cum_diff']:+.4f} cum_band_diff={r['cum_band_diff']:+.4f} band_extra_n={r['band_extra_n']} concord={r['concord']}")
            gt, bt = t["gaps_trading"], t["band"]["gaps_trading"]
            log(f"CELL {uname} {label} quarter={t['quarter']['seg_start']}..{t['quarter']['seg_end']} qdays={t['quarter']['trading_days']} "
                f"n_ev={t['n_events']} n_band={t['n_band']} seq={t['sequence']} first={t['first_date']} offset={t['first_offset']} "
                f"pos_ratio={t['first_pos_ratio']:.4f} last={t['last_date']} offset={t['last_offset']} span_ratio={t['span_ratio']:.4f} "
                f"halves={t['halves_events']} thirds={t['thirds_events']} months_ev={[t['months'][m]['n_events'] for m in ('01','02','03')]} "
                f"gap_mean={gt['mean']:.4f} uniform_ref={t['uniform_gap_trading_ref']:.4f} "
                f"band_cv={bt['cv'] if bt['cv'] is None else round(bt['cv'],4)} band_sum={t['band']['sum_diff']:+.4f} "
                f"judgement={t['judgement']['combined']}")
        else:
            log(f"CELL {uname} {label} n_ev={t['n_events']} judgement={t['judgement']['combined']}")
        if y == 2026:
            eA, eB, eS, eD = EXP_ADD05_2026[uname]
            assert round(summ["sum_A"],4)==eA and round(summ["sum_B"],4)==eB and round(summ["sum_shap"],4)==eS and round(summ["sum_diff"],4)==eD, f"2625 additive {uname} 2026Q1 STOP"
            log(f"REPRO_ADD05 {uname} 2026Q1 sum_A={summ['sum_A']:+.4f} sum_B={summ['sum_B']:+.4f} sum_shap={summ['sum_shap']:+.4f} sum_diff={summ['sum_diff']:+.4f} OK")
            chk(f"repro_{uname}_2026Q1_event_seq", [(r["date"], r["driver"]) for r in t["events"]] == EXP_SEQ_2026[uname])
    results["universes"][uname] = urec

chk("repro_2625_odd_2026Q1", cells[("odd",2026)]["judgement"]["combined"]=="全季散布+band窗口内散布(等距)"
    and round(cells[("odd",2026)]["span_ratio"],4)==0.8364 and cells[("odd",2026)]["halves_events"]==[2,2])
chk("repro_2620_even_2026Q1", cells[("even",2026)]["judgement"]["combined"]=="后段聚集+band窗口内散布(等距)"
    and round(cells[("even",2026)]["span_ratio"],4)==0.4182 and cells[("even",2026)]["halves_events"]==[0,5]
    and round(cells[("even",2026)]["band"]["sum_diff"],4)==-0.1362)

hist = [(u,y) for y in YEARS[:5] for u in ("odd","even")]
def dim1(u,y): return cells[(u,y)]["judgement"]["quarter_position"]
k = sum(1 for u,y in hist if dim1(u,y)=="后段聚集")
k_odd = sum(1 for y in YEARS[:5] if dim1("odd",y)=="后段聚集")
k_even = sum(1 for y in YEARS[:5] if dim1("even",y)=="后段聚集")
n_unjudge = sum(1 for u,y in hist if dim1(u,y).startswith("不可判"))
counts = {}
for u,y in hist: counts[dim1(u,y)] = counts.get(dim1(u,y),0)+1
if k == 0: verdict = "2026偶独有(限2021-2026Q1奇偶格内)"
elif k <= 4: verdict = "非独有但非常态(偶发)"
else: verdict = "历年常态(过半)"
summary = dict(hist_cells=10, k_late_clustered=k, k_odd=k_odd, k_even=k_even,
               n_unjudgeable=n_unjudge, dim1_counts=counts, verdict=verdict,
               per_year={str(y): {u: dim1(u,y) for u in ("odd","even")} for y in YEARS},
               clustered_cells=[f"{y}Q1-{u}" for u,y in hist if dim1(u,y)=="后段聚集"])
for y in YEARS:
    log(f"YEARQ1 {y} odd={dim1('odd',y)}(n={cells[('odd',y)]['n_events']},span_ratio={cells[('odd',y)].get('span_ratio')}) "
        f"even={dim1('even',y)}(n={cells[('even',y)]['n_events']},span_ratio={cells[('even',y)].get('span_ratio')})")
log(f"HISTORY k={k}/10 k_odd={k_odd}/5 k_even={k_even}/5 unjudgeable={n_unjudge} dim1_counts={counts} "
    f"clustered_cells={summary['clustered_cells']} verdict={verdict}")
results["timing2630"] = dict(cells={f"{y}Q1-{u}": cells[(u,y)] for y in YEARS for u in ("odd","even")},
                             summary=summary)
chk("formal_pass_zero", results["formal_pass"] == 0)
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2630只诊断: 不立规则、不扫阈值、不换分半、不改判停、不包装策略、不报过线候选; 执行/真实滑点/滚动样本外未核实")
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE results.json output.txt lines={len(LINES)}")
