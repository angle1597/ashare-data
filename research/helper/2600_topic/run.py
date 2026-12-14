"""2600 W4偶2026Q2负季逐事件归因(只诊断, formal_pass=0, 不报过线).
背景(2594): 偶逐季带Shapley log@0.5% 12季9正, 负和-0.1574中2026Q2一季-0.1568
占0.9965(顺序A-0.1572/B-0.1565, 段内9入场日/11信号, 段末排除1日), 判单季噪声型
但典型季变薄. 本项只拆该季: 逐事件带项贡献与信号构成, 判单事件主导还是整季失效.
预注册口径(跑前写定, 不扫阈值、不换分半、不挑事件):
- 引擎/五臂/代码末位奇偶分半/成本三档/税后分红div_factor=0.8/1万整手/入离场
  全同2594(源2589/2584). 先assert复现2594基线后才拆事件: 全期低开带Shapley
  奇+1.7744/偶+0.8845(log奇+1.6904/偶+1.0041), 偶2026Q2带shap_log三档
  -0.1552/-0.1568/-0.1602(A@0.5%-0.1572/B-0.1565, 段内9日/11信号/段末排除1日,
  池候选 涨停311/带15/其余95/W4 11), 奇2026Q2 shap_log@0.5%+0.0716(段内6日/9信号).
- 事件=季段内W4入场日(偶2026Q2共9个; 段末排除日只列不入归因). 奇同季6事件同法对照,
  判定主体偶半. 另固定邻季2026Q1/Q3同法可加和作背景, 不挑季.
- 主归因(可加期望log日贡献): 每事件每臂对池内全部候选算单笔因子
  1+f*(r-cost+div_frac)(f=1万整手占比, r=开盘入至离场收盘[跌停顺延/季末标记],
  div同引擎税后), 臂日值=池内mean(log因子)(均匀抽1只的期望log, 无种子噪声; 整手为0/无离场候选抽中即跳过记log0, 同引擎; 池空记0);
  A日=涨停+带-涨停池, B日=W4-涨停+其余无带, Shapley日=(A日+B日)/2, 季可加和=sum日.
  可加和与2594中位Shapley log不恒等(中位vs期望/序贯不重叠跳过/整手), 只比符号量级并报差.
- 交叉核对(LOEO中位): 逐事件从四臂入场日集合同删该日, 季段重置30种子重跑,
  贡献c_e=全季中位shap_log-删该日后shap_log, 并报删top1/top2(按可加日贡献最负排序)
  后的中位shap_log符号. LOEO种子抽取序随删日移位, 只作符号核对不作主判.
- 信号构成: 逐事件五臂池大小、各臂候选r均值/中位/正占比、W4候选逐只
  (代码/开盘比/rp60/前收/r/顺延日数)、W4与带池候选r符号计数、30种子实际入场频次.
- 判据(@0.5%偶可加日贡献, 事前): neg_sum=负日贡献和, top1/top2=最负1/2日
  占|neg_sum|比例, ex_top1/ex_top2=可加和剔最负1/2日后值, neg_ev=负日数.
  (1) 单事件主导: top1>=0.5 且 ex_top1>=0 => single_event_dominant;
  (2) 双事件主导: 非(1) 且 top2>=0.5 且 ex_top2>=0 => two_event_dominant;
  (3) 整季失效: ex_top2<0 且 neg_ev>=5(9日过半为负) => broad_quarter_failure;
  (4) 其余 => mixed_concentrated_or_thin(集中但剔top后仍负且负日未过半, 或负日少而量级散).
  三档成本同算top占比/ex符号看格局一致性, 主判0.5%. 奇半同判据只作对照标签.
- 试验计数: 2594全量复现(全期2半x5臂x30种子x3成本+逐季12季x2半x5臂x30种子x3成本)
  + LOEO(偶9+奇6事件)x4臂x30种子x3成本 + 可加日贡献(两半2026Q1/Q2/Q3逐事件逐候选确定性计算).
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
log("NOTE 2600只诊断: W4偶2026Q2负季逐事件归因(可加期望log日贡献主判+LOEO中位交叉核对+信号构成, 奇同季对照)预注册见docstring; formal_pass=0不报过线; 执行/真实滑点/滚动样本外未核实")
log("NOTE 2584引擎原样: 五臂固定W4入场日拆解(随机主板/涨停池/涨停+低开带/涨停+其余过滤无带/W4) "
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
EXP_BAND_SHAP05 = {"odd": 1.7744, "even": 0.8845}
EXP_BAND_LOG05 = {"odd": 1.6904, "even": 1.0041}

results = dict(
    task="2600 W4 even 2026Q2 negative-quarter per-event attribution (diagnostic only, formal_pass=0): 2594 even 2026Q2 band shap_log@0.5% -0.1568 (9 in-seg entry days/11 signals) split by entry-day event via additive expected-log day contributions (main) + leave-one-event-out median cross-check + signal composition, pre-stated single-event vs broad-quarter criteria, odd same-quarter control, code-last-digit parity, same 2594/2589/2584 engine",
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
    trials="2594 full repro (full 2x5x30x3 + quarterly 12q x2x5x30x3) + LOEO (even9+odd6 events)x4 arms x30 seeds x3 costs + additive day contributions both halves 2026Q1/Q2/Q3 deterministic; pre-registered in docstring, no threshold scan, no split change, no event picking",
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

    # ---- 2589: assert复现2584低开带项后逐年拆解 ----
    d05 = decomp["0.005"]
    assert round(d05["band_shapley"], 4) == EXP_BAND_SHAP05[uname], f"band shapley vs 2584 {uname} STOP"
    assert round(d05["log"]["band_shapley"], 4) == EXP_BAND_LOG05[uname], f"band log vs 2584 {uname} STOP"
    log(f"REPRO2584_BAND {uname} band_shap05={d05['band_shapley']:+.4f} expect=+{EXP_BAND_SHAP05[uname]} "
        f"band_log05={d05['log']['band_shapley']:+.4f} expect=+{EXP_BAND_LOG05[uname]} OK")
    # 副口径: 中位曲线逐年倍数 -> 逐年log带Shapley
    ymult = {n: arms[n]["by_cost"]["0.005"]["yearly"] for n in pools}
    medcurve_band_log = []
    for yi, y in enumerate(range(2021, 2027)):
        ba = float(np.log(ymult["lu_band"][yi]/ymult["limitup_pool"][yi]))
        bb = float(np.log(ymult["w4"][yi]/ymult["lu_other_noband"][yi]))
        medcurve_band_log.append(dict(year=y, bandA_log=ba, bandB_log=bb, band_shap_log=(ba+bb)/2))
        log(f"MEDCURVE_BAND {uname} year={y} bandA_log={ba:+.4f} bandB_log={bb:+.4f} shap_log={(ba+bb)/2:+.4f}")
    log(f"MEDCURVE_BAND_SUM {uname} sum6y_log={sum(z['band_shap_log'] for z in medcurve_band_log):+.4f} "
        f"vs2584_log={d05['log']['band_shapley']:+.4f}")
    # ---- 2594 主口径: 逐季信号漏斗(2021-26原始) + 2024-26逐季段重置 ----
    EXP_W4DAYS_YEAR = {"odd": [14,27,6,15,13,31], "even": [12,26,5,14,12,34]}  # 2589年段内W4日
    def q_of(en):
        y = int(days[en][:4]); m = int(days[en][5:7]); return y, (m-1)//3+1
    sig_q = {}
    for y in range(2021, 2027):
        for q in range(1, 5):
            idx_q = [i for i in range(s0, e0+1) if q_of(i) == (y, q)]
            ens_q = [en for en in sig if q_of(en) == (y, q)]
            sig_q[f"{y}Q{q}"] = dict(year=y, q=q, trading_days=len(idx_q),
                                     seg_start=days[idx_q[0]] if idx_q else None,
                                     seg_end=days[idx_q[-1]] if idx_q else None,
                                     w4_days_raw=len(ens_q),
                                     w4_signals_raw=int(sum(len(sig[en]) for en in ens_q)))
            log(f"SIGNAL_Q {uname} {y}Q{q} trading_days={len(idx_q)} w4_days_raw={len(ens_q)} "
                f"w4_signals_raw={sig_q[f'{y}Q{q}']['w4_signals_raw']} seg={sig_q[f'{y}Q{q}']['seg_start']}..{sig_q[f'{y}Q{q}']['seg_end']}")
    # 年段内W4日复现2589(段末日排除口径)
    for yi, y in enumerate(range(2021, 2027)):
        idx_y = [i for i in range(s0, e0+1) if yrs[i] == y]
        a_y, b_y = idx_y[0], idx_y[-1]
        nd_in = len([en for en in sig if a_y <= en < b_y])
        assert nd_in == EXP_W4DAYS_YEAR[uname][yi], f"2589 w4days {uname} {y} STOP"
    log(f"REPRO2589_W4DAYS {uname} yearly_inseg={EXP_W4DAYS_YEAR[uname]} OK")
    quarterly = {}
    for y in range(2024, 2027):
        for q in range(1, 5):
            idx_q = [i for i in range(s0, e0+1) if q_of(i) == (y, q)]
            a_q, b_q = idx_q[0], idx_q[-1]
            ens_in = [en for en in sig if a_q <= en < b_q]
            ens_excl = [en for en in sig if en == b_q]
            qkey = f"{y}Q{q}"
            qrec = dict(year=y, q=q, seg_start=days[a_q], seg_end=days[b_q],
                        trading_days=len(idx_q), w4_days_in_seg=len(ens_in),
                        w4_day_at_seg_end_excluded=len(ens_excl),
                        w4_signals_in_seg=int(sum(len(sig[en]) for en in ens_in)),
                        pool_cands_on_w4days={}, arms={})
            for name, sp in pools.items():
                qrec["pool_cands_on_w4days"][name] = int(sum(len(sp[en]) for en in ens_in if en in sp))
            log(f"FUNNEL_Q {uname} {qkey} trading_days={len(idx_q)} w4_days_inseg={len(ens_in)} "
                f"excluded_seg_end={len(ens_excl)} w4_signals_inseg={qrec['w4_signals_in_seg']} "
                f"pool_cands " + " ".join(f"{n}={qrec['pool_cands_on_w4days'][n]}" for n in pools) +
                f" seg={days[a_q]}..{days[b_q]}")
            for name, sp in pools.items():
                sp_q = {en: v for en, v in sp.items() if a_q <= en < b_q}
                by_cost_q = {}
                for cost in COSTS:
                    runs = run_w4_segment(sp_q, a_q, b_q, cost=cost, seeds=range(30), div_factor=0.8)
                    terms = np.array([r["terminal"] for r in runs])
                    by_cost_q[str(cost)] = dict(
                        med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                        p90=float(np.percentile(terms, 90)), mean=float(terms.mean()),
                        trades_med=float(np.median([len(r["trades"]) for r in runs])),
                        terms=[float(x) for x in terms])
                qrec["arms"][name] = by_cost_q
                r = by_cost_q["0.005"]
                log(f"Q_ARM {uname} {qkey} {name} med05={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
                    f"trades_med={r['trades_med']:.0f} w4days_inseg={len(ens_in)}")
            qrec["band"] = {}
            for cost in COSTS:
                med = {n: qrec["arms"][n][str(cost)]["med"] for n in pools}
                ba = med["lu_band"]-med["limitup_pool"]; bb = med["w4"]-med["lu_other_noband"]
                lba = float(np.log(med["lu_band"]/med["limitup_pool"]))
                lbb = float(np.log(med["w4"]/med["lu_other_noband"]))
                qrec["band"][str(cost)] = dict(med=med, bandA=ba, bandB=bb, band_shap=(ba+bb)/2,
                                               bandA_log=lba, bandB_log=lbb, band_shap_log=(lba+lbb)/2)
                log(f"Q_BAND {uname} {qkey} cost={cost} bandA={ba:+.4f} bandB={bb:+.4f} shap={((ba+bb)/2):+.4f} "
                    f"bandA_log={lba:+.4f} bandB_log={lbb:+.4f} shap_log={((lba+lbb)/2):+.4f} "
                    f"med lu={med['limitup_pool']:.4f} lu_band={med['lu_band']:.4f} lu_other={med['lu_other_noband']:.4f} w4={med['w4']:.4f}")
            quarterly[qkey] = qrec
    # 衰减形态汇总(三档, 主判0.5%)
    qkeys = [f"{y}Q{q}" for y in range(2024, 2027) for q in range(1, 5)]
    decay = {}
    days_2123 = [sig_q[f"{y}Q{q}"]["w4_days_raw"] for y in range(2021, 2024) for q in range(1, 5)]
    days_2426_raw = [sig_q[k]["w4_days_raw"] for k in qkeys]
    days_2026_raw = [sig_q[f"2026Q{q}"]["w4_days_raw"] for q in range(1, 5)]
    sig_2123 = [sig_q[f"{y}Q{q}"]["w4_signals_raw"] for y in range(2021, 2024) for q in range(1, 5)]
    sig_2426 = [sig_q[k]["w4_signals_raw"] for k in qkeys]
    mean_d_2123 = float(np.mean(days_2123)); mean_d_2426 = float(np.mean(days_2426_raw))
    exhaustion = bool(mean_d_2426 < 0.5*mean_d_2123)
    for cost in COSTS:
        logs_q = np.array([quarterly[k]["band"][str(cost)]["band_shap_log"] for k in qkeys])
        diffs_q = np.array([quarterly[k]["band"][str(cost)]["band_shap"] for k in qkeys])
        neg = logs_q[logs_q < 0]; iw = int(np.argmin(logs_q)); ib = int(np.argmax(logs_q))
        decay[str(cost)] = dict(
            band_shap_log_by_q=[float(x) for x in logs_q], qkeys=qkeys,
            band_shap_diff_by_q=[float(x) for x in diffs_q],
            sum_log_2426=float(logs_q.sum()), sum_diff_2426=float(diffs_q.sum()),
            pos_q=int((logs_q > 0).sum()), median_q_log=float(np.median(logs_q)),
            worst_q=qkeys[iw], worst_log=float(logs_q[iw]), best_q=qkeys[ib], best_log=float(logs_q[ib]),
            neg_sum_log=float(neg.sum()) if len(neg) else 0.0,
            worst_share_neg=float(abs(logs_q[iw])/abs(neg.sum())) if len(neg) and neg.sum() != 0 else 0.0,
            sum_ex_worst=float(logs_q.sum()-logs_q[iw]),
            sum_2024=float(logs_q[:4].sum()), sum_2025=float(logs_q[4:8].sum()),
            sum_2026=float(logs_q[8:].sum()), pos_q_2026=int((logs_q[8:] > 0).sum()))
        dc = decay[str(cost)]
        log(f"DECAY {uname} cost={cost} shap_log_by_q=" + ",".join(f"{k}:{v:+.4f}" for k, v in zip(qkeys, logs_q)) +
            f" sum2426={dc['sum_log_2426']:+.4f} sum_diff={dc['sum_diff_2426']:+.4f} pos_q={dc['pos_q']}/12 "
            f"median_q={dc['median_q_log']:+.4f} worst={dc['worst_q']}:{dc['worst_log']:+.4f} best={dc['best_q']}:{dc['best_log']:+.4f} "
            f"neg_sum={dc['neg_sum_log']:+.4f} worst_share_neg={dc['worst_share_neg']:.4f} sum_ex_worst={dc['sum_ex_worst']:+.4f} "
            f"sum2024={dc['sum_2024']:+.4f} sum2025={dc['sum_2025']:+.4f} sum2026={dc['sum_2026']:+.4f} pos_q_2026={dc['pos_q_2026']}/4")
    inseg_days_2426 = int(sum(quarterly[k]["w4_days_in_seg"] for k in qkeys))
    d05q = decay["0.005"]
    log(f"SIGNAL_SUM {uname} w4days_raw_by_q_2123={days_2123} mean_q_2123={mean_d_2123:.4f} "
        f"w4days_raw_by_q_2426={days_2426_raw} mean_q_2426={mean_d_2426:.4f} "
        f"ratio_2426_vs_2123={mean_d_2426/mean_d_2123:.4f} exhaustion_lt_half={exhaustion} "
        f"w4days_raw_2026_by_q={days_2026_raw} mean_q_2026={float(np.mean(days_2026_raw)):.4f} "
        f"signals_mean_q_2123={float(np.mean(sig_2123)):.4f} signals_mean_q_2426={float(np.mean(sig_2426)):.4f} "
        f"inseg_w4days_2426={inseg_days_2426} band_log_per_inseg_day@0.5={d05q['sum_log_2426']/inseg_days_2426:+.4f}")
    if exhaustion:
        verdict = "signal_exhaustion"
    elif d05q["pos_q"] >= 8 and d05q["worst_share_neg"] >= 0.5 and d05q["sum_ex_worst"] > 0:
        verdict = "single_quarter_noise_not_exhaustion"
    elif d05q["pos_q"] <= 5 or d05q["median_q_log"] <= 0:
        verdict = "broad_decay_not_exhaustion"
    else:
        verdict = "mixed_thinning_not_exhaustion"
    log(f"VERDICT2594 {uname} verdict={verdict} pos_q={d05q['pos_q']}/12 median_q={d05q['median_q_log']:+.4f} "
        f"worst={d05q['worst_q']}:{d05q['worst_log']:+.4f} worst_share_neg={d05q['worst_share_neg']:.4f} "
        f"sum2426={d05q['sum_log_2426']:+.4f} sum_ex_worst={d05q['sum_ex_worst']:+.4f} "
        f"mean_w4days_q_2123={mean_d_2123:.4f} mean_w4days_q_2426={mean_d_2426:.4f} exhaustion={exhaustion} "
        f"(pre-registered criteria, diagnostic only, formal_pass=0)")
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond))); log(f"CHECK {uname} {name}={'OK' if cond else 'FAIL'}")
        assert cond, f"check fail {uname} {name} STOP"
    chk("quarter_count_12", len(quarterly) == 12)
    chk("inseg_plus_excluded_eq_raw_2426",
        inseg_days_2426 + sum(quarterly[k]["w4_day_at_seg_end_excluded"] for k in qkeys) == sum(days_2426_raw))
    chk("decay_sum_eq_qsum", abs(d05q["sum_log_2426"] - sum(d05q["band_shap_log_by_q"])) < 1e-9)
    chk("pos_q_count", d05q["pos_q"] == sum(1 for v in d05q["band_shap_log_by_q"] if v > 0))
    chk("signal_q_24_quarters", len(sig_q) == 24)
    log(f"CHECKS {uname} {sum(1 for _,c in checks if c)}/{len(checks)} OK")

    # ---- 2600: 2026Q2逐事件归因(偶主体, 奇对照; 先assert2594基线) ----
    EXP_Q2 = {"even": dict(shap_log={"0.0025": -0.1552, "0.005": -0.1568, "0.01": -0.1602},
                            bandA_log05=-0.1572, bandB_log05=-0.1565, days=9, signals=11, excl=1,
                            cands=dict(limitup_pool=311, lu_band=15, lu_other_noband=95, w4=11)),
              "odd": dict(shap_log={"0.005": 0.0716}, bandA_log05=0.0282, bandB_log05=0.1151,
                          days=6, signals=9, excl=0,
                          cands=dict(limitup_pool=233, lu_band=14, lu_other_noband=71, w4=9))}
    q2 = quarterly["2026Q2"]; exp2 = EXP_Q2[uname]
    for cs_, v_ in exp2["shap_log"].items():
        assert round(q2["band"][cs_]["band_shap_log"], 4) == v_, f"2594 Q2 shap {uname} {cs_} STOP"
    assert round(q2["band"]["0.005"]["bandA_log"], 4) == exp2["bandA_log05"], "2594 Q2 A STOP"
    assert round(q2["band"]["0.005"]["bandB_log"], 4) == exp2["bandB_log05"], "2594 Q2 B STOP"
    assert q2["w4_days_in_seg"] == exp2["days"] and q2["w4_signals_in_seg"] == exp2["signals"] \
        and q2["w4_day_at_seg_end_excluded"] == exp2["excl"], "2594 Q2 funnel STOP"
    for n_, v_ in exp2["cands"].items():
        assert q2["pool_cands_on_w4days"][n_] == v_, f"2594 Q2 cands {n_} STOP"
    log(f"REPRO2594_Q2 {uname} shap_log05={q2['band']['0.005']['band_shap_log']:+.4f} "
        f"A05={q2['band']['0.005']['bandA_log']:+.4f} B05={q2['band']['0.005']['bandB_log']:+.4f} "
        f"days_inseg={q2['w4_days_in_seg']} signals={q2['w4_signals_in_seg']} excl={q2['w4_day_at_seg_end_excluded']} OK")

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
                    factor=float(factor), log_factor=float(np.log(factor)),
                    exit_date=days[x], defer=int(x-(en+1)), realized=bool(x <= b_q),
                    open_ratio=float(O[en, i]/Cf[en-1, i]), rp60=float(rp60[en-1, i]),
                    prev_close=float(Cf[en-1, i]))

    def additive_quarter(qkey, cost):
        idx_q = [i for i in range(s0, e0+1) if q_of(i) == (int(qkey[:4]), int(qkey[-1]))]
        a_q, b_q = idx_q[0], idx_q[-1]
        ens = sorted(en for en in sig if a_q <= en < b_q)
        events = []
        for en in ens:
            armst = {}
            for name, sp in pools.items():
                recs_all = [cand_rec(en, i, b_q, cost) for i in sp.get(en, [])]
                recs = [z for z in recs_all if z is not None]
                rs = np.array([z["r"] for z in recs]) if recs else np.array([])
                armst[name] = dict(n_pool=int(len(sp.get(en, []))), n_valid=len(recs),
                    mean_log=float(np.mean([z["log_factor"] if z else 0.0 for z in recs_all])) if recs_all else 0.0,
                    mean_r=float(rs.mean()) if len(rs) else None,
                    med_r=float(np.median(rs)) if len(rs) else None,
                    frac_pos_r=float(np.mean(rs > 0)) if len(rs) else None,
                    cands=recs if name in ("w4", "lu_band") else [])
            a_day = armst["lu_band"]["mean_log"] - armst["limitup_pool"]["mean_log"]
            b_day = armst["w4"]["mean_log"] - armst["lu_other_noband"]["mean_log"]
            events.append(dict(date=days[en], en=int(en), arms=armst,
                               bandA_day=float(a_day), bandB_day=float(b_day),
                               shap_day=float((a_day+b_day)/2)))
        sh = np.array([z["shap_day"] for z in events])
        neg = sh[sh < 0]; order = np.argsort(sh)
        summ = dict(qkey=qkey, cost=cost, n_events=len(events),
                    sum_shap=float(sh.sum()), sum_A=float(sum(z["bandA_day"] for z in events)),
                    sum_B=float(sum(z["bandB_day"] for z in events)),
                    neg_sum=float(neg.sum()) if len(neg) else 0.0,
                    neg_ev=int((sh < 0).sum()), pos_ev=int((sh > 0).sum()),
                    top1_date=events[order[0]]["date"] if len(events) else None,
                    top1_day=float(sh[order[0]]) if len(events) else 0.0,
                    top2_day=float(sh[order[1]]) if len(events) > 1 else 0.0,
                    top1_share_neg=float(abs(sh[order[0]])/abs(neg.sum())) if len(neg) and neg.sum() != 0 else 0.0,
                    top2_share_neg=float(abs(sh[order[0]]+sh[order[1]])/abs(neg.sum())) if len(neg) and len(events) > 1 and neg.sum() != 0 else 0.0,
                    ex_top1=float(sh.sum()-sh[order[0]]) if len(events) else 0.0,
                    ex_top2=float(sh.sum()-sh[order[0]]-sh[order[1]]) if len(events) > 1 else float(sh.sum()),
                    mean_day=float(sh.mean()) if len(events) else 0.0,
                    median_day=float(np.median(sh)) if len(events) else 0.0)
        return a_q, b_q, ens, events, summ

    event2600 = {"quarters": {}, "loeo": {}, "verdict2600": None}
    for qkey in ("2026Q1", "2026Q2", "2026Q3"):
        event2600["quarters"][qkey] = {}
        for cost in COSTS:
            a_q, b_q, ens, events, summ = additive_quarter(qkey, cost)
            med_shap = quarterly[qkey]["band"][str(cost)]["band_shap_log"]
            summ["median_shap_log_2594"] = float(med_shap)
            summ["additive_minus_median"] = float(summ["sum_shap"] - med_shap)
            event2600["quarters"][qkey][str(cost)] = dict(summary=summ, events=events)
            log(f"ADDQ {uname} {qkey} cost={cost} n_ev={summ['n_events']} sum_shap={summ['sum_shap']:+.4f} "
                f"sum_A={summ['sum_A']:+.4f} sum_B={summ['sum_B']:+.4f} median_shap2594={med_shap:+.4f} "
                f"gap={summ['additive_minus_median']:+.4f} neg_ev={summ['neg_ev']} pos_ev={summ['pos_ev']} "
                f"neg_sum={summ['neg_sum']:+.4f} top1={summ['top1_date']}:{summ['top1_day']:+.4f} "
                f"top1_share_neg={summ['top1_share_neg']:.4f} top2_share_neg={summ['top2_share_neg']:.4f} "
                f"ex_top1={summ['ex_top1']:+.4f} ex_top2={summ['ex_top2']:+.4f} "
                f"mean_day={summ['mean_day']:+.4f} median_day={summ['median_day']:+.4f}")
    # 2026Q2逐事件明细(@0.5%)
    ev05 = event2600["quarters"]["2026Q2"]["0.005"]["events"]
    for z in ev05:
        log(f"EVENT {uname} {z['date']} shap_day={z['shap_day']:+.4f} A_day={z['bandA_day']:+.4f} B_day={z['bandB_day']:+.4f} "
            + " ".join(f"{n}:n={z['arms'][n]['n_pool']} mean_r={z['arms'][n]['mean_r']:+.4f} med_r={z['arms'][n]['med_r']:+.4f} pos={z['arms'][n]['frac_pos_r']:.3f}"
                       for n in ("randmain_2574", "limitup_pool", "lu_band", "lu_other_noband", "w4")))
        for c in z["arms"]["w4"]["cands"]:
            log(f"EVENT_W4CAND {uname} {z['date']} code={c['code']} open_ratio={c['open_ratio']:.4f} rp60={c['rp60']:.4f} "
                f"prev_close={c['prev_close']:.4f} r={c['r']:+.4f} exit={c['exit_date']} defer={c['defer']} f={c['f']:.4f} div={c['div_frac']:+.4f}")
        for c in z["arms"]["lu_band"]["cands"]:
            log(f"EVENT_BANDCAND {uname} {z['date']} code={c['code']} open_ratio={c['open_ratio']:.4f} rp60={c['rp60']:.4f} "
                f"prev_close={c['prev_close']:.4f} r={c['r']:+.4f} exit={c['exit_date']} defer={c['defer']} f={c['f']:.4f}")
    ranked = sorted(ev05, key=lambda z: z["shap_day"])
    log(f"EVENT_RANK {uname} 2026Q2 by shap_day asc: " + ",".join(f"{z['date']}:{z['shap_day']:+.4f}" for z in ranked))
    # 信号构成汇总(@0.5%候选层)
    for name in ("limitup_pool", "lu_band", "lu_other_noband", "w4"):
        allr = []
        a_q = [i for i in range(s0, e0+1) if q_of(i) == (2026, 2)][0]
        b_q = [i for i in range(s0, e0+1) if q_of(i) == (2026, 2)][-1]
        for en in sorted(en for en in sig if a_q <= en < b_q):
            for i in pools[name].get(en, []):
                rc = cand_rec(en, i, b_q, 0.005)
                if rc: allr.append(rc)
        rs = np.array([z["r"] for z in allr])
        log(f"COMPOSITION {uname} 2026Q2 {name} cands={len(allr)} mean_r={rs.mean():+.4f} med_r={np.median(rs):+.4f} "
            f"frac_pos={np.mean(rs > 0):.4f} min_r={rs.min():+.4f} max_r={rs.max():+.4f} "
            f"defer_gt0={sum(1 for z in allr if z['defer'] > 0)} open_ratio_mean={np.mean([z['open_ratio'] for z in allr]):.4f}")
        event2600.setdefault("composition05", {})[name] = dict(
            cands=len(allr), mean_r=float(rs.mean()), med_r=float(np.median(rs)),
            frac_pos=float(np.mean(rs > 0)), min_r=float(rs.min()), max_r=float(rs.max()),
            defer_gt0=int(sum(1 for z in allr if z["defer"] > 0)))
    # 30种子实际入场频次(w4/lu_band@0.5%)
    for name in ("w4", "lu_band"):
        sp_q = {en: v for en, v in pools[name].items() if a_q <= en < b_q}
        runs = run_w4_segment(sp_q, a_q, b_q, cost=0.005, seeds=range(30), div_factor=0.8)
        taken_ct = {}
        for r_ in runs:
            for z in r_["trades"]: taken_ct[days[z["en"]]] = taken_ct.get(days[z["en"]], 0) + 1
        log(f"TAKEN {uname} 2026Q2 {name}@0.5 trades_med={float(np.median([len(r_['trades']) for r_ in runs])):.0f} "
            f"per_event_taken_of30=" + ",".join(f"{z['date']}:{taken_ct.get(z['date'], 0)}" for z in ev05))
        event2600.setdefault("taken05", {})[name] = taken_ct
    # LOEO中位交叉核对(三档)
    for cost in COSTS:
        full = q2["band"][str(cost)]["band_shap_log"]
        fullA = q2["band"][str(cost)]["bandA_log"]; fullB = q2["band"][str(cost)]["bandB_log"]
        loeo = []
        for en in sorted(en for en in sig if a_q <= en < b_q):
            meds = {}
            for name in ("limitup_pool", "lu_band", "lu_other_noband", "w4"):
                sp_ex = {e2: v for e2, v in pools[name].items() if a_q <= e2 < b_q and e2 != en}
                runs = run_w4_segment(sp_ex, a_q, b_q, cost=cost, seeds=range(30), div_factor=0.8)
                meds[name] = float(np.median([r_["terminal"] for r_ in runs]))
            la = float(np.log(meds["lu_band"]/meds["limitup_pool"]))
            lb = float(np.log(meds["w4"]/meds["lu_other_noband"]))
            loeo.append(dict(date=days[en], med=meds, bandA_log=la, bandB_log=lb,
                             shap_log=(la+lb)/2, contrib=float(full-(la+lb)/2),
                             contribA=float(fullA-la), contribB=float(fullB-lb)))
            log(f"LOEO {uname} 2026Q2 cost={cost} ex={days[en]} shap_log_ex={((la+lb)/2):+.4f} "
                f"A_ex={la:+.4f} B_ex={lb:+.4f} contrib={full-(la+lb)/2:+.4f} "
                f"contribA={fullA-la:+.4f} contribB={fullB-lb:+.4f} full_shap={full:+.4f}")
        # 删top1/top2(按可加日贡献最负, 同成本排序)
        ev_c = event2600["quarters"]["2026Q2"][str(cost)]["events"]
        top_dates = [z["date"] for z in sorted(ev_c, key=lambda z: z["shap_day"])[:2]]
        ex_top = {}
        for k in (1, 2):
            drop = set(top_dates[:k]); meds = {}
            for name in ("limitup_pool", "lu_band", "lu_other_noband", "w4"):
                sp_ex = {e2: v for e2, v in pools[name].items()
                         if a_q <= e2 < b_q and days[e2] not in drop}
                runs = run_w4_segment(sp_ex, a_q, b_q, cost=cost, seeds=range(30), div_factor=0.8)
                meds[name] = float(np.median([r_["terminal"] for r_ in runs]))
            la = float(np.log(meds["lu_band"]/meds["limitup_pool"]))
            lb = float(np.log(meds["w4"]/meds["lu_other_noband"]))
            ex_top[f"ex_top{k}"] = dict(drop=sorted(drop), bandA_log=la, bandB_log=lb, shap_log=(la+lb)/2)
            log(f"LOEO_EXTOP {uname} 2026Q2 cost={cost} ex_top{k} drop={','.join(sorted(drop))} "
                f"shap_log={((la+lb)/2):+.4f} A={la:+.4f} B={lb:+.4f}")
        event2600["loeo"][str(cost)] = dict(full_shap_log=float(full), events=loeo, ex_top=ex_top,
                                            top_dates_by_additive=top_dates)
    # 判据(@0.5%可加)
    sm = event2600["quarters"]["2026Q2"]["0.005"]["summary"]
    if sm["top1_share_neg"] >= 0.5 and sm["ex_top1"] >= 0:
        verdict2600 = "single_event_dominant"
    elif sm["top2_share_neg"] >= 0.5 and sm["ex_top2"] >= 0:
        verdict2600 = "two_event_dominant"
    elif sm["ex_top2"] < 0 and sm["neg_ev"] >= 5:
        verdict2600 = "broad_quarter_failure"
    else:
        verdict2600 = "mixed_concentrated_or_thin"
    event2600["verdict2600"] = verdict2600
    log(f"VERDICT2600 {uname} verdict={verdict2600} n_ev={sm['n_events']} sum_shap={sm['sum_shap']:+.4f} "
        f"median_shap2594={sm['median_shap_log_2594']:+.4f} neg_ev={sm['neg_ev']} pos_ev={sm['pos_ev']} "
        f"neg_sum={sm['neg_sum']:+.4f} top1={sm['top1_date']}:{sm['top1_day']:+.4f} top1_share_neg={sm['top1_share_neg']:.4f} "
        f"top2_share_neg={sm['top2_share_neg']:.4f} ex_top1={sm['ex_top1']:+.4f} ex_top2={sm['ex_top2']:+.4f} "
        f"loeo_ex_top1_shap05={event2600['loeo']['0.005']['ex_top']['ex_top1']['shap_log']:+.4f} "
        f"loeo_ex_top2_shap05={event2600['loeo']['0.005']['ex_top']['ex_top2']['shap_log']:+.4f} "
        f"(pre-registered criteria, diagnostic only, formal_pass=0)")
    chk("event_count_q2", sm["n_events"] == exp2["days"])
    chk("additive_sum_eq_events", abs(sm["sum_shap"] - sum(z["shap_day"] for z in ev05)) < 1e-9)
    chk("top_shares_in_01", 0 <= sm["top1_share_neg"] <= 1 and 0 <= sm["top2_share_neg"] <= 1)
    chk("loeo_events_eq_n", len(event2600["loeo"]["0.005"]["events"]) == exp2["days"])
    log(f"CHECKS2600 {uname} OK")

    for name in arms:
        arms[name].pop("_med_curve", None); arms[name].pop("_wk", None)
    results["universes"][uname] = dict(
        univ_main=int((main & pm).sum()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        eqw_terminal=float(EQW[uname][-1]), arms=arms, increments=incs, decomposition=decomp, contrast_wk_t=wkc,
        signal_by_quarter=sig_q, quarterly=quarterly, decay=decay, verdict2594=verdict, event2600=event2600, signal_summary=dict(mean_w4days_q_2123=mean_d_2123, mean_w4days_q_2426=mean_d_2426, exhaustion=exhaustion, inseg_w4days_2426=inseg_days_2426), medcurve_band_log=medcurve_band_log)

log("NOTE 2600 diagnostic only: even 2026Q2 per-event attribution, pre-registered single-event vs broad-quarter criteria, no threshold scan, no split change, no event picking, formal_pass=0, no pass candidate; execution/real slippage/rolling OOS 未核实")
log("NOTE 2584-engine diagnostic only: five-arm fixed-entry-day decomposition, both orderings + Shapley, "
    "no threshold scan, no five-line verdict, no pass candidate, formal_pass=0; "
    "execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
