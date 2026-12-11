#!/usr/bin/env python3
"""29: rebalance frequency (HELPER_TODO item 29) on cold-pool D+gate lag1 (62 final).
Definitions fixed before running: K=8 slots 1/8 each.
 A open-cadence: new entries only every F trading days ((t-start-phase)%F==0), hold Hd;
   main row Hd=10, F=1 == 62 baseline (must reproduce 0.5% med 2.535/p10 2.185/mdd -0.216).
 B full-rebalance diagonal Hd=F: sync cohort, whole book turns over every F days.
 Factorial F{1,2,3,5,10} x Hd{2,3,5,10,15} (+F1Hd1) separates cadence / holding / cost drag.
 Costs flat round-trip per trade (0/0.25/0.5/1% in one pass); T signal, T+1 close buy
 (T+1-executable per AGENTS), sealed limit-up excluded, limit-down/suspension exit deferred.
 Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz + meta.csv.
 Window 2021-01-04..2026-11-30, seeds 0..29. Engine reused from 28-deep run.py.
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

def run(mask_=None, K=8, B=0, Hd=10, lag=1, gate=True, costs=(0.0,0.0025,0.005,0.01), F=1, phase=0,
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
            if t < e0 and cands[t] is not None and (t-s0-phase) % F == 0:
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
WIN_S, WIN_E = s, e
BENCH = bench_stats(); print(f"BENCH main-board EQW: {BENCH}")
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}")
RES["bench"]=BENCH
COSTS=(0.0,0.0025,0.005,0.01); CI={c:i for i,c in enumerate(COSTS)}
TRIALS={"factorial_FxHd":0,"phase":0,"random":0,"breakeven":0,"capacity":0,"wf_train":0,"variants":0}
def rec_full(o, early=None, late=None):
    r=dict(costs={f"cost{c}":summ(o,CI[c]) for c in COSTS}, yearly=yearly(o,2),
           weekly_t_vs_bench=weekly_t(o,ci=2), concentration=concentration(o,2),
           avg_expo=round(float(np.median(o["expo"],axis=0).mean()),3))
    if early is not None: r["seg_2021_23"]=summ(early,2); r["seg_2024_26"]=summ(late,2)
    tr=pd.DataFrame(o["trades"]) if o["trades"] else pd.DataFrame()
    if len(tr):
        r["trade"]=dict(n_pooled=int(len(tr)), n_per_sim_med=int(np.median(o["ntr"])),
            trades_per_year=round(float(np.median(o["ntr"])/o["yrs"]),1),
            slot_turnover_per_year=round(float(np.median(o["ntr"])/o["yrs"]/8),2),
            mean_gross=round(float(tr["r"].mean()),4), mean_net05=round(float((tr["r"]-0.005).mean()),4),
            median_net05=round(float((tr["r"]-0.005).median()),4),
            win_net05=round(float(((tr["r"]-0.005)>0).mean()),3),
            avg_hold_days=round(float((tr["ex"]-tr["ent"]).mean()),2),
            amt_en_med=float(tr["amt_en"].median()))
    return r

# ---- factorial F x Hd, K=8 ----
FS=(1,2,3,5,10); HDS=(2,3,5,10,15); fact={}
for F in FS:
  for Hd in HDS:
    o=run(K=8,F=F,Hd=Hd,curve=True,collect=2); TRIALS["factorial_FxHd"]+=1
    r=rec_full(o); fact[(F,Hd)]=(o,r)
    print(f"FACT F={F} Hd={Hd}: gross={r['costs']['cost0.0']['med']} 0.25%={r['costs']['cost0.0025']['med']} 0.5%={r['costs']['cost0.005']} 1%={r['costs']['cost0.01']['med']} expo={r['avg_expo']} trade={r.get('trade')} weekly_t={r['weekly_t_vs_bench']}",flush=True)
RES["factorial"]={f"F{F}_Hd{Hd}":fact[(F,Hd)][1] for F,Hd in fact}
base=fact[(1,10)][1]["costs"]["cost0.005"]
assert abs(base["med"]-2.535)<0.002, base
print("BASELINE-CHECK F1 Hd10 0.5% =",base,"(62: 2.535/2.185/-0.216)")

# segments for main A row (Hd10) + diagonal full-rebalance (Hd=F, F>=2; F=1 Hd1 extra)
main={}
for F in FS:
    early=run(K=8,F=F,Hd=10,end="2023-12-29"); late=run(K=8,F=F,Hd=10,start="2024-01-02")
    main[F]=dict(seg_2021_23=summ(early,2),seg_2024_26=summ(late,2))
    print(f"MAIN-A F={F} Hd10 seg21-23={main[F]['seg_2021_23']} seg24-26={main[F]['seg_2024_26']} yearly={fact[(F,10)][1]['yearly']} conc={fact[(F,10)][1]['concentration']}",flush=True)
RES["mainA_segments"]= {str(k):v for k,v in main.items()}
diag={}
for F in FS:
    Hd=max(F,1)
    if F==1:
        o=run(K=8,F=1,Hd=1,curve=True,collect=2); TRIALS["factorial_FxHd"]+=1; r=rec_full(o)
    else:
        o,r=fact[(F,F)] if F in HDS else (None,None)
    early=run(K=8,F=F,Hd=Hd,end="2023-12-29"); late=run(K=8,F=F,Hd=Hd,start="2024-01-02")
    diag[F]=dict(Hd=Hd,costs=r["costs"],seg_2021_23=summ(early,2),seg_2024_26=summ(late,2),trade=r.get("trade"),expo=r["avg_expo"])
    print(f"DIAG full-rebal F={F} Hd={Hd}: 0.5%={r['costs']['cost0.005']} 1%={r['costs']['cost0.01']['med']} seg={diag[F]['seg_2021_23']['med']}/{diag[F]['seg_2024_26']['med']} trade={r.get('trade')}",flush=True)
RES["diag_full_rebalance"]={str(k):v for k,v in diag.items()}

# ---- phase sensitivity: offsets for F=5,10 (Hd10 and diag) ----
phase={}
for F,Hd in ((5,10),(10,10),(5,5),(10,10),(3,10)):
    vals=[]
    for ph in range(F):
        if ph==0: med=fact[(F,Hd)][1]["costs"]["cost0.005"]["med"]; p10=fact[(F,Hd)][1]["costs"]["cost0.005"]["p10"]
        else:
            o=run(K=8,F=F,Hd=Hd,phase=ph); TRIALS["phase"]+=1; s=summ(o,2); med,p10=s["med"],s["p10"]
        vals.append((ph,med,p10))
    phase[f"F{F}_Hd{Hd}"]=vals
    print(f"PHASE F={F} Hd={Hd}: {vals} med_range={min(v[1] for v in vals)}..{max(v[1] for v in vals)}",flush=True)
RES["phase"]=phase

# ---- random controls same shape ----
for F,Hd in ((1,10),(5,10),(10,10),(5,5)):
    rc=run(mask_=elig,K=8,F=F,Hd=Hd,curve=True); TRIALS["random"]+=1
    rec=dict(cost05=summ(rc,2),weekly_t_strat_vs_random=weekly_t(fact[(F,Hd)][0],other=rc,ci=2),weekly_t_random_vs_bench=weekly_t(rc,ci=2))
    RES.setdefault("random",{})[f"F{F}_Hd{Hd}"]=rec; print(f"RANDOM F={F} Hd={Hd}: {rec}",flush=True)

# ---- breakeven main A ----
grid=tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(o,target=1.0,stat="med"):
    vals=np.array([float(np.median(o["fin"][:,i])) if stat=="med" else float(np.percentile(o["fin"][:,i],10)) for i in range(len(grid))]); cs=np.array(grid)
    for i in range(len(cs)-1):
        if (vals[i]-target)*(vals[i+1]-target)<=0 and vals[i]!=vals[i+1]:
            return round(float(cs[i]+(target-vals[i])*(cs[i+1]-cs[i])/(vals[i+1]-vals[i])),4)
    return None
be={}
for F in FS:
    o=run(K=8,F=F,Hd=10,costs=grid); TRIALS["breakeven"]+=1
    be[str(F)]=dict(med_eq1=breakeven(o,1.0),p10_eq1=breakeven(o,1.0,"p10"),med_eq_bench=breakeven(o,BENCH["fin"]))
    print(f"BREAKEVEN F={F} Hd10: {be[str(F)]} bench={BENCH['fin']}",flush=True)
RES["breakeven_mainA"]=be

# ---- capacity main F=1,5,10 ----
cap={}
for F in (1,5,10):
    cap[str(F)]={}
    for acct in (100_000,500_000,2_000_000):
        o=run(K=8,F=F,Hd=10,costs=(0.005,),capacity_cny=acct,collect=2); TRIALS["capacity"]+=1
        t_=pd.DataFrame(o["trades"])
        cap[str(F)][str(acct)]=dict(**summ(o,0),bind_share=round(float((t_["f"]<0.999).mean()),4),mean_f=round(float(t_["f"].mean()),4))
        print(f"CAPACITY F={F} acct={acct}: {cap[str(F)][str(acct)]}",flush=True)
RES["capacity"]=cap

# ---- variants on F=5 (gate/lag/drop-best) vs baseline known from 28 ----
tr=pd.DataFrame(fact[(5,10)][0]["trades"]); thr=float(tr["r"].quantile(0.95)); VAR={}
for tag,kw in (("no_gate",dict(gate=False)),("lag0",dict(lag=0)),("drop_best5pct_zero",dict(r_zero_above=thr))):
    o=run(K=8,F=5,Hd=10,**kw); TRIALS["variants"]+=1; VAR[tag]=summ(o,2)
    print(f"VAR F5_{tag}: {VAR[tag]} thr95={thr:.4f}",flush=True)
RES["variants_F5"]=VAR

# ---- rolling OOS choose F (Hd10) ----
WF={}
for y in (2024,2025,2026):
    tr_kw=dict(start=f"{y-3}-01-01",end=f"{y-1}-12-31"); te_kw=dict(start=f"{y}-01-01",end="2026-11-30" if y==2026 else f"{y}-12-31")
    sc=[]
    for F in FS:
        o=run(K=8,F=F,Hd=10,**tr_kw); TRIALS["wf_train"]+=1; sc.append((float(np.median(o["fin"][:,2])),F))
    sc.sort(reverse=True); ch=sc[0][1]
    rec=dict(train=f"{y-3}..{y-1}",train_meds={str(F):round(v,3) for v,F in sc},chosen_F=ch,
        chosen_test=summ(run(K=8,F=ch,Hd=10,**te_kw),2),fixed_F1_test=summ(run(K=8,F=1,Hd=10,**te_kw),2),
        fixed_F5_test=summ(run(K=8,F=5,Hd=10,**te_kw),2),fixed_F10_test=summ(run(K=8,F=10,Hd=10,**te_kw),2))
    WF[y]=rec; print(f"WF3 {y}: {rec}",flush=True)
for key in ("chosen_test","fixed_F1_test","fixed_F5_test","fixed_F10_test"):
    print(f"WF3 cumulative 2024-26 {key}: {float(np.prod([WF[y][key]['med'] for y in WF])):.3f}",flush=True)
RES["wf3_choose_F"]={str(k):v for k,v in WF.items()}

# ---- regimes F1 vs F5 vs F10 ----
def regimes(tag,o):
    months,mr,bm=monthly(o,2)
    groups={"bench>+2%":[m for m in months if bm[m]>0.02],"bench_-2..+2%":[m for m in months if -0.02<=bm[m]<=0.02],"bench<-2%":[m for m in months if bm[m]<-0.02]}
    gs={m:float(np.mean([above[t] for t in range(WIN_S,WIN_E+1) if days[t][:7]==m])) for m in months}; med=np.median(list(gs.values()))
    groups["gate_mostly_above"]=[m for m in months if gs[m]>=med]; groups["gate_mostly_below"]=[m for m in months if gs[m]<med]
    out={}
    for g,mos in groups.items():
        sm=np.array([mr[m] for m in mos]); bv=np.array([bm[m] for m in mos])
        out[g]=dict(n=len(mos),strat_mean=round(float(sm.mean()),4),bench_mean=round(float(bv.mean()),4),excess=round(float((sm-bv).mean()),4),pos_share=round(float((sm>0).mean()),3),beat_share=round(float((sm>bv).mean()),3),worst_mo=round(float(sm.min()),4))
        print(f"REGIME {tag} {g}: {out[g]}",flush=True)
    return out
RES["regimes"]={f"F{F}":regimes(f"F{F}",fact[(F,10)][0]) for F in (1,5,10)}
for F in FS:
    cur=np.median(fact[(F,10)][0]["curves"][:,:,2],axis=0); pk=np.maximum.accumulate(cur)
    under=cur<pk-1e-12; longest=cl=0
    for u in under: cl=cl+1 if u else 0; longest=max(longest,cl)
    print(f"RISK F={F} Hd10: median-curve mdd {float((cur/pk-1).min()):.4f} longest_underwater {longest}d",flush=True)

# ---- trades seed0 F1/F5/F10 + best/worst ----
for F in (1,5,10):
    tr=pd.DataFrame([t for t in fact[(F,10)][0]["trades"] if t["seed"]==0]); rows=[]
    for r_ in tr.itertuples():
        en,ex,i=int(r_.ent),int(r_.ex),int(r_.i)
        rows.append(dict(sym=syms[i],name=name_of.get(syms[i],"未核实"),entry=days[en],exit=days[ex],hold=ex-en,
            r_gross=round(float(r_.r),4),r_net05=round(float(r_.r-0.005),4),
            bench_hold=round(float(np.prod(1+mret[en+1:ex+1])-1),4),
            amt_en_cny=float(r_.amt_en) if np.isfinite(r_.amt_en) else None,
            n_limitdown_hold=int(dnS[en+1:ex+1,i].sum()) if ex>en else 0,
            became_ST=bool(ISST[en+1:ex+1,i].any()) if ex>en else False,deferred=bool((ex-en)>10)))
    df0=pd.DataFrame(rows).sort_values("entry"); df0.to_csv(f"{OUT}/trades_F{F}_Hd10_seed0.csv",index=False)
    print(f"TRADES F={F} seed0 n={len(df0)} mean_net {df0['r_net05'].mean():.4f} win {(df0['r_net05']>0).mean():.3f}",flush=True)
    print(f"BEST10 F={F}:\n"+df0.nlargest(10,"r_net05").to_string(index=False),flush=True)
    print(f"WORST10 F={F}:\n"+df0.nsmallest(10,"r_net05").to_string(index=False),flush=True)
    los=df0[df0["r_net05"]<0]
    print(f"LOSS-DIAG F={F}: n_loss {len(los)} became_ST {int(los['became_ST'].sum())} deferred {int(los['deferred'].sum())} with_limitdown {int((los['n_limitdown_hold']>0).sum())} bench_also_down {int((los['bench_hold']<0).sum())}",flush=True)

pd.DataFrame([dict(F=F,Hd=Hd,gross_med=fact[(F,Hd)][1]["costs"]["cost0.0"]["med"],
  c025_med=fact[(F,Hd)][1]["costs"]["cost0.0025"]["med"],c05_med=fact[(F,Hd)][1]["costs"]["cost0.005"]["med"],
  c05_p10=fact[(F,Hd)][1]["costs"]["cost0.005"]["p10"],c05_p90=fact[(F,Hd)][1]["costs"]["cost0.005"]["p90"],
  c10_med=fact[(F,Hd)][1]["costs"]["cost0.01"]["med"],mdd_med=fact[(F,Hd)][1]["costs"]["cost0.005"]["mdd_med"],
  expo=fact[(F,Hd)][1]["avg_expo"],weekly_t=fact[(F,Hd)][1]["weekly_t_vs_bench"]["t"],
  trades_per_year=fact[(F,Hd)][1]["trade"]["trades_per_year"],mean_net05=fact[(F,Hd)][1]["trade"]["mean_net05"])
  for F,Hd in fact]).to_csv(f"{OUT}/scan_factorial.csv",index=False)
print(f"TRIALS this run: {TRIALS} total={sum(TRIALS.values())}; inherited rule from prior ~15000-set search; segment/phase0 reruns of same config not double-counted")
RES["meta"]=dict(window="2021-01-04..2026-11-30",seeds="0..29",K=8,
 rule="cold D+gate lag1 thr 0.4/0.2/0.2 (r20p>0.6,amtp<=0.2,offp<=0.2), gate bench>20dMA on entry day, T signal T+1 close buy, sealed limit-up excluded, limit-down/suspension exit deferred",
 defA="open-cadence: new entries only on (t-start-phase)%F==0, hold Hd fixed; main Hd=10, F=1 is 62 baseline",
 defB="full-rebalance diagonal Hd=F (sync cohort, all slots same entry day)",
 costs="flat round-trip per trade on slot capital; gross also run for cost-drag",
 trials=TRIALS)
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("SAVED results.json + scan_factorial.csv + trades_F1/F5/F10_Hd10_seed0.csv")
