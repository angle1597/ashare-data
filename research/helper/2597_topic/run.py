"""2597 W4带项成本平衡逐年(只压力测试, 正式过线=0): 2589带项逐年下平衡成本奇偶,
判近段成本垫是否变薄.

口径复用2589原样(不改2589): 四臂=涨停池/涨停+低开带/涨停+其余过滤无带/W4,
入场日固定=W4信号日, 代码末位奇偶分半不换, 税后分红div_factor=0.8, 1万整手,
开盘入次日收盘出(跌停顺延), seed0..29均匀抽1只, 年段重置(段初资本1.0,
入场日=该年内W4日, 段末未平按年末收盘标记). 先assert复现2589逐年带项
Shapley log@0.25/0.5/1%三档(24格x3)与W4逐年中位/信号数后才解平衡成本.

成本口径(与2589一致, 事前写明): 2589的cost参数是每笔往返一次性扣除,
cap *= 1+f*(r-cost+div_frac), f=整手投入比例; 它不是单边成本, 引擎不拆
买卖两边(股数按开盘价毛额定, 成本不影响股数). 基准0.5%即往返0.5%、
单边等价0.25%(仅算术换算=往返/2). 段末未平仓按收盘标记且不扣cost
(2589原样), 故下述成本垫对含未平仓的年份略偏乐观, 逐年打印未平仓中位笔数.

平衡成本定义(事前写定): 若成本对四臂共同收取, 带项差(两顺序Shapley log)
对共同成本近乎不变(2589三档已示, 本项assert复现), 共同成本下不存在有意义
的带项平衡点. 故平衡成本=增量成本垫delta: 只加在带臂(涨停+低开带与W4)
每笔往返上、叠加于基准往返0.5%(无带两臂保持0.5%), 解该年该半带项
Shapley log(delta)=0. 带臂平衡往返总成本=0.5%+delta, 单边等价=(0.5%+delta)/2,
成本垫=delta(往返)/delta/2(单边等价). 基准下带项已<=0的格子delta为负
(需补贴才归零), 如实报负值不截断. delta用二分法在[-2%,+8%]往返区间求根
(压力参数求根, 非策略阈值扫描; 带[0.96,0.97]/rp60<=0.5/价>=3全固定不扫).
终值对cost的解析式(已实现笔连乘1+f*(r-cost+div), 未平仓标记因子)与2589
引擎逐种子assert相等后才用于求根, 种子/选股/交易集不随delta变.

副口径(判近段): 2021-23/2024-26/全期三段合并段(段内不重置)同法解delta;
近段变薄判据(事前): 合并段delta(2024-26)<delta(2021-23)且逐年delta中位数
2024-26<2021-23, 两者同向才判变薄, 一者同向判混合, 均反向判未变薄; 奇偶分开判.
只压力测试: 不判五线、不报过线候选、formal_pass=0. 执行/真实滑点/滚动样本外未核实.
需pyarrow: 见report复跑命令.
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

CHECKS = [0, 0]
def check(cond, label):
    CHECKS[1] += 1
    if cond: CHECKS[0] += 1
    else: log(f"CHECK_FAIL {label}")
    assert cond, label

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (F3, "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    check(h.hexdigest() == exp, "SHA mismatch STOP")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
check(list(bs["days"]) == days and list(bs["syms"]) == syms, "bs align STOP")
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
COSTS = (0.0025, 0.005, 0.01); BASE = 0.005
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("NOTE 2597只压力测试: 2589带项逐年平衡成本(增量成本垫delta只加带臂, 基准往返0.5%)事前写定见docstring; "
    "cost为每笔往返一次性扣除非单边, 单边等价=往返/2仅算术换算; 不扫阈值不换分半不判五线不报过线候选, formal_pass=0; 执行/真实滑点/滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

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

def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())

# ---- 除息识别: daily_bs preclose 参考价 (同2589) ----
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
check(abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP")

# 2589逐年带项Shapley log三档共同成本 (output.txt YEAR_BAND shap_log) + W4逐年中位@0.5%/信号
EXP_BAND_LOG = {
    "odd": {2021: (0.1174, 0.1151, 0.1110), 2022: (0.4132, 0.4130, 0.4128),
            2023: (0.2653, 0.2661, 0.2678), 2024: (0.3211, 0.3206, 0.3196),
            2025: (0.0779, 0.0785, 0.0797), 2026: (0.3747, 0.3775, 0.3828)},
    "even": {2021: (0.3251, 0.3287, 0.3357), 2022: (0.3214, 0.3246, 0.3330),
             2023: (0.1267, 0.1278, 0.1297), 2024: (0.0924, 0.0923, 0.0920),
             2025: (0.2015, 0.2018, 0.2024), 2026: (-0.0616, -0.0628, -0.0645)}}
EXP_W4_YEAR_MED05 = {"odd": {2021: 1.2434, 2022: 1.1847, 2023: 1.2204, 2024: 1.0145, 2025: 1.0408, 2026: 1.1886},
                     "even": {2021: 1.2479, 2022: 1.3695, 2023: 1.1004, 2024: 0.9986, 2025: 1.2581, 2026: 0.7367}}
EXP_SIG = {"odd": {2021: (14, 14, 13), 2022: (27, 32, 24), 2023: (6, 7, 6),
                   2024: (15, 18, 15), 2025: (13, 13, 12), 2026: (31, 40, 27)},
           "even": {2021: (12, 13, 10), 2022: (26, 32, 19), 2023: (5, 5, 5),
                    2024: (14, 15, 13), 2025: (12, 13, 10), 2026: (34, 45, 28)}}
EXP_FULL_BAND_LOG05 = {"odd": 1.6904, "even": 1.0041}
ARMS = ("limitup_pool", "lu_band", "lu_other_noband", "w4")
BAND_ARMS = ("lu_band", "w4")

def terminal_at(trades, b, cost):
    """2589引擎终值对cost的解析式: 已实现笔连乘, 段末未平标记(不扣cost)."""
    term = 1.0
    for z in trades:
        if z["realized"]:
            term *= 1 + z["f"]*(z["r"] - cost + z["div_frac"])
        else:
            term *= (1 - z["f"] + z["f"]*Cf[b, z["i"]]/O[z["en"], z["i"]]
                     + z["f"]*z["div_cum"].get(b, 0.0))
    return term

def med_at(runs, b, cost):
    return float(np.median([terminal_at(r["trades"], b, cost) for r in runs]))

EVALS = [0]
def band_log(runs_by_arm, b, delta, noband_med):
    """带臂cost=BASE+delta, 无带臂cost=BASE; 返回Shapley log与两顺序."""
    EVALS[0] += 1
    m_band = med_at(runs_by_arm["lu_band"], b, BASE + delta)
    m_w4 = med_at(runs_by_arm["w4"], b, BASE + delta)
    if m_band <= 0 or m_w4 <= 0:
        return -999.0, -999.0, -999.0, m_band, m_w4
    a_ = float(np.log(m_band/noband_med["limitup_pool"]))
    b_ = float(np.log(m_w4/noband_med["lu_other_noband"]))
    return (a_ + b_)/2, a_, b_, m_band, m_w4

def solve_delta(runs_by_arm, b, noband_med, label):
    lo, hi = -0.02, 0.08
    flo = band_log(runs_by_arm, b, lo, noband_med)[0]
    fhi = band_log(runs_by_arm, b, hi, noband_med)[0]
    check(flo > 0 and fhi < 0, f"bracket sign {label} flo={flo} fhi={fhi} STOP")
    for _ in range(70):
        mid = (lo + hi)/2
        if band_log(runs_by_arm, b, mid, noband_med)[0] > 0: lo = mid
        else: hi = mid
    root = (lo + hi)/2
    resid = band_log(runs_by_arm, b, root, noband_med)[0]
    check(abs(resid) < 1e-6, f"root residual {label} resid={resid} STOP")
    return root, resid

def build_pools(par):
    pm = pmask(par)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    pools = {"w4": sig}
    for name in ("limitup_pool", "lu_band", "lu_other_noband"):
        sp = {}
        for en in sig:
            t = en - 1
            idx = np.where(main & pm & LU[t] & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                           & tradable_entry[en])[0]
            if name == "lu_band" and len(idx):
                op = O[en, idx]/Cf[t, idx]
                idx = idx[(op >= 0.96) & (op <= 0.97)]
            elif name == "lu_other_noband" and len(idx):
                idx = idx[(~LU[t-1, idx]) & np.isfinite(rp60[t, idx]) & (rp60[t, idx] <= 0.5)]
            if len(idx): sp[en] = idx
        pools[name] = sp
    return sig, pools

def run_cell(uname, label, a, b, sig, pools):
    """一段(年或合并段)四臂基准跑 + 解析式核对 + 平衡delta求根."""
    sig_days = [en for en in sig if a <= en < b]
    n_sig = int(sum(len(sig[en]) for en in sig_days))
    runs_by_arm, arm_rec = {}, {}
    for name in ARMS:
        sp = {en: v for en, v in pools[name].items() if a <= en < b}
        runs = run_w4_segment(sp, a, b, cost=BASE, seeds=range(30), div_factor=0.8)
        runs_by_arm[name] = runs
        # 解析终值逐种子 == 引擎终值 (基准cost)
        err = max(abs(terminal_at(r["trades"], b, BASE) - r["terminal"]) for r in runs)
        check(err < 1e-12, f"analytic terminal {uname} {label} {name} err={err} STOP")
        terms = np.array([r["terminal"] for r in runs])
        med_curve = np.median(np.array([r["curve"] for r in runs]), axis=0)
        arm_rec[name] = dict(med05=float(np.median(terms)),
                             p10=float(np.percentile(terms, 10)), p90=float(np.percentile(terms, 90)),
                             trades_med=float(np.median([len(r["trades"]) for r in runs])),
                             unre_med=float(np.median([sum(1 for z in r["trades"] if not z["realized"])
                                                       for r in runs])),
                             mdd_medcurve=mdd_of(med_curve), analytic_max_err=float(err))
        log(f"CELL_ARM {uname} {label} {name} med05={arm_rec[name]['med05']:.4f} "
            f"p10={arm_rec[name]['p10']:.4f} p90={arm_rec[name]['p90']:.4f} "
            f"trades_med={arm_rec[name]['trades_med']:.0f} unre_med={arm_rec[name]['unre_med']:.0f} "
            f"mdd_medcurve={arm_rec[name]['mdd_medcurve']:.4f}")
    noband_med = {n: arm_rec[n]["med05"] for n in ("limitup_pool", "lu_other_noband")}
    base_log, base_a, base_b, _, _ = band_log(runs_by_arm, b, 0.0, noband_med)
    root, resid = solve_delta(runs_by_arm, b, noband_med, f"{uname} {label}")
    total = BASE + root
    log(f"BREAKEVEN {uname} {label} seg={days[a]}..{days[b]} w4_days={len(sig_days)} w4_signals={n_sig} "
        f"w4_trades_med={arm_rec['w4']['trades_med']:.0f} luband_trades_med={arm_rec['lu_band']['trades_med']:.0f} "
        f"band_log@base05={base_log:+.4f} (A{base_a:+.4f}/B{base_b:+.4f}) "
        f"delta_cushion_roundtrip={root*100:+.4f}% delta_cushion_oneway_equiv={root*50:+.4f}% "
        f"breakeven_total_roundtrip={total*100:.4f}% breakeven_oneway_equiv={total*50:.4f}% "
        f"total_x_base05={total/BASE:.3f} resid_log={resid:+.2e}")
    rec = dict(label=label, seg_start=days[a], seg_end=days[b], w4_days=len(sig_days),
               w4_signals=n_sig, arms=arm_rec, band_log_base05=base_log,
               bandA_log_base05=base_a, bandB_log_base05=base_b,
               delta_cushion_roundtrip=root, delta_cushion_oneway_equiv=root/2,
               breakeven_total_roundtrip=total, breakeven_oneway_equiv=total/2,
               total_x_base05=total/BASE, root_resid_log=resid)
    return rec, runs_by_arm, noband_med

results = dict(
    task="2597 W4 band-term breakeven cost by year x parity (stress only, formal_pass=0): "
         "incremental round-trip cost delta on band arms only (lu_band+w4) on top of base 0.5% "
         "round-trip, solving yearly band Shapley log=0, 2589 engine/pools/year-reset reused; "
         "cost deducted once per round trip (not one-way), one-way equiv = round-trip/2",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND),
    base_cost_roundtrip=BASE, div_factor=0.8,
    definition=dict(
        delta="extra round-trip cost per trade on band arms only; noband arms stay at base 0.5%",
        breakeven_total_roundtrip="0.5%+delta", oneway_equiv="round-trip/2 arithmetic only, engine does not split buy/sell",
        uniform_cost_note="band Shapley log near-invariant to common cost (asserted vs 2589 3 costs), so common-cost breakeven is ill-posed",
        unrealized_note="segment-end unrealized marked at close with no cost deduction (2589 as-is); cushion slightly optimistic where unre_med>0"),
    trials="yearly 2 halves x6 years + segments 2x3 cells, each 4 arms x30 seeds baseline segment-run "
           "(72 segment-runs); 18 delta root solves by 70-step bisection on [-2%,+8%] round-trip "
           "(stress root-finding, counted in output evals); uniform-cost 3-level band log analytic "
           "repro 2x6x3; band/rp60/price thresholds fixed from 2589, no threshold scan, split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, universes={})

for uname, par in UNIV:
    sig, pools = build_pools(par)
    log(f"FUNNEL {uname} univ_main={int((main & pmask(par)).sum())} w4_signals={sum(len(v) for v in sig.values())} "
        f"w4_signal_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    yearly = {}
    for y in range(2021, 2027):
        idx_y = [i for i in range(s0, e0+1) if yrs[i] == y]
        a_y, b_y = idx_y[0], idx_y[-1]
        rec, runs_by_arm, noband_med = run_cell(uname, f"year={y}", a_y, b_y, sig, pools)
        # 2589复现: 信号/日/交易中位, W4中位, 共同成本三档带项log
        exp_days, exp_sig, exp_tr = EXP_SIG[uname][y]
        check(rec["w4_days"] == exp_days and rec["w4_signals"] == exp_sig
              and rec["arms"]["w4"]["trades_med"] == exp_tr, f"2589 signals {uname} {y} STOP")
        check(round(rec["arms"]["w4"]["med05"], 4) == EXP_W4_YEAR_MED05[uname][y],
              f"2589 w4 med {uname} {y} STOP")
        uni = {}
        for ci, cost in enumerate(COSTS):
            med = {n: med_at(runs_by_arm[n], b_y, cost) for n in ARMS}
            shap = ((np.log(med["lu_band"]/med["limitup_pool"]))
                    + np.log(med["w4"]/med["lu_other_noband"]))/2
            uni[str(cost)] = float(shap)
            check(round(float(shap), 4) == round(EXP_BAND_LOG[uname][y][ci], 4),
                  f"2589 band log uniform {uname} {y} cost={cost} got={shap:.4f} STOP")
        rec["band_log_uniform_costs"] = uni
        log(f"REPRO2589_YEAR {uname} year={y} w4_days={rec['w4_days']} w4_signals={rec['w4_signals']} "
            f"w4_trades_med={rec['arms']['w4']['trades_med']:.0f} w4_med05={rec['arms']['w4']['med05']:.4f} "
            f"band_log_uniform 0.25%={uni['0.0025']:+.4f} 0.5%={uni['0.005']:+.4f} 1%={uni['0.01']:+.4f} OK")
        yearly[str(y)] = rec
    uni_sum = {str(c): float(sum(yearly[str(y)]["band_log_uniform_costs"][str(c)] for y in range(2021, 2027)))
               for c in COSTS}
    log(f"UNIFORM_SUM {uname} yearly_band_log_sum 0.25%={uni_sum['0.0025']:+.4f} "
        f"0.5%={uni_sum['0.005']:+.4f} 1%={uni_sum['0.01']:+.4f} (common cost near-invariant)")
    # 合并段副口径
    segs = {}
    for label, y0, y1 in (("2021-2023", 2021, 2023), ("2024-2026", 2024, 2026), ("2021-2026full", 2021, 2026)):
        idx_s = [i for i in range(s0, e0+1) if y0 <= yrs[i] <= y1]
        rec, _, _ = run_cell(uname, f"seg={label}", idx_s[0], idx_s[-1], sig, pools)
        segs[label] = rec
    check(round(segs["2021-2026full"]["band_log_base05"], 4) == EXP_FULL_BAND_LOG05[uname],
          f"2584 full band log {uname} STOP")
    log(f"REPRO2584_FULL {uname} band_log05={segs['2021-2026full']['band_log_base05']:+.4f} "
        f"expect=+{EXP_FULL_BAND_LOG05[uname]} OK")
    # 近段判读(事前判据)
    d_yr = {y: yearly[str(y)]["delta_cushion_roundtrip"] for y in range(2021, 2027)}
    med_early = float(np.median([d_yr[y] for y in (2021, 2022, 2023)]))
    med_late = float(np.median([d_yr[y] for y in (2024, 2025, 2026)]))
    seg_early = segs["2021-2023"]["delta_cushion_roundtrip"]
    seg_late = segs["2024-2026"]["delta_cushion_roundtrip"]
    thin_seg, thin_med = seg_late < seg_early, med_late < med_early
    verdict = ("cushion_thinner_recent" if thin_seg and thin_med else
               "mixed" if thin_seg or thin_med else "cushion_not_thinner_recent")
    log(f"SUMMARY {uname} delta_by_year_pct=" + ",".join(f"{y}:{d_yr[y]*100:+.4f}%" for y in range(2021, 2027)) +
        f" yearly_median_delta 2021-23={med_early*100:+.4f}% 2024-26={med_late*100:+.4f}% "
        f"pooled_delta 2021-23={seg_early*100:+.4f}% 2024-26={seg_late*100:+.4f}% "
        f"full={segs['2021-2026full']['delta_cushion_roundtrip']*100:+.4f}% "
        f"min_year={min(d_yr, key=d_yr.get)}:{min(d_yr.values())*100:+.4f}% "
        f"max_year={max(d_yr, key=d_yr.get)}:{max(d_yr.values())*100:+.4f}% "
        f"pos_cushion_years={sum(1 for v in d_yr.values() if v > 0)}/6")
    log(f"VERDICT2597 {uname} verdict={verdict} pooled_thinner={thin_seg} yearly_median_thinner={thin_med} "
        f"(pre-stated criteria, stress only)")
    results["universes"][uname] = dict(
        univ_main=int((main & pmask(par)).sum()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        yearly=yearly, segments=segs, uniform_yearly_band_log_sum=uni_sum,
        summary=dict(delta_by_year={str(y): d_yr[y] for y in d_yr},
                     yearly_median_delta_2021_23=med_early, yearly_median_delta_2024_26=med_late,
                     pooled_delta_2021_23=seg_early, pooled_delta_2024_26=seg_late,
                     pos_cushion_years=int(sum(1 for v in d_yr.values() if v > 0))),
        verdict2597=verdict)

log(f"TRIALS root_solves=18 band_log_evals={EVALS[0]} baseline_segment_runs=72 seeds_per_run=30 "
    f"uniform_cost_repro_cells=36 threshold_scan=none split=code_last_digit_only")
check(CHECKS[0] == CHECKS[1], "checks incomplete STOP")
log(f"CHECKS {CHECKS[0]}/{CHECKS[1]} passed")
results["checks"] = f"{CHECKS[0]}/{CHECKS[1]}"
results["band_log_evals"] = EVALS[0]
log("NOTE 2597 stress only: yearly breakeven incremental cost cushion, pre-stated definition/criteria, "
    "no threshold scan, no five-line verdict, no pass candidate, formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
