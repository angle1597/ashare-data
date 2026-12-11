#!/usr/bin/env python3
"""33 rolling OOS (2y train -> 1y test, 2023-2026) on cold-pool D+gate family.
Engine verbatim from 62-deep (itself 10/62). Predeclared BEFORE running:
 family: a(r20 top) in {.3,.4,.5} x b(amt) in {.15,.2,.25} x c(off60) in {.15,.2,.25}
         x gate{on,off} x H{5,10}, K=8 fixed, lag1 = 108 combos/yr
 select: max train median terminal @0.5% cost, train seeds 0-9; ties -> closer to
         base (.4/.2/.2,gate,H10) in grid steps, then lexicographic
 test: seeds 0-29, costs .25/.5/1%, each year flat restart; fixed base same protocol
 secondary (same train grid, no extra search): select by train p10 instead of median
 diagnostic (post-hoc, labelled): all-108 test distribution (10 seeds) -> chosen percentile/oracle
 P2 literal also: 3y-train WF for 2024-26 same family/rule (62-deep replication check)
62-deep original docstring follows.
 cold-pool final version (D+gate lag1) deep-dive per GUIDE_FROM_HARK / H standard.
Reuses the exact engine formulas of 10_cold_v2/run.py + 62_cold_final/run.py
(same features, eligibility with real per-day isST, slot engine, seeds 0..29,
flat round-trip cost per slot capital: cap *= 1 + r - cost). Extensions only:
breakeven cost scan, monthly concentration, early-segment decomposition,
capacity cap (single ticket <= 1% of entry-day turnover; accounts 100k/500k/2M CNY,
uninvested excess stays cash), turnover-tier slippage stress, >=5 variants,
best/worst trades audit, control weekly t (bench + gated random), rolling OOS
(train 3y -> test next year), regime/failure splits, risk stats.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (real isST, amt in CNY) + full5_last_traded_v2.npy + meta.csv (names).
Window 2021-01-04..2026-11-30. Base must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)  # CNY (verified amt/(close*vol_lots) median ~100)
last_traded = np.load(f"{W}/full5_last_traded_v2.npy")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

# ---------- features (identical to 10_cold_v2/run.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)  # close*vol(lots); amt20 ranking only, as before
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
def cand_mask(a=0.4, b=0.2, c=0.2):
    return elig & (r20p > 1 - a) & (amtp <= b) & (offp <= c)
mask = cand_mask()
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
def gate_above(w=20):
    ma = pd.Series(lvl).rolling(w).mean().values
    return lvl > ma
above = gate_above(20)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# ---------- slot engine (10/62 engine + optional capacity/slippage/open-entry/r-cap) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, slip_tier=None, r_cap=None, r_zero_above=None, entry_open=False):
    """collect: 0 none, 1 seed0 trades, 2 all-seed trades.
    capacity_cny: initial account CNY; per-ticket invested CNY <= 1% of entry-day
      turnover (AMT_BS); excess of the slot stays cash (earns 0). Single cost col used.
    slip_tier: (amt_threshold_cny, extra_roundtrip_cost) added when entry amt < threshold.
    r_cap / r_zero_above: cap gross trade return / zero it if above threshold."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = gate_above(gate_w) if gate else np.ones(T, bool)
    cands = [None] * T
    for t in range(s0, e0):
        if not okday[t]:
            continue
        if entry_open:  # signal t-1 close, buy t open: only traded-at-open known then
            mm = mask_[t - 1] & traded[t] & np.isfinite(O[t]) & (O[t] > 0)
        else:
            mm = mask_[t - lag] & traded[t] & ~luS[t]
            if lag:
                mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        frac = [1.0] * K; extra = [0.0] * K; slot_cny = [np.nan] * K
        eq = np.zeros((e0 - s0 + 1, nc)); ex_daily = np.zeros(e0 - s0 + 1); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i] / P[ent[j], i] - 1
                    if entry_open and np.isfinite(O[ent[j], i]) and O[ent[j], i] > 0:
                        r = (1 + r) * Cf[ent[j], i] / O[ent[j], i] - 1
                    r_raw = r
                    if r_cap is not None:
                        r = min(r, r_cap)
                    if r_zero_above is not None and r > r_zero_above:
                        r = 0.0
                    cap[j] *= (1 + frac[j] * (r - np.array(costs) - extra[j]))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw),
                                   f=float(frac[j]), extra=float(extra[j]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan,
                                   amt_ex=float(AMT_BS[t, i]) if np.isfinite(AMT_BS[t, i]) else np.nan,
                                   slot_cny_en=float(slot_cny[j])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t + Hd
                        amt_en = AMT_BS[t, i]
                        if capacity_cny is not None:
                            slot_cny[j] = cap[j, 0] * capacity_cny
                            frac[j] = 1.0 if not np.isfinite(amt_en) else min(1.0, 0.01 * amt_en / slot_cny[j])
                        else:
                            frac[j] = 1.0
                        extra[j] = slip_tier[1] if (slip_tier and np.isfinite(amt_en) and amt_en < slip_tier[0]) else 0.0
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * (1 + frac[j] * (P[t, i] / P[ent[j], i] - 1))
            eq[t - s0] = v.sum(0)
            ex_daily[t - s0] = sum(1 for h in hold if h >= 0) / K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = len(tl)
        if curve:
            curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0):
            trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades)
    if curve:
        out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0:
            continue
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr

def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1 + mret[s0 + 1:e0 + 1])
    pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0 + 1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if len(idx) == 0:
            continue
        v = lv[idx[-1]]; by[y] = round(float(v / prev - 1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv / pk - 1).min()), 3), by_year=by)

def weekly_series(curve_vals, s0, e0):
    dd = np.array(days[s0:e0 + 1])
    lr = np.diff(np.log(curve_vals))
    wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + lr[i]
    keys = sorted(wk)
    return keys, np.array([wk[k] for k in keys])

def weekly_ttest(o, ci=1, other=None):
    """Paired t on weekly log returns: strat median curve vs bench (other=None)
    or vs other run's median curve."""
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"] + 1:o["e"] + 1]
        wk = {}
        dd = np.array(days[o["s"]:o["e"] + 1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0) + br[i]
        b = np.array([wk[k] for k in keys])
    else:
        ocur = np.median(other["curves"][:, :, ci], axis=0)
        _, b = weekly_series(ocur, other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(t), 2), p=round(float(p), 4),
                mean_wk_strat=round(float(np.mean(a)), 4), mean_wk_other=round(float(np.mean(b)), 4))

RES = {}
import itertools
BASEP = ((0.4,0.2,0.2), True, 10)
def dist_base(p):
    (a,b,c),g,H = p
    return abs(a-0.4)/0.1+abs(b-0.2)/0.05+abs(c-0.2)/0.05+(0 if g else 1)+(0 if H==10 else 1)
def seg_stats(o):
    return {f"cost{c}": summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
# funnel
elig_day = elig[s:e+1].sum(1); cand_day = mask[s:e+1].sum(1)
print(f"FUNNEL window days {e-s+1}: eligible/day mean {elig_day.mean():.1f} -> base candidates/day mean {cand_day.mean():.2f} med {np.median(cand_day):.0f} zero-days {int((cand_day==0).sum())}", flush=True)
# base full + segments + yearly + controls (P2)
base = run(curve=True, collect=2)
B = seg_stats(base); B["yearly_0.5%"] = yearly(base,1)
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    B[seg]=summ(run(**kw),1)
B["weekly_ttest_vs_bench"]=weekly_ttest(base,1)
print(f"BASE D+gate lag1: {B}", flush=True)
BENCH=bench_stats(); print(f"BENCH main-board EQW: {BENCH}", flush=True)
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}", flush=True)
rc=run(mask_=elig,curve=True); RC=seg_stats(rc)
print(f"RANDOM-CONTROL gated: {RC}", flush=True)
print(f"WEEKLY-T strat vs random: {weekly_ttest(base,1,other=rc)}", flush=True)
print(f"WEEKLY-T random vs bench: {weekly_ttest(rc,1)}", flush=True)
RES["base"]=B; RES["bench"]=BENCH; RES["random_control"]=RC
RES["weekly_t_vs_random"]=weekly_ttest(base,1,other=rc)

masks27={(a,b,c):cand_mask(a=a,b=b,c=c) for a in (0.3,0.4,0.5) for b in (0.15,0.2,0.25) for c in (0.15,0.2,0.25)}
GRID=list(itertools.product(masks27,(True,False),(5,10)))
print(f"GRID {len(GRID)} combos/yr; base in grid: {BASEP in GRID}", flush=True)

def wf(train_years, test_years, tag):
    out={}; chosen_fin=[]; fixed_fin=[]; p10_fin=[]; curves_c=[]; curves_f=[]
    for y in test_years:
        tr0,tr1=f"{y-train_years}-01-01",f"{y-1}-12-31"
        te0,te1=f"{y}-01-01",("2026-11-30" if y==2026 else f"{y}-12-31")
        sc=[]
        for p in GRID:
            mk,g,H=p
            o=run(mask_=masks27[mk],gate=g,Hd=H,nsim=10,start=tr0,end=tr1)
            f=o["fin"][:,1]
            sc.append(dict(p=p,train_med=float(np.median(f)),train_p10=float(np.percentile(f,10)),
                           train_mdd=float(np.median(o["mdd"][:,1])),train_ntr=int(np.median(o["ntr"]))))
        by_med=sorted(sc,key=lambda r:(-round(r["train_med"],10),dist_base(r["p"]),str(r["p"])))
        by_p10=sorted(sc,key=lambda r:(-round(r["train_p10"],10),dist_base(r["p"]),str(r["p"])))
        base_rank=[r["p"] for r in by_med].index(BASEP)+1
        base_train=[r for r in sc if r["p"]==BASEP][0]
        def test(p,curve=False):
            mk,g,H=p; return run(mask_=masks27[mk],gate=g,Hd=H,nsim=30,start=te0,end=te1,curve=curve)
        oc=test(by_med[0]["p"],curve=True); of=test(BASEP,curve=True); op=test(by_p10[0]["p"])
        chosen_fin.append(oc["fin"][:,1]); fixed_fin.append(of["fin"][:,1]); p10_fin.append(op["fin"][:,1])
        curves_c.append(np.median(oc["curves"][:,:,1],axis=0)); curves_f.append(np.median(of["curves"][:,:,1],axis=0))
        # post-hoc diagnostic: all-108 test, 10 seeds
        diag=[]
        for p in GRID:
            mk,g,H=p; o=run(mask_=masks27[mk],gate=g,Hd=H,nsim=10,start=te0,end=te1)
            diag.append((float(np.median(o["fin"][:,1])),p))
        diag_sorted=sorted(diag,key=lambda x:-x[0])
        chosen_test10=[v for v,p in diag if p==by_med[0]["p"]][0]
        pctile=float(np.mean([v<=chosen_test10 for v,_ in diag]))
        bench_y=bench_stats(start=te0,end=te1)
        rec=dict(train=f"{tr0}..{tr1}",test=f"{te0}..{te1}",
                 chosen=dict(abc=by_med[0]["p"][0],gate=by_med[0]["p"][1],H=by_med[0]["p"][2],
                             train_med=round(by_med[0]["train_med"],3),train_p10=round(by_med[0]["train_p10"],3),
                             train_mdd=round(by_med[0]["train_mdd"],3),train_ntr=by_med[0]["train_ntr"]),
                 chosen_test=seg_stats(oc), fixed_test=seg_stats(of),
                 p10sel=dict(abc=by_p10[0]["p"][0],gate=by_p10[0]["p"][1],H=by_p10[0]["p"][2],
                             train_p10=round(by_p10[0]["train_p10"],3),test_cost005=summ(op,1)),
                 base_train_rank_of_108=base_rank, base_train_med=round(base_train["train_med"],3),
                 train_top5=[(r["p"],round(r["train_med"],3)) for r in by_med[:5]],
                 train_med_median_of_grid=round(float(np.median([r["train_med"] for r in sc])),3),
                 train_med_max=round(by_med[0]["train_med"],3),
                 diag_all108_test10=dict(chosen_test10=round(chosen_test10,3),chosen_percentile=round(pctile,3),
                     oracle_best=(round(diag_sorted[0][0],3),diag_sorted[0][1]),
                     grid_test_med_median=round(float(np.median([v for v,_ in diag])),3),
                     share_grid_test_gt1=round(float(np.mean([v>1 for v,_ in diag])),3)),
                 bench_test=bench_y)
        out[y]=rec
        print(f"{tag} {y}: {rec}", flush=True)
    def chain(fins):
        prod=np.prod(np.array(fins),axis=0)
        return dict(seedwise_med=round(float(np.median(prod)),3),seedwise_p10=round(float(np.percentile(prod,10)),3),
                    seedwise_p90=round(float(np.percentile(prod,90)),3),
                    product_of_year_medians=round(float(np.prod([np.median(f) for f in fins])),3))
    cum=dict(chosen=chain(chosen_fin),fixed=chain(fixed_fin),p10sel=chain(p10_fin),
             bench_product=round(float(np.prod([out[y]["bench_test"]["fin"] for y in test_years])),3))
    print(f"{tag} CUMULATIVE {test_years}: {cum}", flush=True)
    # weekly t on concatenated median curves (within-year log returns only)
    def wk_concat(curves,test_years):
        wk={}
        for cur,y in zip(curves,test_years):
            te0=f"{y}-01-01"; te1="2026-11-30" if y==2026 else f"{y}-12-31"
            s0=days.index(next(x for x in days if x>=te0)); e0=max(i for i,x in enumerate(days) if x<=te1)
            dd=np.array(days[s0:e0+1]); lr=np.diff(np.log(cur))
            for i,dstr in enumerate(dd[1:]):
                k=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+lr[i]
        ks=sorted(wk); return ks,np.array([wk[k] for k in ks])
    ks,a=wk_concat(curves_c,test_years); _,b=wk_concat(curves_f,test_years)
    # bench weekly same weeks
    wk={}
    for y in test_years:
        te0=f"{y}-01-01"; te1="2026-11-30" if y==2026 else f"{y}-12-31"
        s0=days.index(next(x for x in days if x>=te0)); e0=max(i for i,x in enumerate(days) if x<=te1)
        dd=np.array(days[s0:e0+1])
        for i,dstr in enumerate(dd[1:]):
            k=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+mret[s0+1+i]
    bb=np.array([wk[k] for k in ks])
    for nm,x,yv in (("chosen_vs_fixed",a,b),("chosen_vs_bench",a,bb),("fixed_vs_bench",b,bb)):
        t,p=stats.ttest_rel(x,yv)
        print(f"{tag} WEEKLY-T {nm}: n_weeks {len(ks)} mean_wk_excess {np.mean(x-yv):.4f} t {t:.2f} p {p:.4f}", flush=True)
        cum[nm]=dict(n_weeks=len(ks),mean_wk_excess=round(float(np.mean(x-yv)),4),t=round(float(t),2),p=round(float(p),4))
    return out,cum

WF2,cum2=wf(2,(2023,2024,2025,2026),"WF2")
RES["wf2"]={str(k):v for k,v in WF2.items()}; RES["wf2_cum"]=cum2
WF3,cum3=wf(3,(2024,2025,2026),"WF3")
RES["wf3"]={str(k):v for k,v in WF3.items()}; RES["wf3_cum"]=cum3
print("TRIALS: WF2 train 4x108=432 evals(10 seeds) + test chosen/fixed/p10sel 4x3(30 seeds) + diag 4x108(10 seeds, post-hoc); "
      "WF3 train 3x108=324 + test 3x3 + diag 3x108; base/segments/random full runs; "
      "plus inherited prior ~15000-set search that produced D+gate (62 report) - rolling OOS cannot wash that out", flush=True)
RES["meta"]=dict(task="HELPER_TODO 33 rolling OOS 2y-train/1y-test 2023-2026, cold D+gate family",
  family="a{.3,.4,.5}x b{.15,.2,.25}x c{.15,.2,.25}x gate{on,off}x H{5,10}, K8 lag1, 108/yr",
  select="max train median @0.5%, train seeds0-9, tie->nearer base; test seeds0-29 flat restart/yr",
  data="cache_full5_v2.npz 1500x3446 + bs_aligned_v2 real isST; window 2021-01-04..2026-11-30",
  unverified="real slippage/minute fills, earnings filter, 2018-2020 true OOS")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
# chosen-params trades seed0 per WF2 year
rows=[]
for y in (2023,2024,2025,2026):
    ch=WF2[y]["chosen"]; mk=tuple(ch["abc"])
    o=run(mask_=masks27[mk],gate=ch["gate"],Hd=ch["H"],nsim=1,start=f"{y}-01-01",
          end="2026-11-30" if y==2026 else f"{y}-12-31",collect=1)
    for tr_ in o["trades"]:
        rows.append(dict(test_year=y,chosen=str((mk,ch["gate"],ch["H"])),sym=syms[tr_["i"]],
                         name=name_of.get(syms[tr_["i"]],"未核实"),entry=days[tr_["ent"]],exit=days[tr_["ex"]],
                         r_gross=round(tr_["r"],4),r_net05=round(tr_["r"]-0.005,4)))
pd.DataFrame(rows).to_csv(f"{OUT}/trades.csv",index=False)
print(f"SAVED results.json + trades.csv (WF2 chosen seed0 trades n={len(rows)})", flush=True)
