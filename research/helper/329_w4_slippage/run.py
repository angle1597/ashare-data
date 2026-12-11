#!/usr/bin/env python3
"""329: W4 extra-slippage stress 0.2/0.5/1% on top of base 0.5% round-trip cost,
terminal values and break-even slippage.
Engine verbatim from helper-327/299/291: main board, point-in-time isST, t-1 limit-up
(>=9.5%) & t-2 not, rp60<=0.5, price>=3; t open 0.96-0.97 of prev close buy; exit
en+1 close (limit-down/missing extend). T+1 executable. Base costs 0.25/0.5/1%.
Primary slippage model: extra round-trip slippage s added to cost (total c=0.5%+s),
same additive form as engine cost. Secondary check: price-impact split, entry
O*(1+s/2), exit C*(1-s/2), lot fraction recomputed, plus base 0.5% cost.
Break-even s* by bisection on the same 30 seed trade paths (selection is cost-
independent, each seed terminal is monotone decreasing in c, so median is too).
Manifest: panel cache_full5_v2.npz sha256 d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f605
          bs_aligned_v2.npz sha256 9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf
Trials: 1 fixed rule x 30 seeds; slippage levels/grid are a stress curve on that one
rule, not a parameter search (no level is selected as a rule).
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0

COSTS = (0.0025, 0.005, 0.01); CAPITAL = 10000.0
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL//(p*100))*100
    return (sh*p/CAPITAL) if sh > 0 else 0.0
def preopen_cand(t):
    return np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
def signals_w4(t0, t1):
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = preopen_cand(t)
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def finish_w4(tl, cost):
    taken = []; free2 = -1
    for tr in tl:
        en, x, i = tr
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=int(i), entry=days[en],
                          r=float(C[x, i]/O[en, i]-1), f=float(f), cost=float(cost),
                          yr=int(days[en][:4])))
        free2 = x+1
    eq = 1.0
    for tr in taken: eq *= 1+tr["f"]*(tr["r"]-tr["cost"])
    return eq, taken
def run_w4(sig, cost, s_period, e_period, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = s_period
        for en in sorted(sig):
            if en < s_period or en >= e_period or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
    return runs
def summarize_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); tr = runs[med_i]["trades"]
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg_prod(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] in years]))
                if any(t["yr"] in years for t in r["trades"]) else 1.0 for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                max_drawdown_median_seed=round(float(mdd), 4),
                seg_21_23=seg_prod({2021, 2022, 2023}), seg_24_26=seg_prod({2024, 2025, 2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021, 2027)})

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]
sig = signals_w4(t0, t1)
print("SIGNALS_W4", sum(len(v) for v in sig.values()), "days", len(sig), "(299: 247 / 186)")

# all preopen candidates with open ratio + event return (for band partitions)
ev_all = []
for t in range(max(t0, 2), t1):
    cand = preopen_cand(t)
    for i in cand:
        if not np.isfinite(O[t, i]): continue
        x = exit_day(t, int(i), 1)
        if x and x > t:
            ev_all.append(dict(en=t, entry=days[t], yr=int(days[t][:4]), mon=days[t][:7],
                               q=f"{days[t][:4]}Q{(int(days[t][5:7])-1)//3+1}", i=int(i),
                               op=float(O[t, i]/Cf[t-1, i]),
                               r=float(C[x, i]/O[t, i]-1),
                               ew_hold=float(np.prod(1+ew_r[t:x+1])-1)))
alldf = pd.DataFrame(ev_all); alldf["net"] = alldf.r - 0.005
df = alldf[(alldf.op >= 0.96) & (alldf.op <= 0.97)].copy()
df["band"] = (df.op - 0.96) / 0.01
print("PREOPEN_EVENTS executable", len(alldf), "W4_EVENTS", len(df))
ev_r = df.r.to_numpy()
print("EVENT_W4", json.dumps(dict(n=len(df), mean=round(float(ev_r.mean()), 4),
      median=round(float(np.median(ev_r)), 4), win=round(float((ev_r > 0).mean()), 3),
      t=round(float(ev_r.mean()/(ev_r.std(ddof=1)/np.sqrt(len(ev_r)))), 2))))

runs_w4 = {}
for c in COSTS:
    runs_w4[c] = run_w4(sig, c, t0, t1)
    print(f"BASE_W4 cost {c}", json.dumps(summarize_w4(runs_w4[c])), "(299 med 5.3617/3.7996/1.9034)", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])), 4), "(299: 1.3009)")
# random control + weekly t (299口径, for P2 completeness)
pool = {}
for t in range(1, T):
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
def random_w4(cost=0.005):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(1000+sd); tl = []; free = t0
        for en in sorted(sig):
            if en < t0 or en >= t1 or en < free: continue
            idx = [i for i in pool.get(en, []) if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
    return runs
rr_w4 = random_w4()
print("RANDOM_W4 0.5", json.dumps(summarize_w4(rr_w4)))
def wk_log(trades):
    out = {}
    for t in trades:
        y, m, dd = map(int, t["entry"].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0)+math.log(max(1e-12, 1+t["f"]*(t["r"]-t["cost"])))
    return out
def med_run(runs):
    terms = np.array([r["terminal"] for r in runs])
    return runs[int(np.argsort(terms)[len(terms)//2])]
A = wk_log(med_run(runs_w4[0.005])["trades"]); B = wk_log(med_run(rr_w4)["trades"]); E = {}
for t in range(t0, t1):
    y, m, dd = map(int, days[t].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0)+math.log1p(ew_r[t])
for label, other in [("vs_random", B), ("vs_EW", E)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"WEEKLY_T_W4 {label}", json.dumps(dict(weeks=len(ks),
          mean_diff=round(float(diff.mean()), 4),
          t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))


# ---- rolling standalone (P2, 327口径) ----
parts = {}
for y in range(2021, 2027):
    ys = [t for t in range(T) if days[t][:4] == str(y)]
    s_y, e_y = ys[0], min(ys[-1]+1, t1)
    parts[y] = summarize_w4(run_w4(signals_w4(s_y, e_y), 0.005, s_y, e_y))["terminal_median"]
print("ROLLING_W4 yearly standalone 0.5% medians", json.dumps(parts),
      "cum_product_of_medians", round(float(np.prod(list(parts.values()))), 4), "(327 cum 4.1176)")

# ---- 329: extra slippage stress ----
BASE_C = 0.005
ew_term = float(np.prod(1+ew_r[t0:t1]))
seed_trades = [r["trades"] for r in runs_w4[BASE_C]]  # selection cost-independent
print(f"\n== SLIPPAGE STRESS base_cost={BASE_C} EW_terminal={ew_term:.4f} seeds={len(seed_trades)} "
      f"trades_per_seed={[len(t) for t in seed_trades]}")

def terms_at(c, years=None):
    out = []
    for tr in seed_trades:
        eq = 1.0
        for t in tr:
            if years is None or t["yr"] in years:
                eq *= 1+t["f"]*(t["r"]-c)
        out.append(eq)
    return np.array(out)

def summ_at(c):
    terms = terms_at(c)
    med_i = int(np.argsort(terms)[len(terms)//2]); tr = seed_trades[med_i]
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1+t["f"]*(t["r"]-c); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return dict(total_cost=round(c, 4), extra_slip=round(c-BASE_C, 4),
                terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                frac_seeds_gt1=round(float((terms > 1).mean()), 3),
                frac_seeds_gt_EW=round(float((terms > ew_term).mean()), 3),
                max_drawdown_median_seed=round(float(mdd), 4),
                seg_21_23=round(float(np.median(terms_at(c, {2021, 2022, 2023}))), 4),
                seg_24_26=round(float(np.median(terms_at(c, {2024, 2025, 2026}))), 4),
                per_year_median={str(y): round(float(np.median(terms_at(c, {y}))), 4)
                                 for y in range(2021, 2027)})

# sanity: recompute-from-trades must match engine at 1% and a direct rerun at 1.5%
print("CHECK recompute c=0.01 median", round(float(np.median(terms_at(0.01))), 4), "(BASE 1.9034)")
direct = run_w4(sig, 0.015, t0, t1)
print("CHECK direct run c=0.015 median", summarize_w4(direct)["terminal_median"],
      "recompute", round(float(np.median(terms_at(0.015))), 4))

for s in (0.0, 0.002, 0.005, 0.01):
    c = BASE_C+s
    ev_net = df.r.to_numpy()-c
    print(f"SLIP extra={s} total_cost={c}", json.dumps(summ_at(c)),
          "event", json.dumps(dict(n=len(df), net_mean=round(float(ev_net.mean()), 4),
          net_median=round(float(np.median(ev_net)), 4),
          win_net=round(float((ev_net > 0).mean()), 3))), flush=True)

print("SLIP_GRID extra -> terminal_median/p10/seg24_26:")
for s in np.arange(0.0, 0.0201, 0.002):
    c = BASE_C+float(s)
    print(f"  extra={s:.3f} med={np.median(terms_at(c)):.4f} "
          f"p10={np.percentile(terms_at(c), 10):.4f} "
          f"seg24_26={np.median(terms_at(c, {2024, 2025, 2026})):.4f}")

def bisect_decreasing(fn, target, lo=-0.02, hi=0.10, tol=1e-7):
    flo, fhi = fn(lo)-target, fn(hi)-target
    if flo < 0 or fhi > 0:
        return None  # no crossing in bracket
    for _ in range(80):
        mid = (lo+hi)/2
        if fn(mid) > target: lo = mid
        else: hi = mid
        if hi-lo < tol: break
    return (lo+hi)/2

def be(label, fn, target=1.0):
    c = bisect_decreasing(fn, target)
    if c is None:
        print(f"BREAKEVEN {label} target={target} no_crossing_in_total_cost[-0.02,0.10] "
              f"value_at_base={fn(BASE_C):.4f}")
    else:
        print(f"BREAKEVEN {label} target={target} total_cost={c:.4f} extra_slip={c-BASE_C:.4f} "
              f"check_value={fn(c):.4f}")
    return c

be("terminal_median=1", lambda c: float(np.median(terms_at(c))))
be("terminal_p10=1", lambda c: float(np.percentile(terms_at(c), 10)))
be("terminal_median=EW", lambda c: float(np.median(terms_at(c))), target=ew_term)
be("seg_21_23_median=1", lambda c: float(np.median(terms_at(c, {2021, 2022, 2023}))))
be("seg_24_26_median=1", lambda c: float(np.median(terms_at(c, {2024, 2025, 2026}))))
for y in range(2021, 2027):
    be(f"year{y}_factor_median=1", lambda c, y=y: float(np.median(terms_at(c, {y}))))
# event-layer break-even: gross mean - total cost = 0  =>  extra = gross_mean - base
for lab, g in [("all", df), ("2021-23", df[df.yr <= 2023]), ("2024-26", df[df.yr >= 2024]),
               ("2026", df[df.yr == 2026])]:
    gm = float(g.r.mean())
    print(f"BREAKEVEN event_mean {lab} n={len(g)} gross_mean={gm:.4f} "
          f"total_cost={gm:.4f} extra_slip={gm-BASE_C:.4f} net_mean_at_base={gm-BASE_C:.4f}")

# secondary: price-impact split (entry +s/2, exit -s/2, lot recomputed) + base cost
def terms_price_impact(s):
    out = []
    for tr in seed_trades:
        eq = 1.0
        for t in tr:
            en, x, i = t["en"], t["ex"], t["i"]
            entry = O[en, i]*(1+s/2); f = lot_fraction(entry)
            r2 = C[x, i]*(1-s/2)/entry-1
            eq *= 1+f*(r2-BASE_C)
        out.append(eq)
    return np.array(out)
for s in (0.0, 0.002, 0.005, 0.01):
    tp = terms_price_impact(s)
    print(f"PRICE_IMPACT extra={s} terminal_median={np.median(tp):.4f} "
          f"p10={np.percentile(tp, 10):.4f} p90={np.percentile(tp, 90):.4f} "
          f"frac_gt1={(tp > 1).mean():.3f} (additive med {np.median(terms_at(BASE_C+s)):.4f})")
s_be = bisect_decreasing(lambda s: float(np.median(terms_price_impact(s))), 1.0)
print(f"BREAKEVEN price_impact terminal_median=1 extra_slip={s_be:.4f}" if s_be is not None
      else "BREAKEVEN price_impact no crossing")
print("TRIALS: 1 fixed W4 rule x 30 seeds; extra slippage 0/0.2/0.5/1% + grid/bisection "
      "are a stress curve on that rule, no level selected, no parameter search")
print("DONE 329")
