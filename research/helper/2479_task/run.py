#!/usr/bin/env python3
"""2479 确定性合并成本滑点压力奇偶: 2462版(2406 amt_raw升序确定性冷门袖+W4 50/50
日再平衡) x 往返成本0.25/0.5/1% x 日再平衡摩擦0/0.025/0.05/0.1%/日, 两半终值vs等权
找共同平衡, 与2450随机版对照。

事前写定(不换分半、不扫阈值、不调权重、不试其他排序):
- 确定性合并同2462逐字: 冷门候选先过滤次日开盘可成交、剔已持仓, 按信号日s=t-1的
  amt_raw升序、并列代码字符串升序, 空槽按槽号升序依次取(单路径); W4袖rng seed k
  每信号日抽1只(k=0..29); 合并日收益=0.5*冷门+0.5*W4复利, 确定性冷门单曲线与W4
  seed k逐一配对30条合并曲线(分布仅源于W4抽样, p10带宽窄于随机版, 明标)。
- 摩擦口径同2450写定: 每交易日合并净值再乘(1-f), f in {0,0.00025,0.0005,0.001},
  1431日终值因子=(1-f)^1431; 压力假设非实测换手成本: 实际日再平衡换手比例/单边
  费率/T+1整手可执行性未核实, 明标。f=0格仅作2462基线assert。
- 随机版对照同2450/2447: 冷门随机抽seed k x W4 seed k, 同摩擦网格(2450原网格
  0.05/0.1/0.2%/日, 本项网格0.025/0.05/0.1%/日, 重叠0.05/0.1两档逐数对照),
  f=0中位与2450共同平衡点assert复现。
- 对照=各半等权终值(未扣成本, 平衡点对合并偏保守)。共同平衡点解析非扫描:
  每成本每半 f_be=1-(EQW/med_f0)^(1/1431), 共同=min(奇,偶); 另报p10/终值=1
  平衡点参照。网格事前压力档, 不挑档、不扫阈值救活。
- 分半代码末位奇/偶; 冷门分位半宇宙内重算、门above[s]全主板、W4限半宇宙。
- 报告门槛: 本项不重判五线(2462 f=0两半5/5只称合并候选带注记); 压力结果不升级
  宣称, 正式过线仍为0。滚动样本外未做, 未核实。纸面回测不动真钱不下单。
- 数据cache_full5_v2+bs_aligned_v2 sha256 assert同2462/2450; 净值2021-01-04..2026-11-30。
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
log("TRIALS odd/even: cold_det_1path + cold_randpick_30seeds (3costs parallel) + W4_30seedsx3costs "
    "+ merge_det_3costsx4friction(0/0.025/0.05/0.1%/day)x30W4seeds=24cells "
    "+ merge_randver_3costsx4frictionx30seedpairs=24cells + breakeven_analytic_2versionsx2halvesx3costs(med/p10/vs1) ; "
    "param_search=0 weight_search=0 threshold_scan=0 other_sorts=0 split_method=code_last_digit_only")
log("FRICTION_GRID f_per_day=0/0.00025/0.0005/0.001 applied_as_daily_factor_(1-f) ndays=1431 terminal_factor=(1-f)^1431 ; actual_turnover_unverified")
log("NOTE 成本滑点压力只测稳健性不重判五线不升级宣称; 2462 f=0两半5/5只称合并候选带注记; 正式过线=0; 等权未扣成本; 滚动样本外未核实")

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

def summarize(name, uname, cur, rand_cur):
    fin = cur[:, -1]; ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly_curves(cur); w_eqw = weekly_curves(EQW[uname]["curve"])[0]
    wr = weekly_curves(rand_cur); rfin = rand_cur[:, -1]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year_curve(cur)
    rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)),
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               segs=segs, yrs=yrs_out,
               wk_t_vs0_med=float(np.median(t0)),
               wk_t_vsEQW_med=float(np.median(te)),
               wk_t_vsEQW_p10=float(np.percentile(te, 10)),
               wk_t_vsEQW_p90=float(np.percentile(te, 90)),
               eqw_terminal=EQW[uname]["terminal"],
               diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
               ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
               rand_med=float(np.median(rfin)), rand_p10=float(np.percentile(rfin, 10)),
               rand_p90=float(np.percentile(rfin, 90)),
               rand_inc=float(np.median(fin)-np.median(rfin)),
               wk_t_vsRAND_med=float(np.median(tr)),
               wk_t_vsRAND_p10=float(np.percentile(tr, 10)),
               wk_t_vsRAND_p90=float(np.percentile(tr, 90)))
    log(f"{name} {uname} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
        f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
        f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
        f"ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} rand_med={rec['rand_med']:.4f} "
        f"rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
        f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} "
        f"wk_t_vsRAND_p10={rec['wk_t_vsRAND_p10']:.3f} wk_t_vsRAND_p90={rec['wk_t_vsRAND_p90']:.3f}")
    return rec

def boot_weekly(cur05):
    terms = cur05[:, -1]
    k = int(np.argsort(terms)[len(terms)//2])
    wk = weekly_curves(cur05[k:k+1])[0]
    assert abs(np.prod(1+wk) - terms[k]) < 1e-9, "weekly product != terminal STOP"
    rng = np.random.default_rng(20261211)
    idx = rng.integers(0, len(wk), size=(500, len(wk)))
    boot = np.prod(1+wk[idx], axis=1)
    return dict(median_seed_pair=k, median_seed_terminal=float(terms[k]),
                nweeks=len(wk), boot_p10=float(np.percentile(boot, 10)),
                boot_med=float(np.median(boot)), boot_p90=float(np.percentile(boot, 90)))


# ---------- 2479 主体: 奇/偶 确定性合并+随机版对照 x 成本 x 日摩擦 ----------
FRICS = (0.0, 0.00025, 0.0005, 0.001)
ND = e0 - s0 + 1
results = dict(task="2479 确定性合并(2462版)成本滑点压力奇偶 0.25/0.5/1%成本+日再平衡摩擦0.025/0.05/0.1%/日 vs等权共同平衡 与2450随机版对照",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=ND),
               costs=list(COSTS), frictions_per_day=list(FRICS), nweeks=len(GROUPS),
               friction_definition="each trading day merged NAV *= (1-f); terminal factor (1-f)^1431; stress assumption, actual turnover unverified",
               trials="odd/even cold_det 1path + cold_randpick 30seeds (3costs parallel), W4 30seeds x3costs, "
                      "merge_det 3costs x4friction x30 W4 seeds=24cells, merge_randver 3costs x4friction x30 seedpairs=24cells, "
                      "analytic breakeven 2versions x2halves x3costs (med/p10/vs1); param/weight/threshold/other-sort search=0",
               rolling_oos="未核实（本项未做滚动样本外）",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u in ("odd", "even")},
               universes={}, common_breakeven={})
sig_days = list(range(s0-1, e0-1)); gate_open = int(sum(1 for s in sig_days if above[s]))
# 基线: 2462确定性合并f=0中位 / 2450随机版合并f=0中位 / 2406确定性冷门终值@0.5% / 等权
TARGET_DET = {("odd",0.0025):2.5947,("odd",0.005):2.1381,("odd",0.01):1.4534,
              ("even",0.0025):2.4325,("even",0.005):2.0583,("even",0.01):1.4745}
TARGET_RAND = {("odd",0.0025):2.4509,("odd",0.005):2.0258,("odd",0.01):1.3785,
               ("even",0.0025):2.3380,("even",0.005):1.9664,("even",0.01):1.3916}
TARGET_DETCOLD05 = {"odd":1.8854, "even":2.2684}
TARGET_EQW = {"odd":1.3569, "even":1.3691}
TARGET_COMMON2450_PCT = {0.0025:0.0374, 0.005:0.0253, 0.01:0.0011}  # 2450随机版共同平衡点%/日

def cell_rec(uname, cur, f, w_eqw):
    fin = cur[:, -1]; ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly_curves(cur)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year_curve(cur)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()), segs=segs, yrs=yrs_out,
                wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                wk_t_vsEQW_p10=float(np.percentile(te, 10)), wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                eqw_terminal=EQW[uname]["terminal"], diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                terminal_friction_factor=float((1-f)**ND), above_eqw=bool(np.median(fin) > EQW[uname]["terminal"]))

def log_cell(tag, uname, c, f, rec):
    log(f"CELL_{tag} {uname} cost={c} f_per_day={f} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(rec['yrs'])) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
        f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
        f"fric_factor={rec['terminal_friction_factor']:.4f} above_eqw={rec['above_eqw']}")

for uname, par in [("odd", 1), ("even", 0)]:
    pm = pmask(par); elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_curves, det_st = run_cold(cands, s0, e0, mode="det")
    cold_curves, cold_st = run_cold(cands, s0, e0, nsim=30)
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    log(f"SELECTED {uname} cold_det_trades={det_st[0]['ntr']} "
        f"cold_randpick_trades_med={np.median([x['ntr'] for x in cold_st]):.0f} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} "
        f"eqw_terminal={EQW[uname]['terminal']:.4f} eqw_mdd={EQW[uname]['mdd']:.4f}")
    assert round(EQW[uname]["terminal"], 4) == TARGET_EQW[uname], "EQW baseline mismatch STOP"
    detcold05 = float(det_curves[0, -1, 1])
    log(f"BASELINE {uname} det_cold_0.5%={detcold05:.4f} target2406={TARGET_DETCOLD05[uname]}")
    assert round(detcold05, 4) == TARGET_DETCOLD05[uname], "det cold baseline mismatch STOP"
    urec = dict(univ_main=int((main&pm).sum()), cold_det_trades=int(det_st[0]["ntr"]),
                cold_randpick_trades_med=float(np.median([x["ntr"] for x in cold_st])),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                cells_det={}, cells_randver={}, breakeven_det={}, breakeven_randver={})
    w_eqw = weekly_curves(EQW[uname]["curve"])[0]
    for ci, c in enumerate(COSTS):
        w4_by = np.array([r["curve"] for r in w4_runs[c]])
        merged_det = merge_daily(np.tile(det_curves[0, :, ci][None, :], (30, 1)), w4_by)
        merged_rand = merge_daily(cold_curves[:, :, ci], w4_by)
        for tag, merged, target, cells_key, be_key in (
                ("DET", merged_det, TARGET_DET, "cells_det", "breakeven_det"),
                ("RANDVER", merged_rand, TARGET_RAND, "cells_randver", "breakeven_randver")):
            med0 = float(np.median(merged[:, -1])); p100 = float(np.percentile(merged[:, -1], 10))
            src = "2462" if tag == "DET" else "2450"
            log(f"BASELINE {uname} {tag} cost={c} merged_med_f0={med0:.4f} target{src}={target[(uname,c)]} p10_f0={p100:.4f}")
            assert round(med0, 4) == target[(uname, c)], f"{tag} merged baseline mismatch STOP"
            for f in FRICS:
                cur = merged * ((1-f)**np.arange(1, ND+1))[None, :]
                rec = cell_rec(uname, cur, f, w_eqw)
                urec[cells_key][f"cost{c}_f{f}"] = rec
                log_cell(tag, uname, c, f, rec)
            eq = EQW[uname]["terminal"]
            be = dict(f_be_med_vs_eqw=float(1-(eq/med0)**(1/ND)), f_be_p10_vs_eqw=float(1-(eq/p100)**(1/ND)),
                      f_be_med_vs_1=float(1-(1.0/med0)**(1/ND)), med_f0=med0, p10_f0=p100, eqw=eq)
            be["f_be_med_pct_per_day"] = be["f_be_med_vs_eqw"]*100
            be["f_be_med_bp_per_day"] = be["f_be_med_vs_eqw"]*10000
            be["drag_250d_at_be_pct"] = float((1-(1-be["f_be_med_vs_eqw"])**250)*100)
            urec[be_key][str(c)] = be
            log(f"BREAKEVEN_{tag} {uname} cost={c} f_be_med_vs_eqw={be['f_be_med_vs_eqw']:.6f} "
                f"({be['f_be_med_pct_per_day']:.4f}%/day {be['f_be_med_bp_per_day']:.2f}bp/day drag250d={be['drag_250d_at_be_pct']:.2f}%) "
                f"f_be_p10_vs_eqw={be['f_be_p10_vs_eqw']:.6f} ({be['f_be_p10_vs_eqw']*100:.4f}%/day) "
                f"f_be_med_vs_1={be['f_be_med_vs_1']:.6f} ({be['f_be_med_vs_1']*100:.4f}%/day)")
    results["universes"][uname] = urec

for c in COSTS:
    rec_c = {}
    for tag, be_key, cells_key in (("det", "breakeven_det", "cells_det"), ("randver", "breakeven_randver", "cells_randver")):
        fo = results["universes"]["odd"][be_key][str(c)]["f_be_med_vs_eqw"]
        fe = results["universes"]["even"][be_key][str(c)]["f_be_med_vs_eqw"]
        common = min(fo, fe); binding = "odd" if fo <= fe else "even"
        grid = {str(f): bool(results["universes"]["odd"][cells_key][f"cost{c}_f{f}"]["above_eqw"]
                             and results["universes"]["even"][cells_key][f"cost{c}_f{f}"]["above_eqw"]) for f in FRICS}
        rec_c[tag] = dict(f_common=common, f_common_pct_per_day=common*100, f_common_bp_per_day=common*10000,
                          binding_half=binding, drag_250d_pct=float((1-(1-common)**250)*100),
                          grid_both_above_eqw=grid)
        log(f"COMMON_BREAKEVEN_{tag.upper()} cost={c} f_common={common:.6f} ({common*100:.4f}%/day {common*10000:.2f}bp/day "
            f"drag250d={rec_c[tag]['drag_250d_pct']:.2f}%) binding={binding} grid_both_above_eqw={grid}")
    # 2450随机版共同平衡点复现assert
    assert round(rec_c["randver"]["f_common_pct_per_day"], 4) == TARGET_COMMON2450_PCT[c], "2450 common breakeven mismatch STOP"
    log(f"BASELINE randver common breakeven cost={c} {rec_c['randver']['f_common_pct_per_day']:.4f}%/day target2450={TARGET_COMMON2450_PCT[c]}%/day")
    rec_c["det_minus_randver_common_pct_per_day"] = rec_c["det"]["f_common_pct_per_day"] - rec_c["randver"]["f_common_pct_per_day"]
    rec_c["det_minus_randver_common_bp_per_day"] = rec_c["det"]["f_common_bp_per_day"] - rec_c["randver"]["f_common_bp_per_day"]
    log(f"DET_VS_RANDVER_COMMON cost={c} det={rec_c['det']['f_common_pct_per_day']:.4f}%/day randver={rec_c['randver']['f_common_pct_per_day']:.4f}%/day "
        f"diff={rec_c['det_minus_randver_common_pct_per_day']:+.4f}%/day ({rec_c['det_minus_randver_common_bp_per_day']:+.2f}bp/day)")
    results["common_breakeven"][str(c)] = rec_c

log("VERDICT 确定性合并摩擦网格两半中位是否仍>各半等权与共同平衡点见COMMON_BREAKEVEN_DET, 与2450随机版差见DET_VS_RANDVER_COMMON; 不重判五线不升级宣称 正式过线=0 实际换手未核实")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
