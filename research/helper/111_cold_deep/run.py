#!/usr/bin/env python3
"""HELPER_TODO #111 deep topic1: why cold-rebound D (62: 2.535x in-sample,
90: 2018-20 OOS 1.0315) collapsed out-of-sample; per-parameter drift.

Method / anti-contamination rules (pre-declared in this docstring):
- Base = 62 D+gate lag1 frozen: r20 pct>0.6, amt20 pct<=0.2, off60 pct<=0.2,
  EW>MA20 gate at entry, K=8, hold10, T signal -> T+1 close buy.
- One-at-a-time variants (22 distinct configs incl base) across 7 parameter
  families: amt pct / off60 pct / r20 pct / gate / hold / lag / K.
- Each variant judged on THREE eras: 2018-20 (was true OOS in #90; NOW seen,
  so any 'best on 2018-20' is in-sample for that window and is NOT adopted),
  2021-23, 2024-26, plus yearly empty-start 2018..2026 and rolling-OOS
  (train prior 3y yearly-median product, test next year, 2021..2026).
- Highest cell is recorded only, never adopted; no claim that tuning on
  2018-20 yields an OOS-valid version. A variant would only 'stabilise' if
  it is >1 with p10>1 in 2018-20 AND both later segments >1 AND its
  neighbours are flat -- and even then it needs post-2026-12 future data.
- Candidate-level forward-10d decomposition per era explains drift
  (edge per trade vs candidate supply vs gate share).
Data: 9y panel cache_full5_9y + bs_aligned_9y (same as #90). Caveats:
survivorship (panel built later, pre-2018 delisted absent, optimistic,
magnitude 未核实), 2018H1 nhist truncation, earnings filter not in (62).
Costs roundtrip; variants at 0.5%, base also 0.25/1% + breakeven per era.
30 seeds. Trial count printed at end; inherits ~15000 prior sets.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA 9y T={T} N={N} {days[0]}..{days[-1]}")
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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
GATES = {"none": np.ones(T, bool)}
for w in (10, 20, 60):
    GATES[f"MA{w}"] = lvl > pd.Series(lvl).rolling(w).mean().values
code6 = [x[-6:] for x in syms]
def widx(start, end):
    return days.index(next(x for x in days if x >= start)), max(i for i, x in enumerate(days) if x <= end)

def make_mask(r20_thr=0.6, amt_thr=0.2, off_thr=0.2):
    return elig & (r20p > r20_thr) & (amtp <= amt_thr) & (offp <= off_thr)
BASE_MASK = make_mask()

def cold_run(mask_, K=8, Hd=10, gate="MA20", lag=1, costs=(0.005,),
             start="2018-01-02", end="2020-12-31", nsim=30, curve=False, collect=False):
    s0, e0 = widx(start, end); above = GATES[gate]
    cands = {}
    for t in range(s0, e0):
        if not above[t]: continue
        st = t - lag
        if st < 0: continue
        idx = np.where(mask_[st] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                    hold[j] = -1
            if t < e0 and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + (P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, trades=trades,
               cand_days=len(cands),
               cand_per_day=float(np.mean([len(v) for v in cands.values()])) if cands else 0.0,
               gate_share=float(np.mean(above[s0:e0+1])))
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci=0):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 4), p10=round(float(np.percentile(f, 10)), 4),
                p90=round(float(np.percentile(f, 90)), 4),
                mdd=round(float(np.median(o["mdd"][:, ci])), 4),
                ntr=int(np.median(o["ntr"])), cand_day=round(o["cand_per_day"], 2),
                gate_share=round(o["gate_share"], 4))

ERAS = [("2018-20", "2018-01-02", "2020-12-31"), ("2021-23", "2021-01-04", "2023-12-29"),
        ("2024-26", "2024-01-02", "2026-11-30"), ("2021-26", "2021-01-04", "2026-11-30")]
# variant registry: name -> kwargs for cold_run (mask built separately)
VARIANTS = [("BASE", {})]
for v in (0.10, 0.15, 0.25, 0.30): VARIANTS.append((f"amt{v}", dict(amt_thr=v)))
for v in (0.10, 0.15, 0.25, 0.30): VARIANTS.append((f"off{v}", dict(off_thr=v)))
for v in (0.5, 0.7): VARIANTS.append((f"r20>{v}", dict(r20_thr=v)))
for g in ("none", "MA10", "MA60"): VARIANTS.append((f"gate_{g}", dict(gate=g)))
for h in (5, 15, 20): VARIANTS.append((f"hold{h}", dict(Hd=h)))
for lg in (0, 2): VARIANTS.append((f"lag{lg}", dict(lag=lg)))
for k in (3, 5, 12): VARIANTS.append((f"K{k}", dict(K=k)))
print(f"VARIANTS n={len(VARIANTS)} names={[n for n,_ in VARIANTS]}")

def run_variant(kw, start, end, costs=(0.005,), curve=False, collect=False):
    kw = dict(kw)
    mask_ = make_mask(kw.pop("r20_thr", 0.6), kw.pop("amt_thr", 0.2), kw.pop("off_thr", 0.2))
    return cold_run(mask_, start=start, end=end, costs=costs, curve=curve, collect=collect, **kw)

RES = {"variants": {}, "yearly": {}, "rolling": {}}
rows = []
for name, kw in VARIANTS:
    RES["variants"][name] = {}
    for era, st, en in ERAS:
        o = run_variant(kw, st, en)
        s = summ(o); RES["variants"][name][era] = s
        print(f"VAR {name} {era}: med={s['med']} p10={s['p10']} p90={s['p90']} mdd={s['mdd']} ntr={s['ntr']} cand_day={s['cand_day']} gate={s['gate_share']}", flush=True)
    rows.append(dict(variant=name, **{f"{e}_med": RES["variants"][name][e]["med"] for e,_,_ in ERAS},
                     **{f"{e}_p10": RES["variants"][name][e]["p10"] for e,_,_ in ERAS},
                     **{f"{e}_mdd": RES["variants"][name][e]["mdd"] for e,_,_ in ERAS},
                     ntr_1820=RES["variants"][name]["2018-20"]["ntr"]))

# yearly empty-start for every variant (rolling-OOS input + drift path)
YEARS = list(range(2018, 2027))
for name, kw in VARIANTS:
    RES["yearly"][name] = {}
    for y in YEARS:
        o = run_variant(kw, f"{y}-01-01", f"{y}-12-31")
        RES["yearly"][name][str(y)] = summ(o)
    print(f"YEARLY {name}: " + " ".join(f"{y}={RES['yearly'][name][str(y)]['med']}" for y in YEARS), flush=True)

# rolling OOS: train prior 3y (product of yearly medians), test next year
print("ROLLING train=prior3y product of yearly medians, test=next year empty-start")
roll_sel, roll_fix = 1.0, 1.0
for ty in range(2021, 2027):
    train = [str(ty-3), str(ty-2), str(ty-1)]
    scores = {n: float(np.prod([RES["yearly"][n][t]["med"] for t in train])) for n,_ in VARIANTS}
    best = max(scores, key=scores.get)
    test_med = RES["yearly"][best][str(ty)]["med"]; base_med = RES["yearly"]["BASE"][str(ty)]["med"]
    roll_sel *= test_med; roll_fix *= base_med
    RES["rolling"][str(ty)] = dict(train=train, selected=best, train_score=round(scores[best], 4),
                                   base_train_score=round(scores["BASE"], 4),
                                   test_med=test_med, base_test_med=base_med)
    print(f"ROLLING test{ty} train{train} selected={best} train_score={scores[best]:.4f} base_train={scores['BASE']:.4f} test={test_med} base_test={base_med}")
print(f"ROLLING cumulative 2021-26 selected={roll_sel:.4f} fixed_BASE={roll_fix:.4f}")
RES["rolling"]["cum_selected"] = round(roll_sel, 4); RES["rolling"]["cum_fixed_base"] = round(roll_fix, 4)

# base detail: 3 costs + breakeven per era + weekly t + random + concentration
def bench(start, end):
    s0, e0 = widx(start, end); lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]), 4), mdd=round(float((lv/pk-1).min()), 4), s=s0, e=e0)
def weekly(vals, s0, e0):
    dd = days[s0:e0+1]; lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
    for i, ds in enumerate(dd[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
    return wk
def ew_weekly(s0, e0):
    wk = {}; dd = days[s0:e0+1]
    for i, ds in enumerate(dd[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+mret[s0+1+i]
    return wk
def tdiff(A, B):
    ks = sorted(set(A) & set(B)); diff = np.array([A[k]-B[k] for k in ks])
    t, p = stats.ttest_1samp(diff, 0)
    return dict(n_weeks=len(ks), mean_wk=round(float(diff.mean()), 5), t=round(float(t), 3), p=round(float(p), 4))
grid = tuple(round(0.001*i, 4) for i in range(0, 41))
def be_from(vals):
    for i in range(len(grid)-1):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(1-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])), 4)
    return None
RES["base_detail"] = {}
for era, st, en in ERAS:
    o = run_variant({}, st, en, costs=(0.0025, 0.005, 0.01), curve=True, collect=True)
    rnd = cold_run(elig, start=st, end=en, curve=True)
    og = run_variant({}, st, en, costs=grid)
    vals = np.array([np.median(og["fin"][:, ci]) for ci in range(len(grid))])
    tr = pd.DataFrame(o["trades"])
    A = weekly(np.median(o["curves"][:, :, 1], axis=0), o["s"], o["e"])
    rec = dict(costs={str(c): summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))},
               bench=bench(st, en), breakeven=be_from(vals),
               random_med005=round(float(np.median(rnd["fin"][:, 0])), 4),
               wt_vs_ew=tdiff(A, ew_weekly(o["s"], o["e"])),
               wt_vs_random=tdiff(A, weekly(np.median(rnd["curves"][:, :, 0], axis=0), rnd["s"], rnd["e"])),
               trade_mean_net005=round(float((tr.r-0.005).mean()), 5),
               trade_win_net005=round(float(((tr.r-0.005) > 0).mean()), 4),
               ntr_med=int(np.median(o["ntr"])))
    RES["base_detail"][era] = rec
    print(f"BASE_DETAIL {era}: costs={ {c: rec['costs'][c]['med'] for c in rec['costs']} } bench={rec['bench']['fin']} be={rec['breakeven']} "
          f"random={rec['random_med005']} wt_ew={rec['wt_vs_ew']} wt_rand={rec['wt_vs_random']} mean_net={rec['trade_mean_net005']} win={rec['trade_win_net005']} ntr={rec['ntr_med']}")
    if era in ("2018-20", "2021-26"):
        tt = tr[tr.seed == 0].copy()
        tt["entry_day"] = [days[t] for t in tt.ent]; tt["exit_day"] = [days[t] for t in tt.ex]
        tt["code"] = [code6[i] for i in tt.i]; tt["era"] = era
        tt[["era","entry_day","exit_day","code","r"]].to_csv(f"{OUT}/trades_base_{era}.csv", index=False)
        print(f"TRADES {era} seed0 n={len(tt)} best10={tt.nlargest(10,'r')[['entry_day','code','r']].values.tolist()}")
        print(f"TRADES {era} worst10={tt.nsmallest(10,'r')[['entry_day','code','r']].values.tolist()}")
    # concentration (median curve, 0.5%)
    cur = np.median(o["curves"][:, :, 1], axis=0); dd = days[o["s"]:o["e"]+1]
    lm = {}; prev = 1.0
    for mo in sorted(set(x[:7] for x in dd)):
        idx = [i for i, x in enumerate(dd) if x[:7] == mo]
        lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONC {era}: total_log={tot:.4f} top3={[(a, round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot if tot else float('nan'):.4f} "
          f"pos_months={sum(1 for v in lm.values() if v>0)}/{len(lm)} worst={min(lm.items(), key=lambda kv: kv[1])}")
    RES["base_detail"][era]["conc_top3_share"] = round(float(sum(b for _,b in top3)/tot), 4) if tot else None

# candidate-level fwd10 decomposition per era (drift mechanism)
# entry t (gate on), signal t-1 mask, fwd = P[t+10]/P[t]-1-0.005, candidate-day pooled
print("CAND_FWD10 pooled candidate-days, gate on, lag1, net 0.5%")
fwd = np.full_like(C, np.nan); fwd[:-10] = P[10:]/P[:-10]-1-0.005
for name, kw in VARIANTS:
    kw2 = dict(kw); gate = kw2.pop("gate", "MA20"); kw2.pop("Hd", None); kw2.pop("K", None); kw2.pop("lag", None)
    mask_ = make_mask(kw2.pop("r20_thr", 0.6), kw2.pop("amt_thr", 0.2), kw2.pop("off_thr", 0.2))
    line = []
    for era, st, en in ERAS[:3]:
        s0, e0 = widx(st, en); vals = []; ndays = 0; ncand = []
        for t in range(s0, e0-10):
            if not GATES[gate][t]: continue
            idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx):
                v = fwd[t, idx]; v = v[np.isfinite(v)]
                if len(v): vals.append(v); ndays += 1; ncand.append(len(idx))
        allv = np.concatenate(vals) if vals else np.array([])
        daymean = float(np.mean([v.mean() for v in vals])) if vals else float('nan')
        line.append(f"{era}: n_cand={len(allv)} days={ndays} cand_day={np.mean(ncand) if ncand else 0:.2f} "
                    f"pooled_mean={allv.mean() if len(allv) else float('nan'):.5f} daymean={daymean:.5f} win={(allv>0).mean() if len(allv) else float('nan'):.4f}")
    print(f"CAND {name}: " + " | ".join(line))

# drift summary: best cell per era (record only), stability screen
for era,_,_ in ERAS:
    ranked = sorted(VARIANTS, key=lambda nk: -RES["variants"][nk[0]][era]["med"])
    print(f"BEST_CELL_RECORD_ONLY {era}: " + ", ".join(f"{n}={RES['variants'][n][era]['med']}" for n,_ in ranked[:5])
          + f" | BASE rank={ [n for n,_ in ranked].index('BASE')+1 }/{len(ranked)}")
stable = [n for n,_ in VARIANTS
          if RES["variants"][n]["2018-20"]["med"] > 1 and RES["variants"][n]["2018-20"]["p10"] > 1
          and RES["variants"][n]["2021-23"]["med"] > 1 and RES["variants"][n]["2024-26"]["med"] > 1]
print(f"STABILITY_SCREEN med>1 all eras AND 2018-20 p10>1: {stable} (screen only; picking from it = tuning on seen 2018-20, NOT adopted)")
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv", index=False)
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
ntrials = len(VARIANTS)*len(ERAS) + len(VARIANTS)*len(YEARS)
print(f"TRIALS this item: {len(VARIANTS)} configs x {len(ERAS)} eras + {len(VARIANTS)}x{len(YEARS)} yearly = {ntrials} sims (30 seeds each) "
      f"+ base cost/breakeven grids; inherits ~15000 prior sets; NO variant adopted from 2018-20 ranking")
print("DONE")
