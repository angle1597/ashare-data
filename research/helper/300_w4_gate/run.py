#!/usr/bin/env python3
"""300: W4 + 62 gate (main-board EW level > 20d MA) - does it fix 2026? One cell, no search.
W4 engine verbatim from helper-299/291: main board, point-in-time isST, t-1 limit-up
(>=9.5%) & t-2 not, rp60<=0.5, price>=3; t open 0.96-0.97 of prev close buy;
exit en+1 close (limit-down/missing extend). T+1 executable. Costs 0.25/0.5/1%.
Gate series verbatim from helper-291 rule62: Rc = close ret clipped (|R|>0.25 -> 0);
mret[t] = mean Rc[t] over main & traded & ~bad; lvl=cumprod(1+mret);
ma20 = rolling20 mean(lvl); above[t] = lvl[t] > ma20[t].
TIMING (no lookahead): rule62 buys at T+1 CLOSE and checks above[T+1] (known at that
close). W4 buys at t OPEN, so the last known gate value is above[t-1] (t-1 close,
the limit-up day). Using above[t] for an open fill would be lookahead. Same series,
lagged to last observable close. Variant: keep signal day t iff above[t-1].
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from collections import defaultdict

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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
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
# W4 EW benchmark (299口径, weekly t only)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
# 62 gate series (291口径 verbatim)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
print(f"GATE62 lvl_end={lvl[-1]:.4f} above_share_all={above.mean():.3f} "
      f"(291 BENCH62 lvl ratio check in report)")

COSTS = (0.0025, 0.005, 0.01); CAPITAL = 10000.0
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL//(p*100))*100
    return (sh*p/CAPITAL) if sh > 0 else 0.0
def signals_w4(t0, t1, gated=False):
    sig = {}
    for t in range(max(t0, 2), t1):
        if gated and not above[t-1]: continue
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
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
def mdd_of(trades):
    eq = peak = 1.0; mdd = 0.0
    for t in trades:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return mdd
def summarize_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2])
    def seg_prod(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] in years]))
                if any(t["yr"] in years for t in r["trades"]) else 1.0 for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                max_drawdown_median_seed=round(float(mdd_of(runs[med_i]["trades"])), 4),
                max_drawdown_median=round(float(np.median([mdd_of(r["trades"]) for r in runs])), 4),
                seg_21_23=seg_prod({2021, 2022, 2023}), seg_24_26=seg_prod({2024, 2025, 2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021, 2027)})

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]
sig_all = signals_w4(t0, t1, gated=False)
sig_gate = signals_w4(t0, t1, gated=True)
for lab, sig in [("W4", sig_all), ("W4_GATE62", sig_gate)]:
    print(f"SIGNALS {lab}", sum(len(v) for v in sig.values()), "days", len(sig),
          "(299 W4: 247 / 186)")
# gate state on signal days / all days, by year
print("\n== GATE STATE ==")
for y in range(2021, 2027):
    yd = [t for t in range(t0, t1) if days[t][:4] == str(y)]
    sd_all = [t for t in sig_all if days[t][:4] == str(y)]
    print(f"GATE {y}", json.dumps(dict(
        trading_days=len(yd), gate_open_share_alldays=round(float(np.mean([above[t-1] for t in yd])), 3),
        sig_days=len(sd_all), sig_days_gate_open=int(sum(1 for t in sd_all if above[t-1])),
        signals=sum(len(sig_all[t]) for t in sd_all),
        signals_gate_open=sum(len(sig_all[t]) for t in sd_all if above[t-1]),
        signals_gate_closed=sum(len(sig_all[t]) for t in sd_all if not above[t-1]))))

def events(sig):
    ev = []
    for en, idxs in sig.items():
        for i in idxs:
            x = exit_day(en, i, 1)
            if x and x > en and np.isfinite(O[en, i]):
                ev.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), i=int(i),
                               r=float(C[x, i]/O[en, i]-1), gate=bool(above[en-1])))
    return ev
ev_all = events(sig_all); ev_gate = events(sig_gate)
def estat(evs):
    if not evs: return dict(n=0)
    r = np.array([e["r"] for e in evs])
    return dict(n=len(evs), gross_mean=round(float(r.mean()), 4),
                net025=round(float(r.mean()-0.0025), 4), net05=round(float(r.mean()-0.005), 4),
                net10=round(float(r.mean()-0.01), 4), median_gross=round(float(np.median(r)), 4),
                win_net05=round(float((r-0.005 > 0).mean()), 3),
                t_gross=round(float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))), 2) if len(r) > 1 else None)
print("\n== EVENT LAYER ==")
for lab, ev in [("W4", ev_all), ("W4_GATE62_kept", ev_gate),
                ("FILTERED_OUT_gate_closed", [e for e in ev_all if not e["gate"]])]:
    print(f"EVENT {lab} ALL", json.dumps(estat(ev)))
    print(f"EVENT {lab} HIST2021-25", json.dumps(estat([e for e in ev if e["yr"] <= 2025])))
    print(f"EVENT {lab} 2026", json.dumps(estat([e for e in ev if e["yr"] == 2026])))
    print(f"EVENT {lab} SEG21-23", json.dumps(estat([e for e in ev if e["yr"] <= 2023])),
          f"SEG24-26", json.dumps(estat([e for e in ev if e["yr"] >= 2024])))
    for y in range(2021, 2027):
        print(f"EVENT {lab} {y}", json.dumps(estat([e for e in ev if e["yr"] == y])))
# 2026 monthly kept vs filtered
print("\n== 2026 MONTHLY kept/filtered (net05) ==")
for m in range(1, 12):
    mon = f"2026-{m:02d}"
    k = [e for e in ev_gate if e["entry"][:7] == mon]
    f = [e for e in ev_all if e["entry"][:7] == mon and not e["gate"]]
    print(f"MON26 {mon} kept", json.dumps(estat(k)), "filtered", json.dumps(estat(f)))

print("\n== PORTFOLIO (30 seeds, single stock, lot-rounded) ==")
runs = {}
for lab, sig in [("W4", sig_all), ("W4_GATE62", sig_gate)]:
    for c in COSTS:
        runs[(lab, c)] = run_w4(sig, c, t0, t1)
        print(f"BASE {lab} cost {c}", json.dumps(summarize_w4(runs[(lab, c)])),
              "(299 W4 med 5.3617/3.7996/1.9034)" if lab == "W4" else "", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])), 4), "(299: 1.3009)")
# random control on gated days too (same pool口径 as 299) for weekly t reference
pool = {}
for t in range(1, T):
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
def random_w4(sig, cost=0.005):
    out = []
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
        out.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
    return out
def wk_log(trades):
    out = {}
    for t in trades:
        y, m, dd = map(int, t["entry"].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0)+math.log(max(1e-12, 1+t["f"]*(t["r"]-t["cost"])))
    return out
def med_run(rr):
    terms = np.array([r["terminal"] for r in rr])
    return rr[int(np.argsort(terms)[len(terms)//2])]
E = {}
for t in range(t0, t1):
    y, m, dd = map(int, days[t].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0)+math.log1p(ew_r[t])
wk = {}
for lab, sig in [("W4", sig_all), ("W4_GATE62", sig_gate)]:
    rr = random_w4(sig)
    print(f"RANDOM {lab} 0.5 (same signal days)", json.dumps(summarize_w4(rr)))
    A = wk_log(med_run(runs[(lab, 0.005)])["trades"]); wk[lab] = A
    B = wk_log(med_run(rr)["trades"])
    for name, other in [("vs_random", B), ("vs_EW", E)]:
        ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
        print(f"WEEKLY_T {lab} {name}", json.dumps(dict(weeks=len(ks),
              mean_diff=round(float(diff.mean()), 4),
              t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))
# paired weekly gated-minus-original, union weeks (0 fill), median seeds 0.5%
ks = sorted(set(wk["W4"]) | set(wk["W4_GATE62"]))
diff = np.array([wk["W4_GATE62"].get(k, 0.0)-wk["W4"].get(k, 0.0) for k in ks])
print("WEEKLY_T PAIRED gate-minus-W4 union0fill", json.dumps(dict(weeks=len(ks),
      mean_diff=round(float(diff.mean()), 4),
      t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))
ks26 = [k for k in ks if k[0] == 2026]
diff26 = np.array([wk["W4_GATE62"].get(k, 0.0)-wk["W4"].get(k, 0.0) for k in ks26])
print("WEEKLY_T PAIRED 2026-only", json.dumps(dict(weeks=len(ks26),
      mean_diff=round(float(diff26.mean()), 4) if len(diff26) else None,
      t=round(float(diff26.mean()/(diff26.std(ddof=1)/np.sqrt(len(diff26)))), 2)
      if len(diff26) > 1 and diff26.std(ddof=1) > 0 else None)))
# rolling fixed-param yearly standalone 0.5%
for lab, gated in [("W4", False), ("W4_GATE62", True)]:
    cum = 1.0; parts = {}
    for y in range(2021, 2027):
        ys = [t for t in range(T) if days[t][:4] == str(y)]
        s_y, e_y = ys[0], min(ys[-1]+1, t1)
        sy = summarize_w4(run_w4(signals_w4(s_y, e_y, gated=gated), 0.005, s_y, e_y))
        parts[y] = sy["terminal_median"]; cum *= sy["terminal_median"]
    print(f"ROLLING {lab} fixed-param yearly standalone 0.5% medians", json.dumps(parts),
          "cum_product_of_medians", round(cum, 4))
print("TRIALS: 1 cell (W4 vs W4+62gate), no parameter search; 30 seeds x 3 costs x 2 variants; gate threshold/series fixed from 62")
print("DONE 300")
