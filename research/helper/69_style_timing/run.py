#!/usr/bin/env python3
"""69 style timing: small/large relative-strength switch on cold pool (62 D+gate lag1).

PREDECLARED (before any run, no threshold scan, 2 cells only):
  Proxy (local data has NO CSI1000/CSI300 index series and NO market-cap field;
  unverified as index substitute): main-board eligible stocks stratified by
  20d mean turnover (amt20) percentile at t-1: small = bottom 20%, large = top 20%.
  Daily equal-weight return of each stratum (classification lagged 1 day).
  RS = cum(small)/cum(large); style_on[t] = RS20[t-1] > 0  (20d RS momentum, zero
  is the natural threshold, not fitted). Signal known at t-1 close, entry t close.
  A = baseline gate (main EQW > 20d MA, entry-day as in 62) AND style_on
  B = style_on only (replaces gate)
Baseline must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
Rolling OOS: train 3y choose among {base,A,B} by train median (0.5%), test next year
(2024/2025/2026-to-Nov); fixed A/B also reported per test year (no fitting).
Trials: 2 predeclared cells + baseline + 1 random control; rolling selection 3x3.
No other thresholds/windows tried in this item.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (as 62-deep).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
print("INDEX-DATA: none local (no CSI1000/CSI300, no mktcap field) -> turnover-strata PROXY, unverified")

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
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values

# ---- style proxy: strata by amtp[t-1], eqw return at t ----
small_ret = np.zeros(T); large_ret = np.zeros(T); n_small = np.zeros(T); n_large = np.zeros(T)
for t in range(1, T):
    base_el = elig[t-1] & traded[t] & ~bad[t]
    sm = base_el & (amtp[t-1] <= 0.2); lg = base_el & (amtp[t-1] > 0.8)
    n_small[t] = sm.sum(); n_large[t] = lg.sum()
    if sm.any(): small_ret[t] = Rc[t, sm].mean()
    if lg.any(): large_ret[t] = Rc[t, lg].mean()
cum_s = np.cumprod(1+small_ret); cum_l = np.cumprod(1+large_ret); RS = cum_s/cum_l
rs20 = np.full(T, np.nan); rs20[20:] = RS[20:]/RS[:-20]-1
style_on = np.zeros(T, bool); style_on[1:] = rs20[:-1] > 0  # known at t-1 close
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")
win = slice(s, e+1)
print(f"PROXY strata counts med small={np.median(n_small[win]):.0f} large={np.median(n_large[win]):.0f}; "
      f"style_on share={style_on[win].mean():.3f} gate share={above[win].mean():.3f} both={(above[win]&style_on[win]).mean():.3f}")
for y in range(2021, 2027):
    idx = [t for t in range(s, e+1) if days[t][:4] == str(y)]
    if idx:
        print(f"PROXY {y}: small={np.prod(1+small_ret[idx])-1:.3f} large={np.prod(1+large_ret[idx])-1:.3f} "
              f"style_on={style_on[idx].mean():.3f} gate={above[idx].mean():.3f}")
print(f"PROXY full: small_fin={np.prod(1+small_ret[win]):.3f} large_fin={np.prod(1+large_ret[win]):.3f} RS_end={RS[e]/RS[s]:.3f}")

OK = {"base": above, "A_gate+style": above & style_on, "B_style_only": style_on}

def run(okday, mask_=None, K=8, Hd=10, costs=(0.0025,0.005,0.01,0.015),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not okday[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1)
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntr[k] += 1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + P[t, i]/P[ent[j], i]-1)
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        if curve: curves.append(eq); expo.append(ex_daily)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), cagr=round(float(med**(1/o["yrs"])-1),3),
                mdd_med=round(float(np.median(md)),3), ntr=int(np.median(o["ntr"])))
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
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        ocur = np.median(other["curves"][:, :, ci], axis=0)
        _, b = weekly_series(ocur, other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4), t=round(float(t),2),
                p=round(float(p),4), mean_wk_strat=round(float(np.mean(a)),4), mean_wk_other=round(float(np.mean(b)),4))
def breakeven(o):
    cs = np.array([0.0025,0.005,0.01,0.015]); vals = np.array([np.median(o["fin"][:,i]) for i in range(4)])
    for i in range(3):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            return round(float(cs[i]+(1-vals[i])*(cs[i+1]-cs[i])/(vals[i+1]-vals[i])),4)
    return None

RES = {}
runs = {}
for name, ok in OK.items():
    o = run(ok, curve=True); runs[name] = o
    r = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01,0.015))}
    r["yearly_0.5%"] = yearly(o, 1)
    r["2021-23"] = summ(run(ok, end="2023-12-29"), 1)
    r["2024-26"] = summ(run(ok, start="2024-01-02"), 1)
    r["breakeven_cost_med_interp"] = breakeven(o)
    r["expo_mean"] = round(float(o["expo"].mean()),3)
    r["weekly_vs_bench"] = weekly_ttest(o, 1)
    RES[name] = r
    print(f"{name}: {r}", flush=True)
print(f"BENCH main-board EQW: {bench_stats()}")
print(f"BENCH 2021-23: {bench_stats(end='2023-12-29')}  2024-26: {bench_stats(start='2024-01-02')}")
for nm in ("A_gate+style","B_style_only"):
    print(f"WEEKLY-T {nm} vs base: {weekly_ttest(runs[nm],1,other=runs['base'])}")
# random control under A switch
rc = run(OK["A_gate+style"], mask_=elig, curve=True)
RC = {f"cost{c}": summ(rc, ci) for ci, c in enumerate((0.0025,0.005,0.01,0.015))}
print(f"RANDOM-CONTROL A-switch shape: {RC}")
print(f"WEEKLY-T A vs random-A: {weekly_ttest(runs['A_gate+style'],1,other=rc)}")
print(f"WEEKLY-T random-A vs bench: {weekly_ttest(rc,1)}")
RES["random_A"] = RC

# candidate forward-return diagnostic by style state (all candidates, entry t)
for seg, (a_, b_) in {"full":(s,e), "2021-23":(s, days.index("2023-12-29")), "2024-26":(days.index("2024-01-02"), e)}.items():
    for lab, cond in (("style_on", style_on), ("style_off", ~style_on)):
        fr = []
        for t in range(a_, b_):
            if not cond[t]: continue
            mm = mask[t-1] & traded[t] & ~luS[t] & elig[t]
            idx = np.where(mm)[0]
            if len(idx): fr.append(np.mean(P[min(t+10,e), idx]/P[t, idx]-1-0.005))
        fr = np.array(fr)
        print(f"CAND-FWD10 {seg} {lab}: days={len(fr)} mean_day_eqw={fr.mean():.4f} median={np.median(fr):.4f} win={np.mean(fr>0):.3f}")

# concentration for A (median curve)
o = runs["A_gate+style"]; cur = np.median(o["curves"][:,:,1], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
for mo in months:
    idx = np.where([x[:7]==mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = float(cur[idx[-1]])
tot = sum(lm.values()); top3 = sorted(lm.items(), key=lambda kv:-kv[1])[:3]
print(f"CONCENTRATION A: total_log={tot:.4f} top3={[(k,round(v,4)) for k,v in top3]} share={sum(v for _,v in top3)/tot:.4f} "
      f"without_top3={np.exp(tot-sum(v for _,v in top3)):.3f} worst3={[(k,round(v,4)) for k,v in sorted(lm.items(),key=lambda kv:kv[1])[:3]]}")

# rolling OOS: train 3y choose among base/A/B, test next year
print("ROLLING-OOS train3y->test1y (choose by train med 0.5%):")
chosen_fin = np.ones(30); fixed_fin = {k: np.ones(30) for k in OK}
for tr_s, tr_e, te_s, te_e in (("2021-01-04","2023-12-29","2024-01-02","2024-12-31"),
                               ("2022-01-04","2024-12-31","2025-01-02","2025-12-31"),
                               ("2023-01-03","2025-12-31","2026-01-05","2026-11-30")):
    train = {k: summ(run(ok, start=tr_s, end=tr_e),1) for k, ok in OK.items()}
    pick = max(train, key=lambda k: train[k]["med"])
    test = {k: run(ok, start=te_s, end=te_e) for k, ok in OK.items()}
    tsumm = {k: summ(v,1) for k, v in test.items()}
    chosen_fin *= test[pick]["fin"][:,1]
    for k in OK: fixed_fin[k] *= test[k]["fin"][:,1]
    print(f"ROLL train {tr_s}..{tr_e} meds={{ {', '.join(k+':'+str(v['med']) for k,v in train.items())} }} pick={pick} "
          f"test {te_s}..{te_e} {{ {', '.join(k+':'+str(v['med'])+'/p10 '+str(v['p10'])+'/ntr '+str(v['ntr']) for k,v in tsumm.items())} }} "
          f"bench={bench_stats(te_s,te_e)['fin']}")
print(f"ROLL cumulative test (per-seed product, median/p10): chosen={np.median(chosen_fin):.3f}/{np.percentile(chosen_fin,10):.3f} "
      + " ".join(f"fixed_{k}={np.median(v):.3f}/{np.percentile(v,10):.3f}" for k,v in fixed_fin.items()))
print("TRIALS: 2 predeclared cells (A,B; RS20>0 natural zero, no threshold/window scan) + base + random-A; rolling selection among 3 x 3 windows. Prior timing rules all failed (LESSONS) -> treat any gain as suspect.")
with open(f"{OUT}/results.json","w") as f: json.dump(RES, f, ensure_ascii=False, indent=1, default=str)
print("DONE")
