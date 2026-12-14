"""2587 冷门2025偶增量个股归因(只诊断, 正式过线=0): 2581偶2025 det对同池随机
对数差+0.1817(det年倍数1.4857 vs 随机30种子年倍数中位1.2388, 占偶正年对数差和89.4%)
拆到个股贡献与池构成, 判单股集中还是普涨. 引擎/分红税后口径/代码末位奇偶分半/同池随机
构造(2546/2570/2574/2581: 同池同门同8槽持10日均匀无放回, seed0..29同种子同抽样,
税后分红调整@0.5%)全同2581原样重跑并assert基线(det冷门袖终值奇1.9249/偶2.3037,
同池随机袖中位奇1.9079/偶2.0872, 偶2025 det1.4857/随机中位1.2388/对数差+0.1817)后才归因;
本项唯一新增=记录偶det与偶同池随机30种子的逐槽逐日持仓价值(不改任何交易/RNG逻辑).
归因口径(事前写定): 2025年内逐日, 每槽价值增量归到当日该槽股票(入场/持有/离场日均归该股,
现金槽增量0), 个股当日对数贡献=槽增量/前日净值*log(1+R_t)/R_t(R_t=当日袖收益, R_t=0取因子1),
逐日逐股精确加总=袖2025对数年倍数(det与每一种子各assert). 个股excess=det贡献-30种子贡献均值
(随机期望), 合计=log(det年倍数)-mean_seed log(随机年倍数); 与2581头条log(det/随机年倍数中位)
=+0.1817之差为中位vs几何均值桥接项, 明报; 集中度占比在两种口径下同比例缩放不变.
判定标准(事前写定): top1占正excess和>=50%或top3>=70%判单股/少数集中; top5<50%且正excess
股票>=30只判普涨型分散; 否则中间/少数股倾斜. 池构成: 2025偶候选池(信号日mask与入场日
可交易池)股票日/唯一股/池规模, det入场与随机期望入场的amt_raw/r20/off60/RAW价/池内amt分位
分布、板块前缀与末位构成、重复入场、槽占用. 不换分半、不扫阈值、不立新规则; 只诊断不判
五线不报过线候选; 执行/真实滑点/滚动样本外未核实. 需pyarrow: 见report复跑命令.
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
log("NOTE 2587只诊断: 2581引擎原样+偶2025个股归因, 基线assert后拆det对同池随机期望; 判定标准事前写定(top1>=50%正部或top3>=70%=单股/少数集中; top5<50%且正excess>=30只=普涨型分散; 否则中间); 不换分半不扫阈值, 不判五线不报过线候选, 正式过线=0; 执行/真实滑点/滚动样本外未核实")
log("NOTE 2581基线只诊断: 2574引擎原样, 基线assert(det/同池随机袖终值奇1.9249/1.9079 偶2.3037/2.0872)后逐年拆冷门det对同池随机增量奇偶; 不换分半不扫阈值, 不判五线不报过线候选, 正式过线=0; 执行/真实滑点/滚动样本外未核实")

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

def run_cold_det(cands_, a, b, K=8, Hd=10, div_factor=0.0):  # 2587: 附带记录逐槽逐日价值/持仓(不改逻辑)
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [np.zeros(nc) for _ in range(K)]; div_ev = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; ntr_div = 0; div_frac_sum = 0.0
    slot_fac = [[] for _ in range(K)]
    slot_val = np.zeros((b-a+1, K)); slot_stock = np.full((b-a+1, K), -1, int)
    slot_entry = np.full((b-a+1, K), -1, int); entries_rec = []; exits_rec = []
    cap_entry = [0.0]*K
    for t in range(a, b+1):
        entered_today = [-1]*K; exited_today = [-1]*K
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
                        entered_today[j] = i; cap_entry[j] = float(cap[j][CI])
                        entries_rec.append(dict(t=int(t), i=int(i), slot=int(j), cap_entry=float(cap[j][CI])))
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
                exits_rec.append(dict(entry_t=int(enday[j]), exit_t=int(t), i=int(i), slot=int(j),
                    cap_entry=float(cap_entry[j]),
                    factor=float((1+r-COSTS[CI]) + (div_acc[j][CI]/cap_entry[j] if cap_entry[j] else 0.0)),
                    div_ev=int(div_ev[j])))
                exited_today[j] = i
                ntr += 1; hold[j] = -1; div_acc[j] = np.zeros(nc); div_ev[j] = 0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum(0)
        for j in range(K):
            slot_val[t-a, j] = v[j][CI]
            act = entered_today[j] if entered_today[j] >= 0 else (exited_today[j] if exited_today[j] >= 0 else hold[j])
            slot_stock[t-a, j] = act
            slot_entry[t-a, j] = enday[j] if act >= 0 else -1
    open_fac = [float(P[b, hold[j]]/ent_adj[j] + (div_acc[j][CI]/cap[j][CI] if cap[j][CI] else 0.0)) if hold[j] >= 0 else 1.0 for j in range(K)]
    return eq, dict(ntr=ntr, nent=nent, ntr_div=ntr_div, div_frac_sum=div_frac_sum,
                    slot_fac=slot_fac, open_fac=open_fac, slot_val=slot_val,
                    slot_stock=slot_stock, slot_entry=slot_entry,
                    entries=entries_rec, exits=exits_rec,
                    open_hold=[int(h) for h in hold], open_entry=[int(x) for x in enday])

def run_cold_random(cands_, a, b, seed, K=8, Hd=10, div_factor=0.8, record=False):
    """随机冷门袖@0.5%单档: 同门同槽同持仓期, 候选均匀无放回抽填空槽(2534 elig随机/2546同池随机同分布)."""
    cost = COSTS[CI]
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [0.0]*K
    eq = np.zeros(b-a+1); ntr = 0
    slot_val = np.zeros((b-a+1, K)); slot_stock = np.full((b-a+1, K), -1, int)
    slot_entry = np.full((b-a+1, K), -1, int); entries_rec = []; exits_rec = []
    cap_entry = [0.0]*K
    for t in range(a, b+1):
        entered_today = [-1]*K; exited_today = [-1]*K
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
                        entered_today[j] = i; cap_entry[j] = float(cap[j])
                        entries_rec.append(dict(t=int(t), i=int(i), slot=int(j), cap_entry=float(cap[j])))
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] += cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                exits_rec.append(dict(entry_t=int(enday[j]), exit_t=int(t), i=int(i), slot=int(j),
                    cap_entry=float(cap_entry[j]),
                    factor=float((1+r-cost) + (div_acc[j]/cap_entry[j] if cap_entry[j] else 0.0))))
                exited_today[j] = i
                cap[j] = cap[j]*(1+r-cost) + div_acc[j]
                ntr += 1; hold[j] = -1; div_acc[j] = 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum()
        if record:
            for j in range(K):
                slot_val[t-a, j] = v[j]
                act = entered_today[j] if entered_today[j] >= 0 else (exited_today[j] if exited_today[j] >= 0 else hold[j])
                slot_stock[t-a, j] = act
                slot_entry[t-a, j] = enday[j] if act >= 0 else -1
    if record:
        return eq, ntr, dict(slot_val=slot_val, slot_stock=slot_stock, slot_entry=slot_entry,
                             entries=entries_rec, exits=exits_rec,
                             open_hold=[int(h) for h in hold], open_entry=[int(x) for x in enday])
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
    task="2587 cold 2025 even-increment per-stock attribution (diagnostic only, formal_pass=0): 2581 even-2025 det-vs-samepool-random log increment +0.1817 (det 1.4857 vs random-median 1.2388, 89.4% of positive-year log sum) decomposed to per-stock daily log contributions (det actual holdings vs 30-seed random expectation, exact add-up to log yearly multiples, median-vs-geomean bridge reported) plus 2025 pool composition, judging single-stock concentration vs broad-based; engine/baseline asserts same as 2581; predecessor task: 2581 cold-sleeve even-increment era decomposition (diagnostic only, formal_pass=0): 2574 det-vs-samepool-random cold sleeve increment even+0.2164 vs odd+0.0170, decompose by year 2021..2026 (2026 partial to 2026-11-30) det yearly multiple vs samepool-random yearly median (2546/2570 construction seeds0..29), log increment and positive-part concentration, tax20 dividend-adjusted @0.5%, code-last-digit parity, engine/baseline asserts same as 2574",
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
    trials="2587: 2581 engine rerun for baseline asserts + even-2025 per-stock attribution (det + 30 samepool seeds recorded holdings, no new parameters, no threshold scan, split=code_last_digit_only, verdict thresholds pre-stated in docstring); predecessor: 2574 engine rerun for baseline asserts (2 halves x det+W4 30seeds+EW x baseline/tax20 3costs + cold samepool30/elig30 + W4 randmain30 + Shapley30) + yearly decomposition 6 years x 2 halves on det vs samepool-random cold sleeve; no new parameters, no threshold scan; split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
    random_control="冷门同池随机30+elig随机30(背景); W4同入场日随机主板30; 均税后分红调整@0.5%", formal_pass=0, universes={})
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
    if uname == "even":
        EVEN_CTX = dict(cands=cands, mask0=mask0, elig=elig)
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
        if label == "tax20":
            tax20_det_st = det_st
            if uname == "even": EVEN_CTX["det_rec"] = det_st; EVEN_CTX["det_curve"] = det_eq[:, CI].copy()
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

    # ---- 2574 归因 @0.5% 税后分红调整 (构造事前写定见docstring) ----
    EXP_TAX20_MED = {"odd": 2.1604, "even": 2.0890}
    EXP_SAMEPOOL_MED = {"odd": 2.1685, "even": 1.9928}
    EXP_ELIG_MED = {"odd": 1.5578, "even": 1.4358}
    t05 = sleeve["tax20"]["by_cost"]["0.005"]
    assert round(t05["merge_med"], 4) == EXP_TAX20_MED[uname], "tax20 merge med vs 2570 mismatch STOP"
    log(f"REPRO2570 {uname} tax20_merge_med05={t05['merge_med']:.4f} expect={EXP_TAX20_MED[uname]} OK")
    ew_adj_term = float(ew_adj_curve[-1])
    det_term = float(t05["det_cold"]); r_det = daily_ret(tax20_det_curve[None, :])[0]
    w4_terms = np.array([r["terminal"] for r in tax20_w4_runs])
    w4_r = daily_ret(np.array([r["curve"] for r in tax20_w4_runs]))
    assert round(float(np.median(w4_terms)), 4) == round(t05["w4_med"], 4)
    # 冷门随机袖: 同池(主) + elig(背景), 与2570同种子同抽样; 存日收益供四组合
    cold_rand = {}
    for rname, rcands in (("samepool", cands), ("elig", cands_by_entry(elig))):
        curves, terms, ntrs = [], [], []
        for sd in range(30):
            if uname == "even" and rname == "samepool":
                req, rntr, rrec = run_cold_random(rcands, s0, e0, seed=sd, div_factor=0.8, record=True)
                EVEN_CTX.setdefault("rand_recs", []).append(rrec)
            else:
                req, rntr = run_cold_random(rcands, s0, e0, seed=sd, div_factor=0.8)
            curves.append(req); terms.append(float(req[-1])); ntrs.append(rntr)
        terms = np.array(terms); r_rand = daily_ret(np.array(curves))
        merged_terms = np.array([float(np.cumprod(1 + 0.5*r_rand[sd] + 0.5*w4_r[sd])[-1])
                                 for sd in range(30)])
        med_curve_r = np.median(np.array(curves), axis=0)
        wk_det = weekly_curves(tax20_det_curve[None, :])[0]
        wk_r = weekly_curves(med_curve_r[None, :])[0]
        cold_rand[rname] = dict(terms=terms, r=r_rand, merged_terms=merged_terms,
            med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
            p90=float(np.percentile(terms, 90)), mean=float(terms.mean()),
            det_inc_vs_med=float(det_term - np.median(terms)),
            det_pctile=float((np.sum(terms < det_term) + 0.5*np.sum(terms == det_term))/30*100),
            frac_rand_ge_det=float(np.mean(terms >= det_term)),
            trades_med=float(np.median(ntrs)),
            merged_med=float(np.median(merged_terms)),
            merged_p10=float(np.percentile(merged_terms, 10)),
            merged_p90=float(np.percentile(merged_terms, 90)),
            rand_inc_merged=float(t05["merge_med"] - np.median(merged_terms)),
            wk_t_det_vs_randmed=float(wk_t(wk_det - wk_r)))
        cr = cold_rand[rname]
        log(f"COLD_RAND {uname} {rname} det_term={det_term:.4f} rand_med={cr['med']:.4f} "
            f"p10={cr['p10']:.4f} p90={cr['p90']:.4f} mean={cr['mean']:.4f} "
            f"det_inc_vs_med={cr['det_inc_vs_med']:+.4f} det_pctile30={cr['det_pctile']:.1f} "
            f"frac_rand_ge_det={cr['frac_rand_ge_det']:.4f} trades_med={cr['trades_med']:.0f} "
            f"merged_rand_med={cr['merged_med']:.4f} rand_inc_merged={cr['rand_inc_merged']:+.4f} "
            f"wk_t_det_vs_randmed={cr['wk_t_det_vs_randmed']:.3f} seeds=30 tax20@0.5")
    assert round(cold_rand["samepool"]["merged_med"], 4) == EXP_SAMEPOOL_MED[uname], "samepool merged med vs 2570 STOP"
    assert round(cold_rand["elig"]["merged_med"], 4) == EXP_ELIG_MED[uname], "elig merged med vs 2570 STOP"
    log(f"REPRO2570_RAND {uname} samepool_merged_med={cold_rand['samepool']['merged_med']:.4f} "
        f"expect={EXP_SAMEPOOL_MED[uname]} elig_merged_med={cold_rand['elig']['merged_med']:.4f} "
        f"expect={EXP_ELIG_MED[uname]} OK")
    # W4 对照: 同入场日随机主板 (事前写定); W4本身=候选池随机, 无det选票
    sig_rand = {}
    for en in sig:
        t_ = en - 1
        idx = np.where(main & pm & valid[t_] & ~ISST[t_] & (Cf[t_] >= 3) & tradable_entry[en])[0]
        if len(idx): sig_rand[en] = idx
    pool_sz = np.array([len(v) for v in sig_rand.values()], float)
    runs_rw = run_w4_segment(sig_rand, s0, e0, cost=0.005, seeds=range(30), div_factor=0.8)
    rw_terms = np.array([r["terminal"] for r in runs_rw])
    rw_r = daily_ret(np.array([r["curve"] for r in runs_rw]))
    w4_tr_med = float(np.median([len(r["trades"]) for r in tax20_w4_runs]))
    rw_tr_med = float(np.median([len(r["trades"]) for r in runs_rw]))
    w4_f_med = float(np.median([z["f"] for r in tax20_w4_runs for z in r["trades"]]))
    rw_f_med = float(np.median([z["f"] for r in runs_rw for z in r["trades"]]))
    pair_frac = float(np.mean(w4_terms[:, None] > rw_terms[None, :]))
    wk_w4 = weekly_curves(np.median(np.array([r["curve"] for r in tax20_w4_runs]), axis=0)[None, :])[0]
    wk_rw = weekly_curves(np.median(np.array([r["curve"] for r in runs_rw]), axis=0)[None, :])[0]
    log(f"W4_RAND {uname} w4_med={np.median(w4_terms):.4f} p10={np.percentile(w4_terms,10):.4f} "
        f"p90={np.percentile(w4_terms,90):.4f} trades_med={w4_tr_med:.0f} lot_f_med={w4_f_med:.4f} "
        f"randmain_med={np.median(rw_terms):.4f} p10={np.percentile(rw_terms,10):.4f} "
        f"p90={np.percentile(rw_terms,90):.4f} mean={rw_terms.mean():.4f} trades_med={rw_tr_med:.0f} "
        f"lot_f_med={rw_f_med:.4f} pool_days={len(sig_rand)} pool_sz_med={np.median(pool_sz):.0f} "
        f"w4_inc_vs_randmain_med={np.median(w4_terms)-np.median(rw_terms):+.4f} "
        f"pair_frac_w4_gt_rand={pair_frac:.4f} wk_t_w4med_vs_randmed={wk_t(wk_w4-wk_rw):.3f} seeds=30 tax20@0.5")
    # 四组合逐种子 + Shapley (同池随机冷门 x 随机主板W4对照)
    M_dw = tax20_merged_curves[:, -1].copy()
    M_rw4 = cold_rand["samepool"]["merged_terms"].copy()
    r_rc = cold_rand["samepool"]["r"]
    M_drw = np.array([float(np.cumprod(1 + 0.5*r_det + 0.5*rw_r[sd])[-1]) for sd in range(30)])
    M_rr = np.array([float(np.cumprod(1 + 0.5*r_rc[sd] + 0.5*rw_r[sd])[-1]) for sd in range(30)])
    shap_cold = 0.5*((M_dw - M_rw4) + (M_drw - M_rr))
    shap_w4 = 0.5*((M_dw - M_drw) + (M_rw4 - M_rr))
    total_inc = M_dw - M_rr
    assert np.allclose(shap_cold + shap_w4, total_inc), "Shapley additivity fail STOP"
    log(f"COMBO {uname} M_det_w4_med={np.median(M_dw):.4f} M_randcold_w4_med={np.median(M_rw4):.4f} "
        f"M_det_randw4_med={np.median(M_drw):.4f} M_randcold_randw4_med={np.median(M_rr):.4f} "
        f"(中位差非加性, 逐种子Shapley才精确加总)")
    log(f"SHAPLEY {uname} total_inc_vs_double_random mean={total_inc.mean():+.4f} med={np.median(total_inc):+.4f} "
        f"cold mean={shap_cold.mean():+.4f} med={np.median(shap_cold):+.4f} "
        f"p10={np.percentile(shap_cold,10):+.4f} p90={np.percentile(shap_cold,90):+.4f} "
        f"frac_pos={np.mean(shap_cold>0):.4f} share_of_mean_total={shap_cold.mean()/total_inc.mean():.4f} | "
        f"w4 mean={shap_w4.mean():+.4f} med={np.median(shap_w4):+.4f} "
        f"p10={np.percentile(shap_w4,10):+.4f} p90={np.percentile(shap_w4,90):+.4f} "
        f"frac_pos={np.mean(shap_w4>0):.4f} share_of_mean_total={shap_w4.mean()/total_inc.mean():.4f}")
    # 同池口径对数恒等式: log(M_dw/M_rw4)=0.5*log(det/randcold)+log(再平衡红利比), 逐种子精确
    log_inc = np.log(M_dw/M_rw4)
    log_cold_half = 0.5*np.log(det_term/cold_rand["samepool"]["terms"])
    log_bonus = log_inc - log_cold_half
    log(f"LOGDECOMP {uname} samepool merged log_inc med={np.median(log_inc):+.4f} mean={log_inc.mean():+.4f} "
        f"= 0.5*log(det/randcold) med={np.median(log_cold_half):+.4f} mean={log_cold_half.mean():+.4f} "
        f"+ rebal_bonus_log_ratio med={np.median(log_bonus):+.4f} mean={log_bonus.mean():+.4f} "
        f"(逐种子恒等式; 中位分量和与中位总和差={np.median(log_cold_half)+np.median(log_bonus)-np.median(log_inc):+.4f} 非加性残差)")
    log(f"PAIRED_SAMEPOOL {uname} merged_inc_paired_seed med={np.median(M_dw-M_rw4):+.4f} "
        f"mean={np.mean(M_dw-M_rw4):+.4f} frac_pos={np.mean(M_dw>M_rw4):.4f} "
        f"vs median_diff_rand_inc={t05['merge_med']-np.median(M_rw4):+.4f} (2570口径)")

    # ---- 2581 逐年拆解: det冷门袖 vs 同池随机冷门袖 (税后@0.5%, 构造同2574) ----
    EXP_DET_TAX20 = {"odd": 1.9249, "even": 2.3037}
    EXP_RAND_MED = {"odd": 1.9079, "even": 2.0872}
    EXP_INC = {"odd": 0.0170, "even": 0.2164}
    sp = cold_rand["samepool"]
    assert round(det_term, 4) == EXP_DET_TAX20[uname], "det cold tax20 term vs 2574 STOP"
    assert round(sp["med"], 4) == EXP_RAND_MED[uname], "samepool rand med vs 2574 STOP"
    assert round(sp["det_inc_vs_med"], 4) == EXP_INC[uname], "det inc vs 2574 STOP"
    log(f"REPRO2574_SLEEVE {uname} det_term={det_term:.4f} expect={EXP_DET_TAX20[uname]} "
        f"samepool_rand_med={sp['med']:.4f} expect={EXP_RAND_MED[uname]} "
        f"inc={sp['det_inc_vs_med']:+.4f} expect={EXP_INC[uname]:+.4f} OK")
    rand_curves = np.cumprod(1 + sp["r"], axis=1)
    assert np.allclose(rand_curves[:, -1], sp["terms"]), "rand curve reconstruction STOP"
    def year_mult_curve(curve, y):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        return float(curve[idx[-1]]/base), len(idx)
    yearly2581 = {}
    for y in range(2021, 2027):
        det_y, nd_y = year_mult_curve(tax20_det_curve, y)
        rand_y = np.array([year_mult_curve(rand_curves[k], y)[0] for k in range(30)])
        log_inc_y = float(np.log(det_y/np.median(rand_y)))
        log_inc_seed_med = float(np.median(np.log(det_y/rand_y)))
        yearly2581[str(y)] = dict(ndays=nd_y, partial=bool(y == 2026),
            det_mult=det_y, rand_med=float(np.median(rand_y)),
            rand_p10=float(np.percentile(rand_y, 10)), rand_p90=float(np.percentile(rand_y, 90)),
            rand_mean=float(rand_y.mean()), inc_mult_diff=float(det_y-np.median(rand_y)),
            log_inc=log_inc_y, log_inc_per_seed_med=log_inc_seed_med,
            det_pctile30=float((np.sum(rand_y < det_y) + 0.5*np.sum(rand_y == det_y))/30*100),
            frac_rand_ge_det=float(np.mean(rand_y >= det_y)),
            rand_year_mults=[float(x) for x in rand_y])
        yy = yearly2581[str(y)]
        log(f"YEAR2581 {uname} {y}{'残年' if y==2026 else ''} ndays={nd_y} det_mult={det_y:.4f} "
            f"rand_med={yy['rand_med']:.4f} p10={yy['rand_p10']:.4f} p90={yy['rand_p90']:.4f} "
            f"inc_diff={yy['inc_mult_diff']:+.4f} log_inc={log_inc_y:+.4f} "
            f"log_inc_seed_med={log_inc_seed_med:+.4f} det_pctile30={yy['det_pctile30']:.1f} "
            f"frac_rand_ge_det={yy['frac_rand_ge_det']:.4f}")
    log_incs = {y: yearly2581[str(y)]["log_inc"] for y in range(2021, 2027)}
    pos = {y: v for y, v in log_incs.items() if v > 0}
    neg = {y: v for y, v in log_incs.items() if v < 0}
    pos_sum = float(sum(pos.values())); neg_sum = float(sum(neg.values()))
    total_log_inc = float(sum(log_incs.values()))
    full_log_inc = float(np.log(det_term/sp["med"]))
    ranked = sorted(pos.items(), key=lambda kv: -kv[1])
    top1 = ranked[0] if ranked else (None, 0.0)
    top2_sum = float(sum(v for _, v in ranked[:2]))
    conc2581 = dict(log_inc_by_year={str(y): log_incs[y] for y in log_incs},
        pos_years=[int(y) for y in pos], neg_years=[int(y) for y in neg],
        pos_sum=pos_sum, neg_sum=neg_sum, total_log_inc_yearly_sum=total_log_inc,
        full_period_log_inc=full_log_inc, median_nonadditivity_residual=float(total_log_inc-full_log_inc),
        top1_year=(int(top1[0]) if top1[0] else None), top1_log_inc=float(top1[1]),
        top1_share_of_pos=float(top1[1]/pos_sum) if pos_sum > 0 else None,
        top2_years=[int(y) for y, _ in ranked[:2]], top2_share_of_pos=float(top2_sum/pos_sum) if pos_sum > 0 else None,
        n_pos_years=len(pos), n_years=6)
    # 两段对数增量 (段倍数中位口径, 与逐年和对照)
    seg2581 = {}
    for sname, (y0, y1) in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026)), ("2024-25", (2024, 2025))):
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base_i = idx[0]-1
        det_seg = float(tax20_det_curve[idx[-1]]/(tax20_det_curve[base_i] if base_i >= 0 else 1.0))
        rand_seg = np.array([rand_curves[k, idx[-1]]/(rand_curves[k, base_i] if base_i >= 0 else 1.0) for k in range(30)])
        seg2581[sname] = dict(det_mult=det_seg, rand_med=float(np.median(rand_seg)),
                              log_inc=float(np.log(det_seg/np.median(rand_seg))))
        log(f"SEG2581 {uname} {sname} det_mult={det_seg:.4f} rand_med={np.median(rand_seg):.4f} "
            f"log_inc={seg2581[sname]['log_inc']:+.4f}")
    log(f"CONC2581 {uname} pos_years={conc2581['pos_years']} neg_years={conc2581['neg_years']} "
        f"pos_sum={pos_sum:+.4f} neg_sum={neg_sum:+.4f} yearly_log_inc_sum={total_log_inc:+.4f} "
        f"full_log_inc={full_log_inc:+.4f} resid={total_log_inc-full_log_inc:+.4f} "
        f"top1={conc2581['top1_year']}:{top1[1]:+.4f} share_pos={conc2581['top1_share_of_pos']:.4f} "
        f"top2={conc2581['top2_years']} share_pos={conc2581['top2_share_of_pos']:.4f} "
        f"n_pos={len(pos)}/6")

    # ---- 2587 偶2025个股归因: det实际持仓 vs 同池随机期望 (只偶, 只诊断) ----
    attr2587 = None
    if uname == "even":
        y25 = yearly2581["2025"]
        assert round(y25["det_mult"], 4) == 1.4857 and round(y25["rand_med"], 4) == 1.2388 \
            and round(y25["log_inc"], 4) == 0.1817, "2581 even2025 headline mismatch STOP"
        idx25 = [i for i, x in enumerate(dts) if int(x[:4]) == 2025]
        base25 = idx25[0] - 1
        assert days[s0 + base25] == "2024-12-31" or int(days[s0 + base25][:4]) == 2024
        def daily_log_attr(curve, rec):
            """逐槽增量归当日股票, log(1+R)/R缩放; 返回个股/月/交易贡献dict与合计."""
            sv, ss, se = rec["slot_val"], rec["slot_stock"], rec["slot_entry"]
            assert np.allclose(sv.sum(1), curve), "slot_val sum != curve STOP"
            by_stock, by_month, by_trade = {}, {}, {}
            hold_days = {}
            for k in idx25:
                R_t = curve[k]/curve[k-1] - 1
                scale = float(np.log1p(R_t)/R_t) if abs(R_t) > 1e-12 else 1.0
                mon = dts[k][:7]
                for j in range(sv.shape[1]):
                    i = int(ss[k, j])
                    if i < 0:
                        assert abs(sv[k, j] - sv[k-1, j]) < 1e-12, "cash slot moved STOP"
                        continue
                    c = float((sv[k, j] - sv[k-1, j])/curve[k-1]*scale)
                    by_stock[i] = by_stock.get(i, 0.0) + c
                    by_month[mon] = by_month.get(mon, 0.0) + c
                    tk = (i, int(se[k, j]))
                    by_trade[tk] = by_trade.get(tk, 0.0) + c
                    hold_days[i] = hold_days.get(i, 0) + 1
            total = float(sum(by_stock.values()))
            expect = float(np.log(curve[idx25[-1]]/curve[base25]))
            assert abs(total - expect) < 1e-9, f"log attr add-up fail {total} vs {expect} STOP"
            return by_stock, by_month, by_trade, hold_days, total
        det_rec = EVEN_CTX["det_rec"]
        det_by, det_mon, det_trade, det_hold, det_log25 = daily_log_attr(tax20_det_curve, det_rec)
        rand_bys, rand_mons, rand_holds, rand_log25s = [], [], [], []
        for sd in range(30):
            rb, rm, _rt, rh, rl = daily_log_attr(rand_curves[sd], EVEN_CTX["rand_recs"][sd])
            rand_bys.append(rb); rand_mons.append(rm); rand_holds.append(rh); rand_log25s.append(rl)
        rand_log25s = np.array(rand_log25s)
        assert np.allclose(np.exp(rand_log25s), y25["rand_year_mults"]), "rand 2025 mult mismatch STOP"
        union = sorted(set(det_by) | set().union(*[set(x) for x in rand_bys]))
        rows = []
        for i in union:
            dc = det_by.get(i, 0.0)
            rc = float(np.mean([rb.get(i, 0.0) for rb in rand_bys]))
            rows.append(dict(i=int(i), code=syms[i], det_contrib=float(dc), rand_exp_contrib=rc,
                excess=float(dc - rc), det_hold_days_2025=int(det_hold.get(i, 0)),
                rand_exp_hold_days_2025=float(np.mean([rh.get(i, 0) for rh in rand_holds]))))
        net_excess = float(sum(r["excess"] for r in rows))
        mean_log_inc = float(det_log25 - rand_log25s.mean())
        assert abs(net_excess - mean_log_inc) < 1e-9
        headline_log_inc = float(y25["log_inc"])
        bridge = float(headline_log_inc - mean_log_inc)
        scale_head = headline_log_inc/net_excess if net_excess else float("nan")
        pos_rows = sorted([r for r in rows if r["excess"] > 0], key=lambda r: -r["excess"])
        neg_rows = sorted([r for r in rows if r["excess"] < 0], key=lambda r: r["excess"])
        pos_sum = float(sum(r["excess"] for r in pos_rows)); neg_sum = float(sum(r["excess"] for r in neg_rows))
        def top_share(k):
            return float(sum(r["excess"] for r in pos_rows[:k])/pos_sum) if pos_sum > 0 else None
        pos_sh = np.array([r["excess"]/pos_sum for r in pos_rows]) if pos_rows else np.array([])
        abs_sh = np.array([abs(r["excess"]) for r in rows]); abs_sh = abs_sh/abs_sh.sum()
        det_held = [r for r in rows if r["det_hold_days_2025"] > 0]
        conc = dict(net_excess_vs_meanlog=net_excess, headline_log_inc_vs_median=headline_log_inc,
            bridge_median_minus_meanlog=bridge, scale_to_headline=float(scale_head),
            det_log_mult_2025=float(det_log25), rand_mean_log_mult_2025=float(rand_log25s.mean()),
            rand_geomean_mult_2025=float(np.exp(rand_log25s.mean())),
            rand_median_mult_2025=float(y25["rand_med"]), rand_mean_mult_2025=float(y25["rand_mean"]),
            n_union_stocks=len(rows), n_pos_excess=len(pos_rows), n_neg_excess=len(neg_rows),
            pos_excess_sum=pos_sum, neg_excess_sum=neg_sum,
            top1_share_pos=top_share(1), top3_share_pos=top_share(3),
            top5_share_pos=top_share(5), top10_share_pos=top_share(10),
            top1_share_net=float(pos_rows[0]["excess"]/net_excess) if pos_rows else None,
            top2_share_pos=top_share(2),
            top2_share_net=float(sum(r["excess"] for r in pos_rows[:2])/net_excess) if pos_rows else None,
            net_excess_ex_top1=float(net_excess-pos_rows[0]["excess"]) if pos_rows else None,
            net_excess_ex_top2=float(net_excess-sum(r["excess"] for r in pos_rows[:2])) if pos_rows else None,
            net_excess_ex_top3=float(net_excess-sum(r["excess"] for r in pos_rows[:3])) if pos_rows else None,
            top3_share_net=float(sum(r["excess"] for r in pos_rows[:3])/net_excess) if pos_rows else None,
            top5_share_net=float(sum(r["excess"] for r in pos_rows[:5])/net_excess) if pos_rows else None,
            hhi_pos=float((pos_sh**2).sum()) if len(pos_sh) else None,
            eff_n_pos=float(1/(pos_sh**2).sum()) if len(pos_sh) else None,
            hhi_abs=float((abs_sh**2).sum()), eff_n_abs=float(1/(abs_sh**2).sum()),
            n_det_held_2025=len(det_held),
            n_det_held_pos_excess=int(sum(1 for r in det_held if r["excess"] > 0)),
            frac_det_held_pos_excess=float(np.mean([r["excess"] > 0 for r in det_held])) if det_held else None,
            median_excess_det_held=float(np.median([r["excess"] for r in det_held])) if det_held else None,
            median_excess_union=float(np.median([r["excess"] for r in rows])),
            det_contrib_pos_sum=float(sum(max(r["det_contrib"], 0) for r in rows)),
            det_contrib_neg_sum=float(sum(min(r["det_contrib"], 0) for r in rows)),
            rand_exp_contrib_pos_sum=float(sum(max(r["rand_exp_contrib"], 0) for r in rows)),
            rand_exp_contrib_neg_sum=float(sum(min(r["rand_exp_contrib"], 0) for r in rows)))
        if conc["top1_share_pos"] >= 0.50 or conc["top3_share_pos"] >= 0.70:
            verdict = "单股/少数集中"
        elif conc["top5_share_pos"] < 0.50 and conc["n_pos_excess"] >= 30:
            verdict = "普涨型分散"
        else:
            verdict = "中间/少数股倾斜"
        conc["verdict_pre_stated_rule"] = verdict
        log(f"ATTR2587 even2025 det_mult={y25['det_mult']:.4f} rand_med={y25['rand_med']:.4f} "
            f"headline_log_inc={headline_log_inc:+.4f} det_log={det_log25:+.4f} "
            f"rand_mean_log={rand_log25s.mean():+.4f} rand_geomean_mult={np.exp(rand_log25s.mean()):.4f} "
            f"net_excess_vs_meanlog={net_excess:+.4f} bridge_median_minus_meanlog={bridge:+.4f} "
            f"scale_to_headline={scale_head:.4f} addup_assert=OK")
        log(f"CONC2587 union={len(rows)} pos_excess_n={len(pos_rows)} neg_excess_n={len(neg_rows)} "
            f"pos_sum={pos_sum:+.4f} neg_sum={neg_sum:+.4f} top1_share_pos={conc['top1_share_pos']:.4f} "
            f"top3={conc['top3_share_pos']:.4f} top5={conc['top5_share_pos']:.4f} top10={conc['top10_share_pos']:.4f} "
            f"top1_share_net={conc['top1_share_net']:.4f} top3_net={conc['top3_share_net']:.4f} top5_net={conc['top5_share_net']:.4f} "
            f"hhi_pos={conc['hhi_pos']:.4f} eff_n_pos={conc['eff_n_pos']:.1f} hhi_abs={conc['hhi_abs']:.4f} eff_n_abs={conc['eff_n_abs']:.1f}")
        log(f"EXCL2587 net_ex_top1={conc['net_excess_ex_top1']:+.4f} net_ex_top2={conc['net_excess_ex_top2']:+.4f} "
            f"net_ex_top3={conc['net_excess_ex_top3']:+.4f} top2_share_pos={conc['top2_share_pos']:.4f} top2_share_net={conc['top2_share_net']:.4f}")
        log(f"BREADTH2587 det_held_2025={len(det_held)} det_held_pos_excess={conc['n_det_held_pos_excess']} "
            f"frac={conc['frac_det_held_pos_excess']:.4f} median_excess_det_held={conc['median_excess_det_held']:+.4f} "
            f"median_excess_union={conc['median_excess_union']:+.4f} det_contrib_pos={conc['det_contrib_pos_sum']:+.4f} "
            f"det_contrib_neg={conc['det_contrib_neg_sum']:+.4f} rand_exp_pos={conc['rand_exp_contrib_pos_sum']:+.4f} "
            f"rand_exp_neg={conc['rand_exp_contrib_neg_sum']:+.4f} verdict={verdict}")
        # 入场/离场计数与池构成
        t25_lo = s0 + idx25[0]; t25_hi = s0 + idx25[-1]
        def entry_stats(recs):
            per = []
            for rec in recs:
                es = [e for e in rec["entries"] if t25_lo <= e["t"] <= t25_hi]
                cnt = {}
                for e in es: cnt[e["i"]] = cnt.get(e["i"], 0) + 1
                per.append((es, cnt))
            return per
        det_es = [e for e in det_rec["entries"] if t25_lo <= e["t"] <= t25_hi]
        det_entry_cnt = {}
        for e in det_es: det_entry_cnt[e["i"]] = det_entry_cnt.get(e["i"], 0) + 1
        rand_entry_per = entry_stats(EVEN_CTX["rand_recs"])
        rand_exp_entry_cnt = {i: float(np.mean([c.get(i, 0) for _es, c in rand_entry_per])) for i in union}
        for r in rows:
            r["det_entries_2025"] = int(det_entry_cnt.get(r["i"], 0))
            r["rand_exp_entries_2025"] = float(rand_exp_entry_cnt.get(r["i"], 0.0))
            r["excess_scaled_to_headline"] = float(r["excess"]*scale_head)
        rows_sorted = sorted(rows, key=lambda r: -r["excess"])
        for rank, r in enumerate(rows_sorted[:15], 1):
            log(f"TOP2587 rank={rank} code={r['code']} excess={r['excess']:+.4f} excess_scaled_headline={r['excess_scaled_to_headline']:+.4f} "
                f"det_contrib={r['det_contrib']:+.4f} rand_exp={r['rand_exp_contrib']:+.4f} "
                f"det_entries25={r['det_entries_2025']} rand_exp_entries25={r['rand_exp_entries_2025']:.2f} "
                f"det_hold_days25={r['det_hold_days_2025']} rand_exp_hold_days25={r['rand_exp_hold_days_2025']:.1f}")
        for rank, r in enumerate(neg_rows[:5], 1):
            log(f"BOTTOM2587 rank={rank} code={r['code']} excess={r['excess']:+.4f} det_contrib={r['det_contrib']:+.4f} "
                f"rand_exp={r['rand_exp_contrib']:+.4f} det_entries25={r['det_entries_2025']} det_hold_days25={r['det_hold_days_2025']}")
        # 月度 excess
        months = sorted(set(det_mon) | set().union(*[set(x) for x in rand_mons]))
        mon_rows = []
        for mon in months:
            dc = det_mon.get(mon, 0.0); rc = float(np.mean([m.get(mon, 0.0) for m in rand_mons]))
            mon_rows.append(dict(month=mon, det_contrib=float(dc), rand_exp_contrib=rc, excess=float(dc - rc)))
        mon_pos = sum(max(m["excess"], 0) for m in mon_rows)
        for m in mon_rows:
            log(f"MONTH2587 {m['month']} det={m['det_contrib']:+.4f} rand_exp={m['rand_exp_contrib']:+.4f} excess={m['excess']:+.4f}")
        mon_top = max(mon_rows, key=lambda m: m["excess"])
        log(f"MONTH2587_TOP {mon_top['month']} excess={mon_top['excess']:+.4f} share_pos_months={mon_top['excess']/mon_pos:.4f} "
            f"pos_months={sum(1 for m in mon_rows if m['excess'] > 0)}/{len(mon_rows)}")
        # det交易层(与2025重叠; factor为整笔含成本/分红税后, contrib为2025内对数贡献)
        exit_by_key = {(x["i"], x["entry_t"]): x for x in det_rec["exits"]}
        trade_rows = []
        for (i, et), c in sorted(det_trade.items(), key=lambda kv: -kv[1]):
            x = exit_by_key.get((i, et))
            trade_rows.append(dict(code=syms[i], entry_date=days[et],
                exit_date=(days[x["exit_t"]] if x else None),
                factor_full_trade=(float(x["factor"]) if x else None),
                contrib_2025_log=float(c)))
        tr_pos = sum(max(t["contrib_2025_log"], 0) for t in trade_rows)
        for rank, t in enumerate(trade_rows[:10], 1):
            log(f"TRADE2587 rank={rank} code={t['code']} entry={t['entry_date']} exit={t['exit_date']} "
                f"factor_full={t['factor_full_trade']:.4f} contrib2025_log={t['contrib_2025_log']:+.4f}")
        log(f"TRADE2587_N overlapping_trades={len(trade_rows)} pos_contrib_trades={sum(1 for t in trade_rows if t['contrib_2025_log'] > 0)} "
            f"top1_trade_share_pos={trade_rows[0]['contrib_2025_log']/tr_pos:.4f} "
            f"top3_trade_share_pos={sum(t['contrib_2025_log'] for t in trade_rows[:3])/tr_pos:.4f} "
            f"top5_trade_share_pos={sum(t['contrib_2025_log'] for t in trade_rows[:5])/tr_pos:.4f}")
        # det入场与随机种子的同日同股重合(池小/空槽多时近乎强制同选) + top股入场权重
        rand_entry_sets = [set((e["t"], e["i"]) for e in es) for es, _c in rand_entry_per]
        det_overlap_frac = [float(np.mean([(e["t"], e["i"]) in st for st in rand_entry_sets])) for e in det_es]
        forced = dict(det_entries_2025=len(det_es),
            n_det_entries_all30_seeds_same=int(sum(1 for x in det_overlap_frac if x == 1.0)),
            frac_det_entries_all30_same=float(np.mean([x == 1.0 for x in det_overlap_frac])) if det_overlap_frac else None,
            mean_seed_overlap_per_det_entry=float(np.mean(det_overlap_frac)) if det_overlap_frac else None,
            n_det_entries_no_seed_same=int(sum(1 for x in det_overlap_frac if x == 0.0)))
        log(f"FORCED2587 det_entries25={forced['det_entries_2025']} all30_same={forced['n_det_entries_all30_seeds_same']} "
            f"frac={forced['frac_det_entries_all30_same']:.4f} mean_seed_overlap={forced['mean_seed_overlap_per_det_entry']:.4f} "
            f"no_seed_same={forced['n_det_entries_no_seed_same']}")
        top_entry_detail = []
        for r in rows_sorted[:5]:
            des = [e for e in det_es if e["i"] == r["i"]]
            for e in des:
                cl = EVEN_CTX["cands"][e["t"]]
                det_w = float(e["cap_entry"]/tax20_det_curve[e["t"]-s0-1])
                rw = []
                for sd, rec in enumerate(EVEN_CTX["rand_recs"]):
                    for re_ in rec["entries"]:
                        if re_["t"] == e["t"] and re_["i"] == e["i"]:
                            rw.append(float(re_["cap_entry"]/rand_curves[sd][e["t"]-s0-1]))
                top_entry_detail.append(dict(code=r["code"], entry_date=days[e["t"]],
                    pool_size_entry_day=int(len(cl)) if cl is not None else None,
                    amt_rank_in_pool=int(1+np.sum(amt_raw[e["t"]-1, cl] < amt_raw[e["t"]-1, e["i"]])) if cl is not None else None,
                    det_slot_weight_at_entry=det_w,
                    rand_entry_same_day_frac=float(len(rw)/30),
                    rand_slot_weight_at_entry_mean=float(np.mean(rw)) if rw else None))
                log(f"TOPENTRY2587 code={r['code']} entry={days[e['t']]} pool_size={top_entry_detail[-1]['pool_size_entry_day']} "
                    f"amt_rank_in_pool={top_entry_detail[-1]['amt_rank_in_pool']} det_slot_weight={det_w:.4f} "
                    f"rand_same_day_frac={len(rw)/30:.4f} rand_slot_weight_mean={(np.mean(rw) if rw else float('nan')):.4f}")
        # 池构成
        cands_e, mask_e, elig_e = EVEN_CTX["cands"], EVEN_CTX["mask0"], EVEN_CTX["elig"]
        pool_days = [t for t in range(t25_lo, t25_hi + 1) if cands_e[t] is not None and len(cands_e[t])]
        pool_sizes = np.array([len(cands_e[t]) for t in pool_days], float)
        pool_stockdays = [(t, int(i)) for t in pool_days for i in cands_e[t]]
        pool_cand_cnt = {}
        for _t, i in pool_stockdays: pool_cand_cnt[i] = pool_cand_cnt.get(i, 0) + 1
        sig25 = [t for t in range(t25_lo - 1, t25_hi) if int(days[t][:4]) == 2025]
        mask_stockdays = int(sum(int(mask_e[t].sum()) for t in sig25))
        mask_unique = int((mask_e[sig25].sum(0) > 0).sum()) if sig25 else 0
        for r in rows:
            r["pool_cand_entry_days_2025"] = int(pool_cand_cnt.get(r["i"], 0))
        def char_stats(pairs):
            # pairs: (entry_t, i); 特征取信号日 t-1
            if not pairs: return {}
            amt = np.array([amt_raw[t-1, i] for t, i in pairs]); r20v = np.array([r20[t-1, i] for t, i in pairs])
            off = np.array([off60[t-1, i] for t, i in pairs]); raw = np.array([RAW[t-1, i] for t, i in pairs])
            pct_in_pool = []
            for t, i in pairs:
                cl = cands_e[t]
                if cl is not None and len(cl):
                    pct_in_pool.append(float(np.mean(amt_raw[t-1, cl] <= amt_raw[t-1, i])))
            def q(x):
                return dict(median=float(np.median(x)), p25=float(np.percentile(x, 25)), p75=float(np.percentile(x, 75)))
            return dict(n=len(pairs), amt_raw=q(amt), r20=q(r20v), off60=q(off), raw_price=q(raw),
                        amt_pct_within_entry_pool=q(np.array(pct_in_pool)) if pct_in_pool else None)
        det_pairs = [(e["t"], e["i"]) for e in det_es]
        rand_pairs_all = [(e["t"], e["i"]) for es, _c in rand_entry_per for e in es]
        pool_char = char_stats(pool_stockdays); det_char = char_stats(det_pairs); rand_char = char_stats(rand_pairs_all)
        def prefix_shares(pairs):
            pre = [syms[i][-6:][:3] for _t, i in pairs]
            keys = sorted(set(pre))
            return {k: float(np.mean([x == k for x in pre])) if pre else None for k in keys}
        def lastdigit_shares(pairs):
            ld = [syms[i][-1] for _t, i in pairs]
            return {k: float(np.mean([x == k for x in ld])) if ld else None for k in "02468"}
        det_occ = float(np.mean([np.sum(det_rec["slot_stock"][k] >= 0) for k in idx25]))
        rand_occ = float(np.mean([np.mean([np.sum(rec["slot_stock"][k] >= 0) for k in idx25])
                                  for rec in EVEN_CTX["rand_recs"]]))
        pool_info = dict(
            signal_mask_stockdays_2025=mask_stockdays, signal_mask_unique_2025=mask_unique,
            entry_pool_days_2025=len(pool_days), entry_pool_stockdays_2025=len(pool_stockdays),
            entry_pool_unique_2025=len(pool_cand_cnt),
            entry_pool_size_median=float(np.median(pool_sizes)) if len(pool_sizes) else None,
            entry_pool_size_p25=float(np.percentile(pool_sizes, 25)) if len(pool_sizes) else None,
            entry_pool_size_p75=float(np.percentile(pool_sizes, 75)) if len(pool_sizes) else None,
            entry_pool_size_max=int(pool_sizes.max()) if len(pool_sizes) else None,
            det_entries_2025=len(det_es), det_entry_unique_2025=len(det_entry_cnt),
            det_entry_max_repeat=int(max(det_entry_cnt.values())) if det_entry_cnt else 0,
            det_entries_per_unique=float(len(det_es)/len(det_entry_cnt)) if det_entry_cnt else None,
            rand_entries_2025_mean=float(np.mean([len(es) for es, _c in rand_entry_per])),
            rand_entry_unique_2025_mean=float(np.mean([len(c) for _es, c in rand_entry_per])),
            det_mean_holdings_2025=det_occ, rand_mean_holdings_2025=rand_occ,
            det_held_unique_2025=len(det_held),
            frac_pool_unique_det_held=float(len(det_held)/len(pool_cand_cnt)) if pool_cand_cnt else None,
            pool_char=pool_char, det_entry_char=det_char, rand_entry_char=rand_char,
            prefix_shares=dict(pool=prefix_shares(pool_stockdays), det=prefix_shares(det_pairs),
                               rand=prefix_shares(rand_pairs_all)),
            lastdigit_shares=dict(pool=lastdigit_shares(pool_stockdays), det=lastdigit_shares(det_pairs),
                                  rand=lastdigit_shares(rand_pairs_all)))
        log(f"POOL2587 signal_mask_stockdays25={mask_stockdays} unique={mask_unique} "
            f"entry_pool_days25={len(pool_days)}/{len(idx25)} pool_stockdays={len(pool_stockdays)} pool_unique={len(pool_cand_cnt)} "
            f"pool_size_med={pool_info['entry_pool_size_median']:.0f} p25={pool_info['entry_pool_size_p25']:.0f} "
            f"p75={pool_info['entry_pool_size_p75']:.0f} max={pool_info['entry_pool_size_max']}")
        log(f"POOL2587_PICKS det_entries25={len(det_es)} unique={len(det_entry_cnt)} max_repeat={pool_info['det_entry_max_repeat']} "
            f"entries_per_unique={pool_info['det_entries_per_unique']:.2f} rand_entries_mean={pool_info['rand_entries_2025_mean']:.1f} "
            f"rand_unique_mean={pool_info['rand_entry_unique_2025_mean']:.1f} det_mean_holdings={det_occ:.2f}/8 rand_mean_holdings={rand_occ:.2f}/8 "
            f"det_held_unique={len(det_held)} frac_pool_unique_det_held={pool_info['frac_pool_unique_det_held']:.4f}")
        for nm, ch in (("pool", pool_char), ("det_entry", det_char), ("rand_entry", rand_char)):
            log(f"CHAR2587 {nm} n={ch['n']} amt_raw_med={ch['amt_raw']['median']:.1f} r20_med={ch['r20']['median']:+.4f} "
                f"off60_med={ch['off60']['median']:+.4f} raw_price_med={ch['raw_price']['median']:.2f} "
                f"amt_pct_in_pool_med={ch['amt_pct_within_entry_pool']['median']:.4f}")
        log(f"POOL2587_PREFIX pool={pool_info['prefix_shares']['pool']} det={pool_info['prefix_shares']['det']} rand={pool_info['prefix_shares']['rand']}")
        log(f"POOL2587_LASTDIGIT pool={pool_info['lastdigit_shares']['pool']} det={pool_info['lastdigit_shares']['det']} rand={pool_info['lastdigit_shares']['rand']}")
        attr2587 = dict(concentration=conc, pool=pool_info, months=mon_rows, forced_overlap=forced, top_entry_detail=top_entry_detail,
            top_excess=rows_sorted[:20], bottom_excess=neg_rows[:10],
            all_stocks=rows_sorted, det_trades_overlapping_2025=trade_rows,
            month_top=dict(month=mon_top["month"], excess=float(mon_top["excess"]),
                           share_pos_months=float(mon_top["excess"]/mon_pos),
                           pos_months=int(sum(1 for m in mon_rows if m["excess"] > 0)), n_months=len(mon_rows)),
            trade_conc=dict(n_trades=len(trade_rows),
                pos_trades=int(sum(1 for t in trade_rows if t["contrib_2025_log"] > 0)),
                top1_share_pos=float(trade_rows[0]["contrib_2025_log"]/tr_pos),
                top3_share_pos=float(sum(t["contrib_2025_log"] for t in trade_rows[:3])/tr_pos),
                top5_share_pos=float(sum(t["contrib_2025_log"] for t in trade_rows[:5])/tr_pos)))
        log(f"VERDICT2587 {verdict} top1_share_pos={conc['top1_share_pos']:.4f} top3={conc['top3_share_pos']:.4f} "
            f"top5={conc['top5_share_pos']:.4f} n_pos_excess={len(pos_rows)} formal_pass=0")

    attr_rec = dict(cost=0.005, det_cold_term=det_term, w4_med=float(np.median(w4_terms)),
        w4_p10=float(np.percentile(w4_terms, 10)), w4_p90=float(np.percentile(w4_terms, 90)),
        w4_terms=[float(x) for x in w4_terms], w4_trades_med=w4_tr_med, w4_lot_f_med=w4_f_med,
        cold_random={k: dict(med=v["med"], p10=v["p10"], p90=v["p90"], mean=v["mean"],
            det_inc_vs_med=v["det_inc_vs_med"], det_pctile30=v["det_pctile"],
            frac_rand_ge_det=v["frac_rand_ge_det"], trades_med=v["trades_med"],
            merged_med=v["merged_med"], merged_p10=v["merged_p10"], merged_p90=v["merged_p90"],
            rand_inc_merged=v["rand_inc_merged"], wk_t_det_vs_randmed=v["wk_t_det_vs_randmed"],
            terms=[float(x) for x in v["terms"]],
            merged_terms=[float(x) for x in v["merged_terms"]]) for k, v in cold_rand.items()},
        w4_random_main=dict(med=float(np.median(rw_terms)), p10=float(np.percentile(rw_terms, 10)),
            p90=float(np.percentile(rw_terms, 90)), mean=float(rw_terms.mean()),
            terms=[float(x) for x in rw_terms], trades_med=rw_tr_med, lot_f_med=rw_f_med,
            pool_days=int(len(sig_rand)), pool_sz_med=float(np.median(pool_sz)),
            w4_inc_vs_med=float(np.median(w4_terms)-np.median(rw_terms)),
            pair_frac_w4_gt_rand=pair_frac, wk_t_w4med_vs_randmed=float(wk_t(wk_w4-wk_rw))),
        combos=dict(M_det_w4=[float(x) for x in M_dw], M_randcold_w4=[float(x) for x in M_rw4],
            M_det_randw4=[float(x) for x in M_drw], M_randcold_randw4=[float(x) for x in M_rr],
            medians=dict(det_w4=float(np.median(M_dw)), randcold_w4=float(np.median(M_rw4)),
                det_randw4=float(np.median(M_drw)), randcold_randw4=float(np.median(M_rr)))),
        shapley=dict(total_mean=float(total_inc.mean()), total_med=float(np.median(total_inc)),
            cold_mean=float(shap_cold.mean()), cold_med=float(np.median(shap_cold)),
            cold_p10=float(np.percentile(shap_cold, 10)), cold_p90=float(np.percentile(shap_cold, 90)),
            cold_frac_pos=float(np.mean(shap_cold > 0)),
            cold_share_mean=float(shap_cold.mean()/total_inc.mean()),
            w4_mean=float(shap_w4.mean()), w4_med=float(np.median(shap_w4)),
            w4_p10=float(np.percentile(shap_w4, 10)), w4_p90=float(np.percentile(shap_w4, 90)),
            w4_frac_pos=float(np.mean(shap_w4 > 0)),
            w4_share_mean=float(shap_w4.mean()/total_inc.mean()),
            cold_per_seed=[float(x) for x in shap_cold], w4_per_seed=[float(x) for x in shap_w4]),
        log_decomp_samepool=dict(log_inc_med=float(np.median(log_inc)), log_inc_mean=float(log_inc.mean()),
            half_log_cold_med=float(np.median(log_cold_half)), half_log_cold_mean=float(log_cold_half.mean()),
            rebal_bonus_log_med=float(np.median(log_bonus)), rebal_bonus_log_mean=float(log_bonus.mean())),
        paired_samepool=dict(inc_med=float(np.median(M_dw-M_rw4)), inc_mean=float(np.mean(M_dw-M_rw4)),
            frac_pos=float(np.mean(M_dw > M_rw4)),
            median_diff_rand_inc=float(t05["merge_med"]-np.median(M_rw4))),
        yearly2581=yearly2581, concentration2581=conc2581, segments2581=seg2581,
        attribution2587=attr2587,
        ew_gross_adj=ew_adj_term, merge_med=t05["merge_med"],
        wk_t_vs0=t05["wk_t_vs0"], wk_t_diff_vs_eqw_adj=t05["wk_t_diff_vs_eqw_adj"])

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
        sleeves=sleeve, uplift=uplift, attribution=attr_rec)

log("NOTE 2587 diagnostic only: even-2025 per-stock attribution above (verdict per pre-stated rule); predecessor 2581 note:  yearly det-vs-samepool-random cold increment parity above; no five-line verdict, no pass candidate, formal_pass=0; EW dividend-adjusted gross (EW tax 未核实); execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
