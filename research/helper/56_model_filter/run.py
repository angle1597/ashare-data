#!/usr/bin/env python3
"""56: model mine-filter q10/20/30 on all good versions: 62cold/W4/42unlock/41draft.
Score identical to helper-19 (see below).
Original research/18w/ml/ not found in repo (404) nor local -> UNVERIFIED;
score rebuilt here: ridge (numpy, lambda=100 pre-fixed) on 20 PIT price/volume/
turnover features, cross-sectional percentile among elig, target = fwd 10d return
(entry t+1 close -> t+11 close, winsor +-30%). Annual retrain: test year Y trained
on signal days in prior 3 calendar years with label end < Jan1(Y) (purge).
2021 unscored (data starts 2020-09-28) -> filter inactive there; clean comparison
also reported for 2022-01-04..2026-11-30. Filter: drop candidates whose score
percentile among elig that day <= q (q=0.10/0.20 main).
Engine identical to 62-deep run.py (features/elig/slot/cost). Base must reproduce
62: 0.5% med 2.535 p10 2.185 mdd -0.216; segments 1.175/2.247.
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
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
turn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)["turn"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", "")[-6:]: r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")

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
hi60 = pd.DataFrame(Hf).rolling(60).max().values
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
def gate_above(w=20): return lvl > pd.Series(lvl).rolling(w).mean().values
above = gate_above(20)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} days")

# ---------- score features (PIT, signal-day close) ----------
def ret_w(w):
    x = np.full_like(C, np.nan); x[w:] = Cf[w:]/Cf[:-w]-1; return x
def ma_ratio(w):
    cs = np.cumsum(np.where(np.isfinite(Cf), Cf, 0), 0); ma = cs.copy(); ma[w:] = (cs[w:]-cs[:-w])/w; ma[:w] /= np.arange(1, w+1)[:, None]
    return Cf/ma-1
vol20 = np.full_like(C, np.nan)
cs1, cs2 = np.cumsum(Rc, 0), np.cumsum(Rc**2, 0)
mu = (cs1[20:]-cs1[:-20])/20; vol20[20:] = np.sqrt(np.maximum((cs2[20:]-cs2[:-20])/20-mu**2, 0))
amt5 = rsum(AMT, 5)/5
hi250 = pd.DataFrame(Hf).rolling(250).max().values; lo250 = pd.DataFrame(Lf).rolling(250).min().values
amp = np.where(traded, (Hf-Lf)/np.maximum(Cf, 1e-9), np.nan)
amp5 = rsum(np.nan_to_num(amp), 5)/5
turn20 = rsum(np.nan_to_num(turn), 20)/20
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/Cf[:-1]-1
FEATS = {
 "r1": R.copy(), "r5": ret_w(5), "r10": ret_w(10), "r20": r20, "r60": ret_w(60),
 "vol20": vol20, "amt20": amt20, "amt5_20": amt5/np.maximum(amt20, 1e-9),
 "off60": off60, "off250": Cf/hi250-1, "pos250": (Cf-lo250)/np.maximum(hi250-lo250, 1e-9),
 "ma20r": ma_ratio(20), "ma60r": ma_ratio(60),
 "up14": rsum((Rc > 0).astype(float), 14)/14,
 "lu20": rsum(luS.astype(float), 20), "dn20": rsum(dnS.astype(float), 20),
 "amp5": amp5, "turn20": turn20, "gap": gap, "logprice": np.log(np.maximum(Cf, 1e-9)),
}
fnames = list(FEATS); print(f"FEATURES {len(fnames)} {fnames}")
FP = np.empty((T,N,len(fnames)), dtype=np.float32)
for _j,_k in enumerate(fnames): FP[:,:,_j] = pct(FEATS.pop(_k), elig)-0.5
fwd = np.full_like(C, np.nan); fwd[:-11] = P[11:]/P[1:-10]-1  # signal t -> entry t+1, exit t+11
# check alignment: fwd[t]=P[t+11]/P[t+1]-1
assert abs(fwd[100, 0] - (P[111, 0]/P[101, 0]-1)) < 1e-12

def train_score(test_year, lam=100.0, monthly=False):
    """Return score pct matrix rows for test period. Annual: train prior 3 cal years.
    Monthly variant handled separately via expanding retrain each month of test years."""
    score = np.full((T, N), np.nan)
    periods = []
    if monthly:
        for y in range(2022, 2027):
            for mo in range(1, 13): periods.append((y, mo))
    else:
        periods = [(test_year, None)]
    for (y, mo) in periods:
        if mo is None:
            te = [t for t in range(T) if days[t][:4] == str(y)]
            tr_lo, tr_hi_date = f"{y-3}-01-01", f"{y}-01-01"
        else:
            te = [t for t in range(T) if days[t][:7] == f"{y}-{mo:02d}"]
            tr_lo, tr_hi_date = f"{y-3}-{mo:02d}-01", f"{y}-{mo:02d}-01"
        if not te: continue
        # train signal days: every 5th day, label end t+11 < first test day (purge), date in window
        tr = [t for t in range(60, te[0]-11) if days[t] >= tr_lo and days[t] < tr_hi_date and t % 5 == 0]
        Xs, ys = [], []
        for t in tr:
            idx = np.where(elig[t] & np.isfinite(fwd[t]) & np.all(np.isfinite(FP[t]), axis=1))[0]
            if len(idx): Xs.append(FP[t, idx]); ys.append(np.clip(fwd[t, idx], -0.3, 0.3))
        X = np.vstack(Xs); yv = np.concatenate(ys); yv = yv-yv.mean()
        beta = np.linalg.solve(X.T@X + lam*np.eye(X.shape[1]), X.T@yv)
        for t in te:
            idx = np.where(elig[t])[0]
            raw = np.full(N, np.nan); raw[idx] = np.nan_to_num(FP[t, idx])@beta
            o = np.argsort(np.argsort(raw[idx])); score[t, idx] = (o+0.5)/len(idx)
        print(f"SCORE train->{y}-{mo} ntrain={len(yv)} ndays={len(tr)} beta_norm={np.linalg.norm(beta):.4f} "
              f"top={[(fnames[i], round(float(beta[i]),4)) for i in np.argsort(-np.abs(beta))[:5]]}")
    return score

score = np.full((T, N), np.nan)
for y in range(2022, 2027):
    sc = train_score(y); rows = [t for t in range(T) if days[t][:4] == str(y)]; score[rows] = sc[rows]
scored = np.isfinite(score)
del FP, FEATS
import gc; gc.collect()
print(f"FUNNEL elig_cells={int(elig[s:e+1].sum())} cand_cells={int(mask[s:e+1].sum())} "
      f"cand_scored={int((mask[s:e+1]&scored[s:e+1]).sum())} cand_unscored_2021={int((mask[s:e+1]&~scored[s:e+1]).sum())}")
for q in (0.05, 0.10, 0.20, 0.30):
    kept = mask & (~scored | (score > q))
    print(f"FUNNEL q={q} kept_cand={int(kept[s:e+1].sum())} dropped={int(mask[s:e+1].sum()-kept[s:e+1].sum())} "
          f"drop_share_scored={float((mask&scored&(score<=q))[s:e+1].sum()/max((mask&scored)[s:e+1].sum(),1)):.4f}")


for y in range(2022,2027):
    rows=[t for t in range(s,e+1) if days[t][:4]==str(y)]
    cs=score[rows][mask[rows]&scored[rows]]; es=score[rows][elig[rows]&scored[rows]]
    print(f"CAND_SCORE {y} n={len(cs)} q10={np.percentile(cs,10):.3f} med={np.median(cs):.3f} share_le0.1={(cs<=0.1).mean():.4f} share_le0.2={(cs<=0.2).mean():.4f} share_le0.3={(cs<=0.3).mean():.4f} elig_med={np.median(es):.3f}")
# IC / decile diagnostics (OOS years only)
for name, base_mask in (("elig", elig), ("cand", mask)):
    ics, bot, rest = [], [], []
    for t in range(s, e+1):
        idx = np.where(base_mask[t] & scored[t] & np.isfinite(fwd[t]))[0]
        if len(idx) < 30: continue
        ics.append(stats.spearmanr(score[t, idx], fwd[t, idx]).statistic)
        b = idx[score[t, idx] <= 0.10]; r_ = idx[score[t, idx] > 0.10]
        if len(b): bot.append(fwd[t, b].mean())
        if len(r_): rest.append(fwd[t, r_].mean())
    print(f"IC {name}: ndays={len(ics)} meanIC={np.mean(ics):.4f} t={np.mean(ics)/(np.std(ics,ddof=1)/np.sqrt(len(ics))):.2f} "
          f"bottom10_fwd10_mean={np.mean(bot):.4f} rest_mean={np.mean(rest):.4f}")

# ---------- slot engine (identical to 62-deep, trimmed) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, r_zero_above=None):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = above if gate else np.ones(T, bool); cands = [None]*T
    for t in range(s0, e0):
        if not okday[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t]
        if lag: mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves, trades = [], []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; r_raw = r
                    if r_zero_above is not None and r > r_zero_above: r = 0.0
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw),
                                   score=float(score[ent[j]-lag, i]) if np.isfinite(score[ent[j]-lag, i]) else np.nan))
                    hold[j] = -1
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
                if hold[j] >= 0: v[j] = cap[j]*(1 + P[t, hold[j]]/P[ent[j], hold[j]]-1)
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci=1):
    f, md = o["fin"][:, ci], o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0, i1 = max(idx[0]-1, 0), idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),3), mdd=round(float((lv/pk-1).min()),3))
def weekly(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
    lr = np.diff(np.log(cur)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_t(o, other=None, ci=1):
    keys, a = weekly(o, ci)
    if other is None:
        wk = {}
        for i, dstr in enumerate(days[o["s"]+1:o["e"]+1]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+mret[o["s"]+1+i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly(other, ci)
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4), t=round(float(t),2), p=round(float(p),4))

def full(name, mk, **kw):
    o = run(mask_=mk, curve=True, collect=2, **kw)
    r = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    r["yearly"] = yearly(o)
    for seg, skw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02")),
                     ("2022-26_oos", dict(start="2022-01-04"))):
        r[seg] = summ(run(mask_=mk, **{**kw, **skw}), 1)
    print(f"{name}: {r}", flush=True)
    print(f"{name} weekly_vs_bench={weekly_t(o)}", flush=True)
    return o, r


# ---------- 56 main: 4 good versions x base/q10/q20/q30/placebo ----------
# Score day = entry-1 close (PIT, known before entry open/close decision).
# 2021 unscored -> filter inactive (kept), stated in report. Placebo: random
# Bernoulli drop of q share of scored candidates (rng 12345), same q档.
import csv as _csv
RES56 = []
def emit(version, variant, n_cand, n_weeks, dropped_share, scored_share,
         costs_med, p10, p90, mdd, seg1, seg2, yearly_d, weekly_t_val,
         placebo_med=None, extra=""):
    r = dict(version=version, variant=variant, n_cand=int(n_cand), n_weeks=int(n_weeks),
             dropped_share=round(float(dropped_share),4), scored_share=round(float(scored_share),4),
             med_cost0025=round(float(costs_med[0]),4), med_cost005=round(float(costs_med[1]),4),
             med_cost01=round(float(costs_med[2]),4), p10_005=round(float(p10),4),
             p90_005=round(float(p90),4), mdd_005=round(float(mdd),4),
             seg2021_23_005=round(float(seg1),4), seg2024_26_005=round(float(seg2),4),
             yearly_005={str(k): round(float(v),4) for k,v in yearly_d.items()},
             weekly_t=round(float(weekly_t_val),3) if np.isfinite(weekly_t_val) else None,
             placebo_med_005=(round(float(placebo_med),4) if placebo_med is not None else None),
             extra=extra)
    RES56.append(r); print("RESULT56 " + json.dumps(r, ensure_ascii=False), flush=True)
    return r

print(f"BENCH56 {bench_stats()} seg21_23={bench_stats(end='2023-12-29')} seg24_26={bench_stats(start='2024-01-02')}")
# --- 62 cold D+gate lag1 (slot engine above; base must match 2.535/-0.216) ---
cold_outs = {}
for variant, mk in [("base", mask)] + \
        [(f"q{int(q*100)}", mask & (~scored | (score > q))) for q in (0.10,0.20,0.30)] + \
        [(f"placebo{int(q*100)}", mask & ~(scored & (np.random.default_rng(12345).random((T,N)) < q))) for q in (0.10,0.20,0.30)]:
    o, r = full(f"COLD62_{variant}", mk); cold_outs[variant] = (o, r)
    cand = mask[s:e+1]; kept = mk[s:e+1]
    yr = {y: float(np.exp(np.log1p(r["yearly"][y][0]))) for y in r["yearly"]}
    emit("62cold", variant, int(cand.sum()), weekly_t(o)["n_weeks"],
         1-kept.sum()/cand.sum(), (cand & scored[s:e+1]).sum()/cand.sum(),
         [r[f"cost{c}"]["med"] for c in (0.0025,0.005,0.01)],
         r["cost0.005"]["p10"], r["cost0.005"]["p90"], r["cost0.005"]["mdd_med"],
         r["2021-23"]["med"], r["2024-26"]["med"], yr, weekly_t(o)["t"],
         extra=f"ntr_med={r['cost0.005']['ntr']} oos2022_26={r['2022-26_oos']['med']}")
for q in (10,20,30):
    print(f"WEEKLY56 cold q{q}_vs_base={weekly_t(cold_outs[f'q{q}'][0], cold_outs['base'][0])} "
          f"placebo{q}_vs_base={weekly_t(cold_outs[f'placebo{q}'][0], cold_outs['base'][0])}")

# --- generic single-stock non-overlap basket (41/42/W4 original口径) ---
didx = {d:i for i,d in enumerate(days)}; cidx = {s[-6:]:i for i,s in enumerate(syms)}
def basket_runs(cands, cost, seeds=range(30), choice=False):
    """cands: list of (entry_t, exit_t, ret, lot_f). Returns caps,dds,taken."""
    by_day = {}
    for en, ex, ret, f in cands: by_day.setdefault(en, []).append((ex, ret, f))
    caps, dds, tks = [], [], []
    for sd in seeds:
        rng = np.random.default_rng(sd); cap, free, eq, taken = 1.0, -1, [1.0], 0
        for en in sorted(by_day):
            if en <= free: continue
            ex, ret, f = by_day[en][int(rng.choice(len(by_day[en]))) if choice else rng.integers(len(by_day[en]))]
            cap *= (1 + f*(ret-cost)); free = ex; eq.append(cap); taken += 1
        eq = np.array(eq); caps.append(cap)
        dds.append(float((eq/np.maximum.accumulate(eq)-1).min())); tks.append(taken)
    return np.array(caps), np.array(dds), np.array(tks)
def basket_stats(cands, choice=False):
    meds, p10, p90, mdd = [], None, None, None
    for ci, c in enumerate((0.0025,0.005,0.01)):
        caps, dds, tks = basket_runs(cands, c, choice=choice); meds.append(float(np.median(caps)))
        if ci == 1:
            p10, p90, mdd = float(np.quantile(caps,.1)), float(np.quantile(caps,.9)), float(np.median(dds))
    def sub_med(lo, hi):
        sub = [x for x in cands if lo <= int(days[x[0]][:4]) <= hi]
        if not sub: return 1.0
        caps, _, _ = basket_runs(sub, 0.005, choice=choice); return float(np.median(caps))
    yr = {y: sub_med(y, y) for y in range(2021,2027)}
    caps, _, tks = basket_runs(cands, 0.005, choice=choice)
    return meds, p10, p90, mdd, sub_med(2021,2023), sub_med(2024,2026), yr, int(np.median(tks))
def wk_t_from(exc, weeks):
    s = pd.DataFrame({"v":exc,"w":weeks}).dropna().groupby("w").v.mean()
    if len(s) < 3 or s.std(ddof=1) == 0: return len(s), float("nan")
    return len(s), float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s))))
def run_event_version(name, ev, choice=False):
    """ev: list dicts en,ex,ret,exc,week,score(NaN if unscored),f"""
    rngp = np.random.default_rng(12345)
    for e_ in ev: e_["plac_u"] = rngp.random()
    n_scored = sum(np.isfinite(e_["score"]) for e_ in ev)
    print(f"FUNNEL56 {name} cand={len(ev)} scored={n_scored} unscored={len(ev)-n_scored} "
          f"score_q10={np.nanpercentile([e_['score'] for e_ in ev],10):.3f} "
          f"score_med={np.nanmedian([e_['score'] for e_ in ev]):.3f}")
    for variant in ["base","q10","q20","q30","placebo10","placebo20","placebo30"]:
        if variant == "base": sub = ev
        elif variant.startswith("placebo"):
            q = int(variant[7:])/100
            sub = [e_ for e_ in ev if not (np.isfinite(e_["score"]) and e_["plac_u"] < q)]
        else:
            q = int(variant[1:])/100
            sub = [e_ for e_ in ev if not (np.isfinite(e_["score"]) and e_["score"] <= q)]
        cands = [(e_["en"], e_["ex"], e_["ret"], e_.get("f",1.0)) for e_ in sub]
        meds, p10, p90, mdd, seg1, seg2, yr, ntr = basket_stats(cands, choice=choice)
        nw, wt = wk_t_from([e_["exc"] for e_ in sub], [e_["week"] for e_ in sub])
        emit(name, variant, len(ev), nw, 1-len(sub)/len(ev), n_scored/len(ev),
             meds, p10, p90, mdd, seg1, seg2, yr, wt,
             extra=f"kept={len(sub)} basket_trades_med={ntr} exc_mean={np.nanmean([e_['exc'] for e_ in sub]):.4f}")

# --- 41 draft hold20: entry signal_date open, exit +20 close (events41.csv) ---
ev41 = []
df41 = pd.read_csv(f"{OUT}/events41.csv", dtype={"code":str})
for r in df41.itertuples():
    if not (r.buyable is True or str(r.buyable)=="True") or not np.isfinite(r.ret20): continue
    en = didx[str(r.signal_date)[:10]]; i = cidx[str(r.code).zfill(6)]
    ev41.append(dict(en=en, ex=en+20, ret=float(r.ret20), exc=float(r.exc20),
                     week=str(r.week), score=float(score[en-1,i])))
run_event_version("41draft20", ev41)
# --- 42 dingzeng unlock >=5%: entry t0+1 open, exit entry+20 (events42.csv) ---
ev42 = []
df42 = pd.read_csv(f"{OUT}/events42.csv", dtype={"code":str})
df42 = df42[(df42.type=="dingzeng") & (df42.total_ratio>=0.05)]
for _, r in df42.iterrows():
    if not np.isfinite(r["off+1_ret"]): continue
    t0 = didx[str(r["t0_date"])[:10]]; en = t0+1; i = cidx[str(r["code"]).zfill(6)]
    ev42.append(dict(en=en, ex=en+20, ret=float(r["off+1_ret"]), exc=float(r["off+1_exc"]),
                     week=str(r["week"]), score=float(score[en-1,i])))
run_event_version("42unlock_dz5", ev42)
# --- W4: t-1 LU, t-2 not, rp60<=0.5, open/prevclose in [0.96,0.97], exit en+1 defer dn/missing, 1万 lot f ---
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)  # 116 engine口径
H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values; L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
evw4 = []
for en in range(s, e):  # en<2026-11-30, 116口径
    cand = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & ~ISST[en-1]
                    & (Cf[en-1]>=3) & np.isfinite(rp60[en-1]) & (rp60[en-1]<=0.5))[0]
    for i in cand:
        op = O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) else np.nan
        if not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)): x += 1
        if x >= T or not np.isfinite(C[x,i]): continue
        p = O[en,i]; sh = int(10000//(p*100))*100; f = sh*p/10000 if sh>0 else 0.0
        # keep f=0 (price>100) in choice pool, as 116 two-pass
        ret = float(C[x,i]/p-1); bench = float(np.prod(1+mret[en:x+1])-1)
        evw4.append(dict(en=en, ex=x, ret=ret, exc=ret-bench, f=float(f),
                         week=pd.Timestamp(days[en]).strftime("%G-W%V"),
                         score=float(score[en-1,i])))
run_event_version("W4", evw4, choice=True)  # rng.choice as 116
print("TRIALS56 configs=4versions x (base+3q+3placebo)=28; costs3; seeds30; "
      "segment/year reruns are same configs not new params; score lambda100/features20 fixed from helper-19, no search this item; "
      "prior cumulative ~15000 param sets (LESSONS), judge best cell against that")
with open(f"{OUT}/results.csv","w",newline="") as fh:
    w = _csv.DictWriter(fh, fieldnames=list(RES56[0].keys())); w.writeheader()
    for r in RES56: w.writerow(r)
json.dump(RES56, open(f"{OUT}/results.json","w"), indent=1, ensure_ascii=False)
print("DONE56")
