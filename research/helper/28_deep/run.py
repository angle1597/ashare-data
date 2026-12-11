#!/usr/bin/env python3
"""28-deep: position-size scan on cold-pool D+gate lag1 (62 final / 62-deep rule).
Question (HELPER_TODO item 28): 1/2/3/5/8/10 stocks equal-weight, batches 1/2/3/5
staggered -- terminal median vs drawdown trade-off. GUIDE/H depth: mechanism,
breakeven cost, concentration, capacity 100k/500k/2M CNY (ticket <=1% entry-day
turnover), yearly/two-segment, weekly t vs bench+random, rolling OOS, failure regimes.
Definitions (fixed before running, counted as trials below):
  DAILY mode: K slots, weight 1/K each, a free slot may enter any gate-above day
    (T signal, T+1 close buy, hold 10d). K=8 daily == 62 baseline, must reproduce
    0.5% med 2.535 / p10 2.185 / mdd -0.216.
  BATCH mode: B batches x K stocks per batch, S=K*B slots, weight 1/S each.
    Batch b may only OPEN on cycle days (t-start-round(b*10/B)) % 10 == 0, hold 10d,
    so batches are staggered cohorts; if gate is down / pool empty on its cycle day
    the batch sits in cash until its next cycle day (10d later). Sell-then-rebuy at
    the same close is allowed (different lots; A-share T+1 binds shares bought today).
  Empty slots stay cash; candidates < free slots -> take what exists, never fill
    with non-candidates; candidates > free slots -> random draw, seeds 0..29.
  Cost: flat round-trip % of slot capital per trade (cap *= 1+frac*(r-cost)),
    same bookkeeping as 10/62/62-deep. Capacity: frac=min(1, 1%*entry_amt/(cap*acct)).
NOTE: user has decided single-stock only for actual picking (memory 2026-12-11);
this scan is research comparison only and does not change the 62 final rule.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (real isST,
amt CNY) + meta.csv. Window 2021-01-04..2026-11-30.
"""
import json, os, datetime as dt, itertools
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
TRIALS = {"daily_K": 6, "batch_grid_KxB": 24, "random_controls": 0, "capacity": 0,
          "breakeven_configs": 0, "variants": 0, "wf_train_configs": 0}

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")
print(f"FUNNEL window: elig/day med {np.median(elig[s:e+1].sum(1)):.0f} cand/day med {np.median(mask[s:e+1].sum(1)):.0f} "
      f"mean {mask[s:e+1].sum(1).mean():.1f} zero-cand days {int((mask[s:e+1].sum(1)==0).sum())}/{e-s+1} gate-above share {above[s:e+1].mean():.3f}")

def run(mask_=None, K=8, B=0, Hd=10, lag=1, gate=True, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, r_zero_above=None):
    """B=0 daily rolling; B>=1 staggered batches (see docstring). collect 1=seed0, 2=all."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = above if gate else np.ones(T, bool)
    cands = [None]*T
    for t in range(s0, e0):
        if not okday[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t]
        if lag: mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    S = K if B == 0 else K*B
    offsets = [0]*S if B == 0 else [round((j//K)*Hd/B) for j in range(S)]
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves, trades, expo = [], [], []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((S, nc), 1.0/S); hold = [-1]*S; ent = [0]*S; exd = [0]*S
        frac = [1.0]*S; slot_cny = [np.nan]*S
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(S):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; r_raw = r
                    if r_zero_above is not None and r > r_zero_above: r = 0.0
                    cap[j] *= (1 + frac[j]*(r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw),
                                   f=float(frac[j]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan,
                                   amt_ex=float(AMT_BS[t, i]) if np.isfinite(AMT_BS[t, i]) else np.nan,
                                   slot_cny_en=float(slot_cny[j])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                groups = {}
                for j in range(S):
                    if hold[j] < 0 and (B == 0 or (t-s0-offsets[j]) % Hd == 0):
                        groups.setdefault(offsets[j] if B else 0, []).append(j)
                for _, free in sorted(groups.items()):
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    if not cl: break
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t+Hd
                        if capacity_cny is not None:
                            slot_cny[j] = cap[j, 0]*capacity_cny
                            amt_en = AMT_BS[t, i]
                            frac[j] = 1.0 if not np.isfinite(amt_en) else min(1.0, 0.01*amt_en/slot_cny[j])
                        else:
                            frac[j] = 1.0
            v = cap.copy()
            for j in range(S):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + frac[j]*(P[t, i]/P[ent[j], i]-1))
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/S
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades, S=S)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), mean=round(float(f.mean()),3),
                cagr=round(float(med**(1/o["yrs"])-1),3) if med > 0 else None,
                mdd_med=round(float(np.median(md)),3), mdd_p10=round(float(np.percentile(md,10)),3),
                ntr=int(np.median(o["ntr"])), share_fin_lt1=round(float((f<1).mean()),3))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr

def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if len(idx) == 0: continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),3); prev = v
    return dict(fin=round(float(lv[-1]),3), mdd=round(float((lv/pk-1).min()),3), by_year=by)

def weekly(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    dd = np.array(days[o["s"]:o["e"]+1]); lr = np.diff(np.log(np.maximum(cur, 1e-12)))
    wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])

def weekly_t(o, other=None, ci=1):
    keys, a = weekly(o, ci)
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly(other, ci)
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4),
                t=round(float(t),2), p=round(float(p),4))

def monthly(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
    months = sorted(set(x[:7] for x in dd)); mr, bm = {}, {}; prev, prev_lv = 1.0, 1.0
    lv_win = np.cumprod(1+mret[o["s"]:o["e"]+1])
    for mo in months:
        i1 = np.where([x[:7] == mo for x in dd])[0][-1]
        mr[mo] = float(cur[i1]/prev-1); prev = float(cur[i1])
        bm[mo] = float(lv_win[i1]/prev_lv-1); prev_lv = float(lv_win[i1])
    return months, mr, bm

def concentration(o, ci=1):
    months, mr, bm = monthly(o, ci)
    log_m = {mo: float(np.log1p(v)) for mo, v in mr.items()}; tot = sum(log_m.values())
    top3 = sorted(log_m.items(), key=lambda kv: -kv[1])[:3]; t3 = sum(v for _, v in top3)
    return dict(n_months=len(months), total_log=round(tot,4),
                top3=[(mo, round(mr[mo],4)) for mo, _ in top3],
                top3_share_log=round(t3/tot,4) if tot > 0 else None,
                terminal_wo_top3=round(float(np.exp(tot-t3)),3),
                worst_month=min(mr.items(), key=lambda kv: kv[1]),
                pos_months=sum(1 for v in mr.values() if v > 0))

RES = {}
BENCH = bench_stats(); print(f"BENCH main-board EQW: {BENCH}")
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}")
RES["bench"] = BENCH

# ---- 1. daily K scan (K=8 must reproduce 62) ----
KS = (1,2,3,5,8,10); daily = {}
for K in KS:
    o = run(K=K, curve=True, collect=2)
    early = run(K=K, end="2023-12-29"); late = run(K=K, start="2024-01-02")
    tr = pd.DataFrame(o["trades"]); tr["r_net05"] = tr["r"]-0.005
    top5 = tr.nlargest(max(1,int(0.05*len(tr))), "r_net05")["r_net05"].sum()/tr["r_net05"].sum() if tr["r_net05"].sum() != 0 else np.nan
    rec = dict(costs={f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))},
               yearly=yearly(o), seg_2021_23=summ(early,1), seg_2024_26=summ(late,1),
               weekly_t_vs_bench=weekly_t(o), concentration=concentration(o),
               avg_expo=round(float(np.median(o["expo"],axis=0).mean()),3),
               trade=dict(n_pooled=int(len(tr)), mean_net05=round(float(tr["r_net05"].mean()),4),
                          median_net05=round(float(tr["r_net05"].median()),4),
                          win=round(float((tr["r_net05"]>0).mean()),3),
                          worst=round(float(tr["r_net05"].min()),4), best=round(float(tr["r_net05"].max()),4),
                          top5pct_share_net=round(float(top5),3),
                          amt_en_med=float(tr["amt_en"].median())))
    daily[K] = (o, rec)
    print(f"DAILY K={K}: 0.25%={rec['costs']['cost0.0025']} 0.5%={rec['costs']['cost0.005']} 1%={rec['costs']['cost0.01']}", flush=True)
    print(f"DAILY K={K} seg21-23={rec['seg_2021_23']} seg24-26={rec['seg_2024_26']} yearly={rec['yearly']}", flush=True)
    print(f"DAILY K={K} weekly_t_vs_bench={rec['weekly_t_vs_bench']} avg_expo={rec['avg_expo']} trade={rec['trade']}", flush=True)
    print(f"DAILY K={K} concentration={rec['concentration']}", flush=True)
RES["daily_K"] = {str(K): daily[K][1] for K in KS}
base = daily[8][0]
assert abs(daily[8][1]["costs"]["cost0.005"]["med"]-2.535) < 0.002, "baseline K8 not reproduced"
print("BASELINE-CHECK K8 daily 0.5% med/p10/mdd =", daily[8][1]["costs"]["cost0.005"], "(62: 2.535/2.185/-0.216)")

# random controls, same shape, gated (daily K scan)
for K in KS:
    rc = run(mask_=elig, K=K, curve=True); TRIALS["random_controls"] += 1
    rec = dict(cost05=summ(rc,1), weekly_t_strat_vs_random=weekly_t(daily[K][0], other=rc),
               weekly_t_random_vs_bench=weekly_t(rc))
    RES.setdefault("random_daily", {})[str(K)] = rec
    print(f"RANDOM daily K={K}: {rec}", flush=True)

# ---- 2. batch grid K per batch x B batches ----
batch = {}
for K, B in itertools.product(KS, (1,2,3,5)):
    o = run(K=K, B=B, curve=True)
    early = run(K=K, B=B, end="2023-12-29"); late = run(K=K, B=B, start="2024-01-02")
    rec = dict(S=K*B, cost025=summ(o,0), cost05=summ(o,1), cost10=summ(o,2),
               seg_2021_23=summ(early,1), seg_2024_26=summ(late,1), yearly=yearly(o),
               weekly_t_vs_bench=weekly_t(o), concentration=concentration(o),
               avg_expo=round(float(np.median(o["expo"],axis=0).mean()),3))
    batch[(K,B)] = (o, rec)
    print(f"BATCH K={K} B={B} S={K*B}: 0.5%={rec['cost05']} seg={rec['seg_2021_23']['med']}/{rec['seg_2024_26']['med']} "
          f"weekly_t={rec['weekly_t_vs_bench']} expo={rec['avg_expo']} top3share={rec['concentration']['top3_share_log']}", flush=True)
RES["batch_grid"] = {f"K{K}_B{B}": batch[(K,B)][1] for K, B in batch}
# batch random controls on the near-8-slot diagonal
for K, B in ((8,1),(3,3),(2,5),(1,5)):
    rc = run(mask_=elig, K=K, B=B, curve=True); TRIALS["random_controls"] += 1
    rec = dict(cost05=summ(rc,1), weekly_t_strat_vs_random=weekly_t(batch[(K,B)][0], other=rc))
    RES.setdefault("random_batch_diag", {})[f"K{K}_B{B}"] = rec
    print(f"RANDOM batch K={K} B={B}: {rec}", flush=True)

# ---- 3. breakeven cost (daily K + batch diagonal) ----
grid_costs = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(o, target=1.0, stat="med"):
    vals = np.array([float(np.median(o["fin"][:,ci])) if stat=="med" else float(np.percentile(o["fin"][:,ci],10))
                     for ci in range(len(grid_costs))]); cs = np.array(grid_costs)
    for i in range(len(cs)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(cs[i]+(target-vals[i])*(cs[i+1]-cs[i])/(vals[i+1]-vals[i])),4)
    return None
be = {}
for tag, kw in [(f"daily_K{K}", dict(K=K)) for K in KS] + \
               [(f"batch_K{K}_B{B}", dict(K=K,B=B)) for K,B in ((8,1),(3,3),(2,5),(1,5),(1,1))]:
    o = run(costs=grid_costs, **kw); TRIALS["breakeven_configs"] += 1
    be[tag] = dict(med_eq1=breakeven(o,1.0,"med"), p10_eq1=breakeven(o,1.0,"p10"),
                   med_eq_bench=breakeven(o,BENCH["fin"],"med"))
    print(f"BREAKEVEN {tag}: {be[tag]} (bench fin {BENCH['fin']}; GUIDE: <1.5% fragile)", flush=True)
RES["breakeven"] = be

# ---- 4. capacity: ticket <=1% entry-day turnover, excess cash ----
cap = {}
for tag, kw in [(f"daily_K{K}", dict(K=K)) for K in KS] + \
               [(f"batch_K{K}_B{B}", dict(K=K,B=B)) for K,B in ((8,1),(3,3),(2,5),(1,5),(1,1))]:
    cap[tag] = {}
    for acct in (100_000, 500_000, 2_000_000):
        o = run(costs=(0.005,), capacity_cny=acct, collect=2, **kw); TRIALS["capacity"] += 1
        t_ = pd.DataFrame(o["trades"])
        cap[tag][str(acct)] = dict(**summ(o,0), bind_share=round(float((t_["f"]<0.999).mean()),4),
                                   mean_f=round(float(t_["f"].mean()),4))
        print(f"CAPACITY {tag} acct={acct}: {cap[tag][str(acct)]}", flush=True)
RES["capacity"] = cap

# ---- 5. variants (>=5): hold/gate/lag/drop-best5 on K=1 and K=8 ----
VAR = {}
for K in (1,8):
    tr = pd.DataFrame(daily[K][0]["trades"]); thr = float(tr["r"].quantile(0.95))
    for tag, kw in (("H5",dict(Hd=5)),("H15",dict(Hd=15)),("no_gate",dict(gate=False)),
                    ("lag0",dict(lag=0)),("drop_best5pct_zero",dict(r_zero_above=thr))):
        o = run(K=K, **kw); TRIALS["variants"] += 1
        VAR[f"K{K}_{tag}"] = summ(o,1)
        print(f"VAR K{K}_{tag}: {VAR[f'K{K}_{tag}']} (thr95={thr:.4f})" if tag=="drop_best5pct_zero" else f"VAR K{K}_{tag}: {VAR[f'K{K}_{tag}']}", flush=True)
RES["variants"] = VAR

# ---- 6. rolling OOS: train 3y choose K (daily), test next year; vs fixed K8 / K1 ----
WF = {}
for y in (2024,2025,2026):
    tr_kw = dict(start=f"{y-3}-01-01", end=f"{y-1}-12-31")
    te_kw = dict(start=f"{y}-01-01", end="2026-11-30" if y==2026 else f"{y}-12-31")
    sc = []
    for K in KS:
        o = run(K=K, **tr_kw); TRIALS["wf_train_configs"] += 1
        sc.append((float(np.median(o["fin"][:,1])), K))
    sc.sort(reverse=True); chosen = sc[0][1]
    rec = dict(train=f"{y-3}..{y-1}", train_meds={str(K): round(v,3) for v,K in sc}, chosen_K=chosen,
               chosen_test=summ(run(K=chosen, **te_kw),1), fixed_K8_test=summ(run(K=8, **te_kw),1),
               fixed_K1_test=summ(run(K=1, **te_kw),1), fixed_K3_test=summ(run(K=3, **te_kw),1))
    WF[y] = rec; print(f"WF3 {y}: {rec}", flush=True)
for key in ("chosen_test","fixed_K8_test","fixed_K1_test","fixed_K3_test"):
    print(f"WF3 cumulative 2024-26 {key}: {float(np.prod([WF[y][key]['med'] for y in WF])):.3f}", flush=True)
RES["wf3_choose_K"] = {str(k): v for k, v in WF.items()}

# ---- 7. failure regimes (monthly): K1 vs K8 daily, batch K2B5 ----
def regimes(tag, o):
    months, mr, bm = monthly(o)
    groups = {"bench>+2%": [mo for mo in months if bm[mo] > 0.02],
              "bench_-2..+2%": [mo for mo in months if -0.02 <= bm[mo] <= 0.02],
              "bench<-2%": [mo for mo in months if bm[mo] < -0.02]}
    gate_share = {mo: float(np.mean([above[t] for t in range(s,e+1) if days[t][:7]==mo])) for mo in months}
    med_gs = np.median(list(gate_share.values()))
    groups["gate_mostly_above"] = [mo for mo in months if gate_share[mo] >= med_gs]
    groups["gate_mostly_below"] = [mo for mo in months if gate_share[mo] < med_gs]
    out = {}
    for g, mos in groups.items():
        sm = np.array([mr[mo] for mo in mos]); bmv = np.array([bm[mo] for mo in mos])
        out[g] = dict(n=len(mos), strat_mean=round(float(sm.mean()),4), bench_mean=round(float(bmv.mean()),4),
                      excess=round(float((sm-bmv).mean()),4), pos_share=round(float((sm>0).mean()),3),
                      beat_share=round(float((sm>bmv).mean()),3), worst_mo=round(float(sm.min()),4))
        print(f"REGIME {tag} {g}: {out[g]}", flush=True)
    return out
RES["regimes"] = {"daily_K1": regimes("daily_K1", daily[1][0]),
                  "daily_K8": regimes("daily_K8", daily[8][0]),
                  "batch_K2_B5": regimes("batch_K2_B5", batch[(2,5)][0])}
# risk: longest underwater + worst month, K1 vs K8 median curves
for K in (1,3,8):
    cur = np.median(daily[K][0]["curves"][:,:,1], axis=0); pk = np.maximum.accumulate(cur)
    under = cur < pk-1e-12; longest = cur_len = 0
    for u in under:
        cur_len = cur_len+1 if u else 0; longest = max(longest, cur_len)
    print(f"RISK daily K={K}: median-curve mdd {float((cur/pk-1).min()):.4f} longest_underwater {longest}d "
          f"seed mdd p10 {daily[K][1]['costs']['cost0.005']['mdd_p10']} share_seeds_fin<1 {daily[K][1]['costs']['cost0.005']['share_fin_lt1']}", flush=True)

# ---- 8. trades files + best/worst 10 (seed0, K1 and K8) ----
for K in (1,8):
    tr = pd.DataFrame([t for t in daily[K][0]["trades"] if t["seed"]==0])
    rows = []
    for r_ in tr.itertuples():
        en, ex, i = int(r_.ent), int(r_.ex), int(r_.i); seg = Cf[en:ex+1, i]
        rows.append(dict(sym=syms[i], name=name_of.get(syms[i],"未核实"), entry=days[en], exit=days[ex],
                         hold=ex-en, r_gross=round(float(r_.r),4), r_net05=round(float(r_.r-0.005),4),
                         bench_hold=round(float(np.prod(1+mret[en+1:ex+1])-1),4),
                         amt_en_cny=float(r_.amt_en) if np.isfinite(r_.amt_en) else None,
                         maxdd_hold=round(float(np.min(seg/seg[0]-1)),4),
                         n_limitdown_hold=int(dnS[en+1:ex+1,i].sum()) if ex>en else 0,
                         became_ST=bool(ISST[en+1:ex+1,i].any()) if ex>en else False,
                         deferred=bool((ex-en)>10)))
    df0 = pd.DataFrame(rows).sort_values("entry")
    df0.to_csv(f"{OUT}/trades_daily_K{K}_seed0.csv", index=False)
    print(f"TRADES daily K={K} seed0 n={len(df0)} mean_net {df0['r_net05'].mean():.4f} win {(df0['r_net05']>0).mean():.3f}", flush=True)
    print(f"BEST10 K={K}:\n" + df0.nlargest(10,"r_net05").to_string(index=False), flush=True)
    print(f"WORST10 K={K}:\n" + df0.nsmallest(10,"r_net05").to_string(index=False), flush=True)
    los = df0[df0["r_net05"]<0]
    print(f"LOSS-DIAG K={K}: n_loss {len(los)} became_ST {int(los['became_ST'].sum())} deferred {int(los['deferred'].sum())} "
          f"with_limitdown {int((los['n_limitdown_hold']>0).sum())} bench_also_down {int((los['bench_hold']<0).sum())}", flush=True)

# scan tables as csv
pd.DataFrame([dict(K=K, **{f"c05_{k}": v for k,v in daily[K][1]["costs"]["cost0.005"].items()},
                   seg_early=daily[K][1]["seg_2021_23"]["med"], seg_late=daily[K][1]["seg_2024_26"]["med"],
                   weekly_t=daily[K][1]["weekly_t_vs_bench"]["t"], expo=daily[K][1]["avg_expo"],
                   breakeven_med=be[f"daily_K{K}"]["med_eq1"]) for K in KS]).to_csv(f"{OUT}/scan_daily_K.csv", index=False)
pd.DataFrame([dict(K=K, B=B, S=K*B, **{f"c05_{k}": v for k,v in batch[(K,B)][1]["cost05"].items()},
                   seg_early=batch[(K,B)][1]["seg_2021_23"]["med"], seg_late=batch[(K,B)][1]["seg_2024_26"]["med"],
                   weekly_t=batch[(K,B)][1]["weekly_t_vs_bench"]["t"], expo=batch[(K,B)][1]["avg_expo"])
              for K,B in batch]).to_csv(f"{OUT}/scan_batch_grid.csv", index=False)
print(f"TRIALS this run (configs, excl. segment/yearly reruns of same config): {TRIALS} total={sum(TRIALS.values())}; "
      f"inherited rule/params from prior ~15000-set search (62 report) -- best cell must be judged against this count")
RES["meta"] = dict(window="2021-01-04..2026-11-30", seeds="0..29",
                   rule="D+gate lag1 thresholds 0.4/0.2/0.2 hold10 gate bench>20dMA entry day",
                   daily_def="K slots 1/K, free slot enters any gate day",
                   batch_def="B batches x K stocks, S=K*B slots 1/S, batch b opens only (t-start-round(b*10/B))%10==0",
                   capacity_rule="ticket<=1% entry-day turnover, excess cash",
                   trials=TRIALS, note="single-stock-only is user decision; scan is research comparison, does not change 62 final")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json + scan_daily_K.csv + scan_batch_grid.csv + trades_daily_K1/K8_seed0.csv")
