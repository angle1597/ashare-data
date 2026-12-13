#!/usr/bin/env python3
"""1632: corrected two legs, 2024-26 near-end recheck vs full period.

Leg A = 1625 'full' (62 three-fix: gate lag + raw price/real amt +
next-day substitute, 8 slots hold10) + its randfull control.
Leg B = 1627 W4 limit-order versions: limit_frozen/limit_strict
(orders on all candidates, upper bound), limitpre_frozen/strict
(single pre-picked order, truly executable), + random-on-limit-days
controls. Band version not rerun (1627 anchor only, not executable).

Near-end 2024-26 computed two ways, seeds 0-29, costs 0.25/0.5/1%
(main judgement 0.5%):
  SLICE : ratio/MDD/weekly-t of the 2024-26 segment cut from the
          full-period curve (base = last 2023 close; positions and
          RNG path inherited from 2021 start).
  FRESH : rerun starting first trading day >=2024-01-01 with cash=1,
          empty slots, same seeds (62: per-(k,t) shuffle unchanged,
          slot occupancy differs; W4: sequential RNG restarts).
          This is the 'start now' number; initial fill ramp included.
Full period 2021-01-04..2026-11-30 rerun in same script as control;
anchors must match 1625/1627 exactly (printed ANCHOR lines).
Weekly t: ISO-week returns within the stated window (base point 1.0
prepended), t vs 0 and paired t vs main-board equal-weight (EQW).
MDD: within window, peak reset at window base (1.0 prepended).
Trials: 8 configs x 2 windows x 3 costs, no parameter search;
SLICE is derived from full curves, not a new trial.
Panel: cache_full5_v2 (3446 main) + bs_aligned_v2 (daily isST,
close_bs, amt), same as 1625/1627. Engines copied from those run.py
with start-index parameterisation + entry-day counting only.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
n0 = min(i for i, x in enumerate(days) if x >= "2024-01-01")  # first 2024 trading day
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1} near_fresh_start={days[n0]} "
      f"near_ndays={e0-n0+1} near_base_day={days[n0-1]}")

# ---------- shared stats ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())

def weekly_from(curves, dts):
    """curves: (30, len(dts)) equity starting after a prepended base 1.0.
    Week return = last day of week / last day of prev week (base 1 first)."""
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])  # index+1
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

def eqw_curve(a):
    return np.cumprod(1+mret[a:e0+1])

def report(tag, name, curves_by_cost, dts, trades_med=None):
    """curves_by_cost: list over COSTS of (30, ndays). Prints one line per
    cost + weekly t at 0.5%. Returns 0.5% curves."""
    eqw = eqw_curve(s0 if dts[0] == days[s0] else n0)
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    for ci, cost in enumerate(COSTS):
        cur = curves_by_cost[ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        extra = ""
        if ci == 1:
            w, _ = weekly_from(cur, dts)
            t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
            te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
            extra = (f" wk_t_vs0_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f}"
                     f" wk_t_vsEQW_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f}"
                     f" nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}")
        print(f"{tag} {name} cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}"
              + (f" trades_med={trades_med}" if trades_med is not None else "") + extra)
    return curves_by_cost[1]

def slice_curves(full_curves_by_cost):
    """Cut 2024-26 segment from full curves, renormalise to base=1."""
    off = n0 - s0
    return [c[:, off-1:] / c[:, off-1:off] for c in full_curves_by_cost]  # incl base day, =1 at [0]

def report_slice(name, full_by_cost, trades_med=None):
    sl = slice_curves(full_by_cost)
    # drop the base-day column for report(); base 1 is prepended inside
    return report("NEAR_SLICE", name, [c[:, 1:] for c in sl], days[n0:e0+1], trades_med)

def year_lines(name, full_cur_05):
    dts = days[s0:e0+1]; out = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = full_cur_05[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        out.append(f"{y}={np.median(full_cur_05[:, idx[-1]]/base):.4f}")
    print(f"YEAR_SLICE {name} " + " ".join(out))
    segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = full_cur_05[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        segs.append(f"{y0}-{str(y1)[2:]}={np.median(full_cur_05[:, idx[-1]]/base):.4f}")
    print(f"SEG_SLICE {name} " + " ".join(segs))

for tag, a in [("FULL", s0), ("NEAR", n0)]:
    e = eqw_curve(a); dts = days[a:e0+1]
    we, nwk = weekly_from(e[None, :], dts)
    ext = np.concatenate([[1.0], e]); mdd = (ext/np.maximum.accumulate(ext)-1).min()
    print(f"EQW {tag} {dts[0]}..{dts[-1]} terminal={e[-1]:.4f} mdd={mdd:.4f} nweeks={nwk} "
          f"wk_mean={we[0].mean():.5f}")

# ================= Leg A: 62 full (1625 engine) =================
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask_b = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) \
         & (pct_within(off60, elig_b) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def cold_cands(mask_, a):
    cands = [None]*T
    for t in range(a, e0):
        if not above[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a, K=8, Hd=10, nsim=30):
    """1625 cold_run NEXT mode verbatim, start=a; + entry-day counting."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1
            if t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries_near=sum(1 for x in entries if x >= n0),
                            entries=len(entries)))
    return np.array(curves), stats_l  # (30, ndays, 3)

for name, mk in [("62full", mask_b), ("62randfull", elig_b)]:
    full_cur, fst = cold_run(cold_cands(mk, s0), s0)
    by_cost = [full_cur[:, :, ci] for ci in range(3)]
    report("FULL", name, by_cost, days[s0:e0+1],
           trades_med=int(np.median([x["ntr"] for x in fst])))
    print(f"FUNNEL FULL {name} att_med={np.median([x['att'] for x in fst]):.0f} "
          f"blk_med={np.median([x['blk'] for x in fst]):.0f} sub_med={np.median([x['sub'] for x in fst]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in fst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in fst]):.0f} "
          f"entries_2024plus_med={np.median([x['entries_near'] for x in fst]):.0f}")
    c05 = report_slice(name, by_cost,
                       trades_med=int(np.median([x["entries_near"] for x in fst])))
    year_lines(name, by_cost[1])
    fresh_cur, nst = cold_run(cold_cands(mk, n0), n0)
    report("NEAR_FRESH", name, [fresh_cur[:, :, ci] for ci in range(3)], days[n0:e0+1],
           trades_med=int(np.median([x["ntr"] for x in nst])))
    print(f"FUNNEL NEAR_FRESH {name} att_med={np.median([x['att'] for x in nst]):.0f} "
          f"blk_med={np.median([x['blk'] for x in nst]):.0f} sub_med={np.median([x['sub'] for x in nst]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in nst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in nst]):.0f}")
print("ANCHOR 62full FULL cost0.005 med must=2.1868 randfull=0.9069 (1625)")

# ================= Leg B: W4 limit (1627 engine) =================
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)

def w4_candidates(prior2):
    cand = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5) & np.isfinite(O[t]) & (O[t] > 0)
        if prior2: c &= ~LU[t-3]
        idx = np.where(c)[0]
        if len(idx): cand[t] = [int(i) for i in idx]
    return cand

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def make_trade(en, i):
    x = exit_day(en, i)
    if x is None or x <= en: return None
    fill = O[en, i]; f = lot_fraction(fill)
    return dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/fill-1),
                op=float(O[en, i]/Cf[en-1, i]), fill=float(fill))

def trades_from_fills(sig, seed, a):
    rng = np.random.default_rng(seed); tl = []; free = a
    for en in sorted(sig):
        if en < a or en >= e0 or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = a
    for en, x, i in tl:
        if en < free2: continue
        tr = make_trade(en, i)
        if tr is None or tr["f"] <= 0: continue
        taken.append(tr); free2 = x+1
    return taken

def trades_preselect(cand, seed, a):
    rng = np.random.default_rng(seed); tl = []; free = a; attempts = fills = 0
    for en in sorted(cand):
        if en < a or en >= e0 or en < free: continue
        attempts += 1
        i = int(rng.choice(cand[en]))
        if O[en, i]/Cf[en-1, i] > 0.97: continue
        fills += 1
        tr = make_trade(en, i)
        if tr is None: continue
        free = tr["ex"]+1
        if tr["f"] > 0: tl.append(tr)
    return tl, attempts, fills

def w4_curve(trades, cost, a):
    eq = np.ones(e0-a+1); cur = 1.0; ti = 0
    trades = [t for t in trades if a <= t["en"] < e0]
    for t in range(a, e0+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-a] = cur; ti += 1
            else: eq[t-a] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/tr["fill"])
        else: eq[t-a] = cur
    return eq

def w4_by_cost(trs, a):
    return [np.array([w4_curve(trs[k], cost, a) for k in range(30)]) for cost in COSTS]

for label, prior2 in [("frozen", False), ("strict", True)]:
    cand = w4_candidates(prior2)
    limit = {}
    for t, idxs in cand.items():
        if not (s0 <= t < e0): continue
        lm = [i for i in idxs if O[t, i]/Cf[t-1, i] <= 0.97]
        if lm: limit[t] = lm
    nl = sum(len(v) for v in limit.values())
    nl_near = sum(len(v) for t, v in limit.items() if t >= n0)
    print(f"FUNNEL W4_{label} limit_fills={nl} limit_days={len(limit)} "
          f"limit_fills_2024plus={nl_near} limit_days_2024plus={sum(1 for t in limit if t >= n0)}")
    variants = {}
    variants[f"W4limit_{label}"] = ("fills", limit)
    variants[f"W4limitpre_{label}"] = ("pre", cand)
    pool = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                                         & np.isfinite(O[t]) & (O[t] > 0))[0]] for t in limit}
    variants[f"W4random_{label}"] = ("rand", pool)
    for name, (kind, sig) in variants.items():
        for tag, a in [("FULL", s0), ("NEAR_FRESH", n0)]:
            if kind == "pre":
                pre = [trades_preselect(sig, k, a) for k in range(30)]
                trs = [p[0] for p in pre]
                print(f"FUNNEL {tag} {name} attempts_med={int(np.median([p[1] for p in pre]))} "
                      f"fills_med={int(np.median([p[2] for p in pre]))}")
            elif kind == "rand":
                trs = [trades_from_fills(sig, 1000+k, a) for k in range(30)]
            else:
                trs = [trades_from_fills(sig, k, a) for k in range(30)]
            by_cost = w4_by_cost(trs, a)
            dts = days[a:e0+1]
            report(tag, name, by_cost, dts,
                   trades_med=int(np.median([len(t) for t in trs])))
            if tag == "FULL":
                near_entries = int(np.median([sum(1 for x in t if x["en"] >= n0) for t in trs]))
                report_slice(name, by_cost, trades_med=near_entries)
                year_lines(name, by_cost[1])
print("ANCHOR W4limit_frozen FULL 0.005 med must=1.7667 strict=1.4642 "
      "limitpre_frozen=1.2098 strict=1.1449 (1627)")
print("NOTE SLICE inherits positions/RNG path from 2021 start; FRESH starts cash=1 empty slots 2024 first trading day")
print("NOTE W4limit assumes orders on all candidates (upper bound); limitpre single-order executable")
print("DONE")
