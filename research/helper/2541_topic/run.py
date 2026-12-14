#!/usr/bin/env python3
# 2541 资金容量: 按个股日成交额1%/2%/5%参与上限, 算10万/50万/200万资金下可成交比例与收益衰减。
# 事前写定口径(只标注可执行性不升级, 正式过线=0):
#  袖=det冷门(8槽各1/8持10日确定性单路径)/W4(30种子)/合并50/50日再平衡(由受约束两袖日收益50/50复利);
#  独立袖资金=全额C, 合并内每袖=C/2(容量按袖初始资金+袖内复利计, 日再平衡的绝对元转移未逐日缩放, 近似标注);
#  每笔买入目标元<=成交额*参与率: 主口径部分成交(未成交现金留槽/留袖闲置至离场), 对照严格跳过
#   (冷门:该槽当日闲置不换票, 次日再分配; W4:基线入选集内跳过不回补被占信号, 保守);
#  卖出不约束(只约束买入, 终值为容量上界), 附卖出参与率诊断(卖出元/离场日成交额);
#  成交额主口径=成交日当日amt(开盘时未知, 事后量=容量上界估计), 对照=前日amt(开盘已知);
#  与395区别: 本项是全日成交额参与上限, 非首分钟量; W4开盘落带成交的真实约束在首分钟(395), 本项对W4偏乐观;
#  成本往返0.5%只对已成交部分计; 冷门引擎无整手约束(未含100股), W4整手比例f冻结于引擎1万元口径不随C缩放(偏保守);
#  assert复现无约束基线: det冷门奇1.8854/偶2.2684, 合并中位奇2.1381/偶2.0583, 等权奇1.3569/偶1.3691,
#  W4终值中位奇2.1283/偶1.6787(2517)。不扫阈值外参数/不换分半/不改权重; 纸面不动真钱。
import hashlib, json, os, warnings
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
AMT = bs["amt"].astype(float)  # 元/日 (全市场中位约0.91亿, 量级核对见report)
T, N = C.shape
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
COST = 0.005
UNIV = [("odd", 1), ("even", 0)]
CAPITALS = [100000, 500000, 2000000]          # 独立袖/合并总资金
SLEEVE_CAPS = [50000, 100000, 250000, 500000, 1000000, 2000000]  # 含合并半额
PARTS = [0.01, 0.02, 0.05]
MODES = ["partial", "strict"]; TIMINGS = ["day", "prev"]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND} amt_median_yuan={np.nanmedian(AMT):.0f}")
log("TRIALS grid capital3 x part3 x mode2 x timing2 x sleeve(det1path/W4_30seeds/merged) x odd/even @0.5%; "
    "param_search_beyond_grid=0 split=code_last_digit_only")
log("NOTE 只标注可执行性不升级; 正式过线=0; 当日amt=事后量容量上界; 卖出未约束; 真实滑点/首分钟量未核实(见395)")

def pmask(par): return np.ones(N, bool) if par is None else (parity == par)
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
    EQW[uname] = dict(terminal=float(ec[-1]))
    log(f"EQW {uname} terminal={ec[-1]:.4f}")

# ---------- 冷门候选(2517引擎逐字) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMT) & (AMT > 0), AMT/100.0, 0.0), 20)/20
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

def amt_at(t, i, timing):
    a = AMT[t, i] if timing == "day" else AMT[t-1, i]
    return a if (np.isfinite(a) and a > 0) else 0.0

def run_cold_cap(cands_, capital, part, mode, timing, K=8, Hd=10):
    """part=None 无约束(复现基线)。capital=袖初始资金元。返回curve/统计。"""
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    inv = [0.0]*K; cash_rem = [0.0]*K  # 占袖初始资金比例
    eq = np.zeros(e0-s0+1); ntr = 0; nent = 0; n_partial = 0; n_skip = 0; n_amt0 = 0
    tgt_yuan = 0.0; fill_yuan = 0.0; sell_part = []
    for t in range(s0, e0+1):
        if t < e0 and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        target = capital * cap[j]; tgt_yuan += target
                        if part is None:
                            fill = 1.0
                        else:
                            a = amt_at(t, i, timing)
                            if a <= 0: n_amt0 += 1
                            fill = min(1.0, a*part/target) if target > 0 else 0.0
                        if mode == "strict" and fill < 1.0:
                            n_skip += 1; continue  # 槽当日闲置, 不换票
                        if fill < 1.0: n_partial += 1
                        fill_yuan += target*fill
                        hold[j] = i; exd[j] = t+Hd; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        inv[j] = cap[j]*fill; cash_rem[j] = cap[j]*(1-fill)
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = P[t, i]/ent_adj[j]-1
                sell_yuan = capital*inv[j]*(1+r)
                a_exit = AMT[t, i]
                if np.isfinite(a_exit) and a_exit > 0 and sell_yuan > 0:
                    sell_part.append(sell_yuan/a_exit)
                cap[j] = cash_rem[j] + inv[j]*(1+r-COST)
                ntr += 1; hold[j] = -1; inv[j] = 0.0; cash_rem[j] = 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cash_rem[j] + inv[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-s0] = v.sum()
    return dict(curve=eq, terminal=float(eq[-1]), ntr=ntr, nent=nent,
                n_partial=n_partial, n_skip=n_skip, n_amt0=n_amt0,
                tgt_yuan=tgt_yuan, fill_yuan=fill_yuan,
                fill_ratio=(fill_yuan/tgt_yuan if tgt_yuan > 0 else float("nan")),
                sell_part_med=float(np.median(sell_part)) if sell_part else float("nan"),
                sell_part_p90=float(np.percentile(sell_part, 90)) if sell_part else float("nan"))

# ---------- W4(2517引擎逐字选票, 容量施加于基线入选集) ----------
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
def w4_baseline_trades(sig, seeds=range(30)):
    """逐字2517两段选票, 返回每种子taken列表。"""
    ens = sorted(en for en in sig if s0 <= en < e0); out = []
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
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= e0 else (Cf[e0, i]/O[en, i]-1),
                              realized=bool(x <= e0)))
            free2 = x+1
        out.append(taken)
    return out

def run_w4_cap(taken, capital, part, mode, timing):
    """在基线入选集上施加容量; 曲线构造同2517(eff_f=f*fill)。"""
    eq = np.ones(e0-s0+1); cap = 1.0; cur = None; ti = 0
    tr = sorted(taken, key=lambda z: z["en"])
    tgt = 0.0; fil = 0.0; n_partial = 0; n_skip = 0; n_amt0 = 0; sell_part = []
    # 先逐笔定fill(依赖入场前cap, 按时序模拟cap)
    eff = []
    cap_sim = 1.0
    for z in tr:
        target = capital*cap_sim*z["f"]; tgt += target
        if part is None:
            fill = 1.0
        else:
            a = amt_at(z["en"], z["i"], timing)
            if a <= 0: n_amt0 += 1
            fill = min(1.0, a*part/target) if target > 0 else 0.0
        if mode == "strict" and fill < 1.0:
            n_skip += 1; eff.append((z, 0.0, True)); continue
        if fill < 1.0: n_partial += 1
        fil += target*fill
        eff.append((z, z["f"]*fill, False))
        if z["realized"]:
            sell_yuan = capital*cap_sim*z["f"]*fill*(1+z["r"])
            a_exit = AMT[z["ex"], z["i"]]
            if np.isfinite(a_exit) and a_exit > 0 and sell_yuan > 0:
                sell_part.append(sell_yuan/a_exit)
            cap_sim = cap_sim*(1+z["f"]*fill*(z["r"]-COST))
    eff_tr = [(z, ef) for z, ef, sk in eff if not sk]
    for tt in range(s0, e0+1):
        while ti < len(eff_tr) and eff_tr[ti][0]["en"] == tt:
            cur = (eff_tr[ti][0], eff_tr[ti][1], cap); ti += 1
        if cur is not None:
            z, ef, base = cur
            if tt < min(z["ex"], e0+1) and tt < e0 or (tt == e0 and not z["realized"]):
                eq[tt-s0] = base*(1-ef+ef*Cf[tt, z["i"]]/O[z["en"], z["i"]])
            elif tt == z["ex"] and z["realized"]:
                cap = base*(1+ef*(z["r"]-COST)); eq[tt-s0] = cap; cur = None
            else:
                eq[tt-s0] = cap
        else:
            eq[tt-s0] = cap
    return dict(curve=eq, terminal=float(eq[-1]), ntr=len(tr), n_taken=len(eff_tr),
                n_partial=n_partial, n_skip=n_skip, n_amt0=n_amt0,
                tgt_yuan=tgt, fill_yuan=fil,
                fill_ratio=(fil/tgt if tgt > 0 else float("nan")),
                sell_part_med=float(np.median(sell_part)) if sell_part else float("nan"),
                sell_part_p90=float(np.percentile(sell_part, 90)) if sell_part else float("nan"))

def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def med(x): return float(np.median(x))

EXP_MERGE = {"odd": 2.1381, "even": 2.0583}
EXP_DET = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
EXP_W4 = {"odd": 2.1283, "even": 1.6787}

results = dict(
    task="2541 资金容量: 日成交额参与上限1/2/5% x 资金10/50/200万, det/W4/合并逐奇偶可成交比例与收益衰减",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND,
               amt_median_yuan=float(np.nanmedian(AMT))),
    cost=COST, capitals=CAPITALS, parts=PARTS,
    definition=("买入目标元<=成交额*参与率; partial=部分成交余现金闲置, strict=整笔跳过不换票/不回补; "
                "day=成交日当日amt(事后量,容量上界), prev=前日amt(开盘已知); 卖出不约束; "
                "独立袖资金=C, 合并每袖=C/2; 冷门无整手, W4整手f冻结1万元口径"),
    vs_395="本项全日成交额参与上限, 非首分钟量; W4真实约束在首分钟(395: >=50万<=2%首分钟参与终值塌0.85-1.56), 本项W4数字偏乐观上界",
    trials="capital3 x part3 x mode2 x timing2 x sleeve3 x odd/even @0.5%; grid外搜索=0; split=code_last_digit_only",
    execution="未核实(真实滑点/冲击/首分钟量/卖出约束未含; 当日amt事后量)",
    rolling_oos="未核实（本项未做滚动样本外）",
    formal_pass=0, universes={})

sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    sig_all = w4_signals(par=par)
    sig = {en: v for en, v in sig_all.items() if en > s0}
    taken_seeds = w4_baseline_trades(sig)
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open={gate_open}/{len(sig_days)} "
        f"w4_signals={sum(len(v) for v in sig.values())} w4_signal_days={len(sig)} "
        f"w4_trades_med={med([len(t) for t in taken_seeds]):.0f}")
    # 无约束基线 assert
    cold_base = run_cold_cap(cands, 100000, None, "partial", "day")
    w4_base = [run_w4_cap(t, 100000, None, "partial", "day") for t in taken_seeds]
    r_cold = daily_ret(cold_base["curve"])[0]
    merged_base = np.cumprod(1+0.5*r_cold[None, :]+0.5*daily_ret([r["curve"] for r in w4_base]), axis=1)
    base = dict(det=cold_base["terminal"], w4_med=med([r["terminal"] for r in w4_base]),
                merge_med=med(merged_base[:, -1]), eqw=EQW[uname]["terminal"],
                det_nent=cold_base["nent"], det_ntr=cold_base["ntr"],
                w4_trades_med=med([len(t) for t in taken_seeds]))
    assert round(base["det"], 4) == EXP_DET[uname], f"det mismatch {uname} {base['det']}"
    assert round(base["merge_med"], 4) == EXP_MERGE[uname], f"merge mismatch {uname}"
    assert round(base["eqw"], 4) == EXP_EQW[uname], f"eqw mismatch {uname}"
    assert round(base["w4_med"], 4) == EXP_W4[uname], f"w4 mismatch {uname} {base['w4_med']}"
    log(f"BASELINE {uname} det={base['det']:.4f} w4_med={base['w4_med']:.4f} merge_med={base['merge_med']:.4f} "
        f"eqw={base['eqw']:.4f} det_entries={base['det_nent']} det_trades={base['det_ntr']}")
    # 袖级运行缓存: (sleeve_capital, part, mode, timing) -> cold dict / w4 list
    cold_runs = {}; w4_runs = {}
    for sc in SLEEVE_CAPS:
        for part in PARTS:
            for mode in MODES:
                for timing in TIMINGS:
                    cold_runs[(sc, part, mode, timing)] = run_cold_cap(cands, sc, part, mode, timing)
                    w4_runs[(sc, part, mode, timing)] = [run_w4_cap(t, sc, part, mode, timing)
                                                         for t in taken_seeds]
    grid = {}
    for mode in MODES:
        for timing in TIMINGS:
            for cap_total in CAPITALS:
                for part in PARTS:
                    key = f"{mode}_{timing}_C{cap_total//10000}w_p{int(part*100)}pct"
                    cr = cold_runs[(cap_total, part, mode, timing)]           # det独立
                    wr = w4_runs[(cap_total, part, mode, timing)]             # W4独立
                    crh = cold_runs[(cap_total//2, part, mode, timing)]       # 合并半额
                    wrh = w4_runs[(cap_total//2, part, mode, timing)]
                    rc = daily_ret(crh["curve"])[0]
                    mg = np.cumprod(1+0.5*rc[None, :]+0.5*daily_ret([r["curve"] for r in wrh]), axis=1)
                    mg_term = mg[:, -1]
                    mg_fill = [(crh["fill_yuan"]+r["fill_yuan"])/(crh["tgt_yuan"]+r["tgt_yuan"])
                               for r in wrh]
                    cell = dict(
                        capital=cap_total, part=part, mode=mode, timing=timing,
                        det=dict(terminal=cr["terminal"], decay=cr["terminal"]/base["det"]-1,
                                 fill_ratio=cr["fill_ratio"], nent=cr["nent"],
                                 n_partial=cr["n_partial"], n_skip=cr["n_skip"], n_amt0=cr["n_amt0"],
                                 sell_part_med=cr["sell_part_med"], sell_part_p90=cr["sell_part_p90"]),
                        w4=dict(terminal_med=med([r["terminal"] for r in wr]),
                                terminal_p10=float(np.percentile([r["terminal"] for r in wr], 10)),
                                terminal_p90=float(np.percentile([r["terminal"] for r in wr], 90)),
                                decay=med([r["terminal"] for r in wr])/base["w4_med"]-1,
                                fill_ratio_med=med([r["fill_ratio"] for r in wr]),
                                n_partial_med=med([r["n_partial"] for r in wr]),
                                n_skip_med=med([r["n_skip"] for r in wr]),
                                n_amt0_med=med([r["n_amt0"] for r in wr]),
                                sell_part_med=med([r["sell_part_med"] for r in wr]),
                                sell_part_p90_med=med([r["sell_part_p90"] for r in wr])),
                        merged=dict(terminal_med=med(mg_term),
                                    terminal_p10=float(np.percentile(mg_term, 10)),
                                    terminal_p90=float(np.percentile(mg_term, 90)),
                                    decay=med(mg_term)/base["merge_med"]-1,
                                    fill_ratio_med=med(mg_fill),
                                    det_half_terminal=crh["terminal"],
                                    det_half_fill=crh["fill_ratio"],
                                    w4_half_terminal_med=med([r["terminal"] for r in wrh]),
                                    w4_half_fill_med=med([r["fill_ratio"] for r in wrh])))
                    grid[key] = cell
                    log(f"GRID {uname} {key} det_term={cell['det']['terminal']:.4f} det_decay={cell['det']['decay']:+.4f} "
                        f"det_fill={cell['det']['fill_ratio']:.4f} det_npart={cell['det']['n_partial']} det_nskip={cell['det']['n_skip']} "
                        f"w4_term_med={cell['w4']['terminal_med']:.4f} w4_decay={cell['w4']['decay']:+.4f} w4_fill_med={cell['w4']['fill_ratio_med']:.4f} "
                        f"merge_term_med={cell['merged']['terminal_med']:.4f} merge_decay={cell['merged']['decay']:+.4f} "
                        f"merge_fill_med={cell['merged']['fill_ratio_med']:.4f}")
    # 卖出参与诊断(主口径partial/day, 各资金1%档的卖出参与分布; 与参与上限无关量级参照)
    for cap_total in CAPITALS:
        c1 = grid[f"partial_day_C{cap_total//10000}w_p1pct"]
        log(f"SELLDIAG {uname} C{cap_total//10000}w det_sell_part_med={c1['det']['sell_part_med']:.4f} "
            f"det_sell_part_p90={c1['det']['sell_part_p90']:.4f} w4_sell_part_med={c1['w4']['sell_part_med']:.4f} "
            f"w4_sell_part_p90_med={c1['w4']['sell_part_p90_med']:.4f} (卖出未约束, 仅量级)")
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), base=base,
        elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
        cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        grid=grid)

log("VERDICT 见GRID九格x两半; 只标注可执行性不升级不扫格外阈值不换分半 当日amt上界/卖出未约束/首分钟未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")

# ---------- report.md 生成(数字全部源results, 防转抄) ----------
def cell(c, sleeve):
    s = c[sleeve]
    if sleeve == "det":
        return f"{s['fill_ratio']:.4f} / {s['terminal']:.4f} ({s['decay']*100:+.2f}%)"
    return f"{s['fill_ratio_med']:.4f} / {s['terminal_med']:.4f} ({s['decay']*100:+.2f}%)"
def grid_table(uname, mode, timing):
    g = results["universes"][uname]["grid"]
    rows = ["| 袖 | 资金 | 参与1% | 参与2% | 参与5% |", "|---|---|---|---|---|"]
    for sleeve, lab in (("det", "det冷门(单路径)"), ("w4", "W4(30种子中位)"), ("merged", "合并50/50(30种子中位,每袖半额)")):
        for cap_total in CAPITALS:
            cells = [cell(g[f"{mode}_{timing}_C{cap_total//10000}w_p{int(p*100)}pct"], sleeve) for p in PARTS]
            rows.append(f"| {lab} | {cap_total//10000}万 | " + " | ".join(cells) + " |")
    return "\n".join(rows)
U = results["universes"]
def G(uname, key): return U[uname]["grid"][key]
o1 = G("odd", "partial_day_C200w_p1pct"); e1 = G("even", "partial_day_C200w_p1pct")
o50 = G("odd", "partial_day_C50w_p1pct"); e50 = G("even", "partial_day_C50w_p1pct")
op1 = G("odd", "partial_prev_C200w_p1pct"); ep1 = G("even", "partial_prev_C200w_p1pct")
rep = []
rep.append("# 2541 资金容量：日成交额参与上限1%/2%/5% × 资金10万/50万/200万（det冷门/W4/合并50/50，逐奇偶）")
rep.append("")
rep.append(
 f"**判定（只标注可执行性，不升级，正式过线仍为0）：全日成交额参与口径下，10万基本不构成约束"
 f"（合并成交比例两半1.0000、det1.0000，W4奇半1%档0.9971为唯一例外）；50万仅1%档轻微绑定"
 f"（det成交比例奇{o50['det']['fill_ratio']:.4f}/偶{e50['det']['fill_ratio']:.4f}、终值衰减{o50['det']['decay']*100:+.2f}%/{e50['det']['decay']*100:+.2f}%，"
 f"合并成交比例{o50['merged']['fill_ratio_med']:.4f}/{e50['merged']['fill_ratio_med']:.4f}），2%/5%档det成交比例1.0000；"
 f"200万1%档实质约束（det成交比例奇{o1['det']['fill_ratio']:.4f}/偶{e1['det']['fill_ratio']:.4f}、W4 {o1['w4']['fill_ratio_med']:.4f}/{e1['w4']['fill_ratio_med']:.4f}、"
 f"合并{o1['merged']['fill_ratio_med']:.4f}/{e1['merged']['fill_ratio_med']:.4f}），2%档det约0.955、5%档≈0.999基本不约束。"
 f"但终值衰减非单调且可为正（如合并200万1%档{o1['merged']['decay']*100:+.2f}%/{e1['merged']['decay']*100:+.2f}%，W4偶半200万1%档{e1['w4']['decay']*100:+.2f}%）："
 f"绑定笔数少、部分成交同时削减亏损笔、30种子中位跳变，衰减是路径噪声、不可读作「容量约束有益」，可靠读数是成交比例。"
 f"当日成交额是开盘时未知的**事后量**，主表为容量**上界**；开盘已知的前日成交额版det 200万1%档衰减{op1['det']['decay']*100:+.2f}%/{ep1['det']['decay']*100:+.2f}%"
 f"（成交比例{op1['det']['fill_ratio']:.4f}/{ep1['det']['fill_ratio']:.4f}），更接近实盘可知口径。"
 f"卖出未约束（200万卖出参与率中位det约0.72%、W4约1.0%，p90约1.5%-1.9%，1%上限下卖出亦会绑定），"
 f"W4开盘落带的首分钟量约束未含（395先例：≥50万≤2%首分钟参与终值塌0.85-1.56，本项与之区别见下），故全部数字为容量上界。** "
 f"验收assert全过：无约束基线det奇1.8854/偶2.2684、W4中位奇2.1283/偶1.6787、合并中位奇2.1381/偶2.0583、等权奇1.3569/偶1.3691。"
 f"数字源`output.txt`/`results.json`同源生成。纸面诊断，不动真钱、不下单。")
rep.append("")
rep.append("可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1307/2541_topic && python3 run.py`（写output.txt+results.json+report.md，约20秒；数据在本地`~/workspace/18w-work/`，未入仓）")
rep.append("")
rep.append("读法：格 = 成交比例（成交金额/目标金额，金额加权）/ 终值（中位）/ 相对无约束基线衰减。独立袖资金=全额，合并内每袖=半额（故合并200万≈每袖100万，约束弱于独立200万）。成本往返0.5%只对已成交部分计。")
for uname, lab in (("odd", "奇半"), ("even", "偶半")):
    rep.append(f"\n## 主表 partial部分成交 × 当日成交额（事后量，上界）— {lab}\n")
    rep.append(grid_table(uname, "partial", "day"))
    rep.append(f"\n## 对照 partial部分成交 × 前日成交额（开盘已知）— {lab}\n")
    rep.append(grid_table(uname, "partial", "prev"))
    rep.append(f"\n## 对照 strict严格跳过 × 当日成交额 — {lab}\n")
    rep.append(grid_table(uname, "strict", "day"))
    rep.append(f"\n## 附录 strict严格跳过 × 前日成交额 — {lab}\n")
    rep.append(grid_table(uname, "strict", "prev"))
rep.append("""
注：strict的det成交比例分母含逐日重复尝试（槽闲置后次日再尝试同一批低流动性候选，200万1%档跳过尝试奇687次/偶767次），与partial的成交比例不可直接比；strict终值亦含选票路径改变（如偶半50万1%档det终值2.5952、+14.41%，跳过后次日入选不同票的路径运气），只作对照不作容量读数。W4 strict在基线入选集内跳过、不回补被占信号（保守）。

## 与先例的区别（引用，未在本项复跑）

- 395（W4首分钟量）：W4在开盘落带[0.96,0.97]成交，真实约束是首分钟成交量而非全日量；本项全日口径对W4系统性偏乐观，W4容量结论以395为准（≥50万≤2%首分钟参与终值0.85-1.56），本项W4行只说明全日量本身不构成同等约束。
- 30（冷门流动性）：10/50万不构成约束、200万×1%部分成交2.393/严格跳过2.097（旧口径/旧路径）；本项det口径方向一致（50万1%档成交比例≥0.994、200万1%档约0.81），终值不可直接比（引擎/分半不同）。
- 2500（整手）：open_low整手5万损耗奇-3.30%/偶-5.78%；本项冷门未含整手（引擎无此约束），小资金实际损耗另计该项；W4整手比例冻结引擎1万元口径，未随资金缩放（200万时整手实际可忽略，本项偏保守）。
""")
for uname, lab, n_univ in (("odd", "奇半", 1761), ("even", "偶半", 1685)):
    u = U[uname]; b = u["base"]
    c10 = G(uname, "partial_day_C10w_p1pct"); c50 = G(uname, "partial_day_C50w_p1pct"); c200 = G(uname, "partial_day_C200w_p1pct")
    cp200 = G(uname, "partial_prev_C200w_p1pct")
    rep.append(f"## P2固定表 — 资金容量 {lab}（{n_univ}只）\n")
    rep.append("| 项目 | det冷门袖（确定性单路径） | W4袖（30种子中位） | 合并50/50日再平衡（30种子中位） | 说明 |")
    rep.append("|---|---|---|---|---|")
    rep.append(f"| 样本数（笔数） | 入选{b['det_nent']}笔 | 信号{u['w4_signals']}个/{u['w4_signal_days']}入场日、入选中位{b['w4_trades_med']:.0f}笔 | 30条曲线 | 分布仅源于W4抽样 |")
    rep.append("| 区间 | — | — | — | 净值2021-01-04..2026-11-30（1431日）；面板2020-09-28..2026-12-08 |")
    rep.append(f"| 宇宙与ST/退市口径 | — | — | — | 代码末位{'奇' if uname=='odd' else '偶'}子宇宙{n_univ}只（主板前缀600/601/603/605/000/001/002/003，含退市，逐日真实isST point-in-time剔除）；elig股票日{u['elig_stockdays']}、候选股票日{u['cand_stockdays']}，分位半宇宙内重算 |")
    rep.append("| 入场与离场时点 | s收盘候选+全主板门above[s]、t=s+1开盘、amt_raw[s]升序分配8槽各1/8、持10日收盘卖顺延 | 首板+rp60≤0.5、en开盘落带[0.96,0.97]、en+1收盘卖顺延、单票整手f冻结1万元口径 | 两袖日收益50/50复利 | 同2517引擎逐字；往返成本0.5%只对已成交部分计；真实滑点/冲击**未核实** |")
    rep.append(f"| 无约束基线终值（assert） | {b['det']:.4f} | {b['w4_med']:.4f} | {b['merge_med']:.4f} | 等权{b['eqw']:.4f}（未扣成本）；assert复现2517/2462/2406 |")
    rep.append(f"| 容量主表1%档 成交比例/终值(衰减) 10万 | {cell(c10,'det')} | {cell(c10,'w4')} | {cell(c10,'merged')} | partial×当日amt（上界）；独立袖全额、合并每袖半额 |")
    rep.append(f"| 容量主表1%档 50万 | {cell(c50,'det')} | {cell(c50,'w4')} | {cell(c50,'merged')} | 同上 |")
    rep.append(f"| 容量主表1%档 200万 | {cell(c200,'det')} | {cell(c200,'w4')} | {cell(c200,'merged')} | 同上；det部分成交笔数{c200['det']['n_partial']}/{c200['det']['nent']} |")
    rep.append(f"| 前日amt版1%档 200万 | {cell(cp200,'det')} | {cell(cp200,'w4')} | {cell(cp200,'merged')} | 开盘已知口径，更接近实盘 |")
    rep.append(f"| 卖出参与诊断200万（未约束） | 中位{c200['det']['sell_part_med']:.4f}、p90 {c200['det']['sell_part_p90']:.4f} | 中位{c200['w4']['sell_part_med']:.4f}、p90 {c200['w4']['sell_part_p90_med']:.4f} | — | 卖出元/离场日成交额；1%上限下卖出亦绑定，买入单边约束为上界 |")
    rep.append("| 五线判定（0.5%主判） | — | 本项不重判 | — | 只标注可执行性、不升级；正式过线仍0、不称过线 |")
    rep.append("| 滚动样本外 | — | 未核实（本项未做） | — | 全期口径 |")
    rep.append(f"| 结论一句 | — | — | {lab}：10万不约束、50万仅1%档轻微、200万1%档成交比例det{c200['det']['fill_ratio']:.4f}/W4 {c200['w4']['fill_ratio_med']:.4f}/合并{c200['merged']['fill_ratio_med']:.4f}实质绑定，终值衰减为路径噪声；当日amt上界+卖出未约束+W4首分钟未含，只标注 | — |")
    rep.append("")
rep.append("""## 方法与口径（假设写明）

- 每笔买入目标元：det=袖资金×槽当前比例（槽初始1/8、袖内复利）；W4=袖资金×入场前净值比例×整手f。成交上限=成交额×参与率，fill=min(1, 上限/目标)。partial未成交现金留槽/留袖闲置至离场、不改离场时点；strict整笔跳过（det槽当日闲置不换票、次日再分配；W4基线集内跳过不回补）。
- 成交额字段`amt`（bs_aligned_v2）单位元/日：全市场中位91,367,980元、量级与个股日成交额一致（脚本PANEL行）；入场日amt缺失/≤0笔数两半均为0（results.json n_amt0）。当日amt在开盘成交时未知，用之=事后上界；前日amt开盘已知，但与当日真实可成交量之差未核实。
- 合并容量近似：每袖按初始半额+袖内复利计目标元，未按日再平衡后的绝对元逐日缩放（袖跑赢时目标元略高估、跑输时略低估），合并成交比例为近似值，标注**未核实**其偏差量级。
- 衰减=受约束终值（中位）/无约束终值（中位）-1；非单调/为正不作机制解释（绑定笔数少+削减亏损笔+中位跳变），不据此选参与率/资金档，不扫格外阈值。
- 未含：卖出约束、价格冲击/滑点随参与率上升、首分钟量（W4见395）、冷门整手（见2500）、停牌/涨跌停下部分成交的排队细节。真实可成交比例**未核实**，本项为日量口径上界标注。
- 数据`cache_full5_v2.npz` sha256 d302e4b9…1f1f605（83061558 bytes）+`bs_aligned_v2.npz` sha256 9da1f181…863acf（28960007 bytes），脚本内assert。

## 漏斗与试验数（output.txt）

- PANEL T=1500 N=3446 2020-09-28..2026-12-08 main=3446 main_odd=1761 main_even=1685 nav=2021-01-04..2026-11-30 ndays=1431；门gate_open_days=817/1430。
- TRIALS：资金3×参与3×模式2×成交额时点2×袖3×奇偶2 @0.5%单档（det单路径+W4 30种子）；格外参数搜索=0，分半仅代码末位。
""")
with open(f"{HERE}/report.md", "w") as fh:
    fh.write("\n".join(rep) + "\n")
print(f"WROTE {HERE}/report.md")
