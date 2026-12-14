#!/usr/bin/env python3
"""2484 W4单袖回撤盲区诊断: 2483单袖越-0.30达26/30, W4袖自身回撤/水下
分布奇偶与合并层对照, 只诊断不改判停。

事前写定(不调权重/不换分半/不扫阈值/不改2466判停):
- 曲线同2462/2483: 确定性冷门袖(amt_raw升序8槽hold10d单路径)+W4袖
  (rng seed k抽1只,k=0..29)50/50; 主NAV=日0.5/0.5收益再平衡,
  物理NAV=0.5*冷门曲线+0.5*W4曲线; 全宇宙+代码末位奇/偶半;
  成本0.25/0.5/1%三档,0.5%主判; 净值2021-01-04..2026-11-30(1431日)。
  再平衡成本未计=未核实; W4整手1万口径, merged_lot_version=未核实。
- 本项新增: W4袖自身回撤分布(mdd分位/越-0.30曲线数/首次越线日/
  dd<=-0.15/-0.20/-0.30天数)、水下段分布(2482段切分口径: 段数/水下
  占比/已恢复段时长中位均值p90/最长/峰->恢复/删失/期末回撤)、
  与合并层(主/物理NAV)及冷门袖同口径对照; 配对盲区量(同种子:
  合并mdd-W4 mdd稀释量、W4谷日与首次越-0.30日合并dd、
  W4 dd<=-0.30而合并dd>-0.30的盲区天数、W4深段期间合并最深dd);
  滚动242交易日起点袖级vs合并层回撤触发率(曲线重定基近似,
  路径依赖未核实)。-0.30为2466冻结判停线,-0.15/-0.20仅固定
  圆整描述档, 不据此选新阈值、不改判停。
- 基线assert: 2462终值(冷门/W4/合并)与2483袖级mdd/越线数逐数复现。
纸面回测不动真钱、不下单; 正式过线=0, 只称合并候选。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace")
F1 = f"{W}/18w-work/data/cache_full5_v2.npz"; F2 = f"{W}/18w-work/bs_aligned_v2.npz"
CSV3Y = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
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
log("BLIND2484 ref2483 w4_beyond_-0.30 full=26/30 odd=9/30 even=30/30 @0.5% merged_trigger=0/30; stop2466 mdd_stop=-0.30(either_nav) unchanged, diagnose_only")
log("TRIALS det_cold_1path + W4_30seeds x full/odd/even x 3costs(parallel) + merged_primary/physical "
    "+ w4_sleeve_dd/underwater_episodes + paired_blindspot + rolling242_sleeve_vs_merged; "
    "param_search=0 threshold_scan=0 split_change=0 weight_search=0 rule_change=0")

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
COSTS = (0.0025, 0.005, 0.01); UNIV = [("full", None), ("odd", 1), ("even", 0)]
dts = days[s0:e0+1]; ND = len(dts)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")

def pmask(par): return np.ones(N, bool) if par is None else (parity == par)
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    ec = np.cumprod(1+mr[s0:e0+1]); ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

# ---------- 冷门确定性(2462引擎, 增记入场/平仓日) ----------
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
def run_cold_det(cands_, a, b, K=8, Hd=10):
    nc = len(COSTS); cap = np.full((K, nc), 1.0/K)
    hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); entries = []; exits = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                for j, i in zip(free, cl):
                    hold[j] = i; exd[j] = t+Hd; entries.append(t)
                    ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); exits.append(t); hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    return eq, entries, exits

# ---------- W4(2462引擎) ----------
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
def run_w4(sig, a, b, cost, seeds=range(30)):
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
                              realized=bool(x <= b)))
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
                    cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, curve=eq, trades=taken))
    return runs

# ---------- 统计/回放工具 ----------
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
def weekly(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def dd_series(cur):
    ext = np.concatenate([[1.0], cur])
    return ext[1:]/np.maximum.accumulate(ext)[1:]-1
def seg_year(cur):
    segs, yo = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yo.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yo
def rolling_mdd(curves, horizon=242):
    """每起点后horizon交易日重定基最大回撤; 返回(seeds x starts)矩阵。"""
    curves = np.atleast_2d(curves); out = []
    for cur in curves:
        ext = np.concatenate([[1.0], cur])           # ext[a]=起点前日NAV(基)
        win = sw(ext, horizon+1)[:-0 or None]        # win[a]=ext[a:a+horizon+1]
        win = win[:ND-horizon+1]
        peak = np.maximum.accumulate(win, axis=1)
        out.append((win/peak-1).min(axis=1))
    return np.array(out)
def nth_date(idxs, n):
    return days[sorted(idxs)[n-1]] if len(idxs) >= n else None
def precond_date(buys, sells):
    legs = sorted(list(buys)+list(sells))
    if len(buys) < 10 or len(sells) < 10 or len(legs) < 30: return None
    return days[max(sorted(buys)[9], sorted(sells)[9], legs[29])]


# ---------- 2484 回撤/水下分布(2482段切分口径, 阈值档加-0.20/-0.30描述) ----------
EPS = 1e-12
BUCKETS = ((0, 5), (6, 20), (21, 60), (61, 120), (121, 10**9))
BUCKET_NAMES = ("le5", "6_20", "21_60", "61_120", "gt120")
DD_THRESH = (0.05, 0.10, 0.15, 0.20, 0.30)

def _date_of(ext_idx):
    return "期初" if ext_idx == 0 else dts[ext_idx - 1]

def dd_episodes(curve):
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
    curves = np.atleast_2d(curves); nd = curves.shape[1]
    keys = ["n_ep", "n_rec", "censored", "uw_days", "uw_share",
            "uw_med_rec", "uw_mean_rec", "uw_p90_rec", "uw_max_all",
            "p2r_med", "p2r_max", "t2r_med", "t2r_max",
            "deepest_depth", "longest_depth", "end_dd", "days_since_peak_end",
            "underwater_at_end", "n_deep30_ep", "deep30_uw_days"] \
           + [f"bucket_{b}" for b in BUCKET_NAMES] \
           + [f"dd_le_{int(t*100)}_days" for t in DD_THRESH] \
           + [f"dd_le_{int(t*100)}_share" for t in DD_THRESH]
    out = {k: [] for k in keys}; all_eps = []
    for cur in curves:
        eps = dd_episodes(cur); all_eps.append(eps)
        dd = dd_series(cur); mdd = float(dd.min())
        rec_eps = [e for e in eps if e["recovered"]]
        deep30 = [e for e in eps if e["depth"] <= -0.30]
        uw = np.array([e["underwater_days"] for e in eps], float)
        uw_rec = np.array([e["underwater_days"] for e in rec_eps], float)
        assert int(uw.sum()) + int((dd >= -EPS).sum()) == nd, "uw+atpeak != ndays STOP"
        assert abs(min(e["depth"] for e in eps) - mdd) < 1e-12, "deepest != mdd STOP"
        longest = max(eps, key=lambda e: e["underwater_days"])
        ext = np.concatenate([[1.0], cur])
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
            deepest_depth=mdd, longest_depth=float(longest["depth"]),
            end_dd=float(dd[-1]), days_since_peak_end=int(len(ext) - 1 - peak_end),
            underwater_at_end=int(dd[-1] < -EPS),
            n_deep30_ep=len(deep30),
            deep30_uw_days=int(sum(e["underwater_days"] for e in deep30)))
        for (lo, hi), b in zip(BUCKETS, BUCKET_NAMES):
            vals[f"bucket_{b}"] = int(((uw >= lo) & (uw <= hi)).sum())
        for t in DD_THRESH:
            vals[f"dd_le_{int(t*100)}_days"] = int((dd <= -t).sum())
            vals[f"dd_le_{int(t*100)}_share"] = float((dd <= -t).mean())
        for k in keys: out[k].append(vals[k])
    return {k: np.array(v, float) for k, v in out.items()}, all_eps

def agg(ts):
    return {k: dict(med=float(np.nanmedian(v)), p10=float(np.nanpercentile(v, 10)),
                    p90=float(np.nanpercentile(v, 90))) for k, v in ts.items()}

def fmt_dd(name, uname, c, a):
    log(f"DD {name} {uname} cost={c} n_ep={a['n_ep']['med']:.1f} n_rec={a['n_rec']['med']:.1f} "
        f"censored_med={a['censored']['med']:.0f} uw_days={a['uw_days']['med']:.1f} "
        f"uw_share={a['uw_share']['med']:.4f} uw_med_rec={a['uw_med_rec']['med']:.2f} "
        f"uw_mean_rec={a['uw_mean_rec']['med']:.2f} uw_p90_rec={a['uw_p90_rec']['med']:.2f} "
        f"uw_max_all={a['uw_max_all']['med']:.1f}(p10={a['uw_max_all']['p10']:.1f},p90={a['uw_max_all']['p90']:.1f}) "
        f"p2r_med={a['p2r_med']['med']:.2f} p2r_max={a['p2r_max']['med']:.1f} "
        f"t2r_med={a['t2r_med']['med']:.2f} t2r_max={a['t2r_max']['med']:.1f} "
        f"longest_depth={a['longest_depth']['med']:.4f} deepest={a['deepest_depth']['med']:.4f} "
        f"deep30_ep={a['n_deep30_ep']['med']:.1f} deep30_uw_days={a['deep30_uw_days']['med']:.1f} "
        f"buckets_le5/6-20/21-60/61-120/gt120="
        + "/".join(f"{a[f'bucket_{b}']['med']:.1f}" for b in BUCKET_NAMES)
        + f" dd_days_le15={a['dd_le_15_days']['med']:.1f} le20={a['dd_le_20_days']['med']:.1f} "
        f"le30={a['dd_le_30_days']['med']:.1f} dd_share_le15={a['dd_le_15_share']['med']:.4f} "
        f"le20={a['dd_le_20_share']['med']:.4f} le30={a['dd_le_30_share']['med']:.4f} "
        f"end_dd={a['end_dd']['med']:.4f} days_since_peak_end={a['days_since_peak_end']['med']:.1f} "
        f"underwater_at_end_med={a['underwater_at_end']['med']:.0f}")

def fmt_ep(tag, uname, e):
    log(f"{tag} {uname} peak={e['peak_date']} trough={e['trough_date']} "
        f"recovery={e['recovery_date'] if e['recovered'] else '未恢复(删失)'} "
        f"uw_days={e['underwater_days']} peak_to_trough={e['peak_to_trough']} "
        f"trough_to_recovery={e['trough_to_recovery']} peak_to_recovery={e['peak_to_recovery']} "
        f"depth={e['depth']:.4f}")

EXP = dict(full=dict(det_cold=3.5854, w4=3.7996, merged=4.0432, cold_mdd=-0.2112,
                     w4_mdd_med=-0.3338, beyond=26, merged_mdd_med=-0.1802),
           odd=dict(det_cold=1.8854, w4=2.1283, merged=2.1381, cold_mdd=-0.2140,
                    w4_mdd_med=-0.2937, beyond=9, merged_mdd_med=-0.1464),
           even=dict(det_cold=2.2684, w4=1.6787, merged=2.0583, cold_mdd=-0.2903,
                     w4_mdd_med=-0.3830, beyond=30, merged_mdd_med=-0.1987))
results = dict(task="2484 W4单袖回撤盲区诊断(2483单袖越-0.30达26/30; W4袖自身回撤/水下分布奇偶与合并层对照, 只诊断不改判停)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], nav_start=days[s0],
                          nav_end=days[e0], ndays=ND),
               universes={})
sig_days = list(range(s0 - 1, e0 - 1))
gate_open = int(sum(1 for s in sig_days if above[s]))
for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    det_eq, cold_entries, cold_exits = run_cold_det(cands, s0, e0)
    sig = {en: v for en, v in w4_signals(par=par).items() if en > s0}
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} "
        f"cold_det_entries={len(cold_entries)} cold_det_closed={len(cold_exits)} "
        f"w4_signals={sum(len(v) for v in sig.values())} w4_signal_days={len(sig)}")
    urec = dict(univ_main=int((main&pm).sum()), cold_entries=len(cold_entries),
                cold_closed=len(cold_exits), by_cost={})
    for ci, c in enumerate(COSTS):
        cold_cur = det_eq[:, ci]
        w4_runs = run_w4(sig, s0, e0, cost=c)
        w4_cur = np.array([r["curve"] for r in w4_runs])
        primary = np.cumprod(1 + 0.5*daily_ret(cold_cur[None, :]) + 0.5*daily_ret(w4_cur), axis=1)
        physical = 0.5*cold_cur[None, :] + 0.5*w4_cur
        rec = {}
        # 合并层P2基线(同2483)
        for nav_name, curves in (("primary", primary), ("physical", physical)):
            fin = curves[:, -1]
            mdd = np.array([dd_series(x).min() for x in curves])
            segs, yo = seg_year(curves)
            w = weekly(curves); w_eqw = weekly(EQW[uname]["curve"])[0]
            rec[nav_name] = dict(
                terminal_med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                mdd_worst=float(mdd.min()), segs=segs, yrs=yo,
                wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(30)])),
                wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(30)])),
                eqw_terminal=EQW[uname]["terminal"],
                trigger_curves=int((mdd <= -0.30).sum()))
            r = rec[nav_name]
            log(f"MERGED {uname} cost={c} nav={nav_name} med={r['terminal_med']:.4f} "
                f"p10={r['p10']:.4f} p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} "
                f"mdd_worst={r['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
                f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo)) +
                f" wk_t_vs0_med={r['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={r['wk_t_vsEQW_med']:.3f} "
                f"eqw={r['eqw_terminal']:.4f} trigger_-0.30={r['trigger_curves']}/30")
        # W4袖自身终值/回撤分布
        w4_fin = w4_cur[:, -1]
        w4_dds = np.array([dd_series(x) for x in w4_cur]); w4_mdd = w4_dds.min(axis=1)
        cold_dd = dd_series(cold_cur)
        segs_w, yo_w = seg_year(w4_cur)
        w_w4 = weekly(w4_cur)
        rec["w4_sleeve"] = dict(
            terminal_med=float(np.median(w4_fin)), p10=float(np.percentile(w4_fin, 10)),
            p90=float(np.percentile(w4_fin, 90)), segs=segs_w, yrs=yo_w,
            wk_t_vs0_med=float(np.median([stats.ttest_1samp(w_w4[k], 0).statistic for k in range(30)])),
            trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
            mdd_med=float(np.median(w4_mdd)), mdd_p10=float(np.percentile(w4_mdd, 10)),
            mdd_p90=float(np.percentile(w4_mdd, 90)), mdd_worst=float(w4_mdd.min()),
            mdd_best=float(w4_mdd.max()), beyond_030=int((w4_mdd <= -0.30).sum()),
            cold_terminal=float(cold_cur[-1]), cold_mdd=float(cold_dd.min()),
            cold_mdd_trough=dts[int(np.argmin(cold_dd))],
            cold_beyond_030=bool((cold_dd <= -0.30).any()))
        s_ = rec["w4_sleeve"]
        log(f"W4SLEEVE {uname} cost={c} terminal_med={s_['terminal_med']:.4f} "
            f"p10={s_['p10']:.4f} p90={s_['p90']:.4f} seg21-23={segs_w[0]:.4f} seg24-26={segs_w[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yo_w)) +
            f" wk_t_vs0_med={s_['wk_t_vs0_med']:.3f} trades_med={s_['trades_med']:.0f} "
            f"mdd_med={s_['mdd_med']:.4f} mdd_p10={s_['mdd_p10']:.4f} mdd_p90={s_['mdd_p90']:.4f} "
            f"mdd_worst={s_['mdd_worst']:.4f} mdd_best={s_['mdd_best']:.4f} "
            f"beyond_-0.30={s_['beyond_030']}/30 cold_terminal={s_['cold_terminal']:.4f} "
            f"cold_mdd={s_['cold_mdd']:.4f} cold_trough={s_['cold_mdd_trough']} "
            f"cold_beyond_-0.30={s_['cold_beyond_030']}")
        # 水下分布: W4袖 / 主NAV / 物理NAV / 冷门袖(单曲线)
        rec["dd_dist"] = {}
        eps_store = {}
        for name, curves in (("w4", w4_cur), ("primary", primary),
                             ("physical", physical), ("cold", cold_cur[None, :])):
            ts, eps = dd_stats(curves)
            rec["dd_dist"][name] = agg(ts); eps_store[name] = eps
            fmt_dd(name, uname, c, rec["dd_dist"][name])
        # 配对盲区(同种子)
        prim_dds = np.array([dd_series(x) for x in primary])
        phys_dds = np.array([dd_series(x) for x in physical])
        prim_mdd = prim_dds.min(axis=1); phys_mdd = phys_dds.min(axis=1)
        rows = []
        for k in range(30):
            cross = int(np.argmax(w4_dds[k] <= -0.30)) if (w4_dds[k] <= -0.30).any() else -1
            trough = int(np.argmin(w4_dds[k]))
            deep_eps = [e for e in eps_store["w4"][k] if e["depth"] <= -0.30]
            prim_min_in_deep = []
            for e in deep_eps:
                lo = max(0, e["peak_idx"])          # dd下标=ext下标-1, peak日dd≈0不影响min
                hi = (e["recovery_idx"] - 1) if e["recovered"] else ND
                prim_min_in_deep.append(float(prim_dds[k][lo:hi].min()))
            rows.append(dict(
                seed=k, w4_mdd=float(w4_mdd[k]), prim_mdd=float(prim_mdd[k]),
                phys_mdd=float(phys_mdd[k]),
                dilution_prim=float(prim_mdd[k] - w4_mdd[k]),
                dilution_phys=float(phys_mdd[k] - w4_mdd[k]),
                ratio_prim=float(prim_mdd[k] / w4_mdd[k]) if w4_mdd[k] < 0 else np.nan,
                cross_idx=cross, cross_date=dts[cross] if cross >= 0 else None,
                prim_dd_at_cross=float(prim_dds[k][cross]) if cross >= 0 else np.nan,
                phys_dd_at_cross=float(phys_dds[k][cross]) if cross >= 0 else np.nan,
                cold_dd_at_cross=float(cold_dd[cross]) if cross >= 0 else np.nan,
                trough_date=dts[trough],
                prim_dd_at_w4trough=float(prim_dds[k][trough]),
                phys_dd_at_w4trough=float(phys_dds[k][trough]),
                cold_dd_at_w4trough=float(cold_dd[trough]),
                w4_days_le30=int((w4_dds[k] <= -0.30).sum()),
                blind_days_prim=int(((w4_dds[k] <= -0.30) & (prim_dds[k] > -0.30)).sum()),
                blind_days_phys=int(((w4_dds[k] <= -0.30) & (phys_dds[k] > -0.30)).sum()),
                prim_days_le20_while_w4_le30=int(((w4_dds[k] <= -0.30) & (prim_dds[k] <= -0.20)).sum()),
                n_deep30_ep=len(deep_eps),
                prim_min_dd_in_w4deep30=(float(min(prim_min_in_deep)) if prim_min_in_deep else np.nan)))
        def med_p(kk, subset=None):
            v = np.array([r[kk] for r in (subset or rows)], float)
            v = v[np.isfinite(v)]
            if len(v) == 0: return dict(med=np.nan, p10=np.nan, p90=np.nan, n=0)
            return dict(med=float(np.median(v)), p10=float(np.percentile(v, 10)),
                        p90=float(np.percentile(v, 90)), n=int(len(v)))
        crossed = [r for r in rows if r["cross_idx"] >= 0]
        cross_dates = sorted(r["cross_date"] for r in crossed)
        trough_dates = sorted(r["trough_date"] for r in rows)
        blind = {kk: med_p(kk) for kk in
                 ("dilution_prim", "dilution_phys", "ratio_prim", "w4_days_le30",
                  "blind_days_prim", "blind_days_phys", "prim_days_le20_while_w4_le30",
                  "prim_dd_at_w4trough", "phys_dd_at_w4trough", "cold_dd_at_w4trough",
                  "n_deep30_ep", "prim_min_dd_in_w4deep30")}
        blind.update({kk: med_p(kk, crossed) for kk in
                      ("prim_dd_at_cross", "phys_dd_at_cross", "cold_dd_at_cross")})
        blind["crossed_curves"] = len(crossed)
        blind["cross_date_min"] = cross_dates[0] if cross_dates else None
        blind["cross_date_med"] = cross_dates[len(cross_dates)//2] if cross_dates else None
        blind["cross_date_max"] = cross_dates[-1] if cross_dates else None
        blind["w4_trough_date_med"] = trough_dates[len(trough_dates)//2]
        blind["w4_trough_date_min"] = trough_dates[0]
        blind["w4_trough_date_max"] = trough_dates[-1]
        blind["per_seed"] = rows
        rec["blind"] = blind
        b = blind
        log(f"BLIND {uname} cost={c} crossed={b['crossed_curves']}/30 "
            f"cross_date_min/med/max={b['cross_date_min']}/{b['cross_date_med']}/{b['cross_date_max']} "
            f"w4_trough_date_min/med/max={b['w4_trough_date_min']}/{b['w4_trough_date_med']}/{b['w4_trough_date_max']} "
            f"dilution_prim_med={b['dilution_prim']['med']:+.4f}(p10={b['dilution_prim']['p10']:+.4f},p90={b['dilution_prim']['p90']:+.4f}) "
            f"dilution_phys_med={b['dilution_phys']['med']:+.4f} ratio_prim_med={b['ratio_prim']['med']:.4f} "
            f"prim_dd_at_cross_med={b['prim_dd_at_cross']['med']:.4f} phys_dd_at_cross_med={b['phys_dd_at_cross']['med']:.4f} "
            f"cold_dd_at_cross_med={b['cold_dd_at_cross']['med']:.4f} "
            f"prim_dd_at_w4trough_med={b['prim_dd_at_w4trough']['med']:.4f} "
            f"phys_dd_at_w4trough_med={b['phys_dd_at_w4trough']['med']:.4f} "
            f"cold_dd_at_w4trough_med={b['cold_dd_at_w4trough']['med']:.4f} "
            f"w4_days_le30_med={b['w4_days_le30']['med']:.1f}(p90={b['w4_days_le30']['p90']:.1f}) "
            f"blind_days_prim_med={b['blind_days_prim']['med']:.1f} blind_days_phys_med={b['blind_days_phys']['med']:.1f} "
            f"prim_le20_while_w4_le30_med={b['prim_days_le20_while_w4_le30']['med']:.1f} "
            f"deep30_ep_med={b['n_deep30_ep']['med']:.1f} "
            f"prim_min_dd_in_w4deep30_med={b['prim_min_dd_in_w4deep30']['med']:.4f}")
        # 滚动242日起点: 袖级 vs 合并层
        rec["rolling242"] = {}
        for name, curves in (("w4", w4_cur), ("primary", primary),
                             ("physical", physical), ("cold", cold_cur[None, :])):
            roll = rolling_mdd(curves)
            rec["rolling242"][name] = dict(
                starts=int(roll.shape[1]), ncurves=int(roll.shape[0]),
                trigger_frac=float((roll <= -0.30).mean()),
                mdd_med=float(np.median(roll)), mdd_p05=float(np.percentile(roll, 5)),
                mdd_min=float(roll.min()))
            rr = rec["rolling242"][name]
            log(f"ROLL242 {uname} cost={c} {name} starts={rr['starts']} ncurves={rr['ncurves']} "
                f"trigger_frac_-0.30={rr['trigger_frac']:.4f} roll_mdd_med={rr['mdd_med']:.4f} "
                f"roll_mdd_p05={rr['mdd_p05']:.4f} roll_mdd_min={rr['mdd_min']:.4f}")
        urec["by_cost"][str(c)] = rec
        if c == 0.005:
            e = EXP[uname]
            got = dict(det_cold=s_["cold_terminal"], w4=s_["terminal_med"],
                       merged=rec["primary"]["terminal_med"], cold_mdd=s_["cold_mdd"],
                       w4_mdd_med=s_["mdd_med"], merged_mdd_med=rec["primary"]["mdd_med"])
            log(f"BASELINE {uname} det_cold={got['det_cold']:.4f} w4_med={got['w4']:.4f} "
                f"merged_med={got['merged']:.4f} cold_mdd={got['cold_mdd']:.4f} "
                f"w4_mdd_med={got['w4_mdd_med']:.4f} w4_beyond={s_['beyond_030']}/30 "
                f"merged_mdd_med={got['merged_mdd_med']:.4f} (targets2462/2483)")
            for kk in ("det_cold", "w4", "merged", "cold_mdd", "w4_mdd_med", "merged_mdd_med"):
                assert round(got[kk], 4) == e[kk], f"baseline mismatch {uname} {kk} STOP"
            assert s_["beyond_030"] == e["beyond"], f"beyond mismatch {uname} STOP"
            # W4 mdd中位种子: 最深/最长段 + 同种子合并最深段
            mk = int(np.argsort(w4_mdd)[15])
            urec["w4_mdd_median_seed"] = mk
            log(f"MEDSEED_W4 {uname} seed={mk} w4_mdd={w4_mdd[mk]:.4f} "
                f"w4_terminal={w4_fin[mk]:.4f} prim_mdd={prim_mdd[mk]:.4f} phys_mdd={phys_mdd[mk]:.4f}")
            for tag, eps in (("W4_DEEPEST_EP", eps_store["w4"][mk]),
                             ("W4_LONGEST_EP", eps_store["w4"][mk]),
                             ("PRIM_DEEPEST_EP_SAMESEED", eps_store["primary"][mk]),
                             ("COLD_DEEPEST_EP", eps_store["cold"][0])):
                ep = (min(eps, key=lambda x: x["depth"]) if "DEEPEST" in tag
                      else max(eps, key=lambda x: x["underwater_days"]))
                fmt_ep(tag, uname, ep)
            deep_eps = sorted([x for x in eps_store["w4"][mk] if x["depth"] <= -0.30],
                              key=lambda x: x["depth"])
            for j, ep in enumerate(deep_eps):
                fmt_ep(f"W4_DEEP30_EP{j+1}", uname, ep)
    results["universes"][uname] = urec

log("GAPS rebal_cost=未核实 merged_lot_version=未核实 rolling_restart_path_dependence=未核实 "
    "sleeve_stop_effect=未核实(只诊断不改判停, 不模拟袖级停后路径)")
log("VERDICT 只诊断不改判停; 正式过线=0; 合并候选地位不变(2462/2466)")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
