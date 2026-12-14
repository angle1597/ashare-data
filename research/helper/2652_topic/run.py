"""2652 滑点敏感性扫描(只诊断, formal_pass=0): 当前最佳两条既有规则
(62冷门det袖 lineage 与 W4, 均观察/纸面、非过线) 单边滑点
0/0.1/0.2/0.3/0.5% + 显性费用, 终值曲线与盈亏平衡滑点.
复用 helper2641 引擎原样(同面板/同信号/同入出场/税后分红div_factor=0.8/
奇偶分半代码末位不换), 只把每笔往返成本从固定0.5%换成:
  roundtrip(exit_day) = 2*单边滑点 + 2*佣金0.025%(假设万2.5双边, 最低5元忽略未核实)
                        + 印花税卖出单边(2023-08-28前0.1%, 其后0.05%, 按离场日)
成本在离场时一次性从该笔收益扣除(同原引擎口径, 非逐日). 不新挖参数、不扫信号阈值;
滑点档与盈亏平衡二分是本项题面给定/求根, 非选参. 盈亏平衡=终值(冷门det单值/
W4 30种子中位)=1.0 的单边滑点, 二分[0,5%] 40轮; 若0滑点终值<=1记NA.
先 assert 复现 2641 @往返0.5% 税后: 冷门det奇1.9249/偶2.3037, W4中位奇2.1283/偶1.7028.
T+1可执行: 冷门信号日t elig/MA20门, t+1开盘入持10日收盘出(跌停顺延);
W4前日涨停次日开盘96-97%入, 次日收盘出(跌停顺延). 真实滑点/容量未核实. 需pyarrow.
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
UNIV = [("odd", 1), ("even", 0)]
SLIPS = (0.0, 0.001, 0.002, 0.003, 0.005)
COMM = 0.00025
STAMP_CUT = "2023-08-28"
def stamp(t): return 0.001 if days[t] < STAMP_CUT else 0.0005
def rt_cost(slip, t): return 2*slip + 2*COMM + stamp(t)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("NOTE 2652只诊断: 62冷门det袖(8槽,2641引擎原样)与W4均观察/纸面非过线; 单边滑点0/0.1/0.2/0.3/0.5%+佣金万2.5双边(假设,最低5元忽略未核实)+印花税卖出0.1%(2023-08-28前)/0.05%(其后)按离场日; 往返成本离场一次性扣; 不判五线不报过线 formal_pass=0")
for s in SLIPS:
    log(f"COST slip_oneway={s:.4f} roundtrip_pre20230828={2*s+2*COMM+0.001:.4f} roundtrip_post={2*s+2*COMM+0.0005:.4f}")

def pmask(par): return parity == par
mr_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mr_g_mask[t]].mean() if mr_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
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

# 除息 YDIV (2641原样)
try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("需要 pyarrow: python3 -m venv --system-site-packages /tmp/v2564 && /tmp/v2564/bin/pip install -q pyarrow==16.1.0 && /tmp/v2564/bin/python run.py")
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
    Yall = (prev_raw - PRE*Jm)/prev_raw
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
log(f"DIV_ALIGN parquet_rows={len(df)} matched={int(ok.sum())}")

def run_cold_det(cands_, cost_fn, K=8, Hd=10, div_factor=0.8):
    """2641 run_cold_det 单成本版: cost_fn(exit_t)->往返成本率."""
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = np.zeros(K); ntr = 0; nent = 0
    eq = np.zeros(e0-s0+1)
    for t in range(s0, e0+1):
        if t < e0 and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1; enday[j] = t
                        div_acc[j] = 0.0; ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] += cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = P[t, i]/ent_adj[j]-1
                cap[j] = cap[j]*(1+r-cost_fn(t)) + div_acc[j]
                div_acc[j] = 0.0; ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-s0] = v.sum()
    return eq, ntr, nent

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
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
    return {en: v for en, v in sig.items() if en > s0}
def run_w4(sig, cost_fn, seeds=range(30), div_factor=0.8):
    """2641 run_w4_segment 全段版, cost_fn(exit_t). 返回每种子终值/笔数/曲线."""
    ens = sorted(sig); out = []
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
            ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]; acc = 0.0
            if div_factor:
                for tt in range(en+1, min(x, e0)+1):
                    if YDIV[tt, i] > 0: acc += div_factor*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= e0 else (Cf[e0, i]/O[en, i]-1),
                              realized=bool(x <= e0), div_frac=acc))
            free2 = x+1
        cap = 1.0
        for z in taken:
            if z["realized"]:
                cap = cap*(1+z["f"]*(z["r"]-cost_fn(z["ex"])+z["div_frac"]))
            else:
                cap = cap*(1+z["f"]*(z["r"]+z["div_frac"]))
        out.append(dict(seed=sd, terminal=float(cap), ntr=len(taken)))
    return out

def mdd(eq):
    ext = np.concatenate([[1.0], eq]); return float((ext/np.maximum.accumulate(ext)-1).min())

EXP = {"odd": dict(cold=1.9249, w4=2.1283), "even": dict(cold=2.3037, w4=1.7028)}
results = dict(task="2652 slippage sensitivity: 62-cold det sleeve + W4 (both observation/paper, not passing), one-way slippage 0/0.1/0.2/0.3/0.5% + commission 0.025% each side (assumption, min fee ignored) + stamp sell 0.1% pre-2023-08-28 / 0.05% after by exit day; roundtrip deducted at exit; breakeven one-way slippage for terminal=1 by bisection; diagnostic only",
               formal_pass=0, slips=list(SLIPS), commission_oneway=COMM, stamp_cut=STAMP_CUT,
               panel=dict(T=T, N=N, nav_start=days[s0], nav_end=days[e0]), universes={})
checks = []
for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask0 = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask0); sig = w4_signals(par)
    log(f"FUNNEL {uname} cold_cand_stockdays={int(mask0[s0-1:e0].sum())} w4_signals={sum(len(v) for v in sig.values())} w4_entry_days={len(sig)}")
    # 基线复现 @往返0.5%
    eqb, ntrb, nentb = run_cold_det(cands, lambda t: 0.005)
    wb = run_w4(sig, lambda t: 0.005)
    w4b_med = float(np.median([r["terminal"] for r in wb]))
    log(f"REPRO {uname} cold_det@rt0.5%={eqb[-1]:.4f} expect={EXP[uname]['cold']} w4_med@rt0.5%={w4b_med:.4f} expect={EXP[uname]['w4']} cold_ntr={ntrb} cold_nent={nentb} w4_ntr_med={float(np.median([r['ntr'] for r in wb])):.0f}")
    checks.append(round(float(eqb[-1]), 4) == EXP[uname]["cold"]); checks.append(round(w4b_med, 4) == EXP[uname]["w4"])
    uni = dict(cold={}, w4={})
    for s in SLIPS:
        eq, ntr, nent = run_cold_det(cands, lambda t, s=s: rt_cost(s, t))
        wr = run_w4(sig, lambda t, s=s: rt_cost(s, t))
        wt = np.array([r["terminal"] for r in wr])
        uni["cold"][str(s)] = dict(terminal=float(eq[-1]), mdd=mdd(eq), ntr=ntr)
        uni["w4"][str(s)] = dict(med=float(np.median(wt)), p10=float(np.percentile(wt, 10)),
                                 p90=float(np.percentile(wt, 90)), ntr_med=float(np.median([r["ntr"] for r in wr])))
        log(f"SLIP {uname} slip={s:.4f} cold_term={eq[-1]:.4f} cold_mdd={mdd(eq):.4f} cold_ntr={ntr} w4_med={np.median(wt):.4f} w4_p10={np.percentile(wt,10):.4f} w4_p90={np.percentile(wt,90):.4f} w4_ntr_med={np.median([r['ntr'] for r in wr]):.0f}")
    # 盈亏平衡二分 (终值=1)
    def cold_term(s): return float(run_cold_det(cands, lambda t: rt_cost(s, t))[0][-1])
    def w4_term(s): return float(np.median([r["terminal"] for r in run_w4(sig, lambda t: rt_cost(s, t))]))
    for name, fn in (("cold", cold_term), ("w4", w4_term)):
        f0, fhi = fn(0.0), fn(0.05)
        if f0 <= 1.0: be = None
        elif fhi > 1.0: be = float("inf")
        else:
            lo, hi = 0.0, 0.05
            for _ in range(40):
                mid = (lo+hi)/2
                if fn(mid) > 1.0: lo = mid
                else: hi = mid
            be = (lo+hi)/2
        uni[name]["breakeven_slip_oneway"] = be
        log(f"BREAKEVEN {uname} {name} term@slip0={f0:.4f} term@slip5%={fhi:.4f} breakeven_oneway={be if be is None else round(be,6)}")
        checks.append(be is None or be > 0)
    # 单调性
    ct = [uni["cold"][str(s)]["terminal"] for s in SLIPS]
    wt_ = [uni["w4"][str(s)]["med"] for s in SLIPS]
    mono = all(ct[i] > ct[i+1] for i in range(len(ct)-1)) and all(wt_[i] > wt_[i+1] for i in range(len(wt_)-1))
    checks.append(mono); log(f"MONOTONE {uname} cold={['%.4f'%x for x in ct]} w4={['%.4f'%x for x in wt_]} monotone={mono}")
    results["universes"][uname] = uni

log(f"CHECKS {sum(checks)}/{len(checks)} formal_pass=0")
results["checks"] = f"{sum(checks)}/{len(checks)}"
assert all(checks)
# 结论句由数字生成
u = results["universes"]
concl = (f"单边滑点0→0.5%(另加佣金印花税)下冷门det终值奇{u['odd']['cold']['0.0']['terminal']:.4f}→{u['odd']['cold']['0.005']['terminal']:.4f}/"
         f"偶{u['even']['cold']['0.0']['terminal']:.4f}→{u['even']['cold']['0.005']['terminal']:.4f}, "
         f"W4中位奇{u['odd']['w4']['0.0']['med']:.4f}→{u['odd']['w4']['0.005']['med']:.4f}/偶{u['even']['w4']['0.0']['med']:.4f}→{u['even']['w4']['0.005']['med']:.4f}; "
         f"盈亏平衡单边滑点冷门奇{u['odd']['cold']['breakeven_slip_oneway']*100:.3f}%/偶{u['even']['cold']['breakeven_slip_oneway']*100:.3f}%, "
         f"W4奇{u['odd']['w4']['breakeven_slip_oneway']*100:.3f}%/偶{u['even']['w4']['breakeven_slip_oneway']*100:.3f}%; "
         f"两条均观察/纸面非过线, 只诊断, formal_pass=0, 正式过线=0。")
results["conclusion"] = concl
log("CONCLUSION " + concl)
with open(os.path.join(HERE, "results.json"), "w") as fh: json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh: fh.write("\n".join(LINES) + "\n")
