#!/usr/bin/env python3
"""2577 分红调整基准逐年超额: 合并对分红调整等权逐年超额与周t逐年奇偶, 判2570注记年代分布.
复用2570引擎原样(det冷门+W4 50/50日再平衡, 税后20%红利税div_factor=0.8合并 vs 税前gross分红调整等权,
代码末位奇偶不换分半, 不扫阈值, 不立新规则). 基线assert复现2570后才算逐年:
税后合并@0.5%中位奇2.1604/偶2.0890, 分红调整等权奇1.4635/偶1.4796, 周差t奇0.683/偶0.549,
逐年合并/等权倍数逐数assert(2570 report/results).
逐年口径(事前写定): 年倍数=年内末日净值/年内首日前一日净值(2021首日基=1, 同2570 seg_year_curve);
合并年倍数主报30种子中位(附p10/p90), 等权单曲线; 超额比=合并年中位/等权年倍数, 超额差=合并年中位-等权年倍数;
对数超额=log(超额比), 年代集中度=各年对数超额占净和/正部和份额, top1/top2正部份额, 分段(2021-23/2024-25/2024-26/
2021-25)连乘超额比, 逐年剔一连乘比(全报不挑年). 周差t逐年: 303周(ISO周分组同2570)按周内首个交易日所属年归年,
年内周差=合并中位曲线周收益-分红调整等权周收益, t=mean/(sd/sqrt(n)); 2026为残年(净值至2026-11-30)单独标注.
只诊断2570注记(对分红调整等权周差t不显著)的年代分布; 2570只带注记不升级, 正式过线=0.
执行/真实滑点/滚动样本外/等权税负未核实. 需pyarrow: 见report复跑命令.
"""
import hashlib, itertools, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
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
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("PARAMS_DET_COLD Hd=10d K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 gate=MA20above nhist>=120 (基线原样不扰动)")
log("DIV daily_bs preclose=除息/除权参考价; div=prevclose_raw-preclose*J(J=面板ratio跳变,送转倍数); y=div/prevclose_raw; 事件y>0.0005; 现金闲置至离场; 主报税前附20%红利税敏感性")
log("NOTE 2577只诊断逐年超额年代分布; 奇偶不换/不扫阈值; 2570只带注记不升级, 正式过线=0; 执行/真实滑点/滚动样本外/等权税负未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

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

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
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

def run_cold_det(cands_, a, b, K=8, Hd=10, div_factor=0.0):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [np.zeros(nc) for _ in range(K)]; div_ev = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; ntr_div = 0; div_frac_sum = 0.0
    slot_fac = [[] for _ in range(K)]
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1; enday[j] = t
                        div_acc[j] = np.zeros(nc); div_ev[j] = 0
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] = div_acc[j] + cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
                div_ev[j] += 1
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                if div_ev[j] > 0:
                    ntr_div += 1; div_frac_sum += float(div_acc[j][CI]/cap[j][CI]) if cap[j][CI] else 0.0
                slot_fac[j].append(float((1+r-COSTS[CI]) + (div_acc[j][CI]/cap[j][CI] if cap[j][CI] else 0.0)))
                cap[j] = cap[j]*(1+r-np.array(COSTS)) + div_acc[j]
                ntr += 1; hold[j] = -1; div_acc[j] = np.zeros(nc); div_ev[j] = 0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum(0)
    open_fac = [float(P[b, hold[j]]/ent_adj[j] + (div_acc[j][CI]/cap[j][CI] if cap[j][CI] else 0.0)) if hold[j] >= 0 else 1.0 for j in range(K)]
    return eq, dict(ntr=ntr, nent=nent, ntr_div=ntr_div, div_frac_sum=div_frac_sum,
                    slot_fac=slot_fac, open_fac=open_fac)

def run_cold_random(cands_, a, b, seed, K=8, Hd=10, div_factor=0.8):
    """随机冷门袖@0.5%单档: 同门同槽同持仓期, 候选均匀无放回抽填空槽(2534 elig随机/2546同池随机同分布)."""
    cost = COSTS[CI]
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [0.0]*K
    eq = np.zeros(b-a+1); ntr = 0
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    rng = np.random.default_rng((seed, t))
                    pick = rng.choice(cl, size=min(len(free), len(cl)), replace=False)
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; exd[j] = t+Hd; enday[j] = t
                        div_acc[j] = 0.0
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] += cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] = cap[j]*(1+r-cost) + div_acc[j]
                ntr += 1; hold[j] = -1; div_acc[j] = 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum()
    return eq, ntr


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
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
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
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

# ---- 除息识别: daily_bs preclose 参考价 ----
F3 = f"{W}/data/daily_bs.parquet"
h = hashlib.sha256()
with open(F3, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
log(f"INPUT {F3} sha256={h.hexdigest()} bytes={os.path.getsize(F3)}")
assert h.hexdigest() == "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc", "SHA mismatch STOP"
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
log(f"DIV_ALIGN parquet_rows={len(df)} matched_panel={int(ok.sum())} PRE_finite={int(np.isfinite(PRE).sum())} "
    f"RAW_finite={int(np.isfinite(RAW).sum())}")
ratio = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/np.where(RAW > 0, RAW, np.nan), np.nan)
prev_raw = pd.DataFrame(CL).ffill().shift(1).values
prev_ratio = pd.DataFrame(ratio).ffill().shift(1).values
with np.errstate(invalid="ignore", divide="ignore"):
    Jm = np.where(np.isfinite(ratio) & np.isfinite(prev_ratio) & (prev_ratio > 0), ratio/prev_ratio, 1.0)
    DIV = prev_raw - PRE*Jm
    Yall = DIV/prev_raw
    GAP = PRE/prev_raw - 1
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
win = np.zeros(T, bool); win[s0:e0+1] = True
sel = win[:, None] & main[None, :] & np.isfinite(GAP)
ev = sel & (Yall > 0.0005); cash = ev & (Jm <= 1.001); split_ev = ev & (Jm > 1.001)
neg = sel & (Yall < -0.0005)
log(f"DIV_FUNNEL window_main_stockdays_with_preclose={int(sel.sum())} events_y_gt_0.0005={int(ev.sum())} "
    f"cash_only={int(cash.sum())} split_plus_cash={int(split_ev.sum())} neg_y_lt_-0.0005={int(neg.sum())} "
    f"payer_stocks={int((ev.sum(0) > 0).sum())} of main={int(main.sum())}")
for th in (0.0001, 0.001):
    log(f"DIV_THRESH_SENS y>{th} events={int((sel & (Yall > th)).sum())} (只报计数, 不挑阈值)")
for nm, mk in (("cash", cash), ("split_cash", split_ev), ("all", ev)):
    y = Yall[mk]
    log(f"DIV_YIELD {nm} n={len(y)} mean={y.mean():.4f} quantiles=" +
        ",".join(f"{q}:{np.quantile(y, q):.4f}" for q in (0, .1, .25, .5, .75, .9, .99, 1)))
div_cash = DIV[cash]
log(f"DIV_AMOUNT cash_only div_per_share quantiles=" +
    ",".join(f"{q}:{np.quantile(div_cash, q):.4f}" for q in (0, .25, .5, .75, .99, 1)) +
    f" frac_multiple_0.01={np.mean(np.abs(div_cash*100-np.round(div_cash*100)) < 0.01):.4f}")
# 验证: 除息日收盘RAW/面板收益(含市场) vs -y; 加回y后应近0
Rraw = np.full_like(C, np.nan); Rraw[1:] = Cf[1:]/Cf[:-1]-1
mon = np.array([int(x[5:7]) for x in days])
jj = sel & np.isin(mon, [6, 7])[:, None] & ~ev & np.isfinite(Rraw)
log(f"DIV_VALIDATE cash_exdiv_close_ret mean={np.nanmean(Rraw[cash]):.4f} median={np.nanmedian(Rraw[cash]):.4f} "
    f"mean_y={Yall[cash].mean():.4f} ret_plus_y_mean={np.nanmean(Rraw[cash]+Yall[cash]):.4f} "
    f"split_cash ret_mean={np.nanmean(Rraw[split_ev]):.4f} ret_plus_y_mean={np.nanmean(Rraw[split_ev]+Yall[split_ev]):.4f} "
    f"JunJul_nonevent_ret_mean={np.nanmean(Rraw[jj]):.4f} n={int(jj.sum())}")
assert np.mean(np.abs(div_cash*100-np.round(div_cash*100)) < 0.01) > 0.99
assert abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP"
div_by_year = {}
for y in range(2021, 2027):
    mk = ev & (yrs == y)[:, None]
    div_by_year[str(y)] = dict(events=int(mk.sum()), cash=int((cash & (yrs == y)[:, None]).sum()),
        stocks=int((mk.sum(0) > 0).sum()), mean_y=float(Yall[mk].mean()) if mk.sum() else None)
    log(f"DIV_YEAR {y} events={div_by_year[str(y)]['events']} cash={div_by_year[str(y)]['cash']} "
        f"stocks={div_by_year[str(y)]['stocks']} mean_y={div_by_year[str(y)]['mean_y']:.4f}")
log(f"DIV_MONTH events_by_month=" + ",".join(
    f"{m:02d}:{int((ev & (mon == m)[:, None]).sum())}" for m in range(1, 13)))

def yearly_mult(curve):
    out = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out[str(y)] = float(curve[idx[-1]]/base)
    return out
def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())
def ann_uplift(ratio_):
    return float(ratio_**(252.0/ND)-1)

results = dict(
    task="2577 yearly excess vs dividend-adjusted EW: merged(det+W4 50/50) tax20 dividend-adjusted vs gross dividend-adjusted EW, yearly (2021-2026, 2026 partial to 2026-11-30) multiples/excess ratio+diff/within-year weekly diff t by code-last-digit parity, era concentration of 2570 annotation, diagnostic only, formal_pass=0",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
    costs=list(COSTS),
    div_method="div=prevclose_raw-preclose*J, J=panel ratio(C/RAW) jump (split factor), y=div/prevclose_raw, event y>0.0005; holdings crossing ex-div (en<t<=ex) credited y*prev-day position value, cash idle to exit then compounded; gross main, 20% dividend-tax sensitivity for cold/W4 (holding<=1m), EW gross only (tax 未核实)",
    div_events=dict(window_main_stockdays=int(sel.sum()), events=int(ev.sum()), cash_only=int(cash.sum()),
        split_plus_cash=int(split_ev.sum()), neg_anomaly=int(neg.sum()),
        payer_stocks=int((ev.sum(0) > 0).sum()),
        cash_y_mean=float(Yall[cash].mean()), cash_y_median=float(np.median(Yall[cash])),
        cash_exdiv_close_ret_mean=float(np.nanmean(Rraw[cash])),
        cash_ret_plus_y_mean=float(np.nanmean(Rraw[cash]+Yall[cash])),
        by_year=div_by_year),
    trials="2 halves x (det 1 path + W4 30 seeds + EW) x (baseline/tax20) three costs for baseline assert; yearly diagnostic @0.5% only (6 years x 2 halves); no threshold scan, no rule change, no new rule; split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
    random_control="本项未做随机对照(2570 elig随机/同池随机结果见2570, 不重跑)", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    ev_h = ev & pm[None, :]
    log(f"DIV_HALF {uname} events={int(ev_h.sum())} cash={int((cash & pm[None, :]).sum())} "
        f"mean_y={Yall[ev_h].mean():.4f} payer_stocks={int((ev_h.sum(0) > 0).sum())}")
    elig = make_elig_base(3.0) & pm[None, :]
    mask0 = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
            & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask0[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask0[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main & pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    cands = cands_by_entry(mask0)
    # EW baseline + gross adjusted
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    m_ew = main & pm[None, :] & traded & ~bad
    mr_adj = np.array([ (Rc[t, m_ew[t]] + YDIV[t, m_ew[t]]).mean() if m_ew[t].any() else 0 for t in range(T)])
    ew_adj_curve = np.cumprod(1+mr_adj[s0:e0+1])
    ew_events_in = int((m_ew[s0:e0+1] & (YDIV[s0:e0+1] > 0)).sum())
    log(f"EQW_ADJ {uname} baseline={EQW[uname]['terminal']:.4f} gross_adj={ew_adj_curve[-1]:.4f} "
        f"uplift_ratio={ew_adj_curve[-1]/EQW[uname]['terminal']:.4f} ann_uplift={ann_uplift(ew_adj_curve[-1]/EQW[uname]['terminal']):.4f} "
        f"mdd_adj={mdd_of(ew_adj_curve):.4f} events_in_ew={ew_events_in} yearly_adj=" +
        ",".join(f"{y}:{v:.4f}" for y, v in yearly_mult(ew_adj_curve).items()))
    # sleeves by div_factor: 0 baseline, 1 gross, 0.8 tax20
    sleeve = {}
    for label, factor in (("baseline", 0.0), ("tax20", 0.8)):
        det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10, div_factor=factor)
        if label == "tax20": tax20_det_st = det_st
        w4_r = {}; w4_fin = {}; w4_trades_med = None; w4_div_med = None; w4_divfrac_med = None
        for cost in COSTS:
            runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30), div_factor=factor)
            if cost == 0.005: w4_runs_keep = runs
            cur = np.array([r["curve"] for r in runs])
            w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
            if cost == 0.005:
                w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
                w4_div_med = float(np.median([sum(1 for z in r["trades"] if z["div_ev"] > 0) for r in runs]))
                w4_divfrac_med = float(np.median([sum(z["f"]*z["div_frac"] for z in r["trades"]) for r in runs]))
        by_cost = {}
        for c, cost in enumerate(COSTS):
            r_cold = daily_ret(det_eq[:, c][None, :])[0]
            merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
            fin = merged[:, -1]
            ext = np.hstack([np.ones((len(merged), 1)), merged])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            segs_m, yrs_m = seg_year_curve(merged)
            med_curve = np.median(merged, axis=0)
            wk_m = weekly_curves(med_curve[None, :])[0]
            wk_e = weekly_curves(EQW[uname]["curve"][None, :])[0]
            wk_ea = weekly_curves(ew_adj_curve[None, :])[0]
            if label == "tax20" and cost == 0.005:
                tax20_merged_curves = merged; tax20_det_curve = det_eq[:, c].copy()
                tax20_w4_runs = w4_runs_keep
            by_cost[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
                det_mdd=mdd_of(det_eq[:, c]), det_yearly=yearly_mult(det_eq[:, c]),
                w4_med=float(np.median(w4_fin[cost])),
                wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e),
                wk_t_diff_vs_eqw_adj=wk_t(wk_m-wk_ea))
            log(f"SLEEVE {uname} {label} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin, 10):.4f} "
                f"p90={np.percentile(fin, 90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
                f"seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" +
                ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) +
                f" det_cold={det_eq[-1, c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} "
                f"wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f} wk_t_diff_vs_eqw_adj={wk_t(wk_m-wk_ea):.3f}")
        sleeve[label] = dict(by_cost=by_cost, cold_trades=int(det_st["ntr"]),
            cold_entries=int(det_st["nent"]), cold_trades_with_div=int(det_st["ntr_div"]),
            cold_div_frac_sum=float(det_st["div_frac_sum"]),
            w4_trades_med=w4_trades_med, w4_trades_with_div_med=w4_div_med,
            w4_div_frac_sum_med=w4_divfrac_med, w4_fin05=[float(x) for x in w4_fin[0.005]])
        log(f"DIV_CAPTURE {uname} {label} cold_trades={det_st['ntr']} cold_with_div={det_st['ntr_div']} "
            f"cold_div_frac_sum@0.5={det_st['div_frac_sum']:.4f} w4_trades_med={w4_trades_med:.0f} "
            f"w4_with_div_med={w4_div_med:.0f} w4_div_frac_sum_med={w4_divfrac_med:.4f}")
    base05 = sleeve["baseline"]["by_cost"]["0.005"]
    assert round(base05["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(base05["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={base05['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} "
        f"det05={base05['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={EQW[uname]['terminal']:.4f} "
        f"expect={EXP_EQW[uname]} OK")
    for label in ("tax20",):
        sr = np.array(sleeve[label]["w4_fin05"])/np.array(sleeve["baseline"]["w4_fin05"])
        log(f"W4_SEED_UPLIFT {uname} {label} @0.5 ratio med={np.median(sr):.4f} p10={np.percentile(sr, 10):.4f} "
            f"p90={np.percentile(sr, 90):.4f} frac_gt1={np.mean(sr > 1.0001):.4f} max={sr.max():.4f}")
    uplift = {}
    for label in ("tax20",):
        u = {}
        for cost in COSTS:
            b = sleeve["baseline"]["by_cost"][str(cost)]; a = sleeve[label]["by_cost"][str(cost)]
            u[str(cost)] = dict(
                merge_ratio=a["merge_med"]/b["merge_med"], merge_ann=ann_uplift(a["merge_med"]/b["merge_med"]),
                det_ratio=a["det_cold"]/b["det_cold"], det_ann=ann_uplift(a["det_cold"]/b["det_cold"]),
                w4_ratio=a["w4_med"]/b["w4_med"], w4_ann=ann_uplift(a["w4_med"]/b["w4_med"]))
            log(f"UPLIFT {uname} {label} cost={cost} merge {b['merge_med']:.4f}->{a['merge_med']:.4f} "
                f"ratio={u[str(cost)]['merge_ratio']:.4f} ann={u[str(cost)]['merge_ann']:.4f} "
                f"det {b['det_cold']:.4f}->{a['det_cold']:.4f} ratio={u[str(cost)]['det_ratio']:.4f} ann={u[str(cost)]['det_ann']:.4f} "
                f"w4 {b['w4_med']:.4f}->{a['w4_med']:.4f} ratio={u[str(cost)]['w4_ratio']:.4f} ann={u[str(cost)]['w4_ann']:.4f}")
        uplift[label] = u

    # ---- 2577 逐年超额: 税后合并@0.5% vs 分红调整等权, 奇偶逐年 ----
    EXP_TAX20_MED = {"odd": 2.1604, "even": 2.0890}
    EXP_EW_ADJ = {"odd": 1.4635, "even": 1.4796}
    EXP_WK_T = {"odd": 0.683, "even": 0.549}
    EXP_YEARLY_MERGE = {"odd": [1.1344, 1.1823, 1.2047, 1.0725, 1.2234, 1.0541],
                        "even": [1.1579, 1.3114, 1.0487, 1.0039, 1.3915, 0.9543]}
    EXP_YEARLY_EW = {"odd": [1.2617, 0.9587, 1.0403, 1.0369, 1.3230, 0.8478],
                     "even": [1.2743, 0.9532, 1.0389, 1.0283, 1.3245, 0.8610]}
    t05 = sleeve["tax20"]["by_cost"]["0.005"]
    assert round(t05["merge_med"], 4) == EXP_TAX20_MED[uname], "tax20 merge med vs 2570 mismatch STOP"
    ew_adj_term = float(ew_adj_curve[-1])
    assert round(ew_adj_term, 4) == EXP_EW_ADJ[uname], "ew adj vs 2570 mismatch STOP"
    assert round(t05["wk_t_diff_vs_eqw_adj"], 3) == EXP_WK_T[uname], "wk t vs 2570 mismatch STOP"
    for k, y in enumerate(range(2021, 2027)):
        assert round(t05["yearly"][k], 4) == EXP_YEARLY_MERGE[uname][k], f"yearly merge {y} vs 2570 STOP"
        assert round(yearly_mult(ew_adj_curve)[str(y)], 4) == EXP_YEARLY_EW[uname][k], f"yearly ew {y} vs 2570 STOP"
    log(f"REPRO2570 {uname} tax20_merge_med05={t05['merge_med']:.4f} ew_adj={ew_adj_term:.4f} "
        f"wk_t_diff={t05['wk_t_diff_vs_eqw_adj']:.3f} yearly_merge/ew逐数OK")
    med_curve = np.median(tax20_merged_curves, axis=0)
    wk_med = weekly_curves(med_curve[None, :])[0]
    wk_ewadj = weekly_curves(ew_adj_curve[None, :])[0]
    wk_diff = wk_med - wk_ewadj
    assert abs(wk_t(wk_diff) - t05["wk_t_diff_vs_eqw_adj"]) < 1e-9
    wk_year = [int(dts[idx[0]][:4]) for idx in GROUPS]  # 周按周内首个交易日所属年归年
    yearly = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base_seed = tax20_merged_curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(tax20_merged_curves))
        seed_mult = tax20_merged_curves[:, idx[-1]]/base_seed
        merge_med = float(np.median(seed_mult))
        ew_mult = float(yearly_mult(ew_adj_curve)[str(y)])
        ratio = merge_med/ew_mult; diff = merge_med-ew_mult
        wi = [k for k, wy in enumerate(wk_year) if wy == y]
        wd = wk_diff[wi]
        yearly[str(y)] = dict(
            partial=bool(y == 2026), start=dts[idx[0]], end=dts[idx[-1]],
            ndays=len(idx), nweeks=len(wi),
            merge_med=merge_med, merge_p10=float(np.percentile(seed_mult, 10)),
            merge_p90=float(np.percentile(seed_mult, 90)),
            merge_seed_frac_above_ew=float(np.mean(seed_mult > ew_mult)),
            ew_adj=ew_mult, excess_ratio=float(ratio), excess_diff=float(diff),
            log_excess=float(np.log(ratio)),
            wk_diff_mean=float(wd.mean()), wk_diff_sd=float(wd.std(ddof=1)),
            wk_diff_t=wk_t(wd), wk_diff_win_frac=float(np.mean(wd > 0)),
            wk_merge_mean=float(wk_med[wi].mean()), wk_merge_t_vs0=wk_t(wk_med[wi]),
            wk_ew_mean=float(wk_ewadj[wi].mean()))
        log(f"YEARLY {uname} {y}{'残年' if y==2026 else ''} {dts[idx[0]]}..{dts[idx[-1]]} ndays={len(idx)} nweeks={len(wi)} "
            f"merge_med={merge_med:.4f} p10={np.percentile(seed_mult,10):.4f} p90={np.percentile(seed_mult,90):.4f} "
            f"seed_frac_above_ew={np.mean(seed_mult>ew_mult):.3f} ew_adj={ew_mult:.4f} "
            f"excess_ratio={ratio:.4f} excess_diff={diff:+.4f} log_excess={np.log(ratio):+.4f} "
            f"wk_diff_mean={wd.mean():+.5f} wk_diff_sd={wd.std(ddof=1):.5f} wk_diff_t={wk_t(wd):+.3f} "
            f"wk_win={np.mean(wd>0):.3f} wk_merge_t_vs0={wk_t(wk_med[wi]):+.3f}")
    logs_arr = np.array([yearly[str(y)]["log_excess"] for y in range(2021, 2027)])
    pos = np.where(logs_arr > 0, logs_arr, 0.0); neg = np.where(logs_arr < 0, logs_arr, 0.0)
    net = float(logs_arr.sum()); pos_sum = float(pos.sum()); neg_sum = float(neg.sum())
    order = np.argsort(-pos)
    def seg_prod(y0, y1):
        return float(np.exp(sum(yearly[str(y)]["log_excess"] for y in range(y0, y1+1))))
    conc = dict(
        log_excess_net=net, log_excess_pos_sum=pos_sum, log_excess_neg_sum=neg_sum,
        prod_yearly_excess_ratio=float(np.exp(net)),
        terminal_ratio=float(t05["merge_med"]/ew_adj_term),
        prod_yearly_merge_med=float(np.prod([yearly[str(y)]["merge_med"] for y in range(2021, 2027)])),
        merge_terminal_med=float(t05["merge_med"]),
        prod_yearly_ew=float(np.prod([yearly[str(y)]["ew_adj"] for y in range(2021, 2027)])),
        ew_terminal=float(ew_adj_term),
        years_excess_gt1=int(sum(1 for y in range(2021, 2027) if yearly[str(y)]["excess_ratio"] > 1)),
        years_wk_t_pos=int(sum(1 for y in range(2021, 2027) if yearly[str(y)]["wk_diff_t"] > 0)),
        share_of_net={str(y): float(yearly[str(y)]["log_excess"]/net) if net else None for y in range(2021, 2027)},
        share_of_pos={str(y): float(max(yearly[str(y)]["log_excess"], 0.0)/pos_sum) if pos_sum else None for y in range(2021, 2027)},
        top1_pos_year=int(2021+order[0]), top1_pos_share=float(pos[order[0]]/pos_sum) if pos_sum else None,
        top2_pos_years=[int(2021+order[0]), int(2021+order[1])],
        top2_pos_share=float((pos[order[0]]+pos[order[1]])/pos_sum) if pos_sum else None,
        seg_prod_ratio={"2021-23": seg_prod(2021, 2023), "2024-25": seg_prod(2024, 2025),
                        "2024-26": seg_prod(2024, 2026), "2021-25": seg_prod(2021, 2025),
                        "2021-26": seg_prod(2021, 2026)},
        leave_one_year_out_prod_ratio={str(y): float(np.exp(net-yearly[str(y)]["log_excess"])) for y in range(2021, 2027)})
    log(f"CONC {uname} years_excess_gt1={conc['years_excess_gt1']}/6 years_wk_t_pos={conc['years_wk_t_pos']}/6 "
        f"log_net={net:+.4f} log_pos={pos_sum:+.4f} log_neg={neg_sum:+.4f} "
        f"prod_yearly_ratio={np.exp(net):.4f} terminal_ratio={t05['merge_med']/ew_adj_term:.4f} "
        f"prod_merge_med={conc['prod_yearly_merge_med']:.4f} vs terminal_med={t05['merge_med']:.4f} "
        f"prod_ew={conc['prod_yearly_ew']:.4f} vs ew_terminal={ew_adj_term:.4f}")
    log(f"CONC {uname} share_of_net=" + ",".join(f"{y}:{conc['share_of_net'][str(y)]:+.3f}" for y in range(2021, 2027)) +
        f" top1={conc['top1_pos_year']}:{conc['top1_pos_share']:.3f} top2={conc['top2_pos_years']}:{conc['top2_pos_share']:.3f} (正部份额)")
    log(f"CONC {uname} seg_prod_ratio " + " ".join(f"{k}={v:.4f}" for k, v in conc["seg_prod_ratio"].items()) +
        " leave_one_out " + ",".join(f"-{y}:{conc['leave_one_year_out_prod_ratio'][str(y)]:.4f}" for y in range(2021, 2027)))
    yearly_rec = dict(cost=0.005, merge_terminal_med=float(t05["merge_med"]), ew_adj_terminal=ew_adj_term,
        ratio_terminal=float(t05["merge_med"]/ew_adj_term), diff_terminal=float(t05["merge_med"]-ew_adj_term),
        wk_t_diff_full=float(t05["wk_t_diff_vs_eqw_adj"]), wk_t_vs0_full=float(t05["wk_t_vs0"]),
        nweeks_full=len(GROUPS), yearly=yearly, concentration=conc,
        method="年倍数=年末/年首前一日(2021基=1); 合并30种子中位; 超额比=合并/等权, 差=合并-等权; 周按首个交易日年归年, 年内周差t同2570 wk_t; 2026残年至2026-11-30")

    results["universes"][uname] = dict(
        univ_main=int((main & pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        div_events_half=int(ev_h.sum()), div_mean_y_half=float(Yall[ev_h].mean()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        eqw=dict(terminal=EQW[uname]["terminal"], mdd=EQW[uname]["mdd"],
                 gross_adj_terminal=float(ew_adj_curve[-1]), gross_adj_mdd=mdd_of(ew_adj_curve),
                 uplift_ratio=float(ew_adj_curve[-1]/EQW[uname]["terminal"]),
                 ann_uplift=ann_uplift(ew_adj_curve[-1]/EQW[uname]["terminal"]),
                 events_in_ew=ew_events_in, yearly_adj=yearly_mult(ew_adj_curve),
                 yearly_base=yearly_mult(EQW[uname]["curve"])),
        sleeves=sleeve, uplift=uplift, yearly_excess=yearly_rec)

_lo = np.array([results["universes"]["odd"]["yearly_excess"]["yearly"][str(y)]["log_excess"] for y in range(2021, 2027)])
_le = np.array([results["universes"]["even"]["yearly_excess"]["yearly"][str(y)]["log_excess"] for y in range(2021, 2027)])
_to = np.array([results["universes"]["odd"]["yearly_excess"]["yearly"][str(y)]["wk_diff_t"] for y in range(2021, 2027)])
_te = np.array([results["universes"]["even"]["yearly_excess"]["yearly"][str(y)]["wk_diff_t"] for y in range(2021, 2027)])
results["cross_half"] = dict(
    log_excess_corr_odd_even=float(np.corrcoef(_lo, _le)[0, 1]),
    wk_t_corr_odd_even=float(np.corrcoef(_to, _te)[0, 1]),
    years_both_excess_gt1=[y for y in range(2021, 2027) if _lo[y-2021] > 0 and _le[y-2021] > 0],
    years_both_excess_lt1=[y for y in range(2021, 2027) if _lo[y-2021] < 0 and _le[y-2021] < 0],
    years_sign_agree=int(sum(1 for k in range(6) if np.sign(_lo[k]) == np.sign(_le[k]))))
log(f"CROSS_HALF log_excess_corr={results['cross_half']['log_excess_corr_odd_even']:.3f} "
    f"wk_t_corr={results['cross_half']['wk_t_corr_odd_even']:.3f} "
    f"both_gt1={results['cross_half']['years_both_excess_gt1']} both_lt1={results['cross_half']['years_both_excess_lt1']} "
    f"sign_agree={results['cross_half']['years_sign_agree']}/6")
log("NOTE 2577只诊断年代分布; 2570只带注记不升级, formal_pass=0; EW dividend-adjusted gross (EW tax 未核实); 2026残年; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
