#!/usr/bin/env python3
"""2480 只amt袖替代冷门袖与W4合并50/50奇偶五线。

事前写定(不换分半方式、不扫阈值、不调权重):
- 唯一改动 vs 2447: 三因子冷门袖换只amt袖(2455版: elig内amt_raw分位<=0.2单因子,
  8槽各1/8持10日, s收盘候选+门above[s], t=s+1开盘入场可成交先过滤再rng((seed,t))抽,
  t+10收盘卖跌停/停牌顺延, 截尾累乘价P, 成本卖出cap*=(1+r-cost), T+1可执行);
  elig口径不变(traded/nhist>=120/bad60==0/r20与off60有限/raw close>=3/amt_raw>0/
  主板/逐日真实isST剔除), 分位在各宇宙elig内重算。
- W4袖不变(2447/2394原格): t涨停首板+rp60<=0.5, en=t+1开盘落带[0.96,0.97]入场,
  en+1收盘卖顺延, 单票1万整手, rng(seed)每信号日抽1只。合并同2447/2429(A)日再平衡:
  合并日收益=0.5*只amt日收益+0.5*W4日收益复利, 种子配对只amt seed k x W4 seed k;
  随机合并=随机elig袖seed k x W4随机seed 1000+k(口径未变, 应复现2447随机合并)。
  日再平衡本身成本未计、持仓/T+1/整手约束下可执行性未核实。
- 分半=代码末位奇/偶子宇宙, 每半单独五线(2394阈值, 0.5%主判): 合并终值中位>1.44 /
  两段2021-23与2024-26均>1 / p10>1 / 随机增量>0.2 / bootstrap重抽p10>1;
  boot同2447: 中位种子对合并曲线ISO年-周收益有放回重抽500次rng20261211
  (周内两袖相关保留, 跨周依赖未保留, boot_p10偏乐观)。全宇宙仅参照不作判定。
- 报告门槛: 任一半不过只写文件降级观察; 两半都过也只称候选带注记
  (只amt系2446消融+2452单因子看过全期结果后挑出、非独立确认; 日再平衡成本未核实),
  不报正式过线, 正式过线=0。滚动样本外本项未做, 未核实。
- 基线assert@0.5%: 只amt全1.6415/奇1.7629/偶1.8667(2455), W4全3.7996/奇2.1283/
  偶1.6787(2394/2447), 随机合并全0.9019/奇0.7652/偶0.8796(2447)。
- 成本往返0.25/0.5/1%三档; 等权未扣成本作锚(同半宇宙)。
- 数据 cache_full5_v2+bs_aligned_v2 sha256 assert同2447/2455;
  净值2021-01-04..2026-11-30; 主板3446含退市, 逐日真实isST point-in-time。
- 试验数见TRIALS行; 参数/权重/阈值搜索=0, 分半方式=1。纸面回测不动真钱、不下单。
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
log("TRIALS 1variant(only_amt+W4_50/50)x3univ(full_ref+odd+even): only_amt(elig+rand)x30seeds_3costs_parallel "
    "+ W4(sig+rand)x30seedsx3costs + merge_daily_rebal_3costsx30seedpairs(+rand_merge) ; "
    "bootstrap_weekly_2halvesx500 ; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
log("FIVE_LINES cost=0.5% med>1.44 seg21-23>1&seg24-26>1 p10>1 rand_inc>0.2 boot_p10>1 "
    "(boot=median_seedpair_weekly_resample_500_rng20261211)")
log("NOTE 任一半不过降级观察只写文件; 两半都过也只称候选带注记(只amt系2446消融+2452单因子看过结果后挑出非独立确认, 日再平衡成本未核实); 不报正式过线; 正式过线=0")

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

# ---------- 只amt袖(引擎同冷门62) ----------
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

def run_cold(cands_, a, b, K=8, Hd=10, nsim=30):
    """2394/2404引擎: 入场a<=t<b先开盘后收盘退出, 曲线a..b, 段末到期强制/未到期估值。"""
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

# ---------- 全期三宇宙 ----------
results = dict(task="2480 只amt袖替代冷门袖与W4合并50/50日再平衡奇偶五线",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="1 variant only_amt+W4 50/50 x3 univ: only_amt+rand 30seeds 3costs parallel, W4 sig+rand 30seeds x3costs, "
                      "merge daily-rebal 3costs x30 seedpairs (+rand merge); bootstrap weekly 2halves x500; "
                      "param/weight/threshold search=0; split=code_last_digit_only",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               universes={}, rolling="未核实(本项未做滚动样本外)")
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
STORE = {}
for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(amt_raw, elig) <= 0.2)  # 2480: 只amt袖替代三因子冷门袖
    cands = cands_by_entry(mask); rcands = cands_by_entry(elig)
    log(f"FUNNEL ONLY_AMT {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
        f"rand_tradable_stockdays={int(sum((elig[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    cold_curves, cold_st = run_cold(cands, s0, e0, nsim=30)
    cold_rand_curves, cold_rand_st = run_cold(rcands, s0, e0, nsim=30)
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}  # 复现2429/2394 en>=s0+1
    pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3) & pm)[0] for en in sig}
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 "
        f"rand_pool_med={int(np.median([len(v) for v in pool.values()])) if pool else 0}")
    w4_runs = {c: run_w4_segment(sig, s0, e0, cost=c, seeds=range(30)) for c in COSTS}
    w4_rand_runs = {c: run_w4_segment(pool, s0, e0, cost=c, seeds=range(1000, 1030)) for c in COSTS}
    cold_by = {c: cold_curves[:, :, i] for i, c in enumerate(COSTS)}
    cold_rand_by = {c: cold_rand_curves[:, :, i] for i, c in enumerate(COSTS)}
    w4_by = {c: np.array([r["curve"] for r in w4_runs[c]]) for c in COSTS}
    w4_rand_by = {c: np.array([r["curve"] for r in w4_rand_runs[c]]) for c in COSTS}
    log(f"SELECTED {uname} only_amt_trades_med={np.median([x['ntr'] for x in cold_st]):.0f} "
        f"rand_trades_med={np.median([x['ntr'] for x in cold_rand_st]):.0f} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} "
        f"w4_rand_trades_med={np.median([len(r['trades']) for r in w4_rand_runs[0.005]]):.0f}")
    urec = dict(univ_main=int((main&pm).sum()),
                only_amt_trades_med=float(np.median([x["ntr"] for x in cold_st])),
                rand_trades_med=float(np.median([x["ntr"] for x in cold_rand_st])),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs[0.005]])),
                w4_rand_trades_med=float(np.median([len(r["trades"]) for r in w4_rand_runs[0.005]])),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                components={}, merged={})
    for c in COSTS:
        urec["components"][f"only_amt_{c}"] = summarize(f"COMPONENT ONLY_AMT cost={c}", uname, cold_by[c], cold_rand_by[c])
        urec["components"][f"w4_{c}"] = summarize(f"COMPONENT W4 cost={c}", uname, w4_by[c], w4_rand_by[c])
    merged_by, merged_rand_by = {}, {}
    for c in COSTS:
        merged_by[c] = merge_daily(cold_by[c], w4_by[c])
        merged_rand_by[c] = merge_daily(cold_rand_by[c], w4_rand_by[c])
        urec["merged"][str(c)] = summarize(f"MERGED50 daily_rebal cost={c}", uname, merged_by[c], merged_rand_by[c])
    if uname in ("odd", "even"):
        bt = boot_weekly(merged_by[0.005]); urec["bootstrap"] = bt
        r05 = urec["merged"]["0.005"]
        lines = dict(med=r05["med"] > 1.44,
                     seg=r05["segs"][0] > 1 and r05["segs"][1] > 1,
                     p10=r05["p10"] > 1,
                     rand=r05["rand_inc"] > 0.2,
                     boot=bt["boot_p10"] > 1)
        urec["five_lines"] = lines; urec["five_pass"] = int(sum(lines.values()))
        log(f"BOOT {uname} median_seed_pair={bt['median_seed_pair']} "
            f"median_seed_terminal={bt['median_seed_terminal']:.4f} nweeks={bt['nweeks']} "
            f"boot_p10={bt['boot_p10']:.4f} boot_med={bt['boot_med']:.4f} boot_p90={bt['boot_p90']:.4f}")
        log(f"FIVE MERGED50 {uname} med={r05['med']:.4f}>1.44:{lines['med']} "
            f"seg={r05['segs'][0]:.4f}/{r05['segs'][1]:.4f}>1:{lines['seg']} "
            f"p10={r05['p10']:.4f}>1:{lines['p10']} rand_inc={r05['rand_inc']:+.4f}>0.2:{lines['rand']} "
            f"boot_p10={bt['boot_p10']:.4f}>1:{lines['boot']} pass={urec['five_pass']}/5")
    results["universes"][uname] = urec
    STORE[uname] = dict(par=par, elig=elig, mask=mask, cands=cands, rcands=rcands,
                        sig_all=sig_all, sig=sig, pool=pool)

# 基线 assert
targets = dict(full=(1.6415, 3.7996, None), odd=(1.7629, 2.1283, None), even=(1.8667, 1.6787, None))
for uname, (tc, tw, tm) in targets.items():
    u = results["universes"][uname]
    cm = u["components"]["only_amt_0.005"]["med"]; wm = u["components"]["w4_0.005"]["med"]
    mm = u["merged"]["0.005"]["med"]
    log(f"BASELINE {uname} only_amt_med_0.5%={cm:.4f} target={tc} w4_med_0.5%={wm:.4f} target={tw} "
        f"merged_med_0.5%={mm:.4f}" + (f" target={tm}" if tm else ""))
    assert round(cm, 4) == tc and round(wm, 4) == tw, f"component baseline mismatch {uname} STOP"
    if tm: assert round(mm, 4) == tm, "merged baseline mismatch STOP"

# 随机合并应复现2447(随机elig袖+W4随机袖口径未变); 与2447/2462合并对照(常数,非新试验)
RAND_TGT = dict(full=0.9019, odd=0.7652, even=0.8796)
PRIOR = dict(full=(3.6461, None), odd=(2.0258, 2.1381), even=(1.9664, 2.0583))
for uname in ("full", "odd", "even"):
    u = results["universes"][uname]; r05 = u["merged"]["0.005"]
    log(f"RAND_MERGED_ASSERT {uname} rand_med_0.5%={r05['rand_med']:.4f} target2447={RAND_TGT[uname]}")
    assert round(r05["rand_med"], 4) == RAND_TGT[uname], f"rand merged mismatch {uname} STOP"
    p2447, p2462 = PRIOR[uname]
    log(f"CONTRAST {uname} merged_med_0.5%={r05['med']:.4f} vs2447_cold_merge={p2447} diff={r05['med']-p2447:+.4f}"
        + (f" vs2462_det_merge={p2462} diff={r05['med']-p2462:+.4f}" if p2462 else ""))
o = results["universes"]["odd"]["five_pass"]; e = results["universes"]["even"]["five_pass"]
verdict = ("两半都过=只称候选带注记(只amt看过消融后挑出非独立确认+日再平衡成本未核实)不报正式过线" if o == 5 and e == 5
           else "任一半不过=降级观察只写文件不报过线")
log(f"VERDICT MERGED50 odd={o}/5 even={e}/5 {verdict}")
results["verdict"] = verdict

log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
