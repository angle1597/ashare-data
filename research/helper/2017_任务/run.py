#!/usr/bin/env python3
"""2017 panic leg split-half + slippage.

Frozen definition found by grep in ~/workspace/18w-work/11_holding_sim.py:
  R2 panic-ALL-5: panic day = main-board real non-ST limit-down >=50;
     next-day OPEN buy among ALL buyable, hold 5d close exit, random 1 stock.
  R3 panic-P4-5 : same, candidate = P4 (r20 bottom10% AND 5/60 vol-ratio
     bottom30% on panic day), hold 5d.
  R4 panic-P4-10: same as R3, hold 10d.
All three frozen legs are run (no picking). Buyable filter / exit deferral
verbatim from 11_holding_sim.py. Data v2 as tasked. Window 2021-01-04..2026-11-30.
Split: code last digit odd/even (full also printed). 30 seeds, single stock,
non-overlapping (skip panic if still holding). Net factor per trade =
(C_exit/O_entry)*(1-cost)*(1-slip); cost in {0.25,0.5,1}%, slip in {0,0.5,1}%
(round-trip extra drag, assumption stated in report).
Trials: 3 legs x 3 universes(full/odd/even) x 9 cost-slip = 81 combos x 30 seeds.
"""
import hashlib, pathlib
import numpy as np

DATA = pathlib.Path.home()/"workspace/18w-work/data/cache_full5_v2.npz"
BS = pathlib.Path.home()/"workspace/18w-work/bs_aligned_v2.npz"
for p in (DATA, BS):
    print(p, "sha256="+hashlib.sha256(p.read_bytes()).hexdigest())
d = np.load(DATA, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; didx = {x: i for i, x in enumerate(days)}
bs = np.load(BS, allow_pickle=False); ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == [str(x) for x in d["days"]] and list(bs["syms"]) == syms
yrs = np.array([int(x[:4]) for x in days])
s, e = didx["2021-01-04"], didx["2026-11-30"]
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}")

main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"funnel main_board={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LD = valid & (R <= -0.095)
nDN = (LD & ~ISST & valid).sum(1)
panic_days = [t for t in range(s, e) if nDN[t] >= 50]
print(f"funnel panic_days(LD nonST>=50)={len(panic_days)} by_year=" +
      str({y: int(sum(yrs[t]==y for t in panic_days)) for y in range(2021,2027)}))
print("panic_dates=" + ",".join(days[t] for t in panic_days))

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
csV = np.cumsum(np.where(valid, V, 0.0), axis=0); cnA = np.cumsum(valid.astype(float), axis=0)
V5[5:] = (csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5], 1)
V60[60:] = (csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60], 1)
with np.errstate(invalid='ignore', divide='ignore'):
    vr = V5/V60

def qrank(X, msk):
    out = np.full(N, np.nan); idx = np.where(msk & np.isfinite(X))[0]
    if len(idx): out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out

def open_buyable(t, i):
    en = t+1
    if en >= T or not np.isfinite(O[en, i]): return False
    return O[en, i] < Cf[t, i]*1.095 and O[en, i] > Cf[t, i]*0.908

parity = np.array([int(x[-1]) % 2 for x in syms])  # 1 odd, 0 even
groups = {}
for t in panic_days:
    U = main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(amt20[t])
    q20 = qrank(r20[t], U); qv = qrank(vr[t], U)
    p4 = U & (q20 <= 0.10) & (qv <= 0.30)
    groups[t] = dict(
        ALL=[int(i) for i in np.where(U)[0] if open_buyable(t, i)],
        P4=[int(i) for i in np.where(p4)[0] if open_buyable(t, i)],
        U=int(U.sum()))
for g in ("ALL","P4"):
    sizes = [len(groups[t][g]) for t in panic_days]
    print(f"funnel {g} buyable/day median={np.median(sizes):.0f} min={min(sizes)} max={max(sizes)} "
          f"odd_med={np.median([sum(parity[i]==1 for i in groups[t][g]) for t in panic_days]):.0f} "
          f"even_med={np.median([sum(parity[i]==0 for i in groups[t][g]) for t in panic_days]):.0f}")
print(f"funnel U/day median={np.median([groups[t]['U'] for t in panic_days]):.0f}")

def exit_close(en, i, hold):
    x = en + hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def trades_for(seed, group, hold, par):
    """par: None full, 1 odd, 0 even. Returns list (en, ex, i, gross_factor)."""
    rng = np.random.default_rng(seed); tl = []; free = s; skipped_overlap = 0; skipped_exit = 0
    for t in panic_days:
        en = t+1
        if en < free or en >= e:
            skipped_overlap += 1; continue
        idx = [i for i in groups[t][group] if par is None or parity[i] == par]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_close(en, i, hold)
        if x is None or x <= en or x > e:
            skipped_exit += 1; continue
        tl.append((en, x, i, float(C[x, i]/O[en, i]))); free = x+1
    return tl, skipped_overlap, skipped_exit

def equity_dd(tl, cost, slip):
    eq = np.ones(e-s+1); cap = 1.0; ti = 0; cur = None
    for t in range(s, e+1):
        while ti < len(tl) and tl[ti][0] == t:
            cur = (tl[ti], cap); ti += 1
        if cur is not None:
            (en, x, i, gf), base = cur
            if t <= x:
                eq[t-s] = base*Cf[t, i]/O[en, i]
                if t == x:
                    cap = base*gf*(1-cost)*(1-slip); eq[t-s] = cap; cur = None
            else:
                cur = None; eq[t-s] = cap
        else:
            eq[t-s] = cap
    peak = np.maximum.accumulate(eq)
    return float(cap), float((eq/np.maximum(peak,1e-12)-1).min())

def seg_prod(tl, cost, slip, pred):
    fac = [gf*(1-cost)*(1-slip) for en,x,i,gf in tl if pred(yrs[en])]
    return float(np.prod(fac)) if fac else float("nan"), len(fac)

def week_t(tl, cost, slip):
    wk = {}
    for en,x,i,gf in tl:
        import datetime
        iso = datetime.date.fromisoformat(days[en]).isocalendar()
        wk.setdefault((iso[0], iso[1]), []).append(gf*(1-cost)*(1-slip)-1)
    w = np.array([np.mean(v) for v in wk.values()])
    if len(w) < 3 or w.std(ddof=1) == 0: return len(w), float("nan"), float("nan")
    return len(w), float(w.mean()), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))

LEGS = [("ALL-5","ALL",5), ("P4-5","P4",5), ("P4-10","P4",10)]
COSTS = [0.0025, 0.005, 0.01]; SLIPS = [0.0, 0.005, 0.01]
print("trials=3 legs x 3 universes x 9 cost-slip = 81 combos x 30 seeds (no picking)")

summary = {}
for leg, group, hold in LEGS:
    for par, pname in [(None,"full"), (1,"odd"), (0,"even")]:
        tls = [trades_for(sd, group, hold, par)[0] for sd in range(30)]
        ns = [len(tl) for tl in tls]
        # median seed at cost .5 slip 0
        terms05 = np.array([equity_dd(tl, .005, 0)[0] for tl in tls])
        med = int(np.argsort(terms05)[15])
        print(f"\n== {leg} {pname} trades/seed median={np.median(ns):.0f} min={min(ns)} max={max(ns)} median_seed={med}")
        for slip in SLIPS:
            row = []
            for cost in COSTS:
                terms = np.array([equity_dd(tl, cost, slip)[0] for tl in tls])
                row.append(f"cost{cost*100:g}%: med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")
            print(f"  slip{slip*100:g}% | " + " | ".join(row))
        dds = np.array([equity_dd(tl, .005, 0)[1] for tl in tls])
        print(f"  @cost0.5 slip0 maxDD median={np.median(dds):.4f} p10={np.percentile(dds,10):.4f} p90={np.percentile(dds,90):.4f} medseedDD={dds[med]:.4f}")
        for name, pred in [("2021-23", lambda y: y<=2023), ("2024-26", lambda y: y>=2024)]:
            vals = [seg_prod(tl, .005, 0, pred) for tl in tls]
            print(f"  seg {name} terminal median={np.median([v[0] for v in vals]):.4f} n_med={np.median([v[1] for v in vals]):.0f}")
        yrs_out = []
        for y in range(2021,2027):
            vals = [seg_prod(tl, .005, 0, lambda yy, y=y: yy==y)[0] for tl in tls]
            cnt = np.median([seg_prod(tl, .005, 0, lambda yy, y=y: yy==y)[1] for tl in tls])
            yrs_out.append(f"{y}:{np.median(vals):.4f}(n{cnt:.0f})")
        print("  yearly @0.5/0 " + " ".join(yrs_out))
        nw, wm, wt = week_t(tls[med], .005, 0)
        gross = np.array([gf-1 for en,x,i,gf in tls[med]])
        print(f"  medseed week_eq n_weeks={nw} mean_net={wm:.4%} t={wt:.3f} trade_gross_mean={gross.mean():.4%} median={np.median(gross):.4%} win_net={np.mean([gf*.995>1 for en,x,i,gf in tls[med]]):.3f}")
        summary[(leg,pname)] = (float(np.median(terms05)), tls, med)

# control: PIT equal-weight (359) daily rebalance gross, window s..e
elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1]>=3) & valid[1:]
rets = []
for t in range(s, e+1):
    idx = elig[t]; rets.append(float(np.mean(R[t, idx])) if idx.sum() else 0.0)
rets = np.array(rets); eq = np.cumprod(1+rets)
peak = np.maximum.accumulate(eq); dd = float((eq/peak-1).min())
print(f"\ncontrol PIT-EW gross terminal={eq[-1]:.4f} maxDD={dd:.4f} days={len(rets)}")
for name, pred in [("2021-23", lambda y: y<=2023), ("2024-26", lambda y: y>=2024)]:
    m = np.array([pred(yrs[t]) for t in range(s,e+1)])
    print(f"control seg {name}={np.prod(1+rets[m]):.4f}")
print("control yearly " + " ".join(
    f"{y}:{np.prod(1+rets[np.array([yrs[t]==y for t in range(s,e+1)])]):.4f}" for y in range(2021,2027)))
# P4 vs ALL timing control: paired seeds, same cost, terminal diff (descriptive)
for leg in ("P4-5","P4-10"):
    for pname in ("full","odd","even"):
        a = np.array([equity_dd(tl,.005,0)[0] for tl in summary[(leg,pname)][1]])
        b = np.array([equity_dd(tl,.005,0)[0] for tl in summary[("ALL-5",pname)][1]])
        diff = np.log(a)-np.log(b)
        print(f"paired logdiff {leg}-{ 'ALL-5'} {pname}: mean={diff.mean():.4f} t={diff.mean()/(diff.std(ddof=1)/np.sqrt(30)):.3f} (seed-pairing descriptive, overlapping panic episodes not independent)")
print("\nchecks: funnel printed; exit deferral on LD/missing; x>e skipped; no threshold scan; no pass claim")
