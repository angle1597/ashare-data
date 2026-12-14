#!/usr/bin/env python3
"""2454 合并候选整手资金压力: 总资金5万/20万, 两袖整手, 奇偶终值与买不进占比。

事前写定(不调权重、不换分半、不扫阈值、不升级宣称):
- 合并同2447: 50/50日再平衡, 合并日收益=0.5*冷门日收益+0.5*W4日收益复利,
  种子配对冷门seed k x W4 seed k(k=0..29); 分半同2394/2447代码末位奇/偶,
  冷门分位半宇宙内重算、大盘门above全主板原定义、W4信号限半宇宙。
  日再平衡本身成本未计、调仓/T+1可执行性未核实(同2447注记, 本项不消除)。
- 资金压力格: 总资金50000/200000, 两袖各分一半(冷门袖25000/100000、
  W4袖25000/100000)作整手粒度基数; 两袖净值各自归一后按上式合并。
- 整手口径同2407(主模型同选股纯取整): raw_open[t]=O[t]*RAW[t-1]/Cf[t-1];
  冷门8槽固定分区、每槽初始=冷门袖/8、槽内复利槽间不调拨,
  股数=floor(槽现金/(raw_open*100))*100, 买不进(<100股)现金闲置占用至
  原定退出日(含顺延), 余现金不计息, 成本只扣成交额
  exit=resid+inv*(1+r-cost), 期末未平仓盯市不扣成本。
  W4单票同时只持1只, 整手比例f=floor(袖资金/(raw_open*100))*100*raw_open/袖资金
  (袖资金=初始25000/100000固定粒度, 同2447原格1万固定粒度逻辑只换基数;
  净值演化后真实粒度占比会变, 此为原格近似明标), 因子1+f*(r-cost),
  f=0即买不进剔除(两遍式同2447: 先rng(seed)每信号日抽1只占用日历,
  再整手过滤, 被剔除不回补同日其他信号)。
  与2447差异明标: 2447 W4整手用前复权开盘O、基数1万; 本项压力版用
  raw_open、基数袖资金。故损耗含价格口径差+粒度差, 非纯资金差。
- 买不进占比: 冷门=入场机会中股数0占比; W4=第二遍尝试入场中f=0占比;
  另报两袖机会合并占比(分母混合槽机会与单票机会, 只作汇总参照)。
  入场利用率: 冷门成交额/槽现金, W4=f。
- 验收assert: (1)2447基线(冷门无整手+W4原格1万前复权整手合并)
  0.5%中位奇2.0258/偶1.9664, 两袖奇1.8033/2.1283、偶2.2007/1.6787;
  (2)2407冷门整手引擎校验: 冷门单袖50000、0.5%中位奇1.7438/偶2.0735。
- 成本往返0.25/0.5/1%三档(0.5%主判参照); 等权未扣成本作锚(同半宇宙);
  随机对照只引2447无整手随机合并中位作锚, 整手随机未跑(未核实);
  五线不重判、bootstrap/滚动整手版未跑(未核实), 不升级/撤销合并候选,
  正式过线仍为0。参数搜索=0, 资金两档为压力格非扫描。纸面不动真钱。
- 数据 cache_full5_v2+bs_aligned_v2 sha256 assert同2447/2407;
  净值2021-01-04..2026-11-30; 主板含退市, 逐日真实isST point-in-time。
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
CAPITALS = (50000, 200000)  # 总资金; 每袖一半
UNIV = [("odd", 1), ("even", 0)]
# 2447 无整手随机合并中位锚 (整手随机未跑)
RAND_ANCHOR = {"odd": {0.0025: 0.9575, 0.005: 0.7652, 0.01: 0.4884},
               "even": {0.0025: 1.0918, 0.005: 0.8796, 0.01: 0.5705}}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS odd/even: baseline2447(cold_frac_30seeds_3costs + W4_orig10k_30seedsx3costs + merge) "
    "+ validation2407(cold_lot50000_0.5%_30seeds) "
    "+ pressure 2capitalx3costx(cold_lot_sleeve_30seeds + W4_lot_sleeve_30seeds + merge50_daily_rebal_30seedpairs) "
    "; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only capital_tiers=stress_grid")
log("NOTE 只标注整手资金压力, 不升级/撤销合并候选, 五线不重判, 正式过线=0; 日再平衡成本未核实")

def pmask(par): return parity == par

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
RAW_OPEN = np.full_like(C, np.nan)
RAW_OPEN[1:] = O[1:] * RAW[:-1] / Cf[:-1]

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold_frac(cands_, K=8, Hd=10, nsim=30):
    """2447 run_cold 全期版 (无整手, 三档成本并行)。"""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr))
    return np.array(curves), stats_l

def run_cold_lot(cands_, capital, cost, K=8, Hd=10, nsim=30):
    """2407 run_lot 主模型原样 (capital=冷门袖资金)。"""
    curves = []; stats_l = []
    for k in range(nsim):
        slot = np.full(K, capital/K, dtype=float)
        resid = np.zeros(K); inv = np.zeros(K)
        hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros(e0-s0+1); n_opp = 0; n_zero = 0; n_done = 0
        utils = []; prices = []; slot_at_entry = []; daily_inv_frac = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        px = RAW_OPEN[t, i]
                        assert np.isfinite(px) and px > 0, (t, i, px)
                        cash = slot[j]
                        sh = int(cash // (px*100))*100
                        n_opp += 1; prices.append(px); slot_at_entry.append(cash)
                        utils.append(sh*px/cash if cash > 0 else 0.0)
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        inv[j] = sh*px; resid[j] = cash-inv[j]
                        if sh == 0: n_zero += 1
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    slot[j] = resid[j] + inv[j]*(1+r-cost)
                    hold[j] = -1; resid[j] = 0.0; inv[j] = 0.0; n_done += 1
            nav = 0.0; inv_mv = 0.0
            for j in range(K):
                if hold[j] >= 0:
                    mv = inv[j]*P[t, hold[j]]/ent_adj[j]
                    nav += resid[j] + mv; inv_mv += mv
                else:
                    nav += slot[j]
            eq[t-s0] = nav/capital
            daily_inv_frac.append(inv_mv/nav if nav > 0 else 0.0)
        curves.append(eq)
        stats_l.append(dict(n_opp=n_opp, n_zero=n_zero, n_done=n_done,
                            util_mean=float(np.mean(utils)) if utils else 0.0,
                            util_med=float(np.median(utils)) if utils else 0.0,
                            px_med=float(np.median(prices)) if prices else 0.0,
                            slot_entry_med=float(np.median(slot_at_entry)) if slot_at_entry else 0.0,
                            daily_inv_frac_mean=float(np.mean(daily_inv_frac))))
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

def w4_signals(par):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[en] = keep
    return {en: v for en, v in sig.items() if en > s0}  # 复现2447 en>=s0+1

def run_w4(sig, cost=0.005, seeds=range(30), lot_capital=10000, raw_price=False):
    """2447 run_w4_segment 全期版; lot_capital=整手基数, raw_price=True 用
    raw_open 计整手(2407口径), False 用前复权O(2447原格, 基线验收)。"""
    ens = sorted(en for en in sig if s0 <= en < e0); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], s0
        n_attempt = 0; n_zero = 0; utils = []; prices = []
        for en, x, i in tl:
            if en < free2: continue
            px = RAW_OPEN[en, i] if raw_price else O[en, i]
            assert np.isfinite(px) and px > 0, (en, i, px)
            sh = int(lot_capital // (px*100))*100
            f = sh*px/lot_capital if sh > 0 else 0.0
            n_attempt += 1; utils.append(f); prices.append(px)
            if f <= 0:
                n_zero += 1; continue
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= e0 else (Cf[e0, i]/O[en, i]-1),
                              realized=bool(x <= e0), cost=cost))
            free2 = x+1
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], e0+1) and tt < e0 or (tt == e0 and not z["realized"]):
                    eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-s0] = cap; cur = None
                else:
                    eq[tt-s0] = cap
            else:
                eq[tt-s0] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), curve=eq,
                         n_taken=len(taken), n_attempt=n_attempt, n_zero=n_zero,
                         util_mean=float(np.mean(utils)) if utils else 0.0,
                         util_med=float(np.median(utils)) if utils else 0.0,
                         px_med=float(np.median(prices)) if prices else 0.0))
    return runs

# ---------- 统计 ----------
dts = days[s0:e0+1]
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
def weekly_curves(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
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

def summarize(name, uname, cur):
    fin = cur[:, -1]; ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly_curves(cur); w_eqw = weekly_curves(EQW[uname]["curve"])[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year_curve(cur)
    rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), fin=[float(x) for x in fin],
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               segs=segs, yrs=yrs_out,
               wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
               eqw_terminal=EQW[uname]["terminal"],
               diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
               ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]))
    log(f"{name} {uname} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
        f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
        f"ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
    return rec

results = dict(task="2454 合并候选整手资金压力 总资金5万/20万两袖整手奇偶终值与买不进占比",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), capitals_total=list(CAPITALS), nweeks=len(GROUPS),
               trials="odd/even baseline2447 + validation2407 cold_lot50000_0.5% + "
                      "2capitalx3costx(cold_lot_sleeve+W4_lot_sleeve+merge) 30seedpairs; "
                      "param/weight/threshold search=0",
               lot_model="total capital split 50/50 sleeves; cold sleeve/8 slots compound in slot, "
                         "shares=floor(slot_cash/(raw_open*100))*100, zero-share idle occupied, "
                         "cost on invested only; W4 f=floor(sleeve/(raw_open*100))*100*raw_open/sleeve "
                         "fixed initial sleeve granularity, factor 1+f*(r-cost), f=0 dropped no refill; "
                         "raw_open=O[t]*RAW[t-1]/Cf[t-1]; merge daily-rebal 50/50 cost of rebal not counted",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               rand_anchor_2447={u: {str(c): v for c, v in RAND_ANCHOR[u].items()} for u, _ in UNIV},
               universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
BASE_TARGET = {"odd": (1.8033, 2.1283, 2.0258, 1.7438),
               "even": (2.2007, 1.6787, 1.9664, 2.0735)}  # cold,w4,merged2447, cold_lot50k2407 @0.5%

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    sig = w4_signals(par)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    urec = dict(univ_main=int((main&pm).sum()),
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                gate_open_days=gate_open, signal_days=len(sig_days),
                w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
                baseline2447={}, validation2407={}, pressure={})
    # 基线2447
    cold_frac, cold_frac_st = run_cold_frac(cands)
    base_merged_by = {}
    for ci, c in enumerate(COSTS):
        w4_base = run_w4(sig, cost=c, lot_capital=10000, raw_price=False)
        w4_cur = np.array([r["curve"] for r in w4_base])
        merged = merge_daily(cold_frac[:, :, ci], w4_cur)
        base_merged_by[c] = merged
        urec["baseline2447"][str(c)] = dict(
            cold=summarize(f"BASE2447 COLD_FRAC cost={c}", uname, cold_frac[:, :, ci]),
            w4=summarize(f"BASE2447 W4_ORIG10K cost={c}", uname, w4_cur),
            merged=summarize(f"BASE2447 MERGED50 cost={c}", uname, merged),
            cold_trades_med=float(np.median([x["ntr"] for x in cold_frac_st])),
            w4_taken_med=float(np.median([r["n_taken"] for r in w4_base])),
            w4_attempt_med=float(np.median([r["n_attempt"] for r in w4_base])),
            w4_zero_med=float(np.median([r["n_zero"] for r in w4_base])),
            w4_util_mean_med=float(np.median([r["util_mean"] for r in w4_base])),
            w4_px_med_med=float(np.median([r["px_med"] for r in w4_base])))
        log(f"BASE2447 W4UTIL {uname} cost={c} attempt_med={urec['baseline2447'][str(c)]['w4_attempt_med']:.0f} "
            f"zero_med={urec['baseline2447'][str(c)]['w4_zero_med']:.0f} taken_med={urec['baseline2447'][str(c)]['w4_taken_med']:.0f} "
            f"util_mean={urec['baseline2447'][str(c)]['w4_util_mean_med']:.4f} px_adj_med={urec['baseline2447'][str(c)]['w4_px_med_med']:.2f}")
    tc, tw, tm, tv = BASE_TARGET[uname]
    b05 = urec["baseline2447"]["0.005"]
    log(f"BASELINE2447 {uname} cold={b05['cold']['med']:.4f} target={tc} w4={b05['w4']['med']:.4f} "
        f"target={tw} merged={b05['merged']['med']:.4f} target={tm}")
    assert round(b05["cold"]["med"], 4) == tc and round(b05["w4"]["med"], 4) == tw \
        and round(b05["merged"]["med"], 4) == tm, f"2447 baseline mismatch {uname} STOP"
    # 2407引擎校验
    val_cur, val_st = run_cold_lot(cands, 50000, 0.005)
    val = summarize("VALIDATION2407 COLD_LOT capital=50000 cost=0.005", uname, val_cur)
    val.update(n_opp_med=float(np.median([x["n_opp"] for x in val_st])),
               n_zero_med=float(np.median([x["n_zero"] for x in val_st])),
               zero_frac_med=float(np.median([x["n_zero"]/x["n_opp"] for x in val_st])))
    urec["validation2407"] = val
    log(f"VALIDATION2407 {uname} med={val['med']:.4f} target={tv} zero_frac={val['zero_frac_med']:.4f}")
    assert round(val["med"], 4) == tv, f"2407 validation mismatch {uname} STOP"
    # 压力格
    for capital in CAPITALS:
        sleeve = capital // 2
        for c in COSTS:
            cold_cur, cold_st = run_cold_lot(cands, sleeve, c)
            w4_runs = run_w4(sig, cost=c, lot_capital=sleeve, raw_price=True)
            w4_cur = np.array([r["curve"] for r in w4_runs])
            merged = merge_daily(cold_cur, w4_cur)
            rec = dict(capital_total=capital, sleeve_capital=sleeve, cost=c,
                       cold=summarize(f"PRESSURE COLD_LOT total={capital} sleeve={sleeve} cost={c}", uname, cold_cur),
                       w4=summarize(f"PRESSURE W4_LOT total={capital} sleeve={sleeve} cost={c}", uname, w4_cur),
                       merged=summarize(f"PRESSURE MERGED50_LOT total={capital} sleeve={sleeve} cost={c}", uname, merged))
            base_med = urec["baseline2447"][str(c)]["merged"]["med"]
            paired = merged[:, -1]/base_merged_by[c][:, -1]-1
            cold_zero_frac = np.array([x["n_zero"]/x["n_opp"] if x["n_opp"] else 0 for x in cold_st])
            w4_zero_frac = np.array([r["n_zero"]/r["n_attempt"] if r["n_attempt"] else 0 for r in w4_runs])
            pooled = np.array([(cold_st[k]["n_zero"]+w4_runs[k]["n_zero"])/
                               (cold_st[k]["n_opp"]+w4_runs[k]["n_attempt"]) for k in range(30)])
            rec.update(
                loss_vs_base2447_med_pct=float((rec["merged"]["med"]/base_med-1)*100),
                paired_loss_med_pct=float(np.median(paired)*100),
                paired_loss_p10_pct=float(np.percentile(paired, 10)*100),
                paired_loss_p90_pct=float(np.percentile(paired, 90)*100),
                cold_loss_vs_frac_med_pct=float((rec["cold"]["med"]/
                    urec["baseline2447"][str(c)]["cold"]["med"]-1)*100),
                w4_loss_vs_orig_med_pct=float((rec["w4"]["med"]/
                    urec["baseline2447"][str(c)]["w4"]["med"]-1)*100),
                rand_anchor_2447=RAND_ANCHOR[uname][c],
                inc_vs_rand_anchor=float(rec["merged"]["med"]-RAND_ANCHOR[uname][c]),
                cold_n_opp_med=float(np.median([x["n_opp"] for x in cold_st])),
                cold_n_zero_med=float(np.median([x["n_zero"] for x in cold_st])),
                cold_zero_frac_med=float(np.median(cold_zero_frac)),
                cold_util_mean_med=float(np.median([x["util_mean"] for x in cold_st])),
                cold_util_med_med=float(np.median([x["util_med"] for x in cold_st])),
                cold_daily_inv_frac_med=float(np.median([x["daily_inv_frac_mean"] for x in cold_st])),
                cold_px_med_med=float(np.median([x["px_med"] for x in cold_st])),
                cold_slot_entry_med_med=float(np.median([x["slot_entry_med"] for x in cold_st])),
                w4_n_attempt_med=float(np.median([r["n_attempt"] for r in w4_runs])),
                w4_n_zero_med=float(np.median([r["n_zero"] for r in w4_runs])),
                w4_n_taken_med=float(np.median([r["n_taken"] for r in w4_runs])),
                w4_zero_frac_med=float(np.median(w4_zero_frac)),
                w4_util_mean_med=float(np.median([r["util_mean"] for r in w4_runs])),
                w4_util_med_med=float(np.median([r["util_med"] for r in w4_runs])),
                w4_px_med_med=float(np.median([r["px_med"] for r in w4_runs])),
                pooled_zero_frac_med=float(np.median(pooled)))
            urec["pressure"][f"{capital}_{c}"] = rec
            log(f"LOTSTATS {uname} total={capital} sleeve={sleeve} cost={c} "
                f"merged_med={rec['merged']['med']:.4f} loss_vs_base2447_med={rec['loss_vs_base2447_med_pct']:+.2f}% "
                f"paired_loss_med={rec['paired_loss_med_pct']:+.2f}% paired_p10={rec['paired_loss_p10_pct']:+.2f}% "
                f"paired_p90={rec['paired_loss_p90_pct']:+.2f}% "
                f"cold_med={rec['cold']['med']:.4f} cold_loss_vs_frac={rec['cold_loss_vs_frac_med_pct']:+.2f}% "
                f"cold_n_opp_med={rec['cold_n_opp_med']:.0f} cold_n_zero_med={rec['cold_n_zero_med']:.0f} "
                f"cold_zero_frac={rec['cold_zero_frac_med']:.4f} cold_util_mean={rec['cold_util_mean_med']:.4f} "
                f"cold_util_med={rec['cold_util_med_med']:.4f} cold_daily_inv_frac={rec['cold_daily_inv_frac_med']:.4f} "
                f"cold_px_med={rec['cold_px_med_med']:.2f} cold_slot_entry_med={rec['cold_slot_entry_med_med']:.0f} "
                f"w4_med={rec['w4']['med']:.4f} w4_loss_vs_orig={rec['w4_loss_vs_orig_med_pct']:+.2f}% "
                f"w4_n_attempt_med={rec['w4_n_attempt_med']:.0f} w4_n_zero_med={rec['w4_n_zero_med']:.0f} "
                f"w4_n_taken_med={rec['w4_n_taken_med']:.0f} w4_zero_frac={rec['w4_zero_frac_med']:.4f} "
                f"w4_util_mean={rec['w4_util_mean_med']:.4f} w4_util_med={rec['w4_util_med_med']:.4f} "
                f"w4_px_med={rec['w4_px_med_med']:.2f} pooled_zero_frac={rec['pooled_zero_frac_med']:.4f} "
                f"rand_anchor2447={rec['rand_anchor_2447']:.4f} inc_vs_rand_anchor={rec['inc_vs_rand_anchor']:+.4f}")
    results["universes"][uname] = urec

log("NOTE 只标注不升级/撤销合并候选; 五线不重判; 整手随机/bootstrap/滚动未跑=未核实; 日再平衡成本未核实; 正式过线=0")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
