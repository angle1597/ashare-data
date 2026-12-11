#!/usr/bin/env python3
"""251: weekly equal-weight t + block bootstrap (block=4 weeks) CI, re-report 62 / W4 / 41.

Each strategy first replicated in its ORIGINAL weekly-series definition
(62: helper-236 median-seed curve, calendar weeks, strategy log - bench arithmetic sum;
 W4: helper-241 median seed, only weeks with a trade, log diff vs EW;
 41: helper-41 event excess ret-bench averaged within entry week, each week equal weight),
then moving-block bootstrap on that series. Sensitivity: calendar-week log-vs-log
series for 62/W4 (idle weeks included for W4), per-seed weekly-t distribution for 62/W4.
Bootstrap: moving block, L=4 consecutive observations in series order (for W4/41 the
series omits inactive weeks, so blocks are 4 observed weeks, not 4 calendar weeks),
starts uniform on [0, n-L], ceil(n/L) blocks truncated to n, B=10000, fixed seeds.
CI = percentile of bootstrap means; p_boot = centred two-sided
(1+#{|boot_mean-mean|>=|mean|})/(B+1). No parameter search; block length fixed at 4 by task.
Note the three original "equal-weight" benchmarks are NOT the same series
(62 mret / W4 ew_r / 41 mkt definitions differ; terminals printed below).
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import datetime as dt, glob, json, math, os, re
from collections import defaultdict
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
def wk_key(daystr):
    return dt.date.fromisoformat(daystr).isocalendar()[:2]

# ---------- bootstrap ----------
BOOT_N = [0]
def boot(label, x, Lblk=4, B=10000):
    x = np.asarray(x, dtype=float); x = x[np.isfinite(x)]; n = len(x)
    mean = float(x.mean()); sd = float(x.std(ddof=1))
    t_iid = mean/(sd/math.sqrt(n)); p_iid = float(2*stats.t.sf(abs(t_iid), n-1))
    rng = np.random.default_rng(251000 + BOOT_N[0]); BOOT_N[0] += 1
    nb = math.ceil(n/Lblk)
    starts = rng.integers(0, n-Lblk+1, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(Lblk)).reshape(B, nb*Lblk)[:, :n]
    bm = x[idx].mean(axis=1)
    bse = float(bm.std(ddof=1))
    ac = [round(float(np.corrcoef(x[:-k], x[k:])[0, 1]), 3) for k in (1, 2, 3, 4)]
    out = dict(label=label, n=int(n), mean=round(mean, 6), mean_pct=round(mean*100, 4),
               sd=round(sd, 6), t_iid=round(float(t_iid), 3), p_iid=round(p_iid, 4),
               block=Lblk, B=B, boot_se=round(bse, 6),
               t_boot=round(mean/bse, 3) if bse > 0 else None,
               ci95_lo=round(float(np.percentile(bm, 2.5)), 6),
               ci95_hi=round(float(np.percentile(bm, 97.5)), 6),
               ci90_lo=round(float(np.percentile(bm, 5)), 6),
               ci90_hi=round(float(np.percentile(bm, 95)), 6),
               p_boot_centered=round(float((1+np.sum(np.abs(bm-mean) >= abs(mean)))/(B+1)), 4),
               autocorr_lag1_4=ac)
    print("BOOT", json.dumps(out), flush=True)
    return out

def tstat(x):
    x = np.asarray(x, float); return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

# ================= 62 (helper-236 baseline engine) =================
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig62 = main & traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) \
    & np.isfinite(off60) & (amt20 > 0) & (Cf >= 3) & (~ISST)
def pctm(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
cold = elig62 & (pctm(r20, elig62) > 0.6) & (pctm(amt20, elig62) <= 0.2) & (pctm(off60, elig62) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])  # 62 bench
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values

def run62(mask_, elig, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
          start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs))
                    hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ62(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3),
                ntr=int(np.median(o["ntr"])))

o62 = run62(cold, elig62, curve=True)
print("62 costs", {c: summ62(o62, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}, flush=True)
print("62 seg2021_23", summ62(run62(cold, elig62, end="2023-12-29"), 1),
      "seg2024_26", summ62(run62(cold, elig62, start="2024-01-02"), 1), flush=True)
cur = o62["curves"][:, :, 1]; dts = np.array(days[o62["s"]:o62["e"]+1]); yr62 = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i1 = idx[-1]
    rr = cur[:, i1]/cur[:, max(idx[0]-1, 0)]-1 if y > 2021 else cur[:, i1]-1
    yr62[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"62 yearly_0.5% med/p10: {yr62}")
bench62 = float(lvl[e0]/lvl[s0]); bpk = np.maximum.accumulate(lvl[s0:e0+1])
print(f"62 BENCH mainEQW lvl[e]/lvl[s]={bench62:.3f} from_prev_close={lvl[e0]/lvl[s0-1]:.3f} "
      f"mdd={float((lvl[s0:e0+1]/bpk-1).min()):.3f}")
o_rc = run62(elig62, elig62)
print("62 RANDOM gated", {c: summ62(o_rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))})
cum = 1.0; parts = {}
for y in range(2023, 2027):
    sy = summ62(run62(cold, elig62, start=f"{y}-01-01",
                      end=f"{y}-12-31" if y < 2026 else "2026-11-30"), 1)
    parts[y] = sy; cum *= sy["med"]
print(f"62 ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")

# 62 weekly series: original (median curve log - bench arithmetic) + log-vs-log + per-seed
br = mret[o62["s"]+1:o62["e"]+1]
wk62 = {}
for i, dd in enumerate(dts[1:]):
    wk62.setdefault(wk_key(dd), []).append(i)
keys62 = sorted(wk62)
def wk_series62(daily_log):
    return np.array([daily_log[wk62[k]].sum() for k in keys62])
bench_arith_wk = np.array([br[wk62[k]].sum() for k in keys62])
bench_log_wk = np.array([np.log1p(br[wk62[k]]).sum() for k in keys62])
med_curve = np.median(cur, axis=0)
x62_orig = wk_series62(np.diff(np.log(med_curve))) - bench_arith_wk
x62_log = wk_series62(np.diff(np.log(med_curve))) - bench_log_wk
print(f"62 weekly n_weeks={len(keys62)} orig_mean={x62_orig.mean():.4f} (236: 303wk +0.0017 t1.11)")
boot("62_orig_medianCurve_log_minus_benchArith", x62_orig)
boot("62_cal_logVsLog_medianCurve", x62_log)
seed_t62, seed_series62 = [], []
for k in range(30):
    xs = wk_series62(np.diff(np.log(cur[k]))) - bench_log_wk
    seed_series62.append(xs); seed_t62.append(tstat(xs))
seed_t62 = np.array(seed_t62)
med_seed62 = int(np.argsort(o62["fin"][:, 1])[15])
print(f"62 per-seed weekly t (cal log-vs-log, 30 seeds): median={np.median(seed_t62):.3f} "
      f"p10={np.percentile(seed_t62,10):.3f} p90={np.percentile(seed_t62,90):.3f} "
      f"min={seed_t62.min():.3f} max={seed_t62.max():.3f} frac_t>2={float((seed_t62>2).mean()):.3f} "
      f"terminal_median_seed={med_seed62} its_t={seed_t62[med_seed62]:.3f}")
boot("62_cal_logVsLog_terminalMedianSeed", seed_series62[med_seed62])
del cur, o62

# ================= W4 (helper-241 engine) =================
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
elig_w4 = np.zeros_like(valid)
elig_w4[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_w4.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_w4, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
ew_r[0] = 0.0  # W4 bench
sig_w4 = {}
for t in range(max(2, s0), e0):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig_w4[t] = [int(i) for i in keep]
print(f"W4 SIGNALS {sum(len(v) for v in sig_w4.values())} days {len(sig_w4)} (241: 247/186)")
pool_w4 = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
           for t in range(max(s0, 1), e0)}
def exit_w4(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_frac(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def run_w4(sig, cost, seed0=0, pick_pool=None):
    runs = []
    for sd in range(seed0, seed0+30):
        rng = np.random.default_rng(sd); tl = []; free = s0
        for en in sorted(sig):
            if en < s0 or en >= e0 or en < free: continue
            src = pick_pool.get(en, []) if pick_pool is not None else sig[en]
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_w4(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken = []; free2 = -1; eq = 1.0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_frac(O[en, i])
            if f <= 0: continue
            r = float(C[x, i]/O[en, i]-1)
            taken.append(dict(en=en, ex=x, i=i, entry_date=days[en], r=r, f=f,
                              cost=cost, yr=int(days[en][:4])))
            eq *= 1+f*(r-cost); free2 = x+1
        runs.append(dict(seed=sd, terminal=float(eq), trades=taken))
    return runs
def summ_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    mrun = runs[int(np.argsort(terms)[len(terms)//2])]
    eq = peak = 1.0; mdd = 0.0
    for t in mrun["trades"]:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"]
                                if t["yr"] in years]) or 1.0) for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                median_seed=int(mrun["seed"]), mdd_median_seed=round(float(mdd), 4),
                seg_21_23=seg({2021, 2022, 2023}), seg_24_26=seg({2024, 2025, 2026}),
                per_year={str(y): seg({y}) for y in range(2021, 2027)})
runs_w4 = {}
for c in (0.0025, 0.005, 0.01):
    runs_w4[c] = run_w4(sig_w4, c)
    print(f"W4 BASE_COST {c}", json.dumps(summ_w4(runs_w4[c])), flush=True)
print(f"W4 EW terminal no cost {float(np.prod(1+ew_r[s0:e0])):.4f} (241: 1.3009, range s0..e0 excl)")
rr_w4 = run_w4(sig_w4, 0.005, seed0=1000, pick_pool=pool_w4)  # 241: random pick on signal days only
print("W4 RANDOM 0.5", json.dumps(summ_w4(rr_w4)))
print("W4 ROLLING cited_not_rerun: 241 regime-gate rolling (9y) all-take splice 3.8247 p10 2.9914; "
      "fixed excl-up 3.6588 p10 3.1573 (source helper-241 report)")

def med_run(runs):
    terms = np.array([r["terminal"] for r in runs])
    return runs[int(np.argsort(terms)[len(terms)//2])]
def wk_trades(trades):
    out = {}
    for t in trades:
        k = wk_key(t["entry_date"])
        out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t["f"]*(t["r"]-t["cost"])))
    return out
# EW weekly over s0..e0-1 (241 ew range)
ew_wk, mret_wk = {}, {}
for t in range(s0, e0):
    k = wk_key(days[t])
    ew_wk[k] = ew_wk.get(k, 0.0) + math.log1p(ew_r[t])
    mret_wk[k] = mret_wk.get(k, 0.0) + math.log1p(mret[t])
A = wk_trades(med_run(runs_w4[0.005])["trades"])
B = wk_trades(med_run(rr_w4)["trades"])
ks_act = sorted(set(A) & set(ew_wk))
x_w4_orig = np.array([A[k]-ew_wk[k] for k in ks_act])
ks_rnd = sorted(set(A) & set(B))
x_w4_rnd = np.array([A[k]-B[k] for k in ks_rnd])
print(f"W4 weekly orig active_weeks={len(ks_act)} mean_diff_ew={x_w4_orig.mean():.4f} "
      f"t_ew={tstat(x_w4_orig):.2f} mean_diff_random={x_w4_rnd.mean():.4f} t_random={tstat(x_w4_rnd):.2f} "
      f"(241: 120wk 0.0177/3.12, 0.0144/2.36)")
boot("W4_orig_activeWeeks_vsEW", x_w4_orig)
boot("W4_orig_activeWeeks_vsRandom", x_w4_rnd)
ks_cal = sorted(ew_wk)
x_w4_cal = np.array([A.get(k, 0.0)-ew_wk[k] for k in ks_cal])
x_w4_cal_common = np.array([A.get(k, 0.0)-mret_wk[k] for k in ks_cal])
print(f"W4 calendar weeks={len(ks_cal)} idle_weeks={sum(1 for k in ks_cal if k not in A)}")
boot("W4_cal_allWeeks_vsEW_medianSeed", x_w4_cal)
boot("W4_cal_allWeeks_vs62bench_medianSeed", x_w4_cal_common)
seed_t_w4 = []
for r in runs_w4[0.005]:
    Aw = wk_trades(r["trades"])
    seed_t_w4.append(tstat(np.array([Aw.get(k, 0.0)-ew_wk[k] for k in ks_cal])))
seed_t_w4 = np.array(seed_t_w4)
print(f"W4 per-seed weekly t (cal vs EW, 30 seeds): median={np.median(seed_t_w4):.3f} "
      f"p10={np.percentile(seed_t_w4,10):.3f} p90={np.percentile(seed_t_w4,90):.3f} "
      f"min={seed_t_w4.min():.3f} max={seed_t_w4.max():.3f} frac_t>2={float((seed_t_w4>2).mean()):.3f}")

# ================= 41 (helper-41 engine) =================
elig41 = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~ISST
mkt41 = np.where(elig41.sum(1) > 0, (R*elig41).sum(1)/np.maximum(elig41.sum(1), 1), 0.0)
print(f"41 BENCH ew gross {float(np.prod(1+mkt41[s0:e0+1])):.4f} (41 report 1.3427)")
cols = ["code", "title", "type_name", "notice_date", "display_time", "ei_time"]
raw = pd.concat([pd.read_parquet(f, columns=cols)
                 for f in sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))],
                ignore_index=True)
print(f"41 ANN_RAW rows={len(raw)}")
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
def signal_date(row):
    ts = ""
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: ts = f"{mm.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]
        ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket
draft[["signal_date", "bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
ci = {s[-6:]: i for i, s in enumerate(syms)}
rng0 = np.random.default_rng(0); recs = []; skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"] += 1; continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T:
        skips["incomplete_window20"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3:
        skips["prev_lt3_or_missing"] += 1; continue
    if ISST[t-1, i]:
        skips["st_pit_tminus1"] += 1; continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
    rec = dict(code=r.code6, signal_date=sd, year=int(sd[:4]), t0=t, buyable=buyable)
    for h in (20, 60, 120):
        ok = buyable and t+h < T and np.isfinite(C[t+h, i])
        rec[f"ret{h}"] = C[t+h, i]/O[t, i]-1 if ok else np.nan
        rec[f"bench{h}"] = float(np.prod(1+mkt41[t:t+h+1])-1) if t+h < T else np.nan
        rec[f"exc{h}"] = rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        if t+h < T:
            pool = np.where(elig41[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
            j = pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"] = C[t+h, j]/O[t, j]-1 if j >= 0 else np.nan
        else:
            rec[f"plac{h}"] = np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
ev["week"] = pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
print(f"41 events={len(ev)} weeks={ev.week.nunique()} skips={dict(skips)} (41 report 1874/294)")
def wk_mean_series(vals, weeks):
    s = pd.DataFrame({"v": np.asarray(vals, float), "w": np.asarray(weeks)}).dropna() \
        .groupby("w").v.mean().sort_index()
    return s.to_numpy()
for h in (20, 60, 120):
    v = ev[f"ret{h}"].dropna(); exc = ev[f"exc{h}"]
    xs = wk_mean_series(exc, ev.week)
    xd = wk_mean_series(ev[f"ret{h}"]-ev[f"plac{h}"], ev.week)
    print(f"41 hold{h} n={len(v)} weeks={len(xs)} mean={v.mean():.6f} median={v.median():.6f} "
          f"win={float((v>0).mean()):.4f} exc_mean_event={exc.mean():.6f} "
          f"exc_mean_weekly={xs.mean():.6f} t_week_exc={tstat(xs):.3f} "
          f"placebo_mean={ev[f'plac{h}'].mean():.6f} t_week_vs_placebo={tstat(xd):.3f} "
          f"net25/50/100bp={v.mean()-0.0025:.6f}/{v.mean()-0.005:.6f}/{v.mean()-0.01:.6f}")
    boot(f"41_hold{h}_weeklyMeanExc_vsEW", xs)
    boot(f"41_hold{h}_weeklyMeanDiff_vsPlacebo", xd)
    seg = {lab: round(float(ev.loc[m, f"exc{h}"].mean()), 6)
           for lab, m in [("2021-23", ev.year <= 2023), ("2024-26", ev.year >= 2024)]}
    yrs = {int(y): round(float(g[f"exc{h}"].mean()), 6) for y, g in ev.groupby("year")}
    print(f"41 hold{h} exc seg={seg} yearly={yrs}")
def basket41(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], 0
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1+ret-cost); free = ex; eq.append(cap); taken += 1
    eq = np.array(eq)
    return cap, float((eq/np.maximum.accumulate(eq)-1).min()), taken
for h in (20, 60, 120):
    by_day = {}
    for _, r in ev[ev[f"ret{h}"].notna()].iterrows():
        by_day.setdefault(int(r.t0), []).append((int(r.t0)+h, float(r[f"ret{h}"])))
    for c in (0.0025, 0.005, 0.01):
        caps, dds, tks = zip(*[basket41(by_day, c, s) for s in range(30)])
        print(f"41 BASKET hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} "
              f"term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} "
              f"maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
for y in (2024, 2025, 2026):
    prior, cur_y = ev[ev.year.between(y-3, y-1)], ev[ev.year == y]
    print(f"41 ROLLING test={y} prior3y_exc20={prior.exc20.mean():.6f} "
          f"test_exc20={cur_y.exc20.mean():.6f} test_n={int(cur_y.ret20.notna().sum())}")
print("TRIALS: 3 strategies replicated at original definitions; weekly series 62x3(+30 seed t) "
      "W4x4(+30 seed t) 41x6; block length fixed 4, B=10000 each; no parameter/block search")
print("DONE 251")
