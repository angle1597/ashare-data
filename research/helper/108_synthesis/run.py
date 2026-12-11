#!/usr/bin/env python3
"""108 synthesis: cold-pool D+gate lag1 (10/25-28/62) + W4 (116) sleeves.
Object choice (post-hoc, see report): 103/104 falsified, 105-107 unfinished at
run time, so only the two surviving positive sleeves are synthesised. This is
ex-post selection among ~120 helper items / ~15000 prior parameter sets; all
numbers inherit that selection bias and are NOT out-of-sample evidence.
Portfolios: K=1 and K=3 stocks per sleeve; cold-only, W4-only, 50/50 sleeve
split (initial split, no rebalance unless variant says so). Costs round-trip
0.25%/0.5%/1% per trade. Seeds 0..99 (first-30 also reported to align item 28
single-stock 1.837 / mdd -43.6%). Window 2021-01-04..2026-11-30, v2 panel
(main board, delisted included, PIT isST excluded, price>=3 in eligibility).
Cold: signal t-1 mask (r20 pct>0.6, amt20 pct<=0.2, off60 pct<=0.2), gate
bench>20dMA on entry day, buy entry-day close (T+1 executable), hold 10d,
defer exit on suspension/limit-down close, sealed limit-up entry excluded.
W4: t-1 limit-up, t-2 not, rp60<=0.5, entry t open in [0.96,0.97]x prev
close, exit t+1 close (defer suspension/limit-down). Empty slots = cash. W4 here is full-slot (no 100-share lot fraction as in 116), so W4-only terminal differs from 116 3.80x; exit/mark uses last known close Cf.
Data: CACHE/BS/META env or ~/workspace/18w-work defaults (research/data/v2 in repo).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
CACHE = os.environ.get("CACHE", f"{W}/data/cache_full5_v2.npz")
BS = os.environ.get("BS", f"{W}/bs_aligned_v2.npz")
META = os.environ.get("META", f"{W}/data/meta.csv")
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01); NSIM = 100
d = np.load(CACHE, allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(BS, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
name_of = {}
if os.path.exists(META):
    meta = pd.read_csv(META, dtype=str)
    name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]} seeds=0..{NSIM-1}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
# W4 rp60 (116 definition: 60d hi/lo incl t-1)
_rp_cache = {}
def rp60_at(t):
    if t not in _rp_cache:
        with np.errstate(all="ignore"):
            h60 = np.nanmax(H[t-59:t+1], axis=0); l60 = np.nanmin(L[t-59:t+1], axis=0)
            _rp_cache[t] = (Cf[t]-l60)/(h60-l60)
    return _rp_cache[t]
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
S0 = days.index(next(x for x in days if x >= "2021-01-04"))
E0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S0]}..{days[E0]} {E0-S0+1} days yrs={(E0-S0)/243:.2f} "
      f"cold cand/day med {np.median(mask[S0:E0+1].sum(1)):.0f} gate-above {above[S0:E0+1].mean():.3f}")

def w4_signals(s0, e0, random_pool=False):
    sig = {}
    for t in range(max(s0, 2), e0):
        if random_pool:
            cand = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
            if len(cand): sig[t] = cand
            continue
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60_at(t-1)) & (rp60_at(t-1) <= 0.5))[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = keep
    return sig

def run_cold(K, start="2021-01-04", end="2026-11-30", nsim=NSIM, Hd=10,
             mask_=None, capacity_cny=None, r_zero_above=None, collect=False):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, e0-s0+1, nc)); ntr = np.zeros(nsim); trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; frac = [1.0]*K
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; rr = 0.0 if (r_zero_above is not None and r > r_zero_above) else r
                    cap[j] *= (1 + frac[j]*(rr - np.array(COSTS)))
                    if collect and k == 0:
                        trades.append(dict(sleeve="cold", K=K, sym=syms[i], name=name_of.get(syms[i], "未核实"),
                                           entry=days[ent[j]], exit=days[t], r_gross=round(float(r), 4),
                                           amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else None))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t+Hd
                        frac[j] = 1.0 if capacity_cny is None or not np.isfinite(AMT_BS[t, i]) \
                            else min(1.0, 0.01*AMT_BS[t, i]/(cap[j, 0]*capacity_cny))
                        ntr[k] += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + frac[j]*(P[t, hold[j]]/P[ent[j], hold[j]]-1))
            curves[k, t-s0] = v.sum(0)
    return dict(curves=curves, ntr=ntr, s=s0, e=e0, trades=trades)

def run_w4(K, start="2021-01-04", end="2026-11-30", nsim=NSIM, hold_days=1,
           random_pool=False, capacity_cny=None, r_zero_above=None, collect=False):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    sig = w4_signals(s0, e0, random_pool)
    nc = len(COSTS); curves = np.zeros((nsim, e0-s0+1, nc)); ntr = np.zeros(nsim); trades = []
    for k in range(nsim):
        rng = np.random.default_rng(1000+k if random_pool else k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; frac = [1.0]*K; free_at = [s0]*K
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (np.isfinite(C[t, i]) and not (valid[t, i] and R[t, i] <= -0.095) or t == e0):
                    r = Cf[t, i]/O[ent[j], i]-1; rr = 0.0 if (r_zero_above is not None and r > r_zero_above) else r
                    cap[j] *= (1 + frac[j]*(rr - np.array(COSTS)))
                    if collect and k == 0:
                        trades.append(dict(sleeve="w4", K=K, sym=syms[i], name=name_of.get(syms[i], "未核实"),
                                           entry=days[ent[j]], exit=days[t], r_gross=round(float(r), 4),
                                           amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else None))
                    hold[j] = -1; free_at[j] = t+1
            if t < e0 and t in sig:
                free = [j for j in range(K) if hold[j] < 0 and t >= free_at[j]]
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in sig[t] if int(i) not in held and np.isfinite(O[t, i])]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+hold_days
                        frac[j] = 1.0 if capacity_cny is None or not np.isfinite(AMT_BS[t, i]) \
                            else min(1.0, 0.01*AMT_BS[t, i]/(cap[j, 0]*capacity_cny))
                        ntr[k] += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j]*(1 + frac[j]*(Cf[t, hold[j]]/O[ent[j], hold[j]]-1))
            curves[k, t-s0] = v.sum(0)
    return dict(curves=curves, ntr=ntr, s=s0, e=e0, trades=trades, n_sig_days=len(sig),
                n_sig=sum(len(v) for v in sig.values()))

def synth(cold, w4, wc=0.5):
    return dict(curves=wc*cold["curves"] + (1-wc)*w4["curves"],
                ntr=cold["ntr"]+w4["ntr"], s=cold["s"], e=cold["e"], trades=[])

def summ(o, ci=1, nseed=None):
    cur = o["curves"][:nseed, :, ci]; f = cur[:, -1]
    pk = np.maximum.accumulate(cur, axis=1); md = (cur/pk-1).min(axis=1)
    yrs = (o["e"]-o["s"])/243; med = float(np.median(f))
    return dict(med=round(med, 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mean=round(float(f.mean()), 3),
                cagr=round(float(med**(1/yrs)-1), 3) if med > 0 else None,
                mdd_med=round(float(np.median(md)), 3), mdd_p10=round(float(np.percentile(md, 10)), 3),
                ntr=int(np.median(o["ntr"][:nseed])), share_lt1=round(float((f < 1).mean()), 3))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = days[o["s"]:o["e"]+1]; yr = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dd) if x[:4] == str(y)]
        if not idx: continue
        i0 = max(idx[0]-1, 0)
        rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr
def weekly_series(cur_med, s, e):
    dd = days[s:e+1]; lr = np.diff(np.log(np.maximum(cur_med, 1e-12))); wk = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_t(o, other_cur=None, ci=1):
    keys, a = weekly_series(np.median(o["curves"][:, :, ci], axis=0), o["s"], o["e"])
    if other_cur is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = days[o["s"]:o["e"]+1]
        for i, ds in enumerate(dd[1:]):
            key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other_cur[:, :, ci], axis=0), o["s"], o["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4),
                t=round(float(t), 2), p=round(float(p), 4))
def concentration(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = days[o["s"]:o["e"]+1]
    months = sorted(set(x[:7] for x in dd)); mr = {}; prev = 1.0
    for mo in months:
        i1 = max(i for i, x in enumerate(dd) if x[:7] == mo); mr[mo] = float(cur[i1]/prev-1); prev = float(cur[i1])
    log_m = {mo: float(np.log1p(v)) for mo, v in mr.items()}; tot = sum(log_m.values())
    top3 = sorted(log_m.items(), key=lambda kv: -kv[1])[:3]; t3 = sum(v for _, v in top3)
    return dict(top3=[(mo, round(mr[mo], 4)) for mo, _ in top3],
                top3_share_log=round(t3/tot, 4) if tot > 0 else None,
                terminal_wo_top3=round(float(np.exp(tot-t3)), 3),
                worst_month=(min(mr, key=mr.get), round(min(mr.values()), 4)),
                pos_months=sum(1 for v in mr.values() if v > 0), n_months=len(months))
def bench_stats():
    lv = np.cumprod(1+mret[S0+1:E0+1]); pk = np.maximum.accumulate(lv)
    dd = days[S0:E0+1]; by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dd[1:]) if x[:4] == str(y)]
        if idx: by[y] = round(float(lv[idx[-1]]/prev-1), 3); prev = lv[idx[-1]]
    yrs = (E0-S0)/243
    return dict(fin=round(float(lv[-1]), 3), cagr=round(float(lv[-1]**(1/yrs)-1), 3),
                mdd=round(float((lv/pk-1).min()), 3), by_year=by)
BENCH = bench_stats(); print(f"BENCH main-board EQW (28口径, no cost): {BENCH}")
RES = {"bench": BENCH}; TRIALS = 0
ports = {}
for K in (1, 3):
    cold = run_cold(K, collect=True); w4 = run_w4(K, collect=True); syn = synth(cold, w4)
    early_c, early_w = run_cold(K, end="2023-12-29"), run_w4(K, end="2023-12-29")
    late_c, late_w = run_cold(K, start="2024-01-02"), run_w4(K, start="2024-01-02")
    rnd = synth(run_cold(K, mask_=elig, nsim=30), run_w4(K, random_pool=True, nsim=30))
    TRIALS += 9
    for tag, o, eo, lo in (("cold", cold, early_c, late_c), ("w4", w4, early_w, late_w),
                           ("syn50", syn, synth(early_c, early_w), synth(late_c, late_w))):
        rec = dict(costs={str(c): summ(o, ci) for ci, c in enumerate(COSTS)},
                   first30_cost05=summ(o, 1, nseed=30), yearly_cost05=yearly(o),
                   seg21_23_cost05=summ(eo, 1), seg24_26_cost05=summ(lo, 1),
                   weekly_t_vs_bench=weekly_t(o), concentration=concentration(o))
        ports[(K, tag)] = o; RES[f"K{K}_{tag}"] = rec
        print(f"K={K} {tag}: 0.25%={rec['costs']['0.0025']} 0.5%={rec['costs']['0.005']} 1%={rec['costs']['0.01']}", flush=True)
        print(f"K={K} {tag} first30_0.5%={rec['first30_cost05']} seg={rec['seg21_23_cost05']['med']}/{rec['seg24_26_cost05']['med']} "
              f"yearly={rec['yearly_cost05']} weekly_t={rec['weekly_t_vs_bench']} conc={rec['concentration']}", flush=True)
    rec_r = dict(cost05=summ(rnd, 1), weekly_t_syn_vs_random=weekly_t(syn, other_cur=rnd["curves"]))
    RES[f"K{K}_random_syn50"] = rec_r
    print(f"K={K} RANDOM syn50 (30 seeds): {rec_r} w4_sig_days={w4['n_sig_days']} w4_sigs={w4['n_sig']}", flush=True)
    pd.DataFrame(cold["trades"]+w4["trades"]).sort_values(["entry", "sleeve"]).to_csv(
        f"{OUT}/trades_K{K}_seed0.csv", index=False)
print(f"BASELINE-CHECK cold K1 first30 0.5% med/mdd = {RES['K1_cold']['first30_cost05']['med']}/"
      f"{RES['K1_cold']['first30_cost05']['mdd_med']} (item28: 1.837/-0.436)")
# correlation of sleeve weekly returns (median curves, 0.5%)
for K in (1, 3):
    _, a = weekly_series(np.median(ports[(K, "cold")]["curves"][:, :, 1], axis=0), S0, E0)
    _, b = weekly_series(np.median(ports[(K, "w4")]["curves"][:, :, 1], axis=0), S0, E0)
    print(f"CORR K={K} weekly cold-vs-w4 median curves r={float(np.corrcoef(a, b)[0,1]):.3f} n={len(a)}")
    RES[f"K{K}_weekly_corr"] = round(float(np.corrcoef(a, b)[0, 1]), 3)
# breakeven cost by interpolation on cost grid via trade-count approx: rerun syn sleeves at grid costs
# (selection is cost-independent; approximate terminal(c) from 0.5% curve is not exact -> rerun engines
#  with COSTS monkeypatched is avoided; instead report cost sensitivity already in 3 tiers + linear
#  extrapolation of log terminal vs cost between 0.5% and 1% tiers, labelled approx)
for K in (1, 3):
    for tag in ("cold", "w4", "syn50"):
        f05 = RES[f"K{K}_{tag}"]["costs"]["0.005"]["med"]; f10 = RES[f"K{K}_{tag}"]["costs"]["0.01"]["med"]
        slope = (np.log(f10)-np.log(f05))/0.005
        be = 0.005 - np.log(f05)/slope if slope < 0 else None
        be_b = 0.005 + (np.log(BENCH["fin"])-np.log(f05))/slope if slope < 0 else None
        print(f"BREAKEVEN-approx K={K} {tag}: med_eq1={be:.4f} med_eq_bench={be_b:.4f} (log-linear extrap, GUIDE<1.5% fragile)")
        RES[f"K{K}_{tag}"]["breakeven_approx"] = dict(med_eq1=round(float(be), 4), med_eq_bench=round(float(be_b), 4))
# variants >=5 (K=1 and K=3 syn50, 0.5%): weights, cold hold, w4 hold, drop best5%, annual rebalance approx
for K in (1, 3):
    cold, w4 = ports[(K, "cold")], ports[(K, "w4")]
    var = {}
    for wc in (0.3, 0.7):
        var[f"w_cold{wc}"] = summ(synth(cold, w4, wc), 1); TRIALS += 1
    var["cold_H5"] = summ(synth(run_cold(K, Hd=5), w4), 1)
    var["cold_H15"] = summ(synth(run_cold(K, Hd=15), w4), 1)
    var["w4_hold2"] = summ(synth(cold, run_w4(K, hold_days=2)), 1)
    tr = pd.read_csv(f"{OUT}/trades_K{K}_seed0.csv"); thr = float(tr["r_gross"].quantile(0.95))
    var["drop_best5pct_zero"] = summ(synth(run_cold(K, r_zero_above=thr), run_w4(K, r_zero_above=thr)), 1)
    # annual rebalance 50/50: reset sleeve weights each Jan on median-seed-paired curves per seed
    dd = days[S0:E0+1]; jan = [i for i, x in enumerate(dd) if x[5:] >= "01-01" and (i == 0 or dd[i-1][:4] != x[:4])]
    cur = np.zeros_like(cold["curves"][:, :, 1])
    for a, b in zip(jan, jan[1:]+[len(dd)]):
        base_c = cold["curves"][:, a-1, 1] if a > 0 else np.ones(NSIM)
        base_w = w4["curves"][:, a-1, 1] if a > 0 else np.ones(NSIM)
        start = cur[:, a-1] if a > 0 else np.ones(NSIM)
        cur[:, a:b] = start[:, None]*(0.5*cold["curves"][:, a:b, 1]/base_c[:, None]
                                      + 0.5*w4["curves"][:, a:b, 1]/base_w[:, None])
    reb = dict(curves=cur[:, :, None], ntr=cold["ntr"]+w4["ntr"], s=S0, e=E0)
    var["annual_rebalance50"] = summ(reb, 0); TRIALS += 5
    RES[f"K{K}_variants"] = var
    for k2, v in var.items(): print(f"VAR K={K} {k2}: {v}" + (f" thr95={thr:.4f}" if k2 == "drop_best5pct_zero" else ""), flush=True)
# capacity: ticket <=1% entry-day turnover, sleeve capital = acct/2
for K in (1, 3):
    cap = {}
    for acct in (100_000, 500_000, 2_000_000):
        o = synth(run_cold(K, capacity_cny=acct/2), run_w4(K, capacity_cny=acct/2)); TRIALS += 1
        cap[str(acct)] = summ(o, 1); print(f"CAPACITY K={K} acct={acct}: {cap[str(acct)]}", flush=True)
    RES[f"K{K}_capacity"] = cap
# rolling OOS: train 3y choose among cold/w4/syn50 by median terminal, test next year
for K in (1, 3):
    wf = {}
    for y in (2024, 2025, 2026):
        tr = dict(start=f"{y-3}-01-01", end=f"{y-1}-12-31")
        te = dict(start=f"{y}-01-01", end="2026-11-30" if y == 2026 else f"{y}-12-31")
        c_tr, w_tr = run_cold(K, **tr), run_w4(K, **tr)
        c_te, w_te = run_cold(K, **te), run_w4(K, **te); TRIALS += 4
        cand = {"cold": (c_tr, c_te), "w4": (w_tr, w_te), "syn50": (synth(c_tr, w_tr), synth(c_te, w_te))}
        meds = {k2: float(np.median(v[0]["curves"][:, -1, 1])) for k2, v in cand.items()}
        chosen = max(meds, key=meds.get)
        wf[y] = dict(train_meds={k2: round(v, 3) for k2, v in meds.items()}, chosen=chosen,
                     chosen_test=summ(cand[chosen][1], 1), syn50_test=summ(cand["syn50"][1], 1),
                     cold_test=summ(c_te, 1), w4_test=summ(w_te, 1))
        print(f"WF3 K={K} {y}: {wf[y]}", flush=True)
    for key in ("chosen_test", "syn50_test", "cold_test", "w4_test"):
        print(f"WF3 K={K} cumulative2024-26 {key}: {float(np.prod([wf[y][key]['med'] for y in wf])):.3f}")
    RES[f"K{K}_wf3"] = {str(k2): v for k2, v in wf.items()}
# failure regimes (monthly, syn50 median curve vs bench month)
for K in (1, 3):
    o = ports[(K, "syn50")]; cur = np.median(o["curves"][:, :, 1], axis=0); dd = days[S0:E0+1]
    months = sorted(set(x[:7] for x in dd)); mr, bm = {}, {}; prev, plv = 1.0, 1.0
    lv_win = np.cumprod(1+mret[S0:E0+1])
    for mo in months:
        i1 = max(i for i, x in enumerate(dd) if x[:7] == mo)
        mr[mo] = float(cur[i1]/prev-1); prev = float(cur[i1]); bm[mo] = float(lv_win[i1]/plv-1); plv = float(lv_win[i1])
    reg = {}
    for g, mos in (("bench>+2%", [x for x in months if bm[x] > 0.02]),
                   ("bench_-2..+2%", [x for x in months if -0.02 <= bm[x] <= 0.02]),
                   ("bench<-2%", [x for x in months if bm[x] < -0.02])):
        sm = np.array([mr[x] for x in mos]); bv = np.array([bm[x] for x in mos])
        reg[g] = dict(n=len(mos), strat_mean=round(float(sm.mean()), 4), bench_mean=round(float(bv.mean()), 4),
                      excess=round(float((sm-bv).mean()), 4), pos_share=round(float((sm > 0).mean()), 3))
        print(f"REGIME K={K} syn50 {g}: {reg[g]}")
    RES[f"K{K}_regimes"] = reg
# best/worst 10 seed0 trades K=3 syn (both sleeves)
tr = pd.read_csv(f"{OUT}/trades_K3_seed0.csv")
print(f"TRADES K3 seed0 n={len(tr)} by sleeve {tr['sleeve'].value_counts().to_dict()} "
      f"mean_gross {tr['r_gross'].mean():.4f} win {(tr['r_gross']>0.005).mean():.3f} amt_en_med {tr['amt_en'].median():.0f}")
print("BEST10 K3 seed0:\n" + tr.nlargest(10, "r_gross").to_string(index=False))
print("WORST10 K3 seed0:\n" + tr.nsmallest(10, "r_gross").to_string(index=False))
print(f"TRIALS this run configs={TRIALS} (excl segment reruns); inherited ex-post sleeve choice from "
      f"~120 helper items / ~15000 prior parameter sets -- judge best cell against that count")
RES["meta"] = dict(window="2021-01-04..2026-11-30", seeds="0..99", trials_this_run=TRIALS,
                   note="ex-post sleeve selection; 103/104 falsified, 105-107 unfinished, not included")
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json + trades_K1/K3_seed0.csv")
