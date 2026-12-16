#!/usr/bin/env python3
"""5010 shuffle test (overfit self-check), candidate 548 only.

62/632/W4 have no per-trade ledger available here -> HOLD, not reconstructed.
548 ledger: 18w-work/548b_qturn_events.csv (153 buyable events, hold5).

Frozen口径 (chosen before seeing shuffle terminals):
- Same stock, entry day permuted without replacement within the multiset of the
  153 real entry days (sample trading days). This keeps trade count, hold
  structure (buy open en, sell close en+4, defer<=60d if limit-down/no close)
  and calendar clustering identical to the real basket; uniform draws over all
  window days would spread entries out and inflate sequential basket trades
  from 29 to 100+, making terminals incomparable.
- Permuted candidate must pass the same buyability gates as 548 (finite open,
  point-in-time non-ST, prev close>=3, open<1.095*prev close, 100-share lot
  within 10000, sellable exit); ineligible candidates are dropped (counted).
- Basket identical to 548: chronological, non-overlapping, one random pick per
  entry day, factor 1+f*(r-cost), f=lot*open/10000.
- 1000 replicates, master seed 5010. Real terminal = median over basket seeds
  0..29 (replicated from ledger, must equal 1.9259 at 0.5% cost).
- Entry days all <=2026-11-02 (ledger max); panel ends 2026-12-08, so the
  post-2026-12-09 isST-missing segment is never sampled.
Self-check only: creates no new candidate, formal_pass=0 regardless.
"""
import hashlib, json
import numpy as np, pandas as pd
from pathlib import Path

W = Path.home() / "workspace"
WORK = W / "18w-work"
CAP = 10000.0
COSTS = (0.0025, 0.005, 0.01)
NREP = 1000
SEED = 5010

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

assert sha(WORK / "data/cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605", "cache SHA STOP"
assert sha(WORK / "bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf", "bs SHA STOP"
print("SHA GATE PASSED")

d = np.load(WORK / "data/cache_full5_v2.npz", allow_pickle=False)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(WORK / "bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
di = {x: i for i, x in enumerate(days)}
si = {s: i for i, s in enumerate(syms)}
print(f"panel {T}x{N} {days[0]}..{days[-1]}")

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N))
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
sell = np.isfinite(C) & (R > -0.095)
nxt = np.full((T, N), T - 1, dtype=np.int32)
cur = np.full(N, T - 1, dtype=np.int32)
for t in range(T - 1, -1, -1):
    cur = np.where(sell[t], t, cur)
    nxt[t] = cur

def trade_at(en, i):
    """548 buyability gates + hold5 trade; None if ineligible."""
    o = O[en, i]
    if not np.isfinite(o) or o <= 0:
        return None
    if isST[en, i] or Cf[en - 1, i] < 3 or o >= 1.095 * Cf[en - 1, i]:
        return None
    sh = int(CAP // (o * 100)) * 100
    if sh <= 0:
        return None
    ex = min(int(nxt[min(en + 4, T - 1), i]), min(en + 4 + 60, T - 1))
    if not (np.isfinite(C[ex, i]) and R[ex, i] > -0.095):
        return None
    return dict(en=int(en), ex=int(ex), i=int(i), f=float(sh * o / CAP),
                r=float(C[ex, i] / o - 1), yr=int(days[en][:4]))

def basket(by_day, rng, cost):
    free, cap, taken = -1, 1.0, []
    for en in sorted(by_day):
        if en <= free:
            continue
        lst = by_day[en]
        tr = lst[int(rng.integers(len(lst)))]
        taken.append(tr)
        free = tr["ex"]
        cap *= 1 + tr["f"] * (tr["r"] - cost)
    return cap, taken

# --- real 548 basket replicated from ledger ---
e = pd.read_csv(WORK / "548b_qturn_events.csv")
assert len(e) == 153
ens = np.array([di[x] for x in e.date])
idx = np.array([si[s] for s in e.sym])
print(f"ledger events=153 stocks={e.sym.nunique()} entry {e.date.min()}..{e.date.max()} "
      f"entry_days={e.date.nunique()} defer_days={sorted(e.defer_days.unique())}")
real_by = {}
for en, i, (_, row) in zip(ens, idx, e.iterrows()):
    tr = trade_at(int(en), int(i))
    assert tr is not None, "real event ineligible under gates"
    assert abs(tr["r"] - row.r) < 1e-9 and abs(O[en, i] - row.open) < 1e-9, "ledger mismatch"
    real_by.setdefault(int(en), []).append(tr)
print("ledger r/open reproduced from panel for all 153 events")

real = {}
for cost in COSTS:
    terms, nts, dds, seg, yr = [], [], [], {"21-23": [], "24-26": []}, {}
    for sd in range(30):
        cap, taken = basket(real_by, np.random.default_rng(sd), cost)
        terms.append(cap)
        nts.append(len(taken))
        eq = np.cumprod([1 + x["f"] * (x["r"] - cost) for x in taken])
        dds.append(float(np.min(eq / np.maximum.accumulate(eq) - 1)))
        for name, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
            sub = [1 + x["f"] * (x["r"] - cost) for x in taken if m(x["yr"])]
            seg[name].append(float(np.prod(sub)) if sub else np.nan)
        for y in range(2021, 2027):
            sub = [1 + x["f"] * (x["r"] - cost) for x in taken if x["yr"] == y]
            yr.setdefault(y, []).append(float(np.prod(sub)) if sub else np.nan)
    real[cost] = dict(median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                      p90=float(np.percentile(terms, 90)), trades_median=int(np.median(nts)),
                      dd_median=float(np.median(dds)),
                      seg={k: float(np.nanmedian(v)) for k, v in seg.items()},
                      yr={y: float(np.nanmedian(v)) for y, v in yr.items()})
    print(f"REAL cost={cost:.4f} median={real[cost]['median']:.4f} p10={real[cost]['p10']:.4f} "
          f"p90={real[cost]['p90']:.4f} trades={real[cost]['trades_median']} "
          f"dd_median={real[cost]['dd_median']:.4f} seg21-23={real[cost]['seg']['21-23']:.4f} "
          f"seg24-26={real[cost]['seg']['24-26']:.4f} "
          f"yr=" + " ".join(f"{y}:{real[cost]['yr'][y]:.4f}" for y in range(2021, 2027)))
assert abs(real[0.005]["median"] - 1.9259) < 5e-5, "real median != 1.9259"

# weekly equal-weight t on event net returns (0.5% cost)
ev = pd.DataFrame([dict(date=days[en], net=tr["r"] - 0.005)
                   for en, lst in real_by.items() for tr in lst])
ev["week"] = pd.to_datetime(ev.date).dt.strftime("%G-W%V")
wk = ev.groupby("week").net.mean()
t_wk = float(wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))))
print(f"event net mean={ev.net.mean():.4f} median={ev.net.median():.4f} "
      f"hit={(ev.net > 0).mean():.3f} weeks={len(wk)} weekly_t={t_wk:.3f}")

orig = json.load(open(WORK / "548_qturn_lowcold.json"))["grids"]["A_hold5"]["basket"]
print(f"548 original same-day-random control median={orig['random_median']} "
      f"increment={orig['random_increment']} (prior file, not rerun)")

# --- shuffle: permute entry days among the 153 events, same stock ---
rng = np.random.default_rng(SEED)
sh_terms = {c: [] for c in COSTS}
elig_counts, trade_counts = [], []
for rep in range(NREP):
    perm = rng.permutation(ens)
    by = {}
    n_elig = 0
    for en, i in zip(perm, idx):
        tr = trade_at(int(en), int(i))
        if tr is None:
            continue
        n_elig += 1
        by.setdefault(int(en), []).append(tr)
    elig_counts.append(n_elig)
    # one basket draw per replicate; terminals at all costs from same trades
    _, taken = basket(by, rng, 0.005)
    trade_counts.append(len(taken))
    for c in COSTS:
        sh_terms[c].append(float(np.prod([1 + x["f"] * (x["r"] - c) for x in taken])))

elig_counts = np.array(elig_counts)
trade_counts = np.array(trade_counts)
print(f"SHUFFLE reps={NREP} seed={SEED} eligible mean={elig_counts.mean():.2f} "
      f"min={elig_counts.min()} max={elig_counts.max()} (real 153) "
      f"trades mean={trade_counts.mean():.2f} median={int(np.median(trade_counts))} "
      f"min={trade_counts.min()} max={trade_counts.max()} (real {real[0.005]['trades_median']})")
for c in COSTS:
    v = np.array(sh_terms[c])
    rv = real[c]["median"]
    pct = float(np.mean(v <= rv) * 100)
    pval = float((1 + np.sum(v >= rv)) / (NREP + 1))
    print(f"SHUFFLE cost={c:.4f} median={np.median(v):.4f} p5={np.percentile(v,5):.4f} "
          f"p95={np.percentile(v,95):.4f} max={v.max():.4f} frac_lt_1={np.mean(v<1):.3f} "
          f"real={rv:.4f} real_percentile={pct:.1f} p_ge_real={pval:.4f} "
          f"n_ge_real={int(np.sum(v>=rv))}")
print("HOLD 62/632/W4: no per-trade ledger available, not reconstructed")
print("formal_pass=0 (self-check only, no new candidate; 548 status unchanged)")
print("DONE 5010")
