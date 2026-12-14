#!/usr/bin/env python3
"""2462 合并确定性冷门袖版: 2406 amt升序冷门袖 + W4 50/50 奇偶五线与随机版对照。

事前写定(不换分半、不扫阈值、不调权重、不试其他排序):
- 唯一改动 vs 2447 合并随机版: 冷门袖由 rng shuffle 30种子随机抽改为 2406
  确定性单路径(候选先过滤次日开盘可成交、剔已持仓, 按信号日s=t-1的amt_raw
  升序、并列代码字符串升序, 空槽按槽号升序依次取)。W4袖不变(rng seed k
  每信号日抽1只, k=0..29)。合并同2447/2429(A)日再平衡:
  合并日收益=0.5*冷门日收益+0.5*W4日收益复利; 确定性冷门单曲线与W4
  seed k逐一配对得30条合并曲线(分布仅源于W4抽样)。再平衡本身成本未计、
  持仓/T+1/整手约束下可执行性未核实。
- 随机版对照=2447原合并(冷门随机抽seed k x W4 seed k, 同W4种子配对),
  本项复跑并assert复现2447合并中位(全3.6461/奇2.0258/偶1.9664@0.5%);
  确定性冷门袖assert复现2406终值(全3.5854/奇1.8854/偶2.2684@0.5%)。
  对照指标: 两版合并中位差、确定性版中位在随机版30终值中分位、
  同k配对终值差中位/p10/p90、按周配对t中位。
- 分半同2394/2447: 代码末位奇/偶, 冷门分位半宇宙内重算、门above[s]全主板、
  W4信号/随机池限半宇宙; 每半单独五线(2394阈值, 0.5%主判):
  合并终值中位>1.44 / 两段均>1 / p10>1 / 随机增量>0.2 / boot_p10>1。
  随机增量对照=随机合并(冷门随机mask seed k x W4随机seed 1000+k)中位,
  同2447。boot同2447: 中位种子对合并曲线ISO年-周收益重抽500次
  rng20261211(跨周依赖未保留, p10偏乐观, 明标)。
- 报告门槛: 任一半五线不过只写文件降级观察不报过线; 两半都过也只称
  合并候选并带注记(日再平衡成本未核实), 不作过线宣称, 正式过线仍为0。
- 滚动样本外: 本项未做, 未核实。
- 冷门62 canonical/W4原格/成本三档/等权锚/数据sha/净值区间同2447/2406。
- 试验数见TRIALS行; 参数/权重/阈值/排序搜索=0。纸面回测不动真钱。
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
UNIV = [("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS odd/even full-period baseline: cold_det_1path + cold_randpick_30seeds + cold_randctrl_30seeds "
    "(3costs parallel) + W4(sig+rand)x30seedsx3costs + merge_det_3costsx30W4seeds "
    "+ merge_randver_3costsx30seedpairs + merge_randctrl_3costsx30pairs ; "
    "bootstrap_weekly_detmerge_2halvesx500 ; rolling 2halvesx3testyears "
    "(cold_det_1path + cold_randpick_20seeds + cold_randctrl_20seeds + W4(sig+rand)x20seedsx3costs "
    "+ merge_det/randver/randctrl 3costsx20) ; param_search=0 weight_search=0 threshold_scan=0 "
    "other_sorts=0 split_method=code_last_digit_only")
log("FIVE_LINES cost=0.5% med>1.44 seg21-23>1&seg24-26>1 p10>1 rand_inc>0.2 boot_p10>1 "
    "(boot=median_seedpair_weekly_resample_500_rng20261211)")
log("NOTE 2462两半五线5/5只称合并候选(日再平衡成本未核实)本项不重判不升级; 正式过线=0; 滚动固定规则无选参非真样本外")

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

# ---------- 全期三宇宙: 确定性冷门袖合并 + 随机版对照 ----------
results = dict(task="2474 确定性合并(2462版)滚动样本外奇偶 2404口径拼接终值与周t vs等权",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="odd/even full cold_det 1path + cold_randpick/randctrl 30seeds (3costs parallel), "
                      "W4 sig+rand 30seeds x3costs, merge_det/randver/randctrl 3costs x30; "
                      "bootstrap weekly det-merge 2halves x500; rolling 2halves x3 test years "
                      "(cold_det 1path + cold_randpick/randctrl 20seeds, W4 sig+rand 20seeds x3costs, "
                      "merge_det/randver/randctrl 3costs x20); param/weight/threshold/other-sort search=0",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               universes={}, rolling={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
# 基线: 2406确定性冷门终值 / 2447随机版合并中位 / 2394冷门随机抽中位 / W4中位 (@0.5%)
EXP = dict(odd=dict(det_cold=1.8854, randver_merge=2.0258, cold_rand=1.8033, w4=2.1283, det_merge=2.1381),
           even=dict(det_cold=2.2684, randver_merge=1.9664, cold_rand=2.2007, w4=1.6787, det_merge=2.0583))
STORE = {}
for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask); rcands = cands_by_entry(elig)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
        f"rand_tradable_stockdays={int(sum((elig[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    det_curves, det_st = run_cold(cands, s0, e0, mode="det")
    cold_curves, cold_st = run_cold(cands, s0, e0, nsim=30)
    cold_rand_curves, cold_rand_st = run_cold(rcands, s0, e0, nsim=30)
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3) & pm)[0] for en in sig}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 "
        f"rand_pool_med={int(np.median([len(v) for v in pool.values()])) if pool else 0}")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    w4_rand_runs = {c: run_w4_segment(pool, s0, e0, cost=c, seeds=range(1000, 1030)) for c in COSTS}
    det_by = {c: det_curves[0, :, i] for i, c in enumerate(COSTS)}
    cold_by = {c: cold_curves[:, :, i] for i, c in enumerate(COSTS)}
    cold_rand_by = {c: cold_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
    w4_by = {c: np.array([r["curve"] for r in w4_runs[c]]) for c in COSTS}
    w4_rand_by = {c: np.array([r["curve"] for r in w4_rand_runs[c]]) for c in COSTS}
    log(f"SELECTED {uname} cold_det_trades={det_st[0]['ntr']} "
        f"cold_randpick_trades_med={np.median([x['ntr'] for x in cold_st]):.0f} "
        f"cold_randctrl_trades_med={np.median([x['ntr'] for x in cold_rand_st]):.0f} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} "
        f"w4_rand_trades_med={np.median([len(r['trades']) for r in w4_rand_runs[0.005]]):.0f}")
    urec = dict(univ_main=int((main&pm).sum()),
                cold_det_trades=int(det_st[0]["ntr"]),
                cold_randpick_trades_med=float(np.median([x["ntr"] for x in cold_st])),
                cold_randctrl_trades_med=float(np.median([x["ntr"] for x in cold_rand_st])),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
                w4_rand_trades_med=float(np.median([len(r["trades"]) for r in w4_rand_runs[0.005]])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                det_cold={}, components={}, merged_det={}, merged_randver={}, det_vs_randver={})
    for c in COSTS:
        dcur = det_by[c]
        ext = np.concatenate([[1.0], dcur])
        dsegs, dyrs = seg_year_curve(dcur[None, :])
        # seg_year_curve取中位, 单行即单路径段比
        urec["det_cold"][str(c)] = dict(
            terminal=float(dcur[-1]),
            mdd=float((ext/np.maximum.accumulate(ext)-1).min()),
            segs=dsegs, yrs=dyrs)
        log(f"DET_COLD {uname} cost={c} terminal={dcur[-1]:.4f} "
            f"mdd={urec['det_cold'][str(c)]['mdd']:.4f} seg21-23={dsegs[0]:.4f} seg24-26={dsegs[1]:.4f}")
        urec["components"][f"cold_randpick_{c}"] = summarize(f"COMPONENT COLD_RANDPICK cost={c}", uname, cold_by[c], cold_rand_by[c])
        urec["components"][f"w4_{c}"] = summarize(f"COMPONENT W4 cost={c}", uname, w4_by[c], w4_rand_by[c])
    for c in COSTS:
        det_tile = np.tile(det_by[c][None, :], (30, 1))
        merged_det = merge_daily(det_tile, w4_by[c])
        merged_randver = merge_daily(cold_by[c], w4_by[c])
        merged_ctrl = merge_daily(cold_rand_by[c], w4_rand_by[c])
        urec["merged_det"][str(c)] = summarize(f"MERGED_DET50 daily_rebal cost={c}", uname, merged_det, merged_ctrl)
        urec["merged_randver"][str(c)] = summarize(f"MERGED_RANDVER50 daily_rebal cost={c}", uname, merged_randver, merged_ctrl)
        fd, fr = merged_det[:, -1], merged_randver[:, -1]
        wd, wrv = weekly_curves(merged_det), weekly_curves(merged_randver)
        tp = [float(stats.ttest_rel(wd[k], wrv[k]).statistic) for k in range(30)]
        cmp_rec = dict(det_med=float(np.median(fd)), randver_med=float(np.median(fr)),
                       med_diff=float(np.median(fd)-np.median(fr)),
                       det_med_pctile_in_randver=float((fr < np.median(fd)).mean()),
                       paired_diff_med=float(np.median(fd-fr)),
                       paired_diff_p10=float(np.percentile(fd-fr, 10)),
                       paired_diff_p90=float(np.percentile(fd-fr, 90)),
                       paired_win_rate=float((fd > fr).mean()),
                       wk_t_paired_med=float(np.median(tp)),
                       wk_t_paired_p10=float(np.percentile(tp, 10)),
                       wk_t_paired_p90=float(np.percentile(tp, 90)))
        urec["det_vs_randver"][str(c)] = cmp_rec
        log(f"DET_VS_RANDVER {uname} cost={c} det_med={cmp_rec['det_med']:.4f} "
            f"randver_med={cmp_rec['randver_med']:.4f} med_diff={cmp_rec['med_diff']:+.4f} "
            f"det_med_pctile_in_randver={cmp_rec['det_med_pctile_in_randver']:.3f} "
            f"paired_diff_med={cmp_rec['paired_diff_med']:+.4f} "
            f"paired_diff_p10={cmp_rec['paired_diff_p10']:+.4f} paired_diff_p90={cmp_rec['paired_diff_p90']:+.4f} "
            f"paired_win_rate={cmp_rec['paired_win_rate']:.3f} "
            f"wk_t_paired_med={cmp_rec['wk_t_paired_med']:.3f} "
            f"wk_t_paired_p10={cmp_rec['wk_t_paired_p10']:.3f} wk_t_paired_p90={cmp_rec['wk_t_paired_p90']:.3f}")
        if c == 0.005:
            urec["_merged_det_05"] = merged_det
    # 基线 assert
    e = EXP[uname]
    got = dict(det_cold=urec["det_cold"]["0.005"]["terminal"],
               randver_merge=urec["merged_randver"]["0.005"]["med"],
               cold_rand=urec["components"]["cold_randpick_0.005"]["med"],
               w4=urec["components"]["w4_0.005"]["med"],
               det_merge=urec["merged_det"]["0.005"]["med"])
    log(f"BASELINE {uname} det_cold_0.5%={got['det_cold']:.4f} target2406={e['det_cold']} "
        f"randver_merge_med_0.5%={got['randver_merge']:.4f} target2447={e['randver_merge']} "
        f"cold_randpick_med_0.5%={got['cold_rand']:.4f} target={e['cold_rand']} "
        f"w4_med_0.5%={got['w4']:.4f} target={e['w4']} "
        f"det_merge_med_0.5%={got['det_merge']:.4f} target2462={e['det_merge']}")
    for k in e:
        assert round(got[k], 4) == e[k], f"baseline mismatch {uname} {k} STOP"
    if uname in ("odd", "even"):
        bt = boot_weekly(urec.pop("_merged_det_05")); urec["bootstrap_det"] = bt
        r05 = urec["merged_det"]["0.005"]
        lines = dict(med=r05["med"] > 1.44,
                     seg=r05["segs"][0] > 1 and r05["segs"][1] > 1,
                     p10=r05["p10"] > 1,
                     rand=r05["rand_inc"] > 0.2,
                     boot=bt["boot_p10"] > 1)
        urec["five_lines_det"] = lines; urec["five_pass_det"] = int(sum(lines.values()))
        log(f"BOOT_DET {uname} median_seed_pair={bt['median_seed_pair']} "
            f"median_seed_terminal={bt['median_seed_terminal']:.4f} nweeks={bt['nweeks']} "
            f"boot_p10={bt['boot_p10']:.4f} boot_med={bt['boot_med']:.4f} boot_p90={bt['boot_p90']:.4f}")
        log(f"FIVE MERGED_DET50 {uname} med={r05['med']:.4f}>1.44:{lines['med']} "
            f"seg={r05['segs'][0]:.4f}/{r05['segs'][1]:.4f}>1:{lines['seg']} "
            f"p10={r05['p10']:.4f}>1:{lines['p10']} rand_inc={r05['rand_inc']:+.4f}>0.2:{lines['rand']} "
            f"boot_p10={bt['boot_p10']:.4f}>1:{lines['boot']} pass={urec['five_pass_det']}/5")
    else:
        urec.pop("_merged_det_05", None)
    results["universes"][uname] = urec
    STORE[uname] = dict(par=par, cands=cands, rcands=rcands, sig_all=sig_all)

o = results["universes"]["odd"]["five_pass_det"]; e = results["universes"]["even"]["five_pass_det"]
log(f"FULLPERIOD_FIVE_REPRO odd={o}/5 even={e}/5 (2462复现, 本项不重判不升级, 正式过线=0)")

# ---------- 滚动拼接(2404/2447时间口径, 固定规则无选参) ----------
seg = {}
for y in range(2021, 2027):
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")
TESTS = [(2024, [2021, 2022, 2023]), (2025, [2022, 2023, 2024]), (2026, [2023, 2024, 2025])]
# 2447随机版滚动基线: 拼接三档 / 随机合并拼接@0.5% / 等权连乘 / 周t vs等权
ROLL_EXP = dict(odd=dict(randver=[1.6187, 1.4612, 1.1904], randctrl=0.8961, eqw=1.1152, t_eqw=0.590),
                even=dict(randver=[1.3632, 1.2376, 1.0196], randctrl=1.0156, eqw=1.1252, t_eqw=0.093))
for uname in ("odd", "even"):
    st = STORE[uname]; par = st["par"]; pm = pmask(par)
    rows = []; wk = dict(det=[], randver=[], randctrl=[], eqw=[])
    for ty, train in TESTS:
        a, b = seg[ty]
        det_curves, det_st = run_cold(st["cands"], a, b, mode="det")
        cold_curves, cold_st = run_cold(st["cands"], a, b, nsim=20)
        cold_rand_curves, cold_rand_st = run_cold(st["rcands"], a, b, nsim=20)
        sig_y = {en: v for en, v in st["sig_all"].items() if a <= en < b}
        pool_y = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3) & pm)[0]
                  for en in sig_y}
        rec_y = dict(test_year=ty, train_years=train, ndays=b-a+1,
                     w4_signals=int(sum(len(v) for v in sig_y.values())),
                     w4_signal_days=len(sig_y), costs={})
        med_curves = {}
        for ci, c in enumerate(COSTS):
            w4_runs = run_w4_segment(sig_y, a, b, cost=c, seeds=range(20))
            w4_rand_runs = run_w4_segment(pool_y, a, b, cost=c, seeds=range(1000, 1020))
            w4_cur = np.array([r["curve"] for r in w4_runs])
            w4_rand_cur = np.array([r["curve"] for r in w4_rand_runs])
            det_tile = np.tile(det_curves[0, :, ci][None, :], (20, 1))
            merged_det = merge_daily(det_tile, w4_cur)
            merged_randver = merge_daily(cold_curves[:, :, ci], w4_cur)
            merged_ctrl = merge_daily(cold_rand_curves[:, :, ci], w4_rand_cur)
            def summ(cur):
                fin = cur[:, -1]
                ext = np.hstack([np.ones((len(cur), 1)), cur])
                mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
                return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                            p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                            fin=fin.tolist())
            sd_, sv_, sc_ = summ(merged_det), summ(merged_randver), summ(merged_ctrl)
            rec_y["costs"][str(c)] = dict(
                det=sd_, randver=sv_, randctrl=sc_,
                det_cold_terminal=float(det_curves[0, -1, ci]),
                cold_det_trades=int(det_st[0]["ntr"]),
                cold_randpick_trades_med=float(np.median([x["ntr"] for x in cold_st])),
                cold_randctrl_trades_med=float(np.median([x["ntr"] for x in cold_rand_st])),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
                w4_rand_trades_med=float(np.median([len(r["trades"]) for r in w4_rand_runs])))
            if c == 0.005:
                med_curves = dict(det=np.median(merged_det, axis=0),
                                  randver=np.median(merged_randver, axis=0),
                                  randctrl=np.median(merged_ctrl, axis=0))
        eqw_y = float(np.prod(1+EQW[uname]["mret"][a:b+1]))
        rec_y["eqw"] = eqw_y
        r05 = rec_y["costs"]["0.005"]
        log(f"ROLLING_DET {uname} test={ty} train={train} ndays={b-a+1} "
            f"med={r05['det']['med']:.4f} p10={r05['det']['p10']:.4f} p90={r05['det']['p90']:.4f} "
            f"med_costs={[round(rec_y['costs'][str(c)]['det']['med'],4) for c in COSTS]} "
            f"mdd_med={r05['det']['mdd_med']:.4f} det_cold_terminal={r05['det_cold_terminal']:.4f} "
            f"randver_med={r05['randver']['med']:.4f} randctrl_med={r05['randctrl']['med']:.4f} "
            f"eqw={eqw_y:.4f} cold_det_trades={r05['cold_det_trades']} "
            f"cold_randpick_trades_med={r05['cold_randpick_trades_med']:.0f} "
            f"w4_signals={rec_y['w4_signals']} w4_trades_med={r05['w4_trades_med']:.0f}")
        groups_y = wk_groups_for(a, b)
        for k in ("det", "randver", "randctrl"):
            wk[k].append(weekly_curves(med_curves[k], groups_y)[0])
        wk["eqw"].append(weekly_curves(np.cumprod(1+EQW[uname]["mret"][a:b+1]), groups_y)[0])
        rows.append(rec_y)
    splice = {}
    for c in COSTS:
        entry = {}
        for k in ("det", "randver", "randctrl"):
            med_prod = float(np.prod([r["costs"][str(c)][k]["med"] for r in rows]))
            seed_prod = np.prod(np.array([r["costs"][str(c)][k]["fin"] for r in rows]), axis=0)
            entry[k] = dict(med_prod=med_prod,
                            seed_prod_med=float(np.median(seed_prod)),
                            seed_prod_p10=float(np.percentile(seed_prod, 10)),
                            seed_prod_p90=float(np.percentile(seed_prod, 90)))
        splice[str(c)] = entry
    eqw_prod = float(np.prod([r["eqw"] for r in rows]))
    W = {k: np.concatenate(v) for k, v in wk.items()}
    def tt(x, y=None):
        r = stats.ttest_1samp(x, 0) if y is None else stats.ttest_rel(x, y)
        return float(r.statistic), float(r.pvalue), float(np.mean(x if y is None else x-y))
    weekly = {}
    for k in ("det", "randver"):
        t0, p0, d0 = tt(W[k]); te, pe, de = tt(W[k], W["eqw"])
        tc, pc, dc = tt(W[k], W["randctrl"])
        weekly[k] = dict(mean=float(W[k].mean()), t_vs0=t0, p_vs0=p0,
                         t_vsEQW=te, p_vsEQW=pe, mean_diff_eqw=de,
                         t_vsRANDCTRL=tc, p_vsRANDCTRL=pc, mean_diff_randctrl=dc)
    td, pd_, dd_ = tt(W["det"], W["randver"])
    weekly["det_vs_randver"] = dict(t=td, p=pd_, mean_diff=dd_)
    weekly["eqw_mean"] = float(W["eqw"].mean()); weekly["randctrl_mean"] = float(W["randctrl"].mean())
    s05 = splice["0.005"]
    log(f"SPLICE_DET {uname} med_prod={s05['det']['med_prod']:.4f} "
        f"med_prod_costs={[round(splice[str(c)]['det']['med_prod'],4) for c in COSTS]} "
        f"seed_prod_med={s05['det']['seed_prod_med']:.4f} seed_prod_p10={s05['det']['seed_prod_p10']:.4f} "
        f"seed_prod_p90={s05['det']['seed_prod_p90']:.4f} "
        f"randver_med_prod={s05['randver']['med_prod']:.4f} "
        f"randver_med_prod_costs={[round(splice[str(c)]['randver']['med_prod'],4) for c in COSTS]} "
        f"randver_seed_prod_med={s05['randver']['seed_prod_med']:.4f} "
        f"randctrl_med_prod={s05['randctrl']['med_prod']:.4f} eqw_prod={eqw_prod:.4f} "
        f"det_minus_randver={s05['det']['med_prod']-s05['randver']['med_prod']:+.4f} "
        f"det_minus_eqw={s05['det']['med_prod']-eqw_prod:+.4f} "
        f"ratio_vs_eqw={s05['det']['med_prod']/eqw_prod:.4f}")
    log(f"WEEKLY_ROLLING_DET {uname} nweeks={len(W['det'])} det_mean={W['det'].mean():.5f} "
        f"randver_mean={W['randver'].mean():.5f} eqw_mean={W['eqw'].mean():.5f} "
        f"randctrl_mean={W['randctrl'].mean():.5f}")
    wd, wv = weekly["det"], weekly["randver"]
    log(f"WEEKLY_T_ROLLING_DET {uname} vs0 t={wd['t_vs0']:.3f} p={wd['p_vs0']:.4f} | "
        f"vsEQW t={wd['t_vsEQW']:.3f} p={wd['p_vsEQW']:.4f} mean_diff={wd['mean_diff_eqw']:.5f} | "
        f"vsRANDCTRL t={wd['t_vsRANDCTRL']:.3f} p={wd['p_vsRANDCTRL']:.4f} "
        f"mean_diff={wd['mean_diff_randctrl']:.5f} | vsRANDVER t={td:.3f} p={pd_:.4f} mean_diff={dd_:.5f}")
    log(f"WEEKLY_T_ROLLING_RANDVER {uname} vs0 t={wv['t_vs0']:.3f} p={wv['p_vs0']:.4f} | "
        f"vsEQW t={wv['t_vsEQW']:.3f} p={wv['p_vsEQW']:.4f} mean_diff={wv['mean_diff_eqw']:.5f} | "
        f"vsRANDCTRL t={wv['t_vsRANDCTRL']:.3f} p={wv['p_vsRANDCTRL']:.4f} "
        f"mean_diff={wv['mean_diff_randctrl']:.5f}")
    # 2447/2404 基线 assert
    ex = ROLL_EXP[uname]
    got_rv = [splice[str(c)]["randver"]["med_prod"] for c in COSTS]
    log(f"ROLLING_BASELINE {uname} randver_splice_costs={[round(x,4) for x in got_rv]} "
        f"target2447={ex['randver']} randctrl_splice={s05['randctrl']['med_prod']:.4f} "
        f"target={ex['randctrl']} eqw_prod={eqw_prod:.4f} target2404={ex['eqw']} "
        f"randver_wk_t_vsEQW={wv['t_vsEQW']:.3f} target={ex['t_eqw']}")
    assert [round(x, 4) for x in got_rv] == ex["randver"], f"randver rolling baseline mismatch {uname} STOP"
    assert round(s05["randctrl"]["med_prod"], 4) == ex["randctrl"], f"randctrl rolling mismatch {uname} STOP"
    assert round(eqw_prod, 4) == ex["eqw"], f"eqw prod mismatch {uname} STOP"
    assert round(wv["t_vsEQW"], 3) == ex["t_eqw"], f"randver weekly t mismatch {uname} STOP"
    for r in rows:
        for c in COSTS:
            for k in ("det", "randver", "randctrl"):
                r["costs"][str(c)][k].pop("fin")
    results["rolling"][uname] = dict(
        years=rows, splice=splice, eqw_prod=eqw_prod, nweeks=int(len(W["det"])),
        weekly=weekly,
        note="固定规则无选参; 合并想法源于2429全期观察、确定性排序源于2406全期观察, 非规则发现意义真样本外")

log("VERDICT 滚动拼接见SPLICE_DET/WEEKLY_T_ROLLING_DET两半; 不升级正式过线(仍为0), 合并候选地位不变")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
