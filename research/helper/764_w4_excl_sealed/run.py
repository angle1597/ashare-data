#!/usr/bin/env python3
"""764 W4 excluding sealed limit-up samples: terminal & t (paper only).

W4 mechanics verbatim from 18w-work/44_w4_executability.py (round 28):
signal day t-1 limit-up (close ret>=9.5% on forward-filled close), rp60<=0.5,
main board, PIT isST=0, close>=3; entry t open if open/close[t-1] in
[0.96,0.97] (low open 3-4%); exit t+1 close deferred past missing /
limit-down close; single stock, 10k capital, 100-share lot fraction,
two-pass run_single, seeds 0-29, window entry 2021-01-04..2026-11-30.
Two signal definitions (task text vs 44 differ by one day, both reported):
  A = 44 original: no limit-up on t-2 only.
  B = task literal: no limit-up on t-2 AND t-3 ("prior 2 days none").
Main panel: daily_bs.parquet raw prices, tradestatus=0 masked to NaN,
universe = parquet codes (3397; cache_full5_v2 has 49 extra delisted syms
absent from parquet -- cache panel A baseline/S2/B2/U2 printed as anchor
sensitivity vs 44's 247 signals / 3.7996x).
Sealed flags per signal (exit day x = actual deferred exit day, entry day en):
  S1 sell one-word LU : O=H=L=C on x and R[x]>=0.095
  S2 sell sealed close: H=C on x and R[x]>=0.095   (includes S1)
  S3 sell close LU    : R[x]>=0.095                (includes S2)
  B1 buy one-word LU  : O=H=L=C on en and R[en]>=0.095 (expect 0: open band)
  B2 buy sealed close : H=C on en and R[en]>=0.095 (includes B1)
  B3 buy close LU     : R[en]>=0.095               (includes B2)
  U2 = S2|B2, U3 = S3|B3.  Buy-open sealed (open/prevclose>=1.095) counted too.
Exclusion main caliber: post-hoc drop of flagged taken trades per seed
(no replacement; diagnostic attribution -- sealed status is future info at
entry open, NOT a tradable rule). Appendix: signal-filter rerun (flagged
signals removed before portfolio run, replacement trades may enter).
Weekly t: event-layer net returns (r-cost, no lot fraction) grouped by ISO
week of entry; weekly equal-weight mean; t over weeks with >=1 trade.
Costs 0.25%/0.5%/1% (0.5% main). No parameter search.
"""
import os, warnings
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")

CAPITAL = 10_000.0
COSTS = (0.0025, 0.005, 0.01)
EQ = 1e-6

def load_parquet():
    path = os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet")
    df = pd.read_parquet(path, columns=["date", "code", "open", "high", "low",
                                        "close", "tradestatus", "isST"])
    days = sorted(df["date"].unique()); syms = sorted(df["code"].unique())
    di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
    T, N = len(days), len(syms)
    ti = df["date"].map(di).to_numpy(); ii = df["code"].map(si).to_numpy()
    arrs = {}
    for name, col in [("O", "open"), ("H", "high"), ("L", "low"), ("C", "close")]:
        a = np.full((T, N), np.nan); a[ti, ii] = df[col].to_numpy(float); arrs[name] = a
    ISST = np.zeros((T, N), bool); ISST[ti, ii] = df["isST"].to_numpy().astype(bool)
    susp = np.zeros((T, N), bool); susp[ti, ii] = df["tradestatus"].to_numpy() == 0
    for a in arrs.values():
        a[susp] = np.nan
    print(f"PANEL764 parquet T={T} N={N} {days[0]}..{days[-1]} susp_masked={int(susp.sum())}")
    return arrs["O"], arrs["C"], arrs["H"], arrs["L"], ISST, days, syms

def load_cache():
    W = os.path.expanduser("~/workspace/18w-work")
    d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
    O, C, H, L = (d[k].astype(float) for k in "OCHL")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    b = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
    ISST = b["isST"].astype(bool)
    assert list(b["days"]) == days and list(b["syms"]) == syms
    print(f"PANEL764 cache T={C.shape[0]} N={C.shape[1]} {days[0]}..{days[-1]}")
    return O, C, H, L, ISST, days, syms

class Panel:
    def __init__(self, O, C, H, L, ISST, days, syms):
        self.O, self.C, self.H, self.L, self.ISST = O, C, H, L, ISST
        self.days, self.syms = days, syms
        self.T, self.N = C.shape
        self.didx = {x: i for i, x in enumerate(days)}
        self.s, self.e = self.didx["2021-01-04"], self.didx["2026-11-30"]
        self.main = np.array([x[-6:][:3] in ("600", "601", "603", "605",
                                              "000", "001", "002", "003") for x in syms])
        Cf = C.copy()
        for t in range(1, self.T):
            m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
        self.Cf = Cf
        R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
        R[~np.isfinite(R)] = 0; R[0] = 0
        self.R = R
        self.valid = np.isfinite(C) & (np.abs(R) <= 0.25)
        self.LU = self.valid & (R >= 0.095)
        H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
        L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
        with np.errstate(invalid="ignore", divide="ignore"):
            self.rp60 = (Cf - L60) / (H60 - L60)

    def exit_next_close(self, en, i):
        x = en + 1
        while x < self.T and (not np.isfinite(self.C[x, i])
                              or (self.valid[x, i] and self.R[x, i] <= -0.095)):
            x += 1
        return x if x < self.T and np.isfinite(self.C[x, i]) else None

    def signals(self, definition):
        sig, allpool, n_cand = {}, {}, 0
        for t in range(self.s + 1, self.e):
            cand = np.where(self.LU[t - 1] & ~self.LU[t - 2] & self.main
                            & self.valid[t - 1] & ~self.ISST[t - 1]
                            & (self.Cf[t - 1] >= 3) & np.isfinite(self.rp60[t - 1])
                            & (self.rp60[t - 1] <= 0.5))[0]
            if definition == "B":
                cand = cand[~self.LU[t - 3, cand]]
            if len(cand) == 0:
                continue
            n_cand += len(cand)
            op = self.O[t, cand] / self.Cf[t - 1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep):
                sig[t] = [int(i) for i in keep]
            U = np.where(self.main & self.valid[t - 1] & ~self.ISST[t - 1]
                         & (self.Cf[t - 1] >= 3))[0]
            allpool[t] = [int(i) for i in U]
        return sig, allpool, n_cand

    def flags(self, en, i, x):
        def oneword(t):
            return (abs(self.O[t, i] - self.C[t, i]) <= EQ
                    and abs(self.H[t, i] - self.C[t, i]) <= EQ
                    and abs(self.L[t, i] - self.C[t, i]) <= EQ)
        def sealed_close(t):
            return abs(self.H[t, i] - self.C[t, i]) <= EQ and self.R[t, i] >= 0.095
        f = {}
        f["S1"] = bool(oneword(x) and self.R[x, i] >= 0.095)
        f["S2"] = bool(sealed_close(x))
        f["S3"] = bool(self.R[x, i] >= 0.095)
        f["B1"] = bool(oneword(en) and self.R[en, i] >= 0.095)
        f["B2"] = bool(sealed_close(en))
        f["B3"] = bool(self.R[en, i] >= 0.095)
        f["U2"] = f["S2"] or f["B2"]
        f["U3"] = f["S3"] or f["B3"]
        f["Bopen"] = bool(self.O[en, i] / self.Cf[en - 1, i] >= 1.095)
        return f

def lot_fraction(open_price):
    if not np.isfinite(open_price) or open_price <= 0:
        return 0.0
    sh = int(CAPITAL // (open_price * 100)) * 100
    return (sh * open_price / CAPITAL) if sh > 0 else 0.0

def run_single(p, signals, cost=0.005, seeds=range(30)):
    """Two-pass, verbatim mechanics from 44_w4_executability.py."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl, free = [], p.s
        for en in sorted(signals):
            if en < free or en >= p.e:
                continue
            idx = [i for i in signals[en] if np.isfinite(p.O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = p.exit_next_close(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        taken, free2 = [], p.s
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2:
                continue
            f = lot_fraction(p.O[en, i])
            if f <= 0:
                continue
            taken.append(dict(en=en, ex=x, i=int(i), sym=p.syms[i],
                              r=float(p.C[x, i] / p.O[en, i] - 1), f=float(f),
                              yr=int(p.days[en][:4]), flags=p.flags(en, i, x)))
            free2 = x + 1
        runs.append(taken)
    return runs

def terminal(trades, cost, drop=None):
    eq = 1.0
    for tr in trades:
        if drop and tr["flags"][drop]:
            continue
        eq *= 1 + tr["f"] * (tr["r"] - cost)
    return eq

def maxdd(trades, cost, drop=None):
    eq, peak, dd = 1.0, 1.0, 0.0
    for tr in trades:
        if drop and tr["flags"][drop]:
            continue
        eq *= 1 + tr["f"] * (tr["r"] - cost)
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return dd

def tstat(v):
    v = np.asarray(v, float)
    if len(v) < 2 or np.std(v, ddof=1) == 0:
        return float("nan")
    return float(np.mean(v) / (np.std(v, ddof=1) / np.sqrt(len(v))))

def summarize(p, label, definition, sig, variants):
    # event layer
    ev = []
    for en, idxs in sig.items():
        for i in idxs:
            x = p.exit_next_close(en, i)
            if x is not None and x > en and np.isfinite(p.C[x, i]) and np.isfinite(p.O[en, i]):
                iso = pd.Timestamp(p.days[en]).isocalendar()
                ev.append(dict(en=en, i=i, r=float(p.C[x, i] / p.O[en, i] - 1),
                               wk=f"{iso[0]}-{iso[1]:02d}", flags=p.flags(en, i, x)))
    fl = {k: sum(1 for e in ev if e["flags"][k]) for k in
          ("S1", "S2", "S3", "B1", "B2", "B3", "U2", "U3", "Bopen")}
    ov = sum(1 for e in ev if e["flags"]["S2"] and e["flags"]["B2"])
    exc_mean = {k: (float(np.mean([e["r"] for e in ev if e["flags"][k]]))
                    if fl[k] else float("nan")) for k in ("S1", "S2", "B2", "U2")}
    print(f"FLAG764 {label}{definition} " + " ".join(f"{k}={v}" for k, v in fl.items()) +
          f" S2&B2_overlap={ov} excl_mean_gross " +
          " ".join(f"{k}={v:.4f}" for k, v in exc_mean.items()))
    runs = run_single(p, sig)
    base_terms = {c: np.array([terminal(r, c) for r in runs]) for c in COSTS}
    for var in variants:
        drop = None if var == "NONE" else var
        evk = [e for e in ev if not (drop and e["flags"][drop])]
        nex = len(ev) - len(evk)
        rs = np.array([e["r"] for e in evk])
        wk = {}
        for e in evk:
            wk.setdefault(e["wk"], []).append(e["r"] - 0.005)
        wk_means = [float(np.mean(v)) for v in wk.values()]
        terms = {c: np.array([terminal(r, c, drop) for r in runs]) for c in COSTS}
        ntr = [sum(1 for tr in r if not (drop and tr["flags"][drop])) for r in runs]
        seg = {}
        for nm, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
            vals = []
            for r in runs:
                fac = [1 + tr["f"] * (tr["r"] - 0.005) for tr in r
                       if m(tr["yr"]) and not (drop and tr["flags"][drop])]
                vals.append(float(np.prod(fac)) if fac else 1.0)
            seg[nm] = float(np.median(vals))
        yrs = {}
        for y in range(2021, 2027):
            vals = []
            for r in runs:
                fac = [1 + tr["f"] * (tr["r"] - 0.005) for tr in r
                       if tr["yr"] == y and not (drop and tr["flags"][drop])]
                vals.append(float(np.prod(fac)) if fac else 1.0)
            yrs[y] = float(np.median(vals))
        dd = float(np.median([maxdd(r, 0.005, drop) for r in runs]))
        ld = np.log(terms[0.005] / base_terms[0.005]) if drop else np.array([np.nan])
        diff_t = tstat(ld) if drop and np.std(ld, ddof=1) > 1e-9 else float("nan")
        print(f"VAR764 {label}{definition} {var} ev_n={len(evk)} ev_excl={nex} "
              f"ev_mean_gross={np.mean(rs):.4f} ev_med_gross={np.median(rs):.4f} "
              f"win_gross={np.mean(rs > 0):.3f} ev_t_net05={tstat(rs - 0.005):.2f} "
              f"wk_n={len(wk_means)} wk_t_net05={tstat(wk_means):.2f} "
              f"wk_mean_net05={np.mean(wk_means):.4f}")
        print(f"TERM764 {label}{definition} {var} ntr_med={int(np.median(ntr))} " +
              " ".join(f"c{int(c*10000)/100:g}pct_med={np.median(terms[c]):.4f} "
                       f"p10={np.percentile(terms[c], 10):.4f} p90={np.percentile(terms[c], 90):.4f}"
                       for c in COSTS) +
              f" seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              f"maxDD_med={dd:.4f} paired_logdiff_mean={np.nanmean(ld):.4f} paired_logdiff_t_vs_base={diff_t:.2f}")
        print(f"YEAR764 {label}{definition} {var} " +
              " ".join(f"{y}={yrs[y]:.4f}" for y in yrs))
    return ev, runs

def signal_filter(p, label, definition, sig, variants):
    for var in variants:
        fsig = {}
        for en, idxs in sig.items():
            keep = []
            for i in idxs:
                x = p.exit_next_close(en, i)
                if x is None or x <= en:
                    keep.append(i); continue
                if not p.flags(en, i, x)[var]:
                    keep.append(i)
            if keep:
                fsig[en] = keep
        runs = run_single(p, fsig)
        terms = np.array([terminal(r, 0.005) for r in runs])
        ntr = [len(r) for r in runs]
        print(f"FILT764 {label}{definition} excl_{var} sig_days={len(fsig)} "
              f"sig_n={sum(len(v) for v in fsig.values())} ntr_med={int(np.median(ntr))} "
              f"c0.5pct_med={np.median(terms):.4f} p10={np.percentile(terms, 10):.4f} "
              f"p90={np.percentile(terms, 90):.4f}")

def random_control(p, sig, allpool, cost=0.005):
    terms = []
    for sd in range(30):
        rng = np.random.default_rng(1000 + sd)
        tl, free = [], p.s
        for en in sorted(sig):
            if en < free or en >= p.e:
                continue
            idx = [i for i in allpool.get(en, []) if np.isfinite(p.O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = p.exit_next_close(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        eq, free2 = 1.0, p.s
        for tr in tl:
            if tr["en"] < free2:
                continue
            f = lot_fraction(p.O[tr["en"], tr["i"]])
            if f <= 0:
                continue
            eq *= 1 + f * (float(p.C[tr["ex"], tr["i"]] / p.O[tr["en"], tr["i"]] - 1) - cost)
            free2 = tr["ex"] + 1
        terms.append(eq)
    return float(np.median(terms)), float(np.percentile(terms, 10))

VARIANTS = ["NONE", "S1", "S2", "S3", "B1", "B2", "B3", "U2", "U3"]

p = Panel(*load_parquet())
for definition in ("A", "B"):
    sig, allpool, n_cand = p.signals(definition)
    print(f"FUNNEL764 parquet{definition} n_cand={n_cand} sig_days={len(sig)} "
          f"sig_n={sum(len(v) for v in sig.values())}")
    summarize(p, "parquet", definition, sig, VARIANTS)
    signal_filter(p, "parquet", definition, sig, ["S2", "B2", "U2"])
    if definition == "A":
        med, p10 = random_control(p, sig, allpool)
        print(f"RAND764 parquetA c0.5pct_med={med:.4f} p10={p10:.4f}")

pc = Panel(*load_cache())
sig, allpool, n_cand = pc.signals("A")
print(f"FUNNEL764 cacheA n_cand={n_cand} sig_days={len(sig)} "
      f"sig_n={sum(len(v) for v in sig.values())} anchor44 sig_n=247 sig_days=186")
summarize(pc, "cache", "A", sig, ["NONE", "S1", "S2", "B1", "B2", "U2"])
med, p10 = random_control(pc, sig, allpool)
print(f"RAND764 cacheA c0.5pct_med={med:.4f} p10={p10:.4f} anchor44=0.6756/0.3700")

print("TRIAL764 cells: parquet A/B x 9 variants x 3 costs post-hoc + 6 signal-filter "
      "+ cache A 6 variants x 3 costs + 2 random controls; 0 parameter search")
print("NOTE764 sealed status is future info at entry open; exclusion is diagnostic "
      "attribution, not a tradable rule; paper only, no orders")
print("DONE764")
