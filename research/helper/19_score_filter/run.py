#!/usr/bin/env python3
"""19: score-model mine-filter on cold pool D+gate lag1 (62 final).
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
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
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
hi250 = np.full_like(C, np.nan); lo250 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi250[249:] = np.nanmax(sw(Hf, 250, axis=0), axis=2); lo250[249:] = np.nanmin(sw(Lf, 250, axis=0), axis=2)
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
FP = np.stack([pct(FEATS[k], elig)-0.5 for k in fnames], axis=2)  # T,N,F percentile centered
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

RES = {}
base, RES["base"] = full("BASE", mask)
print(f"REPRO check vs 62 med2.535 p10 2.185 mdd-0.216 seg1.175/2.247: {RES['base']['cost0.005']} {RES['base']['2021-23']} {RES['base']['2024-26']}")
print(f"BENCH {bench_stats()} seg {bench_stats(end='2023-12-29')} {bench_stats(start='2024-01-02')} oos {bench_stats(start='2022-01-04')}")
rc, RES["random"] = full("RANDOM_elig_gated", elig)
print(f"WEEKLY base_vs_random={weekly_t(base, rc)}")
outs = {"base": base}
for q in (0.10, 0.20):
    mk = mask & (~scored | (score > q))
    o, RES[f"q{q}"] = full(f"FILTER_q{q}", mk); outs[f"q{q}"] = o
    print(f"WEEKLY q{q}_vs_base={weekly_t(o, base)} q{q}_vs_random={weekly_t(o, rc)}")
# placebo: random drop same share of scored candidates (fixed rng, 5 masks pooled via 30 sims each? 1 mask)
for q in (0.10, 0.20):
    rng = np.random.default_rng(12345); drop = scored & (rng.random((T, N)) < q)
    mk = mask & ~drop
    o, RES[f"placebo{q}"] = full(f"PLACEBO_randdrop{q}", mk)
    print(f"WEEKLY placebo{q}_vs_base={weekly_t(o, base)}")
# variants >=5
for name, mk, kw in [
    ("VAR_q05", mask & (~scored | (score > 0.05)), {}),
    ("VAR_q30", mask & (~scored | (score > 0.30)), {}),
    ("VAR_q20_H5", mask & (~scored | (score > 0.20)), dict(Hd=5)),
    ("VAR_q20_H15", mask & (~scored | (score > 0.20)), dict(Hd=15)),
    ("VAR_q20_nogate", mask & (~scored | (score > 0.20)), dict(gate=False)),
    ("VAR_base_nogate", mask, dict(gate=False)),
    ("VAR_q20_dropbest5", mask & (~scored | (score > 0.20)), dict(r_zero_above=0.1551)),
    ("VAR_base_dropbest5", mask, dict(r_zero_above=0.1551)),
]:
    o = run(mask_=mk, curve=True, **kw)
    print(f"{name}: 0.5%={summ(o,1)} yearly={yearly(o)} seg21-23={summ(run(mask_=mk,end='2023-12-29',**kw),1)} seg24-26={summ(run(mask_=mk,start='2024-01-02',**kw),1)}")
    RES[name] = summ(o, 1)
# lambda sensitivity + monthly retrain (score variants, q20)
for lam in (10.0, 1000.0):
    sc2 = np.full((T, N), np.nan)
    for y in range(2022, 2027):
        sc = train_score(y, lam=lam); rows = [t for t in range(T) if days[t][:4] == str(y)]; sc2[rows] = sc[rows]
    mk = mask & (~np.isfinite(sc2) | (sc2 > 0.20)); o = run(mask_=mk, curve=True)
    print(f"VAR_q20_lam{lam}: 0.5%={summ(o,1)} yearly={yearly(o)}"); RES[f"lam{lam}"] = summ(o, 1)
scm = train_score(0, monthly=True)
mk = mask & (~np.isfinite(scm) | (scm > 0.20)); o = run(mask_=mk, curve=True)
print(f"VAR_q20_monthly_retrain: 0.5%={summ(o,1)} yearly={yearly(o)}"); RES["monthly"] = summ(o, 1)
# rolling OOS by test year (slot reset each year; cumulative product of medians)
for name, mk in [("base", mask), ("q0.1", mask & (~scored | (score > 0.10))), ("q0.2", mask & (~scored | (score > 0.20)))]:
    prod, per = 1.0, {}
    for y in range(2022, 2027):
        o = run(mask_=mk, start=f"{y}-01-04" if y == 2022 else f"{y}-01-02", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        per[y] = summ(o, 1); prod *= per[y]["med"]
    print(f"ROLLING_OOS {name} per_year={per} cumprod_med={prod:.3f}"); RES[f"rolling_{name}"] = per
# breakeven approx via cost grid for q20 vs base
for name, mk in [("base", mask), ("q0.2", mask & (~scored | (score > 0.20)))]:
    grid = tuple(round(0.002*i, 4) for i in range(11)); o = run(mask_=mk, costs=grid)
    meds = [round(float(np.median(o["fin"][:, i])),3) for i in range(len(grid))]
    print(f"COSTSCAN {name} costs={grid} med={meds}")
# concentration + regime (median curve q20 vs base)
for name, o in outs.items():
    cur = np.median(o["curves"][:, :, 1], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
    months = sorted(set(x[:7] for x in dd)); lm, prev = {}, 1.0
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONC {name} top3={[(k,round(v,4)) for k,v in top3]} share={sum(v for _,v in top3)/tot:.4f} wo_top3={np.exp(tot-sum(v for _,v in top3)):.3f} worst_month={min(lm.items(),key=lambda kv:kv[1])}")
# trades best/worst (q20, pooled seeds dedup by ent/i approx: seed0)
tr = pd.DataFrame([t for t in outs["q0.2"]["trades"] if t["seed"] == 0])
tr["entry"] = [days[t] for t in tr["ent"]]; tr["code"] = [syms[i][-6:] for i in tr["i"]]
tr["name"] = [name_of.get(c, "") for c in tr["code"]]; tr["r_net05"] = tr["r"]-0.005
print(f"TRADES q20 seed0 n={len(tr)} mean_net={tr.r_net05.mean():.4f} win={(tr.r_net05>0).mean():.3f}")
print("BEST10\n" + tr.nlargest(10, "r")[["entry","code","name","r","score"]].to_string(index=False))
print("WORST10\n" + tr.nsmallest(10, "r")[["entry","code","name","r","score"]].to_string(index=False))
tr.to_csv(f"{OUT}/trades.csv", index=False)
# dropped-candidate forward audit
for q in (0.10, 0.20):
    for lab, sel in (("dropped", mask & scored & (score <= q)), ("kept", mask & scored & (score > q))):
        vals = fwd[sel & np.isfinite(fwd)]
        print(f"CAND_FWD q{q} {lab} n={len(vals)} mean={vals.mean():.4f} median={np.median(vals):.4f} win={(vals>0).mean():.3f} p10={np.percentile(vals,10):.4f}")
print("TRIALS main=3(base,q10,q20) placebo=2 variants=8 lambda=2 monthly=1 rolling=3x5 costscan=2 total_configs~21; prior cumulative ~15000")
json.dump(RES, open(f"{OUT}/results.json", "w"), indent=1, default=str)
print("DONE")
