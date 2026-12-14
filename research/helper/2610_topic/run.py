"""2610 W4偶2026Q1 bandA/bandB分歧归因(只诊断, formal_pass=0, 不报过线).
任务: 2605已定位偶2026全年bandA/B分歧(中位差-0.2033)主要来自Q1
(逐季可加差Q1-0.1630/Q2-0.0170/Q3+0.0796/Q4-0.0095), 本项逐事件拆
Q1两顺序差来源, 奇半同季对照, 只诊断不立规则.
前提核对(事前写定): 先assert复现2605/2602偶2026全年与逐季中位基线、
偶Q1可加基线(sum_A-0.0662/sum_B+0.0969/sum_shap+0.0153@0.5%)与奇Q1中位/
可加基线, 再拆. Q1分歧成立 iff 偶Q1中位A/B异号或|中位A-B|>=0.05;
Q1为全年分歧主源 iff Q1可加|sum_diff|占逐季|sum_diff|和>=0.50.
口径全同2605/2602/2600(源2594/2597/2584): 主板3446代码末位奇偶分半
(不换分半), point-in-time isST剔除含退市, 四臂同W4入场日/同序贯不重叠/
1万整手/税后分红div_factor=0.8/均匀抽1只/当日开盘入次日收盘出
(跌停顺延, T+1可执行), cost每笔往返一次性扣除三档0.25%/0.5%/1%
(主判0.5%), 段初资本重置1.0, 段末日信号排除. W4: 前日涨停、~LU[t-1]、
rp60<=0.5、面板价>=3、次日开盘落前收96-97%.
bandA=log med(lu_band/limitup_pool)(先加低开带), bandB=log med(w4/lu_other_noband)
(后加低开带), Shapley=(A+B)/2, 30种子段中位.
逐事件主拆(可加期望log, 同2600/2605): 每事件每臂mean_log=池内mean(log单笔因子)
(整手为0/无离场抽中记log0), A日=lu_band-limitup_pool, B日=w4-lu_other_noband.
恒等式: diff=A-B=X-Y, X=lu_band-w4(带池相对W4的过滤差), Y=limitup_pool-lu_other
(涨停池相对其余无带的过滤差). 候选层: band_extra=lu_band minus w4(带内但未过~LU/rp60),
pool_extra=limitup_pool minus lu_other_noband(未过~LU/rp60的涨停池候选);
X=(1-n_w4/n_band)*(mean_log(band_extra)-mean_log(w4)),
Y=(1-n_other/n_pool)*(mean_log(pool_extra)-mean_log(other))(子集关系逐日核对).
LOEO中位交叉核对: Q1逐事件四臂同删该日重跑30种子, 报A_ex/B_ex/diff_ex.
事件concord: both_neg/both_pos/discordant(A/B日符号);
driver: |X|>=|Y|且sign(X)=sign(diff)->band_extra_side, 否则sign(-Y)=sign(diff)
->pool_extra_side, 否则offsetting. 不扫阈值、不换分半、不挑事件、不立规则、不改判停.
试验计数: 中位格2半x(2026年+Q1-Q4)x4臂x30种子x3档; 可加2半xQ1-Q4@0.5%
+Q1三档确定性; LOEO Q1两半逐事件x4臂x30种子@0.5%.
执行/真实滑点/滚动样本外未核实. 需pyarrow: 见report复跑命令.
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
log("NOTE 2610只诊断: W4偶2026Q1 bandA/bandB分歧归因(2605定位Q1为主源后逐事件A-B=X-Y恒等式拆+奇同季对照)事前判据见docstring; formal_pass=0不报过线; 执行/真实滑点/滚动样本外未核实")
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

# ---- 2610 body (2605 engine, Q1 focus) ----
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
    task="2610 W4 even 2026Q1 bandA/bandB divergence attribution (diagnostic only, formal_pass=0): 2605 located full-year divergence mainly in Q1 (additive diff -0.1630); per-event A-B=X-Y identity decomposition of Q1, odd same-quarter control, code-last-digit parity, 2605/2602/2600 engine reused",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0]),
    definition=dict(
        bandA="log med(lu_band/limitup_pool), median segment, 30 seeds",
        bandB="log med(w4/lu_other_noband)",
        additive="per-event arm mean_log over pool candidates (invalid lot/no-exit = log0), A_day/B_day as 2600",
        identity="diff=A-B=X-Y, X=mean_log(lu_band)-mean_log(w4), Y=mean_log(limitup_pool)-mean_log(lu_other_noband); band_extra=lu_band minus w4, pool_extra=limitup_pool minus lu_other_noband"),
    criteria="Q1 divergence iff even 2026Q1 median A/B opposite signs or |median A-B|>=0.05; Q1 main source iff Q1 additive |sum_diff| share of sum_q |sum_diff| >=0.50; driver/concordance as docstring",
    trials="median cells 2 halves x (2026 year + 2026Q1-Q4) x4 arms x30 seeds x3 costs; additive 2 halves x2026Q1-Q4 @0.5% + Q1 @3 costs deterministic; LOEO Q1 2 halves x events x4 arms x30 seeds @0.5%; thresholds fixed, no scan, split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

# baselines: (A,B,shap) @0.5% from 2602 (year/quarters even, year odd) and 2600/2594 (odd Q2)
EXP_MED05 = {
    ("even", "2026"): (-0.1645, 0.0388, -0.0628),
    ("odd", "2026"): (0.3521, 0.4030, 0.3775),
    ("even", "2026Q1"): (-0.0539, 0.1407, 0.0434),
    ("even", "2026Q2"): (-0.1572, -0.1565, -0.1568),
    ("even", "2026Q3"): (0.0448, -0.0374, 0.0037),
    ("even", "2026Q4"): (-0.0164, 0.0323, 0.0080),
    ("odd", "2026Q2"): (0.0282, 0.1151, 0.0716),
    ("odd", "2026Q1"): (0.0784, 0.0529, 0.0656),
}
EXP_ADD05 = {  # 2605 additive sums @0.5%
    ("even", "2026Q1"): (-0.0662, 0.0969, 0.0153),
    ("odd", "2026Q1"): (0.1281, 0.1383, 0.1332),
    ("even", "2026Q2"): (-0.1409, -0.1238, -0.1323),
}

for uname, par in UNIV:
    sig, pools = build_pools(par)
    log(f"FUNNEL {uname} univ_main={int((main & pmask(par)).sum())} w4_signals={sum(len(v) for v in sig.values())} w4_signal_days={len(sig)}")
    urec = dict(median_cells={}, additive={}, loeo_q1_05=None)
    for label, (y, q) in (("2026", (2026, None)), ("2026Q1", (2026, 1)), ("2026Q2", (2026, 2)),
                          ("2026Q3", (2026, 3)), ("2026Q4", (2026, 4))):
        a, b = seg_bounds(y, q)
        ens = [en for en in sig if a <= en < b]
        urec["median_cells"][label] = dict(seg_start=days[a], seg_end=days[b],
                                           w4_days=len(ens),
                                           w4_signals=int(sum(len(sig[en]) for en in ens)), by_cost={})
        for cost in COSTS:
            cell = median_cell(pools, a, b, cost)
            urec["median_cells"][label]["by_cost"][str(cost)] = cell
            log(f"MEDCELL {uname} {label} cost={cost} days={len(ens)} signals={urec['median_cells'][label]['w4_signals']} "
                f"A={cell['bandA_log']:+.4f} B={cell['bandB_log']:+.4f} shap={cell['shap_log']:+.4f} diff={cell['diff_AminusB']:+.4f} "
                + " ".join(f"med_{n}={cell['med'][n]:.4f}" for n in ARMS4))
        if (uname, label) in EXP_MED05:
            eA, eB, eS = EXP_MED05[(uname, label)]
            c05 = urec["median_cells"][label]["by_cost"]["0.005"]
            assert round(c05["bandA_log"], 4) == eA and round(c05["bandB_log"], 4) == eB \
                and round(c05["shap_log"], 4) == eS, f"baseline median {uname} {label} STOP"
            log(f"REPRO_MED05 {uname} {label} A={c05['bandA_log']:+.4f} B={c05['bandB_log']:+.4f} shap={c05['shap_log']:+.4f} expect=({eA:+.4f},{eB:+.4f},{eS:+.4f}) OK")
    for q in (1, 2, 3, 4):
        label = f"2026Q{q}"
        urec["additive"][label] = {}
        for cost in (COSTS if q == 1 else (0.005,)):
            a, b, events, summ = additive_quarter(sig, pools, 2026, q, cost)
            urec["additive"][label][str(cost)] = dict(summary=summ, events=events)
            log(f"ADDQ {uname} {label} cost={cost} n_ev={summ['n_events']} sum_A={summ['sum_A']:+.4f} sum_B={summ['sum_B']:+.4f} "
                f"sum_shap={summ['sum_shap']:+.4f} sum_diff={summ['sum_diff']:+.4f} sum_X={summ['sum_X']:+.4f} sum_Y={summ['sum_Y']:+.4f} "
                f"gross_abs_diff={summ['gross_abs_diff']:.4f} gross_abs_X={summ['gross_abs_X']:.4f} gross_abs_Y={summ['gross_abs_Y']:.4f} "
                f"top1_absdiff={summ['top1_absdiff_date']}:{summ['top1_absdiff']:.4f} share={summ['top1_share_gross_diff']:.4f} "
                f"concord={summ['concord_counts']} driver={summ['driver_counts']} "
                f"sum_shap_both_neg={summ['sum_shap_both_neg']:+.4f} sum_diff_both_neg={summ['sum_diff_both_neg']:+.4f} "
                f"sum_diff_discordant={summ['sum_diff_discordant']:+.4f} id_err={summ['max_identity_err']:.2e} "
                f"Xextra_err={summ['max_Xextra_err']:.2e} Yextra_err={summ['max_Yextra_err']:.2e} "
                f"subset_viol_w4_band={summ['subset_viol_w4_band']} subset_viol_other_pool={summ['subset_viol_other_pool']}")
            chk(f"{uname}_{label}_{cost}_identity", summ["max_identity_err"] < 1e-9)
        if (uname, label) in EXP_ADD05:
            eA, eB, eS = EXP_ADD05[(uname, label)]
            sm = urec["additive"][label]["0.005"]["summary"]
            assert round(sm["sum_A"], 4) == eA and round(sm["sum_B"], 4) == eB \
                and round(sm["sum_shap"], 4) == eS, f"baseline additive {uname} {label} STOP"
            log(f"REPRO_ADD05 {uname} {label} sum_A={sm['sum_A']:+.4f} sum_B={sm['sum_B']:+.4f} sum_shap={sm['sum_shap']:+.4f} OK")
    # Q1 per-event detail @0.5%
    for z in urec["additive"]["2026Q1"]["0.005"]["events"]:
        log(f"EVENT {uname} {z['date']} A={z['A_day']:+.4f} B={z['B_day']:+.4f} shap={z['shap_day']:+.4f} diff={z['diff_day']:+.4f} "
            f"X={z['X_day']:+.4f} Y={z['Y_day']:+.4f} concord={z['concord']} driver={z['driver']} "
            f"n pool/band/other/w4={z['arms']['limitup_pool']['n_pool']}/{z['arms']['lu_band']['n_pool']}/"
            f"{z['arms']['lu_other_noband']['n_pool']}/{z['arms']['w4']['n_pool']} "
            f"band_extra_n={z['band_extra']['n_pool']} band_extra_mean_r={z['band_extra']['mean_r'] if z['band_extra']['mean_r'] is None else round(z['band_extra']['mean_r'],4)} "
            f"pool_extra_n={z['pool_extra']['n_pool']} pool_extra_mean_r={round(z['pool_extra']['mean_r'],4) if z['pool_extra']['mean_r'] is not None else None} "
            f"w4_mean_r={round(z['arms']['w4']['mean_r'],4) if z['arms']['w4']['mean_r'] is not None else None} "
            f"other_mean_r={round(z['arms']['lu_other_noband']['mean_r'],4) if z['arms']['lu_other_noband']['mean_r'] is not None else None} "
            f"band_extra_codes={','.join(z['band_extra_codes']) or '-'} w4_codes={','.join(z['w4_codes'])}")
    ranked = sorted(urec["additive"]["2026Q1"]["0.005"]["events"], key=lambda z: -abs(z["diff_day"]))
    log(f"EVENT_DIFF_RANK {uname} 2026Q1 by |diff| desc: " +
        ",".join(f"{z['date']}:diff{z['diff_day']:+.4f}/X{z['X_day']:+.4f}/Y{z['Y_day']:+.4f}" for z in ranked))
    # LOEO median A/B/diff Q1 @0.5%
    a, b = seg_bounds(2026, 1)
    full = urec["median_cells"]["2026Q1"]["by_cost"]["0.005"]
    loeo = []
    for en in sorted(en for en in sig if a <= en < b):
        med = {}
        for name in ARMS4:
            sp = {e2: v for e2, v in pools[name].items() if a <= e2 < b and e2 != en}
            runs = run_w4_segment(sp, a, b, cost=0.005, seeds=range(30), div_factor=0.8)
            med[name] = float(np.median([r["terminal"] for r in runs]))
        A = float(np.log(med["lu_band"]/med["limitup_pool"])); B = float(np.log(med["w4"]/med["lu_other_noband"]))
        loeo.append(dict(date=days[en], A_ex=A, B_ex=B, shap_ex=(A+B)/2, diff_ex=A-B,
                         contrib_diff=float(full["diff_AminusB"]-(A-B))))
        log(f"LOEO {uname} 2026Q1 ex={days[en]} A_ex={A:+.4f} B_ex={B:+.4f} shap_ex={(A+B)/2:+.4f} diff_ex={A-B:+.4f} "
            f"contrib_diff={full['diff_AminusB']-(A-B):+.4f} full_diff={full['diff_AminusB']:+.4f}")
    urec["loeo_q1_05"] = loeo
    results["universes"][uname] = urec

ev = results["universes"]["even"]; od = results["universes"]["odd"]
q1m = ev["median_cells"]["2026Q1"]["by_cost"]["0.005"]
yrm = ev["median_cells"]["2026"]["by_cost"]["0.005"]
q_diffs = {f"2026Q{q}": ev["additive"][f"2026Q{q}"]["0.005"]["summary"]["sum_diff"] for q in (1, 2, 3, 4)}
q_shaps = {f"2026Q{q}": ev["additive"][f"2026Q{q}"]["0.005"]["summary"]["sum_shap"] for q in (1, 2, 3, 4)}
share_q1 = abs(q_diffs["2026Q1"])/sum(abs(v) for v in q_diffs.values())
premise_div = bool(np.sign(q1m["bandA_log"]) != np.sign(q1m["bandB_log"]) or abs(q1m["diff_AminusB"]) >= 0.05)
ev_q1 = ev["additive"]["2026Q1"]["0.005"]["summary"]
od_q1 = od["additive"]["2026Q1"]["0.005"]["summary"]
verdict = dict(
    premise_q1_divergence=premise_div,
    q1_main_source=bool(share_q1 >= 0.50),
    year_divergence=bool(abs(yrm["diff_AminusB"]) >= 0.05),
    q1_share_abs_quarter_additive_diff=float(share_q1),
    even_quarter_additive_diff=q_diffs, even_quarter_additive_shap=q_shaps,
    even_quarter_additive_diff_sum=float(sum(q_diffs.values())),
    even_q1_additive=dict(sum_A=ev_q1["sum_A"], sum_B=ev_q1["sum_B"], sum_diff=ev_q1["sum_diff"],
                          sum_X=ev_q1["sum_X"], sum_Y=ev_q1["sum_Y"],
                          gross_abs_diff=ev_q1["gross_abs_diff"], gross_abs_X=ev_q1["gross_abs_X"],
                          gross_abs_Y=ev_q1["gross_abs_Y"], concord=ev_q1["concord_counts"],
                          driver=ev_q1["driver_counts"], n_events=ev_q1["n_events"]),
    odd_q1_additive=dict(sum_A=od_q1["sum_A"], sum_B=od_q1["sum_B"], sum_diff=od_q1["sum_diff"],
                         sum_X=od_q1["sum_X"], sum_Y=od_q1["sum_Y"], n_events=od_q1["n_events"]))
results["verdict2610"] = verdict
log(f"QUARTER_DIFF even additive@0.5 " + " ".join(f"{k}:diff{v:+.4f}/shap{q_shaps[k]:+.4f}" for k, v in q_diffs.items()) +
    f" sum_diff={sum(q_diffs.values()):+.4f} q1_share_abs={share_q1:.4f}")
log(f"VERDICT2610 premise_q1_divergence={premise_div} q1_main_source={verdict['q1_main_source']} "
    f"year_A={yrm['bandA_log']:+.4f} year_B={yrm['bandB_log']:+.4f} year_diff={yrm['diff_AminusB']:+.4f} "
    f"q1_A={q1m['bandA_log']:+.4f} q1_B={q1m['bandB_log']:+.4f} q1_diff={q1m['diff_AminusB']:+.4f} "
    f"q1_add_diff={ev_q1['sum_diff']:+.4f} q1_sum_X={ev_q1['sum_X']:+.4f} q1_sum_Y={ev_q1['sum_Y']:+.4f} "
    f"q1_share_abs_quarter_diff={share_q1:.4f} odd_q1_add_diff={od_q1['sum_diff']:+.4f} "
    f"(pre-stated criteria, diagnostic only, formal_pass=0)")
chk("formal_pass_zero", results["formal_pass"] == 0)
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2610只诊断: 不立规则、不扫阈值、不换分半、不改判停、不包装策略、不报过线候选; 执行/真实滑点/滚动样本外未核实")
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE results.json output.txt lines={len(LINES)}")
