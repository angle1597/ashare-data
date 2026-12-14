#!/usr/bin/env python3
"""2477 确定性合并(2462)奇偶周收益分位/最差10周/周VaR与等权对照, 只描述尾部。

事前写定(不调权重/不换分半/不扫阈值/不改规则/不选成本):
- 复用2462曲线生成口径: 确定性冷门袖(2406 amt升序单路径)+W4袖(seed k=0..29)
  50/50日再平衡合并, 代码末位奇/偶半宇宙, 成本0.25%/0.5%/1%三档全报。
  本项不复跑随机冷门/随机合并对照(2462已报, P2表引用并标源)。
- 周收益: 同2462 ISO年-周分组(nweeks=303), 周收益=周末净值/上周末净值-1
  (首周除以1.0)。每条合并曲线(30条/半/档)先在303周上算分位
  q01/q05/q10/q25/q50/q75/q90/q95/q99(numpy percentile线性插值)、
  mean/sd(ddof=1)/负周占比/min/max, 再跨30种子取中位(p10/p90入json)。
- 周VaR(历史法, 只描述): VaR95=-q05, VaR99=-q01, ES95=-mean(周收益<=q05),
  ES99=-mean(周收益<=q01); 跨种子中位。非参数模型、不外推未来尾部。
- 最差10周: 用2462中位种子曲线(0.5%终值argsort第15位, 奇seed12/偶seed4,
  assert)列最差10个ISO周及同周等权收益, 并给同种子同周0.25%/1%收益;
  等权另列自身最差10周。等权=同半宇宙main&traded&~bad日均Rc复利未扣成本。
- 基线assert: 合并终值中位/p10/p90、回撤中位、两段、逐年、周t(vs0/vs等权)、
  确定性冷门终值、等权终值/回撤、漏斗计数, 与2462 results.json逐数一致
  (容差1e-9, 常数嵌入EXPECTED_2462); 周收益复利=终值assert。
- 只描述尾部: 不作过线宣称、不升级, 正式过线=0; 日再平衡本身成本未计、
  持仓/T+1/整手可执行性未核实(同2462注记); 滚动样本外未核实。
  纸面回测不动真钱、不下单。试验数见TRIALS行。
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
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权(全/半)+大盘门(全市场原定义)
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

# ---------- 冷门 ----------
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

def run_cold(cands_, a, b, K=8, Hd=10, nsim=30, mode="random"):
    """2394/2404引擎: 入场a<=t<b先开盘后收盘退出, 曲线a..b, 段末到期强制/未到期估值。"""
    if mode == "det": nsim = 1
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
        for t in range(a, b+1):
            if t < b and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if cl:
                        if mode == "det":
                            cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                        else:
                            rng = np.random.default_rng((k, t)); rng.shuffle(cl)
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
        curves.append(eq); stats_l.append(dict(ntr=ntr, nent=nent))
    return np.array(curves), stats_l

# ---------- W4 ----------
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
    """入场a<=en<b, en+1收盘卖顺延; 退出>b则段末b收盘估值不扣成本(2404段末口径)。
    全期a=s0时en=s0无信号(信号需t=s0-1且原格en>=s0+1, sig已按en>=s0生成但
    en=s0对应t=2020-12-31, 与2429 en>=s0+1差一日; 见下方全期调用用a=s0且
    sig_full过滤en>s0以复现2429, 逐年段允许en=a)。"""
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
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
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
def merge_daily(a_cur, b_cur):
    return np.cumprod(1+0.5*daily_ret(a_cur)+0.5*daily_ret(b_cur), axis=1)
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

EXPECTED_2462 = {'even': {'cand_stockdays': 3954,
          'cold_det_trades': 495,
          'det_cold': {'0.0025': 2.6086113640124036, '0.005': 2.268378750751283, '0.01': 1.7178785336878692},
          'elig_stockdays': 1913930,
          'eqw_mdd': -0.3087740132979018,
          'eqw_terminal': 1.3690991797629442,
          'median_seed': 4,
          'merged': {'0.0025': {'mdd_med': -0.18690777466980152,
                                'mdd_worst': -0.20829971517842827,
                                'med': 2.432528132877777,
                                'p10': 2.2756528448774542,
                                'p90': 2.5681783332427757,
                                'rand_inc': 1.3406909255074124,
                                'rand_med': 1.0918372073703644,
                                'segs': [1.6714856470566453, 1.45829786636362],
                                'wk_t_vs0_med': 2.9269197764087247,
                                'wk_t_vsEQW_med': 1.0145207069204822,
                                'wk_t_vsRAND_med': 1.9940150211392196,
                                'yrs': [1.1821766333463408,
                                        1.3539992163607066,
                                        1.0649204427050278,
                                        1.0316276203597639,
                                        1.4248939552055402,
                                        0.9862864297757566]},
                     '0.005': {'mdd_med': -0.19870638486701186,
                               'mdd_worst': -0.21962997804183726,
                               'med': 2.0583135310596212,
                               'p10': 1.9255535032048035,
                               'p90': 2.1724751550777928,
                               'rand_inc': 1.1786675622940637,
                               'rand_med': 0.8796459687655575,
                               'segs': [1.5509020374854303, 1.3292394488633086],
                               'wk_t_vs0_med': 2.417652831959469,
                               'wk_t_vsEQW_med': 0.6757734579530952,
                               'wk_t_vsRAND_med': 2.124293525881353,
                               'yrs': [1.1570831769819088,
                                       1.3038214835897164,
                                       1.0484394106236286,
                                       1.0034595764194598,
                                       1.3904842289897248,
                                       0.9477670003062146]},
                     '0.01': {'mdd_med': -0.2217516144616295,
                              'mdd_worst': -0.24905461368967374,
                              'med': 1.4744679736219604,
                              'p10': 1.3793403263515216,
                              'p90': 1.5557351301150433,
                              'rand_inc': 0.9039828349610609,
                              'rand_med': 0.5704851386608994,
                              'segs': [1.3351154010745907, 1.1049977674497695],
                              'wk_t_vs0_med': 1.3779391936952474,
                              'wk_t_vsEQW_med': -0.002816229089775018,
                              'wk_t_vsRAND_med': 2.3840644421567387,
                              'yrs': [1.1084393578142582,
                                      1.2088727533263381,
                                      1.0162976048689658,
                                      0.9496419386897275,
                                      1.324445132154508,
                                      0.876518567448362]}},
          'univ_main': 1685,
          'w4_signal_days': 103,
          'w4_signals': 123,
          'w4_trades_med': 85.0},
 'odd': {'cand_stockdays': 4368,
         'cold_det_trades': 512,
         'det_cold': {'0.0025': 2.221229319986781, '0.005': 1.8854126090820995, '0.01': 1.3621522183226502},
         'elig_stockdays': 1999421,
         'eqw_mdd': -0.3073145071078266,
         'eqw_terminal': 1.356923004127725,
         'median_seed': 12,
         'merged': {'0.0025': {'mdd_med': -0.1385207623552171,
                               'mdd_worst': -0.16535474368368974,
                               'med': 2.5946667264998853,
                               'p10': 2.3820400107162443,
                               'p90': 2.809059328567402,
                               'rand_inc': 1.6372036002073118,
                               'rand_med': 0.9574631262925735,
                               'segs': [1.6956617391090747, 1.5124827020906575],
                               'wk_t_vs0_med': 2.6939397456141356,
                               'wk_t_vsEQW_med': 1.2065141596841977,
                               'wk_t_vsRAND_med': 2.4045372679396735,
                               'yrs': [1.158831089664172,
                                       1.2307747488269132,
                                       1.226649778477204,
                                       1.1048537815899326,
                                       1.2639482177475203,
                                       1.0981651928043323]},
                    '0.005': {'mdd_med': -0.14635551273457265,
                              'mdd_worst': -0.17186336106685962,
                              'med': 2.1381126472698195,
                              'p10': 1.9626608740704226,
                              'p90': 2.315386681835547,
                              'rand_inc': 1.3728672336676335,
                              'rand_med': 0.765245413602186,
                              'segs': [1.553622127271503, 1.360402072149553],
                              'wk_t_vs0_med': 2.1977599798156193,
                              'wk_t_vsEQW_med': 0.8117669535957829,
                              'wk_t_vsRAND_med': 2.478964882153943,
                              'yrs': [1.1315215516479924,
                                      1.1782869235385791,
                                      1.2027043879867274,
                                      1.0710684813954985,
                                      1.2215640277021342,
                                      1.0541663624866051]},
                    '0.01': {'mdd_med': -0.16602107095090302,
                             'mdd_worst': -0.20032479776097634,
                             'med': 1.4534271031235093,
                             'p10': 1.3338345968711798,
                             'p90': 1.5746482878795844,
                             'rand_inc': 0.9650189417873201,
                             'rand_med': 0.48840816133618925,
                             'segs': [1.3042107718091858, 1.1017826158713007],
                             'wk_t_vs0_med': 1.1955284044109598,
                             'wk_t_vsEQW_med': 0.021940466045500616,
                             'wk_t_vsRAND_med': 2.6160176886286157,
                             'yrs': [1.0788075584274182,
                                     1.0798393864533615,
                                     1.1562921284622345,
                                     1.0069969430962207,
                                     1.14151165808455,
                                     0.9716064456176688]}},
         'univ_main': 1761,
         'w4_signal_days': 106,
         'w4_signals': 124,
         'w4_trades_med': 97.0}}

# ---------- 2482 回撤持续期描述 ----------
EPS = 1e-12
BUCKETS = ((0, 5), (6, 20), (21, 60), (61, 120), (121, 10**9))
BUCKET_NAMES = ("le5", "6_20", "21_60", "61_120", "gt120")
DD_THRESH = (0.05, 0.10, 0.15)

def _date_of(ext_idx):
    return "期初" if ext_idx == 0 else dts[ext_idx - 1]

def dd_episodes(curve):
    """curve: (ndays,) 日净值 -> 回撤段列表(ext=[1.0]+curve)。"""
    ext = np.concatenate([[1.0], np.asarray(curve, float)])
    n = len(ext); eps = []
    peak_idx, peak_val, i = 0, ext[0], 1
    while i < n:
        if ext[i] >= peak_val * (1 - EPS):
            if ext[i] > peak_val: peak_val = ext[i]
            peak_idx = i; i += 1; continue
        trough_idx, trough_val, j = i, ext[i], i
        while j < n and ext[j] < peak_val * (1 - EPS):
            if ext[j] < trough_val: trough_idx, trough_val = j, ext[j]
            j += 1
        rec = j < n
        eps.append(dict(
            peak_idx=int(peak_idx), peak_date=_date_of(peak_idx), peak_val=float(peak_val),
            trough_idx=int(trough_idx), trough_date=_date_of(trough_idx),
            recovery_idx=int(j) if rec else None,
            recovery_date=_date_of(j) if rec else None,
            recovered=bool(rec), censored=bool(not rec),
            underwater_days=int(j - peak_idx - 1) if rec else int(n - 1 - peak_idx),
            peak_to_trough=int(trough_idx - peak_idx),
            trough_to_recovery=int(j - trough_idx) if rec else None,
            peak_to_recovery=int(j - peak_idx) if rec else None,
            depth=float(trough_val / peak_val - 1)))
        if not rec: break
        peak_val = max(peak_val, ext[j]); i = j
    return eps

def dd_stats(curves):
    """curves: (ncurve, ndays) -> 每曲线回撤持续期统计 dict of arrays + 段列表。"""
    curves = np.atleast_2d(curves); nd = curves.shape[1]
    keys = ["n_ep", "n_rec", "censored", "uw_days", "uw_share",
            "uw_med_rec", "uw_mean_rec", "uw_p90_rec", "uw_max_all",
            "p2r_med", "p2r_max", "t2r_med", "t2r_max", "p2t_med_longest",
            "deepest_depth", "longest_depth", "end_dd", "days_since_peak_end",
            "underwater_at_end"] + [f"bucket_{b}" for b in BUCKET_NAMES] \
           + [f"dd_le_{int(t*100)}_share" for t in DD_THRESH]
    out = {k: [] for k in keys}; all_eps = []
    for cur in curves:
        eps = dd_episodes(cur); all_eps.append(eps)
        ext = np.concatenate([[1.0], cur])
        dd = ext[1:] / np.maximum.accumulate(ext)[1:] - 1
        mdd = float(dd.min())
        rec_eps = [e for e in eps if e["recovered"]]
        uw = np.array([e["underwater_days"] for e in eps], float)
        uw_rec = np.array([e["underwater_days"] for e in rec_eps], float)
        assert int(uw.sum()) + int((dd >= -EPS).sum()) == nd, "uw+atpeak != ndays STOP"
        assert abs(min(e["depth"] for e in eps) - mdd) < 1e-12, "deepest != mdd STOP"
        longest = max(eps, key=lambda e: e["underwater_days"])
        peak_end = int(np.max(np.where(ext >= np.maximum.accumulate(ext)[-1] * (1 - EPS))[0]))
        vals = dict(
            n_ep=len(eps), n_rec=len(rec_eps), censored=int(any(e["censored"] for e in eps)),
            uw_days=int(uw.sum()), uw_share=float(uw.sum() / nd),
            uw_med_rec=float(np.median(uw_rec)) if len(uw_rec) else np.nan,
            uw_mean_rec=float(uw_rec.mean()) if len(uw_rec) else np.nan,
            uw_p90_rec=float(np.percentile(uw_rec, 90)) if len(uw_rec) else np.nan,
            uw_max_all=float(uw.max()),
            p2r_med=float(np.median([e["peak_to_recovery"] for e in rec_eps])) if rec_eps else np.nan,
            p2r_max=float(max(e["peak_to_recovery"] for e in rec_eps)) if rec_eps else np.nan,
            t2r_med=float(np.median([e["trough_to_recovery"] for e in rec_eps])) if rec_eps else np.nan,
            t2r_max=float(max(e["trough_to_recovery"] for e in rec_eps)) if rec_eps else np.nan,
            p2t_med_longest=float(longest["peak_to_trough"]),
            deepest_depth=mdd, longest_depth=float(longest["depth"]),
            end_dd=float(dd[-1]), days_since_peak_end=int(len(ext) - 1 - peak_end),
            underwater_at_end=int(dd[-1] < -EPS))
        for (lo, hi), b in zip(BUCKETS, BUCKET_NAMES):
            vals[f"bucket_{b}"] = int(((uw >= lo) & (uw <= hi)).sum())
        for t in DD_THRESH:
            vals[f"dd_le_{int(t*100)}_share"] = float((dd <= -t).mean())
        for k in keys: out[k].append(vals[k])
    return {k: np.array(v, float) for k, v in out.items()}, all_eps

def agg(ts):
    return {k: dict(med=float(np.nanmedian(v)), p10=float(np.nanpercentile(v, 10)),
                    p90=float(np.nanpercentile(v, 90))) for k, v in ts.items()}

def fmt_dd(name, uname, a):
    log(f"DD {name} {uname} n_ep={a['n_ep']['med']:.1f} n_rec={a['n_rec']['med']:.1f} "
        f"censored_med={a['censored']['med']:.0f} uw_days={a['uw_days']['med']:.1f} "
        f"uw_share={a['uw_share']['med']:.4f} uw_med_rec={a['uw_med_rec']['med']:.2f} "
        f"uw_mean_rec={a['uw_mean_rec']['med']:.2f} uw_p90_rec={a['uw_p90_rec']['med']:.2f} "
        f"uw_max_all={a['uw_max_all']['med']:.1f}(p10={a['uw_max_all']['p10']:.1f},p90={a['uw_max_all']['p90']:.1f}) "
        f"p2r_med={a['p2r_med']['med']:.2f} p2r_max={a['p2r_max']['med']:.1f} "
        f"t2r_med={a['t2r_med']['med']:.2f} t2r_max={a['t2r_max']['med']:.1f} "
        f"longest_p2t={a['p2t_med_longest']['med']:.1f} longest_depth={a['longest_depth']['med']:.4f} "
        f"deepest={a['deepest_depth']['med']:.4f} "
        f"buckets_le5/6-20/21-60/61-120/gt120="
        + "/".join(f"{a[f'bucket_{b}']['med']:.1f}" for b in BUCKET_NAMES)
        + f" dd_le5_share={a['dd_le_5_share']['med']:.4f} dd_le10_share={a['dd_le_10_share']['med']:.4f} "
        f"dd_le15_share={a['dd_le_15_share']['med']:.4f} end_dd={a['end_dd']['med']:.4f} "
        f"days_since_peak_end={a['days_since_peak_end']['med']:.1f} "
        f"underwater_at_end_med={a['underwater_at_end']['med']:.0f}")

def fmt_ep(tag, uname, e):
    log(f"{tag} {uname} peak={e['peak_date']} trough={e['trough_date']} "
        f"recovery={e['recovery_date'] if e['recovered'] else '未恢复(删失)'} "
        f"uw_days={e['underwater_days']} peak_to_trough={e['peak_to_trough']} "
        f"trough_to_recovery={e['trough_to_recovery']} peak_to_recovery={e['peak_to_recovery']} "
        f"depth={e['depth']:.4f}")

log("TRIALS odd/even: cold_det_1path + W4_30seeds x3costs -> merge_det 30curves/half/cost "
    "(2462曲线复用口径, 不复跑随机冷门/随机合并); drawdown_duration episodes/underwater/"
    "recovery x2halvesx3costs + eqw_dd x2halves + longest5/deepest median-seed/eqw; "
    "param_search=0 weight_search=0 threshold_scan=0 rule_change=0 split=code_last_digit_only")
log("NOTE 只描述回撤持续期不升级不称过线; 正式过线=0; 日再平衡成本未计/可执行性未核实; 滚动样本外未核实; 纸面不动真钱")

results = dict(task="2482 合并候选回撤持续期奇偶: 确定性合并水下时长/恢复时长分布与等权对照只描述",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main & (parity == 1)).sum()),
                          main_even=int((main & (parity == 0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0 - s0 + 1),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="odd/even cold_det 1path + W4 30seeds x3costs, merge_det 30 curves/half/cost; "
                      "drawdown duration episodes x2 halves x3 costs + eqw; longest5/deepest median-seed; "
                      "param/weight/threshold/rule search=0",
               rolling_oos="未核实（本项未做滚动样本外）", universes={})
sig_days = list(range(s0 - 1, e0 - 1))
gate_open = int(sum(1 for s in sig_days if above[s]))
for uname, par in (("odd", 1), ("even", 0)):
    exp = EXPECTED_2462[uname]; pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_curves, det_st = run_cold(cands, s0, e0, mode="det")
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    w4_trades_med = float(np.median([len(r["trades"]) for r in w4_runs[0.005]]))
    log(f"SELECTED {uname} cold_det_trades={det_st[0]['ntr']} w4_trades_med={w4_trades_med:.0f} "
        f"merged_curves=30 nweeks={len(GROUPS)}")
    assert int((main & pm).sum()) == exp["univ_main"] and elig_sd == exp["elig_stockdays"] \
        and cand_sd == exp["cand_stockdays"] and det_st[0]["ntr"] == exp["cold_det_trades"] \
        and sum(len(v) for v in sig.values()) == exp["w4_signals"] and len(sig) == exp["w4_signal_days"] \
        and w4_trades_med == exp["w4_trades_med"], f"funnel baseline mismatch {uname} STOP"
    assert abs(EQW[uname]["terminal"] - exp["eqw_terminal"]) < 1e-9 \
        and abs(EQW[uname]["mdd"] - exp["eqw_mdd"]) < 1e-9, f"eqw baseline mismatch {uname} STOP"
    w_eqw = weekly_curves(EQW[uname]["curve"])
    assert abs(np.prod(1 + w_eqw[0]) - EQW[uname]["terminal"]) < 1e-9
    eqw_dd_ts, eqw_eps = dd_stats(EQW[uname]["curve"][None, :])
    eqw_dd = agg(eqw_dd_ts)
    fmt_dd("EQW", uname, eqw_dd)
    urec = dict(univ_main=exp["univ_main"], cold_det_trades=exp["cold_det_trades"],
                w4_signals=exp["w4_signals"], w4_signal_days=exp["w4_signal_days"],
                w4_trades_med=exp["w4_trades_med"], elig_stockdays=elig_sd,
                cand_stockdays=cand_sd, gate_open_days=gate_open, signal_days=len(sig_days),
                eqw=dict(terminal=EQW[uname]["terminal"], mdd=EQW[uname]["mdd"], dd=eqw_dd),
                merged={})
    merged_by_cost, weekly_by_cost, dd_eps_by_cost = {}, {}, {}
    for i, c in enumerate(COSTS):
        dcur = det_curves[0, :, i]
        assert abs(dcur[-1] - exp["det_cold"][str(c)]) < 1e-9, f"det_cold baseline {uname} {c} STOP"
        det_tile = np.tile(dcur[None, :], (30, 1))
        merged = merge_daily(det_tile, np.array([r["curve"] for r in w4_runs[c]]))
        merged_by_cost[c] = merged
        wk = weekly_curves(merged); weekly_by_cost[c] = wk
        assert np.allclose(np.prod(1 + wk, axis=1), merged[:, -1], atol=1e-9), "weekly product STOP"
        fin = merged[:, -1]
        ext = np.hstack([np.ones((30, 1)), merged])
        mdd = (ext / np.maximum.accumulate(ext, 1) - 1).min(1)
        segs, yrs_out = seg_year_curve(merged)
        t0 = [stats.ttest_1samp(wk[k], 0).statistic for k in range(30)]
        te = [stats.ttest_rel(wk[k], w_eqw[0]).statistic for k in range(30)]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                   mdd_worst=float(mdd.min()), segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                   det_cold_terminal=float(dcur[-1]),
                   rand_med_2462=exp["merged"][str(c)]["rand_med"],
                   rand_inc_2462=exp["merged"][str(c)]["rand_inc"],
                   wk_t_vsRAND_med_2462=exp["merged"][str(c)]["wk_t_vsRAND_med"],
                   dd=None)
        e = exp["merged"][str(c)]
        for k in ("med", "p10", "p90", "mdd_med", "mdd_worst", "wk_t_vs0_med", "wk_t_vsEQW_med"):
            assert abs(rec[k] - e[k]) < 1e-9, f"baseline {uname} {c} {k} STOP"
        assert np.allclose(segs, e["segs"], atol=1e-9) and np.allclose(yrs_out, e["yrs"], atol=1e-9), \
            f"baseline segs/yrs {uname} {c} STOP"
        log(f"MERGED_DET50 {uname} cost={c} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+j}:{y:.4f}" for j, y in enumerate(yrs_out))
            + f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={EQW[uname]['terminal']:.4f} rand_med_2462={rec['rand_med_2462']:.4f} "
            f"rand_inc_2462={rec['rand_inc_2462']:+.4f} wk_t_vsRAND_med_2462={rec['wk_t_vsRAND_med_2462']:.3f}")
        dd_ts, dd_eps = dd_stats(merged); dd_eps_by_cost[c] = dd_eps
        rec["dd"] = agg(dd_ts)
        fmt_dd(f"MERGED cost={c}", uname, rec["dd"])
        urec["merged"][str(c)] = rec
    # 最长5段/最深段: 2462中位种子(0.5%终值argsort第15位) + 等权
    kmed = int(np.argsort(merged_by_cost[0.005][:, -1])[15])
    assert kmed == exp["median_seed"], f"median seed {uname} STOP"
    urec["median_seed"] = kmed
    urec["median_seed_terminal_05"] = float(merged_by_cost[0.005][kmed, -1])
    med_eps = dd_eps_by_cost[0.005][kmed]
    longest5 = sorted(med_eps, key=lambda e: -e["underwater_days"])[:5]
    deepest = min(med_eps, key=lambda e: e["depth"])
    eqw_longest5 = sorted(eqw_eps[0], key=lambda e: -e["underwater_days"])[:5]
    eqw_deepest = min(eqw_eps[0], key=lambda e: e["depth"])
    urec["longest5_median_seed_05"] = longest5
    urec["deepest_median_seed_05"] = deepest
    urec["longest5_eqw"] = eqw_longest5
    urec["deepest_eqw"] = eqw_deepest
    log(f"LONGEST5 {uname} median_seed={kmed} terminal_0.5%={urec['median_seed_terminal_05']:.4f} "
        f"n_ep={len(med_eps)} eqw_n_ep={len(eqw_eps[0])}")
    for e in longest5: fmt_ep("LONGEST5_MERGED", uname, e)
    fmt_ep("DEEPEST_MERGED", uname, deepest)
    for e in eqw_longest5: fmt_ep("LONGEST5_EQW", uname, e)
    fmt_ep("DEEPEST_EQW", uname, eqw_deepest)
    log(f"BASELINE {uname} merged_det_med_0.5%={urec['merged']['0.005']['med']:.4f} "
        f"target2462={exp['merged']['0.005']['med']:.4f} eqw={EQW[uname]['terminal']:.4f} "
        f"target2462={exp['eqw_terminal']:.4f} median_seed={kmed} target2462={exp['median_seed']} assert=PASS")
    results["universes"][uname] = urec

log("VERDICT 只描述回撤持续期: 奇偶水下/恢复时长分布与等权对照见DD/LONGEST5行; 不升级不称过线 正式过线=0")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
