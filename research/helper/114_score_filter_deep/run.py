#!/usr/bin/env python3
"""114: score filter deep (based on 56 engine) q10/20/30 on all good versions: 62cold/W4/42unlock/41draft.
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



# ---------- 114 main ----------
# Sleeves: 111proxy=62cold D+gate lag1 K8H10; 113proxy=deepV+cold (orig def
# UNVERIFIED/not in repo: pre-registered 1 cell elig&amtp<=.2&r20p<=.2&r5>0,
# same K8H10 gate lag1 engine); W4 event basket (116口径, from 56).
# 112 panic sleeve done in 11/88, filter leg already falsified there; not rerun.
# Variants/sleeve: base,q05,q10,q20,q30,placebo10,placebo20,rev10(drop top10%).
import csv as _csv
r5 = ret_w(5)
deepv = elig & (amtp <= 0.2) & (r20p <= 0.2) & (r5 > 0)
print(f"FUNNEL114 deepv_cand={int(deepv[s:e+1].sum())} cold_cand={int(mask[s:e+1].sum())} "
      f"deepv_scored_share={float((deepv&scored)[s:e+1].sum()/max(deepv[s:e+1].sum(),1)):.4f}")
rngp = np.random.default_rng(12345); plac_u = rngp.random((T, N))
def variant_masks(base):
    v = {"base": base}
    for q in (0.05, 0.10, 0.20, 0.30):
        v[f"q{int(q*100):02d}"] = base & (~scored | (score > q))
    for q in (0.10, 0.20):
        v[f"placebo{int(q*100)}"] = base & ~(scored & (plac_u < q))
    v["rev10"] = base & (~scored | (score < 0.90))
    return v
RES = []
def emit(sleeve, variant, o, r, base_o=None):
    wt_bench = weekly_t(o); wt_base = weekly_t(o, base_o) if base_o is not None else None
    row = dict(sleeve=sleeve, variant=variant, ntr_med=r["cost0.005"]["ntr"],
        med0025=r["cost0.0025"]["med"], med005=r["cost0.005"]["med"], med01=r["cost0.01"]["med"],
        p10=r["cost0.005"]["p10"], p90=r["cost0.005"]["p90"], mdd=r["cost0.005"]["mdd_med"],
        seg21_23=r["2021-23"]["med"], seg24_26=r["2024-26"]["med"], oos22_26=r["2022-26_oos"]["med"],
        yearly={str(y): r["yearly"][y][0] for y in r["yearly"]},
        n_weeks=wt_bench["n_weeks"], weekly_t_vs_bench=wt_bench["t"],
        weekly_t_vs_base=(wt_base["t"] if wt_base else None),
        weekly_mean_diff_vs_base=(wt_base["mean_wk_excess"] if wt_base else None))
    RES.append(row); print("RESULT114 " + json.dumps(row, ensure_ascii=False), flush=True)
    return row
print(f"BENCH114 {bench_stats()} seg21_23={bench_stats(end='2023-12-29')} seg24_26={bench_stats(start='2024-01-02')}")
sleeve_outs = {}
for sleeve, base in (("111proxy_cold62", mask), ("113proxy_deepVcold", deepv)):
    outs = {}
    for variant, mk in variant_masks(base).items():
        o, r = full(f"{sleeve}_{variant}", mk); outs[variant] = (o, r)
        emit(sleeve, variant, o, r, outs["base"][0] if variant != "base" else None)
    sleeve_outs[sleeve] = outs
    # rolling OOS: yearly medians base/q10/q20 (scored years 2022-26), choose q
    # for year Y by compounded yearly medians of prior scored years (>=2 prior),
    # else q10 fixed; splice = product of chosen yearly medians. Yearly medians
    # are fresh-start each year (not continuous curve) -> stated limitation.
    ym = {}
    for variant in ("base", "q10", "q20", "placebo10"):
        mk = variant_masks(base)[variant]; ym[variant] = {}
        for y in range(2022, 2027):
            oo = run(mask_=mk, start=f"{y}-01-01", end=f"{y}-12-31")
            ym[variant][y] = round(float(np.median(oo["fin"][:, 1])), 4)
    splice, picks = 1.0, {}
    for y in range(2022, 2027):
        prior = [yy for yy in range(2022, y)]
        if len(prior) >= 2:
            cand = {v: float(np.prod([ym[v][yy] for yy in prior])) for v in ("base", "q10", "q20")}
            pick = max(cand, key=cand.get)
        else:
            pick = "q10"
        picks[y] = pick; splice *= ym[pick][y]
    fixed = {v: round(float(np.prod(list(ym[v].values()))), 4) for v in ym}
    print(f"ROLLING114 {sleeve} yearly_med005={ym} picks={picks} splice={splice:.4f} fixed_prod={fixed}", flush=True)
    # decile P&L of base trades (seed0 collect via rerun collect=1, curve off)
    o1 = run(mask_=base, collect=1)
    tr = pd.DataFrame(o1["trades"]); tr = tr[np.isfinite(tr.score)]
    tr["decile"] = pd.cut(tr.score, [0, .1, .2, .3, .5, .7, .9, 1.01],
                          labels=["<=.1", ".1-.2", ".2-.3", ".3-.5", ".5-.7", ".7-.9", ">.9"])
    g = tr.groupby("decile", observed=True).r.agg(["count", "mean", "median",
        lambda x: float((x > 0).mean()), lambda x: float((x < -0.10).mean())])
    g.columns = ["n", "mean", "median", "win", "tail_lt_-10pct"]
    print(f"DECILE114 {sleeve} seed0_scored_trades={len(tr)}\n{g.round(4).to_string()}", flush=True)
    tr.to_csv(f"{OUT}/trades_{sleeve}_seed0.csv", index=False)
    # worst-month / mdd window on median curve base vs q10 vs q20
    for variant in ("base", "q10", "q20"):
        cur = np.median(outs[variant][0]["curves"][:, :, 1], axis=0)
        dd = np.array(days[s:e+1]); pk = np.maximum.accumulate(cur)
        i1 = int(np.argmin(cur/pk-1)); i0 = int(np.argmax(cur[:i1+1]))
        ms = pd.Series(np.diff(np.log(cur)), index=dd[1:]).groupby(lambda x: x[:7]).sum()
        print(f"DRAWDOWN114 {sleeve} {variant} mdd={cur[i1]/cur[i0]-1:.4f} peak={dd[i0]} trough={dd[i1]} "
              f"worst_month={ms.idxmin()} {np.exp(ms.min())-1:.4f} best3mo_share_log="
              f"{float(ms.nlargest(3).sum()/ms[ms>0].sum()):.4f}", flush=True)

# --- W4 event basket (same construction as 56) ---
didx = {d: i for i, d in enumerate(days)}
def basket_runs(cands, cost, seeds=range(30)):
    by_day = {}
    for en, ex, ret, f in cands: by_day.setdefault(en, []).append((ex, ret, f))
    caps, dds, tks = [], [], []
    for sd in seeds:
        rng = np.random.default_rng(sd); cap, free, eq, taken = 1.0, -1, [1.0], 0
        for en in sorted(by_day):
            if en <= free: continue
            ex, ret, f = by_day[en][int(rng.choice(len(by_day[en])))]
            cap *= (1 + f*(ret-cost)); free = ex; eq.append(cap); taken += 1
        eq = np.array(eq); caps.append(cap)
        dds.append(float((eq/np.maximum.accumulate(eq)-1).min())); tks.append(taken)
    return np.array(caps), np.array(dds), np.array(tks)
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60, 1e-12)
evw4 = []
for en in range(s, e):
    cand = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & ~ISST[en-1]
                    & (Cf[en-1] >= 3) & np.isfinite(rp60[en-1]) & (rp60[en-1] <= 0.5))[0]
    for i in cand:
        op = O[en, i]/Cf[en-1, i] if np.isfinite(O[en, i]) else np.nan
        if not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
        if x >= T or not np.isfinite(C[x, i]): continue
        p = O[en, i]; sh = int(10000//(p*100))*100; f = sh*p/10000 if sh > 0 else 0.0
        ret = float(C[x, i]/p-1); bench = float(np.prod(1+mret[en:x+1])-1)
        evw4.append(dict(en=en, ex=x, ret=ret, exc=ret-bench, f=float(f),
                         week=pd.Timestamp(days[en]).strftime("%G-W%V"),
                         score=float(score[en-1, i]), plac=float(plac_u[en-1, i])))
print(f"FUNNEL114 W4 cand={len(evw4)} scored={sum(np.isfinite(x['score']) for x in evw4)}")
def w4_stats(sub):
    cands = [(x["en"], x["ex"], x["ret"], x["f"]) for x in sub]
    meds = []
    for c in (0.0025, 0.005, 0.01):
        caps, dds, tks = basket_runs(cands, c); meds.append(float(np.median(caps)))
        if c == 0.005:
            p10, p90, mdd, ntr = float(np.quantile(caps,.1)), float(np.quantile(caps,.9)), float(np.median(dds)), int(np.median(tks))
    def sub_med(lo, hi):
        ss = [x for x in cands if lo <= int(days[x[0]][:4]) <= hi]
        return float(np.median(basket_runs(ss, 0.005)[0])) if ss else 1.0
    yr = {y: round(sub_med(y, y)-1, 4) for y in range(2021, 2027)}
    wk = pd.DataFrame({"v": [x["exc"] for x in sub], "w": [x["week"] for x in sub]}).groupby("w").v.mean()
    wt = float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk) > 2 else float("nan")
    return meds, p10, p90, mdd, sub_med(2021,2023), sub_med(2024,2026), sub_med(2022,2026), yr, ntr, len(wk), wt
w4_base_wk = None
for variant in ("base","q05","q10","q20","q30","placebo10","placebo20","rev10"):
    if variant == "base": sub = evw4
    elif variant.startswith("placebo"):
        q = int(variant[7:])/100; sub = [x for x in evw4 if not (np.isfinite(x["score"]) and x["plac"] < q)]
    elif variant == "rev10":
        sub = [x for x in evw4 if not (np.isfinite(x["score"]) and x["score"] >= 0.90)]
    else:
        q = int(variant[1:])/100; sub = [x for x in evw4 if not (np.isfinite(x["score"]) and x["score"] <= q)]
    meds, p10, p90, mdd, seg1, seg2, oos, yr, ntr, nw, wt = w4_stats(sub)
    wk = pd.DataFrame({"v": [x["exc"] for x in sub], "w": [x["week"] for x in sub]}).groupby("w").v.mean()
    if variant == "base": w4_base_wk = wk; wt_base = None; mdiff = None
    else:
        both = pd.concat([wk, w4_base_wk], axis=1, join="inner").dropna()
        d_ = both.iloc[:,0]-both.iloc[:,1]
        wt_base = round(float(d_.mean()/(d_.std(ddof=1)/np.sqrt(len(d_)))), 3) if len(d_) > 2 and d_.std(ddof=1) > 0 else None
        mdiff = round(float(d_.mean()), 4)
    row = dict(sleeve="W4", variant=variant, ntr_med=ntr, med0025=round(meds[0],4),
        med005=round(meds[1],4), med01=round(meds[2],4), p10=round(p10,4), p90=round(p90,4),
        mdd=round(mdd,4), seg21_23=round(seg1,4), seg24_26=round(seg2,4), oos22_26=round(oos,4),
        yearly={str(k): v for k, v in yr.items()}, n_weeks=nw, weekly_t_vs_bench=round(wt,3),
        weekly_t_vs_base=wt_base, weekly_mean_diff_vs_base=mdiff, kept=len(sub))
    RES.append(row); print("RESULT114 " + json.dumps(row, ensure_ascii=False), flush=True)
# W4 decile + rolling yearly q choice (fresh-start yearly medians as above)
dfw = pd.DataFrame(evw4); dfw = dfw[np.isfinite(dfw.score)]
dfw["decile"] = pd.cut(dfw.score, [0,.1,.2,.3,.5,.7,.9,1.01],
                       labels=["<=.1",".1-.2",".2-.3",".3-.5",".5-.7",".7-.9",">.9"])
g = dfw.groupby("decile", observed=True).ret.agg(["count","mean","median",
    lambda x: float((x>0).mean()), lambda x: float((x<-0.05).mean())])
g.columns = ["n","mean","median","win","tail_lt_-5pct"]
print(f"DECILE114 W4 scored_cand={len(dfw)}\n{g.round(4).to_string()}")
dfw.to_csv(f"{OUT}/trades_W4_cand.csv", index=False)
ym = {}
for variant in ("base","q10","q20","placebo10"):
    if variant == "base": sub = evw4
    elif variant == "placebo10": sub = [x for x in evw4 if not (np.isfinite(x["score"]) and x["plac"] < 0.10)]
    else:
        q = int(variant[1:])/100; sub = [x for x in evw4 if not (np.isfinite(x["score"]) and x["score"] <= q)]
    ym[variant] = {}
    for y in range(2022, 2027):
        ss = [(x["en"],x["ex"],x["ret"],x["f"]) for x in sub if int(days[x["en"]][:4]) == y]
        ym[variant][y] = round(float(np.median(basket_runs(ss,0.005)[0])),4) if ss else 1.0
splice, picks = 1.0, {}
for y in range(2022, 2027):
    prior = [yy for yy in range(2022, y)]
    pick = max(("base","q10","q20"), key=lambda v: float(np.prod([ym[v][yy] for yy in prior]))) if len(prior) >= 2 else "q10"
    picks[y] = pick; splice *= ym[pick][y]
print(f"ROLLING114 W4 yearly_med005={ym} picks={picks} splice={splice:.4f} "
      f"fixed_prod={{v: round(float(np.prod(list(ym[v].values()))),4) for v in ym}}")
print("TRIALS114 configs=3sleeves x 8variants=24 (+rolling q-choice 3 options/sleeve, decile diag); "
      "costs3 seeds30; score lambda100/20feat fixed from 19/56, no new search; deepV def 1 pre-registered cell; "
      "prior cumulative ~15000 param sets (LESSONS) + 19/56/86/88 filter trials, judge best cell against that")
with open(f"{OUT}/results.csv","w",newline="") as fh:
    keys = sorted({k for r in RES for k in r})
    w = _csv.DictWriter(fh, fieldnames=keys); w.writeheader()
    for r in RES: w.writerow(r)
json.dump(RES, open(f"{OUT}/results.json","w"), indent=1, ensure_ascii=False)
print("DONE114")
