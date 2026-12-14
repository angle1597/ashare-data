#!/usr/bin/env python3
"""2555 基准对比: 合并(det冷门+W4 50/50) vs 主板等权 / 主板小市值等权代理, 超额逐年与周t.
事前写定: 复用2539确定性合并引擎(det amt_raw升序8槽单路径 x W4 seed0..29, 50/50日再平衡,
代码末位奇偶分半), assert复现合并中位奇2.1381/偶2.0583@0.5%, det奇1.8854/偶2.2684,
主板等权奇1.3569/偶1.3691后才对比. 中证1000: 本地无成分/指数/市值字段, 本体未核实不可得;
代理明确非中证1000: 主板小市值等权代理(月调仓, 滞后20日amt/turn推流通市值, elig主板&半&
非ST&RAW>=3&有效>=10日, 最小500只/半, 日等权不扣成本; 成分PIT未核实).
超额=年收益倍数差(pp, 合并中位曲线-基准); 周超额t=周收益差均值/(sd/sqrt(n)), 全期+逐年
(周按末日年份归属); det/W4单袖附同口径; 合并另报30种子逐年超额分布. 基准不扣成本,
策略扣0.5%(三档基线齐全). 只对比不升级不改规则, 正式过线=0.
执行口径/真实滑点/滚动样本外/随机对照未核实; 纸面不动真钱.
"""
import hashlib, itertools, json, os, sys, warnings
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
log("BENCH csi1000_tr_H00852(2575落盘全收益收盘曲线, 税前/税后口径未核实, 成分/权重未核实, 不扣成本) + csi1000_price_000852(2566落盘价格版, 2569并列对照) + mainboard_ew(半内主板日等权不扣成本, 仅上下文)")
log("NOTE 只对比不升级不改规则; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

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

def run_cold_det(cands_, a, b, K=8, Hd=10):
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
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
    return eq, dict(ntr=ntr, nent=nent)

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

# ---- 中证1000全收益H00852(2575落盘) + 价格版000852(2566落盘) ----
def load_index(cands, exp_sha, label):
    path = next((c for c in cands if c and os.path.exists(c)), None)
    assert path, f"{label} csv not found in {cands} STOP 不编"
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    log(f"INPUT_INDEX {label} {path} sha256={h} bytes={os.path.getsize(path)}")
    assert h == exp_sha, f"{label} csv SHA mismatch STOP"
    df = pd.read_csv(path, dtype={"date": str})
    close_by = dict(zip(df["date"], df["close"].astype(float)))
    base_date = days[s0-1]
    assert base_date in close_by, f"基准日 {base_date} {label}缺失 STOP"
    missing = [x for x in dts if x not in close_by]
    extra = [x for x in df["date"] if dts[0] <= x <= dts[-1] and x not in set(dts)]
    log(f"ALIGN {label} base={base_date} close={close_by[base_date]} nav_days={ND} index_rows={len(df)} {df['date'].iloc[0]}..{df['date'].iloc[-1]} index_missing_on_panel_days={len(missing)} {missing[:10]} index_extra_nonpanel_days={len(extra)} {extra[:10]}")
    close = np.array([close_by.get(x, np.nan) for x in dts], float)
    curve = pd.Series(close).ffill().values / close_by[base_date]
    return dict(path=path, sha256=h, df=df, close_by=close_by, base_date=base_date,
                missing=missing, extra=extra, curve=curve)
TR = load_index(([sys.argv[1]] if len(sys.argv) > 1 else []) + [
    f"{HERE}/../2575_topic/index_H00852_raw.csv", f"{HERE}/index_H00852_raw.csv",
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1337/2575_topic/index_H00852_raw.csv")],
    "2ed802a3602dd7ba56f56458c844e0a41c74378ee713360c3f81e82bbecdf8b7", "H00852_TR")
PR = load_index(([sys.argv[2]] if len(sys.argv) > 2 else []) + [
    f"{HERE}/../../helper-1327/2566_topic/index_000852_raw.csv",
    f"{HERE}/../2566_topic/index_000852_raw.csv", f"{HERE}/index_000852_raw.csv",
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1327/2566_topic/index_000852_raw.csv")],
    "d293b1ddfcb9b02b9850b83766218b92d5fbf83208a73683b62682f964f1ad5b", "000852_PRICE")
TR_CURVE = TR["curve"]; PRICE_CURVE = PR["curve"]; IDX_CURVE = TR_CURVE
assert round(float(PRICE_CURVE[-1]), 4) == 0.9426, "price terminal mismatch STOP"
assert round(float(TR_CURVE[-1]), 4) == 1.0073, "TR terminal mismatch STOP"
log(f"INDEX_TR_H00852 terminal={TR_CURVE[-1]:.4f} expect=1.0073 base_close={TR['close_by'][TR['base_date']]} end_close={TR['close_by'][dts[-1]]} 口径=全收益(中证1000全收益指数,2575核实) 税前/税后未核实")
log(f"INDEX_PRICE_000852 terminal={PRICE_CURVE[-1]:.4f} expect=0.9426 base_close={PR['close_by'][PR['base_date']]} end_close={PR['close_by'][dts[-1]]} 口径=价格指数(2575核实)")
log(f"INDEX_TR_OVER_PRICE ratio={TR_CURVE[-1]/PRICE_CURVE[-1]:.4f} diff_pp={TR_CURVE[-1]-PRICE_CURVE[-1]:+.4f}")

def yearly_mult(curve):
    out = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out[y] = float(curve[idx[-1]]/base)
    return out
def seg_mult(curve):
    out = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out.append(float(curve[idx[-1]]/base))
    return out
WK_YEAR = [int(dts[g[-1]][:4]) for g in GROUPS]
def wk_excess_stats(curve, bench_curve):
    wk = weekly_curves(curve[None, :])[0]; wb = weekly_curves(bench_curve[None, :])[0]
    diff = wk - wb
    per_year = {}
    for y in range(2021, 2027):
        d = diff[[i for i, yy in enumerate(WK_YEAR) if yy == y]]
        per_year[y] = dict(n=int(len(d)), mean=float(d.mean()), t=wk_t(d))
    return dict(n=int(len(diff)), mean=float(diff.mean()), sd=float(diff.std(ddof=1)),
                t=wk_t(diff), per_year=per_year)

results = dict(task="2579 CSI1000 total-return benchmark excess recheck: merged/det/W4 vs H00852 total-return (2575 raw csv) side-by-side with 000852 price (2569), yearly excess and weekly excess t by parity, H00852 pre/post-tax dividend basis 未核实, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
 costs=list(COSTS),
 csi1000_tr_H00852=dict(csv=TR["path"], sha256=TR["sha256"], rows=int(len(TR["df"])),
   first=str(TR["df"]["date"].iloc[0]), last=str(TR["df"]["date"].iloc[-1]),
   base_date=TR["base_date"], base_close=float(TR["close_by"][TR["base_date"]]),
   end_close=float(TR["close_by"][dts[-1]]), terminal=float(TR_CURVE[-1]),
   missing_on_panel_days=len(TR["missing"]), extra_nonpanel_days=len(TR["extra"]),
   basis="全收益（中证1000全收益指数 H00852，2575核实）；分红再投资税前/税后口径未核实（编制方案原文未拉）",
   constituents_weights="未核实（本项未拉）", source="2575 akshare index_hist_csindex(H00852) 落盘"),
 csi1000_price_000852=dict(csv=PR["path"], sha256=PR["sha256"], rows=int(len(PR["df"])),
   first=str(PR["df"]["date"].iloc[0]), last=str(PR["df"]["date"].iloc[-1]),
   base_date=PR["base_date"], base_close=float(PR["close_by"][PR["base_date"]]),
   end_close=float(PR["close_by"][dts[-1]]), terminal=float(PRICE_CURVE[-1]),
   missing_on_panel_days=len(PR["missing"]), extra_nonpanel_days=len(PR["extra"]),
   basis="价格指数（000852中证1000指数，2575核实）",
   constituents_weights="未核实（本项未拉）", source="2566 akshare index_hist_csindex(000852) 落盘"),
 trials="2 halves x (merged 30 seeds + det + W4 30 seeds) vs CSI1000 TR H00852 + price 000852 (+mainboard EW context); no new rules/thresholds; split=code_last_digit_only",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask0 = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
            & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask0[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask0[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    w4_r = {}; w4_fin = {}; w4_curves05 = None; w4_trades_med = None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
        if cost == 0.005:
            w4_curves05 = cur
            w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
    eqw_curve = EQW[uname]["curve"]; proxy_curve = TR_CURVE
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    det_eq0, det_st0 = run_cold_det(cands_by_entry(mask0), s0, e0, Hd=10)
    baseline = {}; merged05 = None
    for c, cost in enumerate(COSTS):
        r_cold = daily_ret(det_eq0[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(eqw_curve[None, :])[0]
        baseline[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq0[-1, c]),
            w4_med=float(np.median(w4_fin[cost])),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) + f" det_cold={det_eq0[-1,c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} index={proxy_curve[-1]:.4f} cold_trades={det_st0['ntr']} w4_trades_med={w4_trades_med:.0f} wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
        if cost == 0.005: merged05 = merged
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    assert round(baseline["0.005"]["w4_med"], 4) == {"odd": 2.1283, "even": 1.6787}[uname], "w4 med mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} w4_med05={baseline['0.005']['w4_med']:.4f} eqw={eqw_curve[-1]:.4f} expect={EXP_EQW[uname]} tr_H00852={TR_CURVE[-1]:.4f} expect=1.0073 price_000852={PRICE_CURVE[-1]:.4f} expect=0.9426 OK")

    curves = dict(merged_med=np.median(merged05, axis=0),
                  det=det_eq0[:, CI], w4_med=np.median(w4_curves05, axis=0))
    benches = dict(csi1000_tr_H00852=TR_CURVE, csi1000_price_000852=PRICE_CURVE, mainboard_ew=eqw_curve)
    bench_info = {}
    for bname, bc in benches.items():
        bench_info[bname] = dict(terminal=float(bc[-1]),
            mdd=float((np.concatenate([[1.0], bc])/np.maximum.accumulate(np.concatenate([[1.0], bc]))-1).min()),
            segs=seg_mult(bc), yearly=yearly_mult(bc))
        log(f"BENCH {uname} {bname} terminal={bc[-1]:.4f} mdd={bench_info[bname]['mdd']:.4f} seg21-23={bench_info[bname]['segs'][0]:.4f} seg24-26={bench_info[bname]['segs'][1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in bench_info[bname]['yearly'].items()))
    comp = {}
    for cname, curve in curves.items():
        ym = yearly_mult(curve)
        log(f"CURVE {uname} {cname} terminal={curve[-1]:.4f} yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in ym.items()))
        comp[cname] = dict(terminal=float(curve[-1]), yearly=ym, vs={})
        for bname, bc in benches.items():
            yb = yearly_mult(bc)
            yexc = {y: ym[y]-yb[y] for y in ym}
            wk = wk_excess_stats(curve, bc)
            comp[cname]["vs"][bname] = dict(yearly_excess_pp=yexc, weekly=wk,
                terminal_ratio=float(curve[-1]/bc[-1]))
            log(f"EXCESS {uname} {cname} vs {bname} terminal_ratio={curve[-1]/bc[-1]:.4f} yearly_excess_pp=" +
                ",".join(f"{y}:{v:+.4f}" for y, v in yexc.items()) +
                f" wk_n={wk['n']} wk_mean={wk['mean']:+.5f} wk_sd={wk['sd']:.5f} wk_t={wk['t']:.3f} wk_t_by_year=" +
                ",".join(f"{y}:{wk['per_year'][y]['t']:.3f}(n{wk['per_year'][y]['n']},m{wk['per_year'][y]['mean']:+.5f})" for y in range(2021, 2027)))
    EXP_PRICE_WK_T = {"odd": {"merged_med": 1.247, "det": 1.128, "w4_med": 1.026},
                      "even": {"merged_med": 1.158, "det": 1.371, "w4_med": 0.726}}
    for cname in curves:
        t_price = comp[cname]["vs"]["csi1000_price_000852"]["weekly"]["t"]
        t_tr = comp[cname]["vs"]["csi1000_tr_H00852"]["weekly"]["t"]
        assert round(t_price, 3) == EXP_PRICE_WK_T[uname][cname], f"2569 price wk_t repro mismatch {uname} {cname} {t_price} STOP"
        log(f"DELTA_TR_MINUS_PRICE {uname} {cname} wk_t_tr={t_tr:.3f} wk_t_price={t_price:.3f} delta_t={t_tr-t_price:+.3f} wk_mean_tr={comp[cname]['vs']['csi1000_tr_H00852']['weekly']['mean']:+.5f} wk_mean_price={comp[cname]['vs']['csi1000_price_000852']['weekly']['mean']:+.5f} terminal_ratio_tr={comp[cname]['vs']['csi1000_tr_H00852']['terminal_ratio']:.4f} terminal_ratio_price={comp[cname]['vs']['csi1000_price_000852']['terminal_ratio']:.4f}")
    log(f"REPRO_PRICE_WK_T {uname} merged={comp['merged_med']['vs']['csi1000_price_000852']['weekly']['t']:.3f} det={comp['det']['vs']['csi1000_price_000852']['weekly']['t']:.3f} w4={comp['w4_med']['vs']['csi1000_price_000852']['weekly']['t']:.3f} expect2569 OK")
    # merged per-seed yearly excess distribution vs each bench (seed uncertainty)
    seed_yexc = {}
    for bname, bc in benches.items():
        yb = yearly_mult(bc); seed_yexc[bname] = {}
        for y in range(2021, 2027):
            idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
            base = merged05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(merged05))
            exc = merged05[:, idx[-1]]/base - yb[y]
            seed_yexc[bname][y] = dict(med=float(np.median(exc)), p10=float(np.percentile(exc, 10)),
                                       p90=float(np.percentile(exc, 90)), frac_pos=float((exc > 0).mean()))
        log(f"SEED_YEXC {uname} merged vs {bname} " + ",".join(
            f"{y}:med{seed_yexc[bname][y]['med']:+.4f}/p10{seed_yexc[bname][y]['p10']:+.4f}/p90{seed_yexc[bname][y]['p90']:+.4f}/pos{seed_yexc[bname][y]['frac_pos']:.2f}" for y in range(2021, 2027)))
    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        cold_det_trades=int(det_st0["ntr"]), cold_det_entries=int(det_st0["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=w4_trades_med, baseline_by_cost=baseline,
        benchmarks=bench_info,
        comparison=comp, merged_seed_yearly_excess=seed_yexc)

log("NOTE TR-benchmark excess recheck only; H00852税前/税后口径未核实, 成分/权重未核实; benchmark no-cost vs strategy net of cost; no upgrade/no rule change/no threshold scan/no re-split; formal_pass=0; execution/real slippage/rolling OOS/random control 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
