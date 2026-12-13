#!/usr/bin/env python3
"""1637: W4 limit-order version, cross-sectional split-half by code last digit.

292 lesson gate: universe split odd/even by last digit of the 6-digit code,
each half judged separately on the five lines (0.5% cost):
  L1 terminal median > 1.44
  L2 both segments 2021-23 / 2024-26 (slice medians) > 1
  L3 terminal p10 (seeds 0-29) > 1
  L4 random increment = median - random-control median > 0.2
     (control: same limit-fill days, random stock from same half,
      main & non-ST & price>=3, same exit, seeds 1000-1029; 1632 Leg B)
  L5 resample p10 > 1: for each seed 0-29, take its realised trades'
     factors 1+f*(r-0.005), resample n_trades with replacement,
     500 draws/seed x 30 seeds = 15000 terminals, shared rng
     default_rng(20261211) sequential (200-round method); p10 of pooled.
  Also report share of seeds with terminal >= 2 (not a gate line).
Both halves must pass all five for a variant to be a passing candidate;
no re-splitting, no threshold scan.
Engine: 1632 Leg B verbatim (1627 limit_frozen/limit_strict, 0.97 limit
incl. leak-in <0.96, fill=open, sell next close, single slot, 10k lots).
Only change: candidate set and random pool restricted to the half.
Full-universe anchors rerun first: frozen 1.7667 / strict 1.4642.
Costs 0.25/0.5/1%, main judgement 0.5%. Trials: 2 variants x 2 halves
+ 2 anchors + 4 random controls, no parameter search (cumulative
trials already ~15k+, see report).
Panel: cache_full5_v2 (3446 main) + bs_aligned_v2 (daily isST).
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
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
odd = np.array([int(s[-1]) % 2 == 1 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"main_odd={int((main & odd).sum())} main_even={int((main & ~odd).sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")

def eqw_curve(mask):
    m = mask & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return np.cumprod(1 + mret[s0:e0+1])

def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())

def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

# ---------- Leg B engine (1632 verbatim) ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)

def w4_candidates(prior2, half):
    cand = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & half & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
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

def trades_from_fills(sig, seed, a=s0):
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

def w4_curve(trades, cost, a=s0):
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

def stats_of(trs, eqw):
    """trs: 30 trade lists. Returns dict at each cost + 0.5% detail."""
    out = {}
    dts = days[s0:e0+1]
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    for ci, cost in enumerate(COSTS):
        cur = np.array([w4_curve(trs[k], cost) for k in range(30)])
        fin = cur[:, -1]
        ext = np.hstack([np.ones((30, 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        out[cost] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                         p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                         mdd_worst=float(mdd.min()), ge2=int((fin >= 2).sum()), cur=cur)
    cur = out[0.005]["cur"]
    w, _ = weekly_from(cur, dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    out["wk_t0_med"] = float(np.median(t0)); out["wk_teqw_med"] = float(np.median(te))
    out["wk_teqw_p10"] = float(np.percentile(te, 10)); out["wk_teqw_p90"] = float(np.percentile(te, 90))
    out["nweeks"] = nwk
    segs = {}
    for lab, y0, y1 in [("2021-23", 2021, 2023), ("2024-26", 2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        segs[lab] = float(np.median(cur[:, idx[-1]]/base))
    out["segs"] = segs
    yrs = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        yrs[y] = float(np.median(cur[:, idx[-1]]/base))
    out["years"] = yrs
    out["trades_med"] = int(np.median([len(t) for t in trs]))
    return out

def bootstrap(trs, cost=0.005, n_boot=500):
    rng = np.random.default_rng(20261211); terms = []
    for tr in trs:
        if not tr: continue
        fac = np.array([1 + t["f"]*(t["r"]-cost) for t in tr])
        idx = rng.integers(0, len(fac), size=(n_boot, len(fac)))
        terms.extend(np.prod(fac[idx], axis=1).tolist())
    terms = np.array(terms)
    return dict(n=int(len(terms)), p10=float(np.percentile(terms, 10)),
                med=float(np.median(terms)), frac_lt1=float(np.mean(terms < 1)))

def run_cell(label, prior2, half, half_name):
    cand = w4_candidates(prior2, half)
    limit = {}
    for t, idxs in cand.items():
        if not (s0 <= t < e0): continue
        lm = [i for i in idxs if O[t, i]/Cf[t-1, i] <= 0.97]
        if lm: limit[t] = lm
    ncand = sum(len(v) for t, v in cand.items() if s0 <= t < e0)
    nfill = sum(len(v) for v in limit.values())
    leak = sum(1 for t, v in limit.items() for i in v if O[t, i]/Cf[t-1, i] < 0.96)
    print(f"FUNNEL {label}_{half_name} cand={ncand} limit_fills={nfill} limit_days={len(limit)} "
          f"leak_lt096={leak} leak_frac={leak/max(nfill,1):.4f}")
    eqw = eqw_curve(main & half)
    ext = np.concatenate([[1.0], eqw]); eqw_mdd = (ext/np.maximum.accumulate(ext)-1).min()
    print(f"EQW {half_name} terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f}")
    trs = [trades_from_fills(limit, k) for k in range(30)]
    st = stats_of(trs, eqw)
    for cost in COSTS:
        s = st[cost]
        print(f"RESULT {label}_{half_name} cost={cost} med={s['med']:.4f} p10={s['p10']:.4f} "
              f"p90={s['p90']:.4f} mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} "
              f"trades_med={st['trades_med']} ge2_seeds={s['ge2']}/30")
    print(f"SEG {label}_{half_name} 2021-23={st['segs']['2021-23']:.4f} 2024-26={st['segs']['2024-26']:.4f} "
          + " ".join(f"{y}={st['years'][y]:.4f}" for y in range(2021, 2027)))
    print(f"WKT {label}_{half_name} nweeks={st['nweeks']} wk_t_vs0_med={st['wk_t0_med']:.3f} "
          f"wk_t_vsEQW_med={st['wk_teqw_med']:.3f} p10={st['wk_teqw_p10']:.3f} p90={st['wk_teqw_p90']:.3f}")
    # random control: same limit days, same half pool (1632 pool + half)
    pool = {t: [int(i) for i in np.where(main & half & valid[t-1] & ~ISST[t-1]
                                         & (Cf[t-1] >= 3) & np.isfinite(O[t]) & (O[t] > 0))[0]]
            for t in limit}
    rtrs = [trades_from_fills(pool, 1000+k) for k in range(30)]
    rst = stats_of(rtrs, eqw)
    for cost in COSTS:
        s = rst[cost]
        print(f"RANDOM {label}_{half_name} cost={cost} med={s['med']:.4f} p10={s['p10']:.4f} "
              f"p90={s['p90']:.4f} mdd_med={s['mdd_med']:.4f} trades_med={rst['trades_med']} ge2_seeds={s['ge2']}/30")
    boot = bootstrap(trs)
    print(f"BOOT {label}_{half_name} n={boot['n']} p10={boot['p10']:.4f} med={boot['med']:.4f} "
          f"frac_lt1={boot['frac_lt1']:.4f} method=500draws_per_seed_x30seeds_with_replacement_factors_1+f*(r-0.005)_rng20261211")
    med, p10 = st[0.005]["med"], st[0.005]["p10"]
    seg1, seg2 = st["segs"]["2021-23"], st["segs"]["2024-26"]
    incr = med - rst[0.005]["med"]
    lines = [med > 1.44, seg1 > 1 and seg2 > 1, p10 > 1, incr > 0.2, boot["p10"] > 1]
    print(f"FIVELINES {label}_{half_name} L1_med_gt1.44={med:.4f}:{'PASS' if lines[0] else 'FAIL'} "
          f"L2_segs_gt1={seg1:.4f}/{seg2:.4f}:{'PASS' if lines[1] else 'FAIL'} "
          f"L3_p10_gt1={p10:.4f}:{'PASS' if lines[2] else 'FAIL'} "
          f"L4_rand_incr_gt0.2={incr:.4f}(rand_med={rst[0.005]['med']:.4f}):{'PASS' if lines[3] else 'FAIL'} "
          f"L5_boot_p10_gt1={boot['p10']:.4f}:{'PASS' if lines[4] else 'FAIL'} "
          f"score={sum(lines)}/5 ge2_seeds_0.5pct={st[0.005]['ge2']}/30")
    return dict(med=med, lines=lines, score=sum(lines))

# ---- anchors: full universe first ----
allhalf = np.ones(N, bool)
for label, prior2, want in [("frozen", False, 1.7667), ("strict", True, 1.4642)]:
    cand = w4_candidates(prior2, allhalf)
    limit = {}
    for t, idxs in cand.items():
        if not (s0 <= t < e0): continue
        lm = [i for i in idxs if O[t, i]/Cf[t-1, i] <= 0.97]
        if lm: limit[t] = lm
    trs = [trades_from_fills(limit, k) for k in range(30)]
    fin = np.array([w4_curve(trs[k], 0.005)[-1] for k in range(30)])
    print(f"ANCHOR W4limit_{label} FULL cost=0.005 med={np.median(fin):.4f} must={want} "
          f"p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"trades_med={int(np.median([len(t) for t in trs]))} limit_fills={sum(len(v) for v in limit.values())} "
          f"match={abs(np.median(fin)-want) < 0.00005}")

# ---- split halves ----
res = {}
for label, prior2 in [("frozen", False), ("strict", True)]:
    for half, half_name in [(odd, "odd"), (~odd, "even")]:
        res[(label, half_name)] = run_cell(label, prior2, half, half_name)

for label in ("frozen", "strict"):
    both = res[(label, "odd")]["score"] == 5 and res[(label, "even")]["score"] == 5
    print(f"VERDICT {label} odd={res[(label,'odd')]['score']}/5 even={res[(label,'even')]['score']}/5 "
          f"both_pass={both} -> {'PASSING_CANDIDATE' if both else 'DOWNGRADE_OBSERVATION'}")
print("NOTE split=code last digit odd/even fixed, no re-split no threshold scan; "
      "limit version = orders on all candidates in half (upper bound, 1627/1632)")
print("DONE")
