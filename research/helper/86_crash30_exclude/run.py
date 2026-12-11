#!/usr/bin/env python3
"""HELPER_TODO #86 Crash-30% event pre-features as exclusion (排雷), mirror of 10d+50%.

Pre-declared (fixed before running):
 Event (primary, mirrors K1 point-to-point): signal day t, elig cell,
  CRASH30 = Cf[t+10]/Cf[t]-1 <= -0.30 (coarse-adjusted close, forward-filled).
  Signals 2021-01-04..2026-11-30 minus last 10d so outcome <=2026-11-30.
 Sensitivities: path-min close in t+1..t+10 <=-30%; thresholds -25%/-35%;
  Friday-only signals; +50% mirror on same elig cells.
 Universe/elig/cold mask/engine copied from helper-74 (62-deep D+gate lag1):
  main board, traded, nhist>=120, Cf>=3, real PIT non-ST, no |ret|>25% prior 61d,
  amt20>0, r20/off60 finite. Cold D: r20pct>0.6 & amt20pct<=0.2 & off60pct<=0.2.
  BASE must reproduce 2.5349 @0.5% (K=8, hold10, lag1 T+1 close buy, MA20 gate,
  30 seeds, limit-up entry excluded, limit-down exit deferred).
 Features (all <=t, cross-sectional pct among elig that day; AUC on pct):
  r5 r10 r20 r60, off60, off250, rp60, distMA20, vol20, amp20, amt20pct,
  amt_surge(amt5/amt60), turn20, lu20, dn20, consec_down, logprice.
  Binary: lu20>=1, dn20>=1, cold-mask membership.
 Exclusion arms (pre-declared, mechanism-based, NOT picked by AUC):
  EX_R20HI  drop cold cands with r20pct>=0.8 (recent run-up -> give-back)
  EX_R20LO  drop r20pct<=0.2 (already crashed -> falling knife) [opposite sign]
  EX_VOLHI  drop vol20pct>=0.8
  EX_SURGE  drop amt_surge pct>=0.8
  EX_OFFHI  drop off60pct>=0.8 (near 60d high)
  EX_COMP80 drop mean pct(r20,vol20,surge,off60)>=0.80
  EX_COMP70 same >=0.70 (sensitivity +-1档)
 Mechanism: -30%/10d needs either crowded run-up unwinding (profit-taking /
  leverage unwind, money to early holders) or fundamental blow-up in neglected
  names (no bid). Cold pool already selects deep-drawdown low-amount names, so
  run-up-type exclusion may remove its rebound winners instead -- that tension
  is the test. Failure regime: systemic liquidity crisis (all features crash
  together, exclusion cannot dodge beta) and V-rebound months.
 Rolling OOS: test 2024/2025/2026, train prior 3y AUCs pick best single feature
  (direction by AUC sign, drop risk quintile), standalone-year portfolio vs BASE;
  fixed COMP80 also reported per year. Highest in-sample cell NOT adopted.
Costs roundtrip 0.25/0.5/1%. Data cache_full5_v2 + bs_aligned_v2 + turn_aligned_v2.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(tn["days"]) == days and list(tn["syms"]) == syms
TURN = tn["turn"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]} turn_finite={np.isfinite(TURN).mean():.4f}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code6 = [s[-6:] for s in syms]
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
def ret_n(n):
    x = np.full_like(C, np.nan); x[n:] = Cf[n:]/Cf[:-n]-1; return x
r5, r10, r20, r60 = ret_n(5), ret_n(10), ret_n(20), ret_n(60)
def roll_ext(x, w, fn):
    df = pd.DataFrame(x)
    r = df.rolling(w, min_periods=w)
    return (r.max() if fn is np.nanmax else r.min()).values
hi60 = roll_ext(Hf, 60, np.nanmax); lo60 = roll_ext(Lf, 60, np.nanmin)
hi250 = roll_ext(Hf, 250, np.nanmax)
off60 = Cf/hi60-1; off250 = Cf/hi250-1
rp60 = (Cf-lo60)/np.maximum(hi60-lo60, 1e-9)
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full(x.shape, np.nan, dtype=np.float32)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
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
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
se = e - 10
print(f"WINDOW signals {days[s]}..{days[se]} outcome_to {days[se+10]} elig_cells={int(elig[s:se+1].sum())} cold_cells={int(mask[s:se+1].sum())}")

# ---------- features (<=t only) ----------
ma20 = rsum(Cf, 20)/20
vol20 = np.full_like(C, np.nan)
mu = rsum(Rc, 20)/20; vol20[19:] = np.sqrt(np.maximum(rsum(Rc**2, 20)[19:]/20 - mu[19:]**2, 0))
amp20 = rsum(np.where(traded, (Hf-Lf)/np.maximum(Cf, 1e-9), 0.0), 20)/20
amt5 = rsum(AMT, 5)/5; amt60 = rsum(AMT, 60)/60
surge = amt5/np.maximum(amt60, 1e-9)
turn20 = rsum(np.nan_to_num(TURN), 20)/20
lu20 = rsum(luS.astype(float), 20); dn20 = rsum(dnS.astype(float), 20)
consec = np.zeros((T, N))
for t in range(1, T): consec[t] = np.where(R[t] < 0, consec[t-1]+1, 0)
FEAT = {"r5": r5, "r10": r10, "r20": r20, "r60": r60, "off60": off60, "off250": off250,
        "rp60": rp60, "distMA20": Cf/ma20-1, "vol20": vol20, "amp20": amp20,
        "amt20": amt20, "amt_surge": surge, "turn20": turn20, "lu20": lu20,
        "dn20": dn20, "consec_down": consec, "logprice": np.log(np.maximum(Cf, 1e-9))}
FP = {}
for k in list(FEAT):
    FP[k] = pct(FEAT.pop(k), elig)
del r5, r10, r60, off250, rp60, ma20, vol20, amp20, amt5, amt60, surge, turn20, consec
del O, H, L, V, C, AMT_BS, TURN, Hf, Lf, hi60, lo60, hi250
print(f"FEATURES {list(FP)} pct_coverage_elig=" +
      str({k: round(float(np.isfinite(FP[k][s:se+1][elig[s:se+1]]).mean()),4) for k in FP}))

# ---------- event ----------
fut10 = np.full_like(Cf, np.nan); fut10[:-10] = Cf[10:]/Cf[:-10]-1
pathmin = np.full_like(Cf, np.nan)
mn = pd.DataFrame(Cf).rolling(10, min_periods=10).min().values  # mn[t]=min Cf[t-9..t]
pathmin[:-10] = mn[10:]/Cf[:-10]-1  # min Cf[t+1..t+10]/Cf[t]-1
del mn
crash = fut10 <= -0.30
def rate(sel, ev=crash):
    n = int(sel.sum()); k = int((sel & ev).sum())
    return dict(n=n, k=k, rate=round(k/n, 6) if n else None)
base_sel = elig.copy(); base_sel[:s] = False; base_sel[se+1:] = False
print(f"EVENT primary CRASH30 elig: {rate(base_sel)}")
print(f"EVENT pathmin<=-30%: {rate(base_sel, pathmin <= -0.30)}  thr-25%: {rate(base_sel, fut10 <= -0.25)}  thr-35%: {rate(base_sel, fut10 <= -0.35)}  mirror+50%: {rate(base_sel, fut10 >= 0.50)}")
fri = np.array([dt.date.fromisoformat(x).weekday() == 4 for x in days])
print(f"EVENT Friday-only: {rate(base_sel & fri[:, None])}  cold-mask cells: {rate(base_sel & mask)}  non-cold elig: {rate(base_sel & ~mask)}")
for y in range(2021, 2027):
    tt = np.array([x[:4] == str(y) for x in days])
    print(f"EVENT year {y}: elig {rate(base_sel & tt[:,None])} cold {rate(base_sel & mask & tt[:,None])}")
for lab, tt in (("2021-23", np.array([x[:4] in ('2021','2022','2023') for x in days])),
                ("2024-26", np.array([x[:4] in ('2024','2025','2026') for x in days]))):
    print(f"EVENT seg {lab}: elig {rate(base_sel & tt[:,None])} cold {rate(base_sel & mask & tt[:,None])}")
print(f"EVENT regime bench_aboveMA20: {rate(base_sel & above[:,None])} below: {rate(base_sel & ~above[:,None])} "
      f"cold_above: {rate(base_sel & mask & above[:,None])} cold_below: {rate(base_sel & mask & ~above[:,None])}")

def auc(score, y):
    ok = np.isfinite(score)
    sc, yy = score[ok], y[ok]
    n1 = int(yy.sum()); n0 = len(yy)-n1
    if n1 == 0 or n0 == 0: return None
    rk = stats.rankdata(sc)
    return round(float((rk[yy].sum() - n1*(n1+1)/2)/(n1*n0)), 4)
y_all = crash[s:se+1][elig[s:se+1]]
cold_all = mask[s:se+1][elig[s:se+1]]
print("AUC table (score=cross-sectional pct among elig; AUC>0.5: higher feature -> more crash; quintile crash rates Q1..Q5; cold-cell AUC/rate Q5 vs Q1)")
AUC = {}
for k in FP:
    sc = FP[k][s:se+1][elig[s:se+1]]
    a = auc(sc, y_all)
    qs = []
    for lo, hi in ((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1.01)):
        sel = (sc >= lo) & (sc < hi)
        qs.append(round(float(y_all[sel].mean()),5) if sel.sum() else None)
    a_cold = auc(sc[cold_all], y_all[cold_all])
    q1c = y_all[cold_all & (sc < .2)]; q5c = y_all[cold_all & (sc >= .8)]
    AUC[k] = dict(auc=a, quintiles=qs, auc_cold=a_cold,
                  cold_q1_rate=round(float(q1c.mean()),5) if len(q1c) else None, cold_q1_n=int(len(q1c)),
                  cold_q5_rate=round(float(q5c.mean()),5) if len(q5c) else None, cold_q5_n=int(len(q5c)))
    print(f"AUC {k}: auc={a} quintiles={qs} auc_cold={a_cold} cold_Q1={AUC[k]['cold_q1_rate']}(n={len(q1c)}) cold_Q5={AUC[k]['cold_q5_rate']}(n={len(q5c)})")
for lab, b in (("lu20>=1", lu20 >= 1), ("dn20>=1", dn20 >= 1), ("cold_mask", mask)):
    bb = b[s:se+1][elig[s:se+1]]
    print(f"BINARY {lab}: share={bb.mean():.4f} crash_in={y_all[bb].mean():.5f} crash_out={y_all[~bb].mean():.5f} "
          f"lift={y_all[bb].mean()/max(y_all[~bb].mean(),1e-9):.3f} auc={auc(bb.astype(float), y_all)}")
# AUC by segment for top mechanism features
for lab, yrs in (("2021-23", ('2021','2022','2023')), ("2024-26", ('2024','2025','2026'))):
    tt = [t for t in range(s, se+1) if days[t][:4] in yrs]
    yy = crash[tt][elig[tt]]
    print(f"AUC-SEG {lab}: base_rate={yy.mean():.5f} " +
          " ".join(f"{k}={auc(FP[k][tt][elig[tt]], yy)}" for k in ("r20","vol20","amt_surge","off60","dn20","r60")))

# ---------- slot engine (copied from helper-74; hi_flag = crash of signal cell) ----------
def run(mask_=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        tl = []; eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1)
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r),
                                   crash30=bool(crash[ent[j]-1, i]), fut10=float(fut10[ent[j]-1, i])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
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
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out
def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4), mdd_med=round(float(np.median(md)),4),
                ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = round(float(np.median(rr)),4)
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4))
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0); keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    if np.allclose(a, b): return dict(n_weeks=len(keys), mean_wk_diff=0.0, t=None, p=None)
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_diff=round(float(np.mean(a-b)),5), t=round(float(t),3), p=round(float(p),4))

comp = (FP["r20"] + FP["vol20"] + FP["amt_surge"] + FP["off60"])/4
ARMS = {
 "BASE": mask,
 "EX_R20HI": mask & ~(FP["r20"] >= 0.8),
 "EX_R20LO": mask & ~(FP["r20"] <= 0.2),
 "EX_VOLHI": mask & ~(FP["vol20"] >= 0.8),
 "EX_SURGE": mask & ~(FP["amt_surge"] >= 0.8),
 "EX_OFFHI": mask & ~(FP["off60"] >= 0.8),
 "EX_COMP80": mask & ~(comp >= 0.80),
 "EX_COMP70": mask & ~(comp >= 0.70),
 # exploratory structural arms (added after seeing COMP80/OFFHI/R20LO remove 0 cells
 # because cold D already imposes off60pct<=0.2 & r20pct>0.6; labelled post-hoc, not adopted)
 "EX_COMP60x": mask & ~(comp >= 0.60),
 "EX_R20P90x": mask & ~(FP["r20"] >= 0.9),
 "EX_LUx": mask & ~(lu20 >= 1),
}
for tag, mm in ARMS.items():
    print(f"FUNNEL {tag}: cold_cells_window={int(mm[s:se+1].sum())} removed_share_vs_BASE={1-mm[s:se+1].sum()/max(mask[s:se+1].sum(),1):.4f} crash_rate_kept={rate(base_sel & mm)}")
RES = {}; runs = {}
for tag, mm in ARMS.items():
    o = run(mask_=mm, curve=True, collect=2); runs[tag] = o
    tr = pd.DataFrame(o["trades"])
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"] = yearly(o, 1)
    rec["seg_2021-23"] = summ(run(mask_=mm, end="2023-12-29"), 1)
    rec["seg_2024-26"] = summ(run(mask_=mm, start="2024-01-02"), 1)
    rec["weekly_t_vs_bench"] = weekly_ttest(o, 1)
    if tag != "BASE": rec["weekly_t_vs_BASE"] = weekly_ttest(o, 1, other=runs["BASE"])
    rec["trade_n_allseeds"] = len(tr)
    rec["trade_crash30_share"] = round(float(tr.crash30.mean()),5) if len(tr) else None
    rec["trade_mean_net05"] = round(float((tr.r-0.005).mean()),5) if len(tr) else None
    rec["trade_win_net05"] = round(float(((tr.r-0.005) > 0).mean()),4) if len(tr) else None
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    RES[tag] = rec
    print(f"ARM {tag}: {rec}", flush=True)
    tr.assign(entry_day=[days[t] for t in tr.ent], exit_day=[days[t] for t in tr.ex],
              code=[code6[i] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)
assert abs(RES["BASE"]["cost0.005"]["med"] - 2.5349) < 0.001, "BASE reproduction failed"
print(f"REPRO BASE 0.5% med={RES['BASE']['cost0.005']['med']} target 2.5349 OK")
print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)} weekly_t_r20hi_vs_random={weekly_ttest(runs['EX_R20HI'],1,other=rc)}")

# candidate-level kept vs removed (hypothetical lag1 hold10 gross, all cold cells)
def cand_stats(sel_mask):
    ts, js = np.where(sel_mask[s:se+1]); ts = ts + s
    en = ts + 1; ex = en + 10
    ok = (en < T) & traded[en, js] & ~luS[en, js] & elig[en, js] & above[en]
    ts, js, en, ex = ts[ok], js[ok], en[ok], np.minimum(ex[ok], T-1)
    if not len(ts): return dict(n=0, crash30=None, gross_mean=None, gross_med=None, win_net05=None)
    gross = P[ex, js]/P[en, js]-1
    return dict(n=int(len(ts)), crash30=round(float(crash[ts, js].mean()),5),
                gross_mean=round(float(gross.mean()),5), gross_med=round(float(np.median(gross)),5),
                win_net05=round(float(((gross-0.005) > 0).mean()),4))
for tag, mm in ARMS.items():
    if tag == "BASE": print(f"CAND BASE kept: {cand_stats(mm)}"); continue
    print(f"CAND {tag} kept: {cand_stats(mm)} removed: {cand_stats(mask & ~mm)}")

# rolling OOS: train 3y AUC pick best feature, test next year standalone
for y in (2024, 2025, 2026):
    tr_tt = [t for t in range(s, se+1) if y-3 <= int(days[t][:4]) <= y-1]
    yy = crash[tr_tt][elig[tr_tt]]
    aucs = {k: auc(FP[k][tr_tt][elig[tr_tt]], yy) for k in FP}
    best = max(aucs, key=lambda k: abs(aucs[k]-0.5))
    direction = "drop_top_quintile" if aucs[best] >= 0.5 else "drop_bottom_quintile"
    excl = (FP[best] >= 0.8) if aucs[best] >= 0.5 else (FP[best] <= 0.2)
    kw = dict(start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
    print(f"ROLLING test{y} train{y-3}-{y-1} base_rate={yy.mean():.5f} best={best} auc={aucs[best]} {direction} "
          f"BASE={summ(run(mask_=mask, **kw),1)} EX_BEST={summ(run(mask_=mask & ~excl, **kw),1)} "
          f"EX_COMP80={summ(run(mask_=ARMS['EX_COMP80'], **kw),1)} all_auc={aucs}")

# breakeven + concentration for BASE / COMP80
grid = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(mm, target=1.0):
    o = run(mask_=mm, costs=grid); vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE", "EX_R20HI"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])}")
    cur = np.median(runs[tag]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
    months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONCENTRATION {tag}: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} "
          f"terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} worst_month={min(lm.items(), key=lambda kv: kv[1])}")
# best/worst BASE trades (seed0..all, dedup by entry/code)
tr = pd.DataFrame(runs["BASE"]["trades"]).drop_duplicates(["ent","i"]).sort_values("r")
for lab, sub in (("WORST10", tr.head(10)), ("BEST10", tr.tail(10).iloc[::-1])):
    print(lab + " BASE: " + "; ".join(f"{code6[int(r.i)]} {days[int(r.ent)]} r={r.r:.4f} crash30={bool(r.crash30)}" for r in sub.itertuples()))
print(f"BASE trades dedup n={len(tr)} crash30_share={tr.crash30.mean():.5f} mean_r_crash={tr[tr.crash30].r.mean():.4f} mean_r_noncrash={tr[~tr.crash30].r.mean():.4f}")
k = int(np.floor(0.05*len(tr)))
print(f"TRIM best5% BASE trade mean net05: full={(tr.r-0.005).mean():.5f} trimmed={(tr.nsmallest(len(tr)-k,'r').r-0.005).mean():.5f}")
pd.DataFrame([dict(feature=k, **v) for k, v in AUC.items()]).to_csv(f"{OUT}/summary.csv", index=False)
json.dump(dict(arms=RES, auc=AUC), open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
ts_, js_ = np.where(base_sel & mask & crash)
print("COLD-CRASH cells: " + "; ".join(f"{code6[j]} {days[t]} fut10={fut10[t,j]:.4f}" for t, j in zip(ts_, js_)))
cm = pd.Series([days[t][:7] for t in np.where(base_sel & crash)[0]]).value_counts()
print(f"CRASH concentration: top5 months {cm.head(5).to_dict()} share_top5={cm.head(5).sum()/cm.sum():.4f} months_with_crash={len(cm)}")
print("TRIALS: 17 features AUC+quintiles (elig & cold), 3 binary, 5 event-definition sensitivities, "
      "7 pre-declared + 3 exploratory structural exclusion arms + BASE x3 costs same sims 30 seeds, segments/years/cand/breakeven/concentration re-slices, "
      "rolling 3 test years x17 train AUCs; cold definition inherited from prior ~15000-set search (62), not re-searched; highest cell not adopted")
print("DONE")
