#!/usr/bin/env python3
"""HELPER_TODO #50: margin-eligible vs non-margin stocks inside the cold pool.

Cold pool = 62-deep final D+gate lag1, unchanged: elig (main board incl.
delisted, PIT real isST excluded, >=120 traded days, price>=3, no |ret|>25%
in 60d) & r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; signal day T,
entry T+1 close (elig rechecked, not sealed limit-up, gate: main-board EW
above 20d MA on entry day), hold 10 trading days, sealed limit-down /
suspension exit deferred. T+1 executable (close entry, as 62).

Margin status: NO official point-in-time margin-eligible list is available
locally (unverified). Proxy from helper-05/18 margin parquet (RZYE):
main def = any finite RZYE record in [T-20, T] (T-day margin data is
published next morning, i.e. known before T+1 close entry). Variants:
exact-day T, [T-60,T], ever-in-sample (lookahead, diagnostic only).
Misclassification: eligible names with zero/no reported balance, exchange
coverage gaps, and list-entry/exit timing are unverified.

Layers: (1) event layer, all gated candidates split margin/non, fwd ret10;
(2) portfolio layer, 62 8-slot engine restricted to all/margin/non masks,
30 seeds, costs 0.25/0.5/1% round trip. Controls: main-board EW + gated
random same-shape (all-elig). Rolling OOS: each test year 2024-26 pick
margin vs non by prior-3y event net mean, report test-year event mean.
Data paths via env CACHE/BS/MARGIN_DIR (defaults = local helper-18/62 paths).
"""
import glob, json, os
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
CACHE = os.environ.get("CACHE", f"{W}/data/cache_full5_v2.npz")
BS = os.environ.get("BS", f"{W}/bs_aligned_v2.npz")
MARGIN_DIR = os.environ.get("MARGIN_DIR", os.path.expanduser("~/workspace/helper05_work/data"))
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01)

d = np.load(CACHE, allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(BS, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", "")[-6:]: r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")

# ---- margin matrix (helper-18 route) ----
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
RZ = np.full((T, N), np.nan); rows = bad_date = bad_code = 0
for f in sorted(glob.glob(f"{MARGIN_DIR}/margin_20??.parquet")):
    df = pd.read_parquet(f, columns=["DATE", "SCODE", "RZYE"]); rows += len(df)
    ti = df.DATE.astype(str).str[:10].map(di); ii = df.SCODE.astype(str).str.zfill(6).map(ci)
    bad_date += int(ti.isna().sum()); bad_code += int(ii.isna().sum())
    m = ti.notna() & ii.notna()
    RZ[ti[m].astype(int), ii[m].astype(int)] = df.RZYE[m].astype(float)
has = np.isfinite(RZ)
def rolling_any(w):  # any record in [t-w, t]
    cs = np.cumsum(has, 0); out = cs.copy(); out[w + 1:] = cs[w + 1:] - cs[:-(w + 1)]
    return out > 0
M20, M60, M0 = rolling_any(20), rolling_any(60), has
MEVER = np.broadcast_to(has.any(0), (T, N))
print("FUNNEL_MARGIN", json.dumps(dict(rows=rows, date_outside=bad_date, code_not_in_panel=bad_code,
      filled=int(has.sum()), codes_ever=int(has.any(0).sum()), rzye_zero_cells=int((RZ == 0).sum()),
      rzye_neg_cells=int((RZ < 0).sum()))))

# ---- cold features (identical to 62-deep) ----
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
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
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p, amtp, offp = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
cold = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")
# funnel: signal days in window with entry<=e
sig = np.zeros_like(cold); sig[s:e] = cold[s:e]
print("FUNNEL_COLD", json.dumps(dict(
    elig_cells_window=int(elig[s:e].sum()), cold_signal_cells=int(sig.sum()),
    cold_margin20=int((sig & M20).sum()), cold_non20=int((sig & ~M20).sum()),
    cold_margin0=int((sig & M0).sum()), cold_margin60=int((sig & M60).sum()),
    cold_ever=int((sig & MEVER).sum()),
    elig_margin20_share=round(float((elig[s:e] & M20[s:e]).sum() / elig[s:e].sum()), 4),
    cold_margin20_share=round(float((sig & M20).sum() / sig.sum()), 4))))
for pref in ("600", "000", "002"):
    pm = np.array([x[-6:][:3] == pref for x in syms])
    print(f"PREFIX {pref}: elig_cells={int((elig[s:e][:,pm]).sum())} margin20_share={float((elig[s:e][:,pm]&M20[s:e][:,pm]).sum()/max((elig[s:e][:,pm]).sum(),1)):.4f} cold={int(sig[:,pm].sum())} cold_margin_share={float((sig[:,pm]&M20[:,pm]).sum()/max(sig[:,pm].sum(),1)):.4f}")

# ---- event layer ----
def fwd_ret(entry_idx, i, hold):
    x = entry_idx + hold
    while x < T - 1 and (not traded[x, i] or dnS[x, i]): x += 1
    if x >= T: return np.nan, -1
    return P[x, i] / P[entry_idx, i] - 1, x
def events(margin_mat, gate=True, hold=10):
    recs = []
    for t in range(s, e):  # signal t, entry t+1
        en = t + 1
        if gate and not above[en]: continue
        idx = np.where(cold[t] & elig[en] & traded[en] & ~luS[en])[0]
        for i in idx:
            r, x = fwd_ret(en, i, hold)
            if not np.isfinite(r): continue
            recs.append(dict(sig=days[t], entry=days[en], exit=days[x], code=syms[i][-6:],
                             name=name_of.get(syms[i][-6:], ""), margin=bool(margin_mat[t, i]),
                             ret=r, amt_en=float(AMT_BS[en, i]), price=float(Cf[en, i]),
                             r20=float(r20[t, i]), off60=float(off60[t, i]),
                             amt20=float(amt20[t, i]), gate=bool(above[en])))
    df = pd.DataFrame(recs)
    df["year"] = df.entry.str[:4].astype(int)
    df["week"] = pd.to_datetime(df.entry).dt.strftime("%G-W%V")
    df["month"] = df.entry.str[:7]
    return df
def estats(df, cost=0.005):
    if len(df) == 0: return dict(n=0)
    net = df.ret - cost
    return dict(n=len(df), weeks=int(df.week.nunique()), mean_net=round(float(net.mean()), 4),
                median_net=round(float(net.median()), 4), win=round(float((net > 0).mean()), 4),
                p10=round(float(net.quantile(.1)), 4), p90=round(float(net.quantile(.9)), 4),
                gross_mean=round(float(df.ret.mean()), 4),
                amt_en_med=int(df.amt_en.median()), price_med=round(float(df.price.median()), 2))
def weekly_diff(df, cost=0.005):
    g = df.assign(net=df.ret - cost).groupby(["week", "margin"]).net.mean().unstack()
    g = g.dropna()
    if len(g) < 3 or True not in g or False not in g: return dict(weeks=len(g))
    diff = g[True] - g[False]
    t = stats.ttest_1samp(diff, 0)
    return dict(weeks=len(g), margin_wk_mean=round(float(g[True].mean()), 4),
                non_wk_mean=round(float(g[False].mean()), 4),
                diff_mean=round(float(diff.mean()), 4), diff_t=round(float(t.statistic), 3),
                margin_wk_t=round(float(stats.ttest_1samp(g[True], 0).statistic), 3),
                non_wk_t=round(float(stats.ttest_1samp(g[False], 0).statistic), 3))
ev = events(M20)
print("EVENT_ALL", json.dumps(estats(ev)))
for lab, sub in [("MARGIN", ev[ev.margin]), ("NON", ev[~ev.margin])]:
    print(f"EVENT_{lab}", json.dumps(estats(sub)))
    for c in COSTS: print(f"EVENT_{lab}_COST{c}", json.dumps(estats(sub, c)))
    print(f"EVENT_{lab}_SEG", json.dumps({k: estats(v) for k, v in
          [("2021-23", sub[sub.year <= 2023]), ("2024-26", sub[sub.year >= 2024])]}))
    print(f"EVENT_{lab}_YEAR", json.dumps({int(y): estats(v) for y, v in sub.groupby("year")}))
print("EVENT_WEEKLY_DIFF", json.dumps(weekly_diff(ev)))
for seg, sub in [("2021-23", ev[ev.year <= 2023]), ("2024-26", ev[ev.year >= 2024])]:
    print(f"EVENT_WEEKLY_DIFF_{seg}", json.dumps(weekly_diff(sub)))
# characteristics
for lab, sub in [("MARGIN", ev[ev.margin]), ("NON", ev[~ev.margin])]:
    print(f"CHAR_{lab}", json.dumps(dict(amt20_med=int(sub.amt20.median()),
          r20_med=round(float(sub.r20.median()), 4), off60_med=round(float(sub.off60.median()), 4),
          codes=int(sub.code.nunique()))))
# variants (event layer): defs, hold5, no gate, drop best5%
for lab, mm in [("DEF_EXACTDAY", M0), ("DEF_60D", M60), ("DEF_EVER_LOOKAHEAD", MEVER)]:
    d2 = events(mm)
    print(f"VAR_{lab}", json.dumps(dict(margin=estats(d2[d2.margin]), non=estats(d2[~d2.margin]),
                                        weekly=weekly_diff(d2))))
d5 = events(M20, hold=5)
print("VAR_HOLD5", json.dumps(dict(margin=estats(d5[d5.margin]), non=estats(d5[~d5.margin]), weekly=weekly_diff(d5))))
dng = events(M20, gate=False)
print("VAR_NOGATE", json.dumps(dict(margin=estats(dng[dng.margin]), non=estats(dng[~dng.margin]), weekly=weekly_diff(dng))))
for lab, sub in [("MARGIN", ev[ev.margin]), ("NON", ev[~ev.margin])]:
    cut = sub.ret.quantile(.95)
    print(f"VAR_DROPBEST5_{lab}", json.dumps(estats(sub[sub.ret <= cut])))
# regime: entry-day market 20d return sign (within gated), amt split
mkt20 = np.full(T, np.nan); mkt20[20:] = lvl[20:] / lvl[:-20] - 1
ev2 = ev.copy(); ev2["mkt20"] = [mkt20[di[x]] for x in ev2.entry]
for lab, sub in [("MKT20_POS", ev2[ev2.mkt20 > 0]), ("MKT20_NEG", ev2[ev2.mkt20 <= 0])]:
    print(f"REGIME_{lab}", json.dumps(dict(margin=estats(sub[sub.margin]), non=estats(sub[~sub.margin]), weekly=weekly_diff(sub))))
amed = ev.amt_en.median()
for lab, sub in [("AMT_HI", ev[ev.amt_en >= amed]), ("AMT_LO", ev[ev.amt_en < amed])]:
    print(f"REGIME_{lab}", json.dumps(dict(margin=estats(sub[sub.margin]), non=estats(sub[~sub.margin]), weekly=weekly_diff(sub))))
# rolling OOS group choice (prior 3y event net mean -> test year)
for y in (2024, 2025, 2026):
    tr, te = ev[(ev.year >= y - 3) & (ev.year < y)], ev[ev.year == y]
    means = {bool(k): float(v.ret.mean() - 0.005) for k, v in tr.groupby("margin")}
    pick = max(means, key=means.get)
    print(f"ROLLING_OOS {y}: train_means={ {str(k): round(v,4) for k,v in means.items()} } pick={'margin' if pick else 'non'} "
          f"test_pick={json.dumps(estats(te[te.margin == pick]))} test_margin={json.dumps(estats(te[te.margin]))} test_non={json.dumps(estats(te[~te.margin]))}")
# best/worst 10 per group
for lab, sub in [("MARGIN", ev[ev.margin]), ("NON", ev[~ev.margin])]:
    for tag, part in [("BEST10", sub.nlargest(10, "ret")), ("WORST10", sub.nsmallest(10, "ret"))]:
        print(f"{tag}_{lab}", json.dumps(part[["entry", "code", "name", "ret", "amt_en"]].round(4).to_dict("records"), ensure_ascii=False))
# concentration: monthly event net sum top3 share per group
for lab, sub in [("MARGIN", ev[ev.margin]), ("NON", ev[~ev.margin])]:
    mo = (sub.ret - 0.005).groupby(sub.month).sum().sort_values(ascending=False)
    print(f"CONC_{lab}", json.dumps(dict(top3_months=list(mo.index[:3]),
          top3_share_of_pos=round(float(mo.iloc[:3].sum() / mo[mo > 0].sum()), 4),
          total_net_sum=round(float(mo.sum()), 4), pos_months=int((mo > 0).sum()), months=len(mo))))

# ---- portfolio layer: 62 8-slot engine, mask variants ----
def run(mask_, K=8, Hd=10, gate=True, start="2021-01-04", end="2026-11-30", nsim=30, collect=False):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T
    for t in range(s0, e0):
        if gate and not above[t]: continue
        mm = mask_[t - 1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, 3), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e0 - s0 + 1, 3)); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(COSTS))
                    tl.append(dict(seed=k, entry=days[ent[j]], exit=days[t], code=syms[i][-6:], ret=float(r)))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j] * (1 + P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            eq[t - s0] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq / np.maximum.accumulate(eq, 0) - 1).min(0); ntr[k] = len(tl)
        curves.append(eq)
        if collect: trades.extend(tl)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), s0=s0, e0=e0, trades=trades)
def summ(o):
    out = {}
    for ci_, c in enumerate(COSTS):
        f = o["fin"][:, ci_]
        out[str(c)] = dict(med=round(float(np.median(f)), 4), p10=round(float(np.quantile(f, .1)), 4),
                           p90=round(float(np.quantile(f, .9)), 4),
                           mdd_med=round(float(np.median(o["mdd"][:, ci_])), 4))
    out["ntr_med"] = float(np.median(o["ntr"]))
    return out
def yearly_curve(o):
    med = np.median(o["curves"][:, :, 1], 0); ds = days[o["s0"]:o["e0"] + 1]
    res = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(ds) if x[:4] == str(y)]
        if idx:
            base = med[idx[0] - 1] if idx[0] > 0 else 1.0
            res[y] = round(float(med[idx[-1]] / base - 1), 4)
    return res
def weekly_curve_t(o, other=None):
    med = np.median(o["curves"][:, :, 1], 0); ds = days[o["s0"]:o["e0"] + 1]
    sr = pd.Series(med, index=pd.to_datetime(ds))
    wk = sr.resample("W-FRI").last().pct_change().dropna()
    if other is not None:
        med2 = np.median(other["curves"][:, :, 1], 0)
        wk2 = pd.Series(med2, index=pd.to_datetime(ds)).resample("W-FRI").last().pct_change().dropna()
        j = pd.concat([wk, wk2], axis=1).dropna(); diff = j.iloc[:, 0] - j.iloc[:, 1]
        return dict(weeks=len(j), diff_mean=round(float(diff.mean()), 4),
                    diff_t=round(float(stats.ttest_1samp(diff, 0).statistic), 3))
    return dict(weeks=len(wk), wk_mean=round(float(wk.mean()), 4),
                wk_t=round(float(stats.ttest_1samp(wk, 0).statistic), 3))
# bench
bench_fin = float(lvl[e] / lvl[s])  # 62 convention
bench_seg = {}
for lab, (a, b) in [("2021-23", ("2021-01-04", "2023-12-31")), ("2024-26", ("2024-01-01", "2026-11-30"))]:
    ia = days.index(next(x for x in days if x >= a)); ib = max(i for i, x in enumerate(days) if x <= b)
    bench_seg[lab] = round(float(lvl[ib] / lvl[ia]), 4)
print("BENCH", json.dumps(dict(fin=round(bench_fin, 4), seg=bench_seg)))
masks = dict(ALL=cold, MARGIN=cold & M20, NON=cold & ~M20)
port = {}
for lab, mk in masks.items():
    o = run(mk, collect=(lab != "ALL")); port[lab] = o
    print(f"PORT_{lab}", json.dumps(summ(o)))
    print(f"PORT_{lab}_YEARLY_MEDCURVE", json.dumps(yearly_curve(o)))
    print(f"PORT_{lab}_WEEKLY", json.dumps(weekly_curve_t(o)))
    for seg, (a, b) in [("2021-23", ("2021-01-04", "2023-12-31")), ("2024-26", ("2024-01-01", "2026-11-30"))]:
        print(f"PORT_{lab}_SEG_{seg}", json.dumps(summ(run(mk, start=a, end=b))))
print("PORT_WEEKLY_MARGIN_VS_NON", json.dumps(weekly_curve_t(port["MARGIN"], port["NON"])))
print("PORT_WEEKLY_MARGIN_VS_ALL", json.dumps(weekly_curve_t(port["MARGIN"], port["ALL"])))
print("PORT_WEEKLY_NON_VS_ALL", json.dumps(weekly_curve_t(port["NON"], port["ALL"])))
# random same-shape control (gated, elig universe) + variants hold5/nogate portfolios
rand_mask = elig.copy()
o_rand = run(rand_mask)
print("PORT_RANDOM_ELIG", json.dumps(summ(o_rand)))
for lab, mk in [("MARGIN", masks["MARGIN"]), ("NON", masks["NON"])]:
    print(f"VAR_PORT_{lab}_HOLD5", json.dumps(summ(run(mk, Hd=5))))
    print(f"VAR_PORT_{lab}_NOGATE", json.dumps(summ(run(mk, gate=False))))
# concentration on median curve monthly (0.5%)
for lab in ("ALL", "MARGIN", "NON"):
    o = port[lab]; med = np.median(o["curves"][:, :, 1], 0)
    sr = pd.Series(med, index=pd.to_datetime(days[o["s0"]:o["e0"] + 1]))
    mo = np.log(sr.resample("M").last()).diff().dropna().sort_values(ascending=False)
    print(f"PORT_CONC_{lab}", json.dumps(dict(top3=[x.strftime("%Y-%m") for x in mo.index[:3]],
          top3_share_log=round(float(mo.iloc[:3].sum() / mo.sum()), 4) if mo.sum() != 0 else None,
          log_total=round(float(mo.sum()), 4))))
print("TRIALS main: event 2 groups + portfolio 3 masks; variants: def3 + hold5 + nogate + dropbest5(2) "
      "+ regime4 + rolling3 + port hold5/nogate(4) + random1 = 22 cells this item (plus prior ~15000 background)")
ev.to_csv(f"{OUT}/trades_event.csv", index=False)
pd.DataFrame(port["MARGIN"]["trades"] + port["NON"]["trades"]).to_csv(f"{OUT}/trades_portfolio.csv", index=False)
res = dict(event_margin=estats(ev[ev.margin]), event_non=estats(ev[~ev.margin]),
           weekly=weekly_diff(ev), port={k: summ(v) for k, v in port.items()},
           bench=dict(fin=round(bench_fin, 4), seg=bench_seg))
json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1)
print("DONE")
