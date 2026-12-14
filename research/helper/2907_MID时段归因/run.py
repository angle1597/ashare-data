"""2907 MID return temporal-concentration attribution (diagnostic only).

Reuses 2901 engine/rule verbatim (2899-v1: signal-day turnover + 120d rolling
tercile MID, entry window 2024-04-01..2026-11-30, 62 single-slot engine,
seeds 0-29, costs 0.25/0.5/1% same trades, 0.5% main). No rule change, no
threshold scan, no split change (code last-digit odd/even, each half internal
recompute). 2893 contamination + paper 0 trades: even if all pass, only
"historical candidate pending paper", formal_pass=0; any half fail =>
downgrade to observation.

Attribution definitions (predeclared here, diagnostic):
- Period factor per seed = equity at period end / equity at day before period
  start (1.0 at window start); log contribution = log(factor); log share per
  seed = log(factor)/log(terminal) when terminal>1. Report median factor,
  median log, median share across 30 seeds (medians need not sum to 1).
- Yearly (2024 from Apr, 2025, 2026 to Nov-30), monthly (32 months),
  two segments (2024-04-01..2025-06-30, 2025-07-01..2026-11-30).
- Trade attribution by entry date (pooled seed-trades, net = gross-0.5%).
- Concentration: 2025 log share, best-month and top-3-month log shares,
  positive-month count, HHI of positive monthly logs (per seed, then median).
- Ex-2025 primary: rerun same engine with entry attempts on 2025 entry days
  banned (cash; Dec-2024 spillover exits / pend fills kept); strat/rand/
  resample alike. Diagnostic five lines on ex-2025 curve: L1 med>1.44
  (same bar, shorter effective horizon - harsh, noted), L2 2024-part factor
  and 2026-part factor medians both >1, L3 p10>1, L4 med-rand_med>0.2,
  L5 resample p10>1. Full + odd/even halves.
- Ex-2025 secondary (splice): terminal = 2024 factor x 2026 factor from the
  original curves (keeps original Jan-2026 occupancy/MTM), same five-line
  formula, reported for cross-check only.
- Single-year reliance flags: FULL 2025 median log share >50% and/or
  ex-2025 five lines <5/5 in any of full/odd/even.
"""
import os, warnings, json, csv, gzip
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
last_digit = np.array([int(s[-1]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
w0 = min(i for i, x in enumerate(days) if x >= "2024-04-01")
assert days[w0] == "2024-04-01" and days[e0] == "2026-11-30", (days[w0], days[e0])
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[w0]}..{days[e0]} ndays={e0-w0+1} cands_from={days[s0]}")
print(f"SPLIT odd_main={int((main & (last_digit % 2 == 1)).sum())} "
      f"even_main={int((main & (last_digit % 2 == 0)).sum())}")

# features verbatim 2893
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
P = np.cumprod(1+Rc, axis=0)

def half_setup(hm):
    hm = np.ones(N, bool) if hm is None else hm
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_, a=s0):
    cands = [None]*T
    for t in range(a, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run_log(cands_, a=w0, K=1, Hd=10, nsim=30, seed_off=0):
    """2893 cold_run_log verbatim, a=w0 window start."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        tr = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    tr.append(dict(sym=int(i), entry=int(ent[j]), exit=int(t), r=float(r),
                                   forced_e0=bool(t == e0 and not (traded[t, i] and not dnS[t, i]))))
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
                    rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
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
            hold_days += sum(1 for h in hold if h >= 0)
            pend_days += sum(1 for p in pend if p >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        assert len(tr) == ntr
        curves.append(eq); trades_l.append(tr)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l, trades_l

# turnover panel (2899 load verbatim)
PANEL3Y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
day_idx = {x: i for i, x in enumerate(days)}; sym_idx = {s: i for i, s in enumerate(syms)}
TO = np.full((T, N), np.nan)
rows = matched = blank = unmatched_day = unmatched_sym = 0
with gzip.open(PANEL3Y, "rt", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        rows += 1
        t = day_idx.get(row["date"]); i = sym_idx.get(row["symbol"])
        if t is None: unmatched_day += 1; continue
        if i is None: unmatched_sym += 1; continue
        v = row.get("turnover", "")
        if v in ("", None): blank += 1; continue
        TO[t, i] = float(v); matched += 1
print(f"TO_PANEL rows={rows} matched_finite={matched} blank={blank} "
      f"unmatched_day={unmatched_day} unmatched_sym={unmatched_sym}")

WIN, MIN_POOL, MIN_DAYS = 120, 100, 20
def mid_cands(cands):
    """2899-v1 MID filter; returns window-only cands + funnel counts.
    Bounds pool uses candidate entry days u in [t-120,t-1] (pre-window ok)."""
    cand_val = {t: TO[t-1, cands[t]] for t in range(s0, e0) if cands[t] is not None}
    out = [None]*T
    tot = dict(cand_days_win=0, cand_stockdays_win=0, sig_finite_win=0,
               bounds_days=0, mid_stockdays=0, mid_days=0, low=0, high=0,
               miss_on_bounds_days=0, first_bounds=None, first_mid=None)
    q33s, q67s, pool_ns = [], [], []
    for t in range(w0, e0):
        if cands[t] is None: continue
        vals = cand_val[t]; fin = np.isfinite(vals)
        tot["cand_days_win"] += 1; tot["cand_stockdays_win"] += len(vals)
        tot["sig_finite_win"] += int(fin.sum())
        pool, pool_days = [], 0
        for u in range(max(s0, t-WIN), t):
            if u in cand_val:
                pv = cand_val[u]; pf = pv[np.isfinite(pv)]
                if len(pf): pool_days += 1; pool.extend(pf.tolist())
        if len(pool) >= MIN_POOL and pool_days >= MIN_DAYS:
            q33, q67 = np.quantile(pool, [1/3, 2/3])
            q33s.append(q33); q67s.append(q67); pool_ns.append(len(pool))
            tot["bounds_days"] += 1
            if tot["first_bounds"] is None: tot["first_bounds"] = days[t]
            is_mid = np.isfinite(vals) & (vals > q33) & (vals <= q67)
            tot["low"] += int((np.isfinite(vals) & (vals <= q33)).sum())
            tot["high"] += int((np.isfinite(vals) & (vals > q67)).sum())
            tot["miss_on_bounds_days"] += int((~np.isfinite(vals)).sum())
            tot["mid_stockdays"] += int(is_mid.sum())
            if is_mid.any():
                tot["mid_days"] += 1
                if tot["first_mid"] is None: tot["first_mid"] = days[t]
                out[t] = cands[t][is_mid]
    tot["pool_n_med"] = float(np.median(pool_ns)) if pool_ns else None
    tot["q33_med"] = float(np.median(q33s)) if q33s else None
    tot["q67_med"] = float(np.median(q67s)) if q67s else None
    return out, tot

# ---- stats over window ----
DTS = days[w0:e0+1]
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
SEG_DEFS = [("2024-04-01", "2025-06-30"), ("2025-07-01", "2026-11-30")]
def seg_year_medians(cur):
    segs = []
    for d0, d1 in SEG_DEFS:
        idx = [i for i, x in enumerate(DTS) if d0 <= x <= d1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
        print(f"  SEGDEF {d0}..{d1} actual {DTS[idx[0]]}..{DTS[idx[-1]]} ndays={len(idx)}")
    yrs = {}
    for y in (2024, 2025, 2026):
        idx = [i for i, x in enumerate(DTS) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs[str(y)] = float(np.median(cur[:, idx[-1]]/base))
    return segs, yrs
def stats_at(curves, mret_, ci):
    eqw = np.cumprod(1+mret_[w0:e0+1])
    we, nwk = weekly_from(eqw[None, :], DTS); we = we[0]
    cur = curves[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w, _ = weekly_from(cur, DTS)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    segs, yrs = seg_year_medians(cur)
    return dict(cost=float(COSTS[ci]), med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs=yrs, eqw_term=float(eqw[-1]),
                eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                               np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
                t_eqw_med=float(np.median(te)), t_eqw_p10=float(np.percentile(te, 10)),
                t_eqw_p90=float(np.percentile(te, 90)), t0_med=float(np.median(t0)),
                nwk=nwk, wk_mean_med=float(np.median(w.mean(1))))

RESULTS = {"item": 2907, "version": "2899-v1", "formal_pass": 0,
  "window_entry": [days[w0], days[e0]],
  "rule": "2899-v1 frozen verbatim (see docstring); historical diagnostic, 2893 contamination",
  "five_lines": "L1 med>1.44; L2 segs 2024-04-01..2025-06-30 & 2025-07-01..2026-11-30 med>1; "
                "L3 p10>1; L4 med-rand_med>0.2; L5 resample(seed_off=1000) p10>1; 0.5% main",
  "groups": {}}

STORE = {}
def run_group(label, hm):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med_win={np.median(elig_h[w0:e0].sum(1)):.0f} "
          f"mask_days_med_win={np.median(mask_h[w0:e0].sum(1)):.0f} "
          f"gate_days_win={int(above_h[w0:e0].sum())}/{e0-w0}")
    base_cands = cold_cands(mask_h, elig_h, above_h)
    strat_cands, mid_tot = mid_cands(base_cands)
    print(f"MID_FUNNEL {label} cand_days_win={mid_tot['cand_days_win']} "
          f"cand_stockdays_win={mid_tot['cand_stockdays_win']} sig_finite={mid_tot['sig_finite_win']} "
          f"bounds_days={mid_tot['bounds_days']} first_bounds={mid_tot['first_bounds']} "
          f"mid_stockdays={mid_tot['mid_stockdays']} mid_days={mid_tot['mid_days']} "
          f"first_mid={mid_tot['first_mid']} low={mid_tot['low']} high={mid_tot['high']} "
          f"miss_on_bounds={mid_tot['miss_on_bounds_days']} pool_n_med={mid_tot['pool_n_med']} "
          f"q33_med={mid_tot['q33_med']:.4f} q67_med={mid_tot['q67_med']:.4f}")
    rand_all = cold_cands(elig_h, elig_h, above_h)
    rand_cands = [None]*T
    for t in range(w0, e0): rand_cands[t] = rand_all[t]
    data = {}
    for kind, cands, seed_off in [("strat", strat_cands, 0),
                                  ("rand", rand_cands, 0),
                                  ("resample", strat_cands, 1000)]:
        cur, st, trs = cold_run_log(cands, seed_off=seed_off)
        nm = f"{label} {kind}"
        sts = []
        for ci in range(3):
            s = stats_at(cur, mret_h, ci); sts.append(s)
            print(f"{nm} cost={s['cost']} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
                  f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} "
                  f"trades_med={int(np.median([x['ntr'] for x in st]))} "
                  f"wk_t_vs0_med={s['t0_med']:.3f} wk_t_vsEQW_med={s['t_eqw_med']:.3f} "
                  f"wk_t_vsEQW_p10={s['t_eqw_p10']:.3f} wk_t_vsEQW_p90={s['t_eqw_p90']:.3f} "
                  f"nweeks={s['nwk']} wk_mean_med={s['wk_mean_med']:.5f}")
            print(f"SEG {nm} cost={s['cost']} seg1={s['segs'][0]:.4f} seg2={s['segs'][1]:.4f} "
                  + " ".join(f"{y}={v:.4f}" for y, v in s['yrs'].items()))
        print(f"EQW_LOCAL {nm} terminal={sts[1]['eqw_term']:.4f} mdd={sts[1]['eqw_mdd']:.4f}")
        print(f"FUNNEL {nm} att_med={np.median([x['att'] for x in st]):.0f} "
              f"blk_med={np.median([x['blk'] for x in st]):.0f} sub_med={np.median([x['sub'] for x in st]):.0f} "
              f"nosub_med={np.median([x['nosub'] for x in st]):.0f} "
              f"entries_med={np.median([x['entries'] for x in st]):.0f} "
              f"trades_med={np.median([x['ntr'] for x in st]):.0f} "
              f"trades_min={min(x['ntr'] for x in st)} trades_max={max(x['ntr'] for x in st)} "
              f"hold_days_med={np.median([x['hold_days'] for x in st]):.0f} "
              f"pend_days_med={np.median([x['pend_days'] for x in st]):.0f}")
        ev = None
        if kind == "strat":
            all_tr = [tr for seed in trs for tr in seed]
            r = np.array([tr["r"] for tr in all_tr]); net = r - 0.005
            ev = dict(n_seed_trades=int(len(all_tr)),
                      trades_per_seed_med=float(np.median([len(s) for s in trs])),
                      gross_mean=float(r.mean()), gross_med=float(np.median(r)),
                      net05_mean=float(net.mean()), net05_med=float(np.median(net)),
                      win_net05=float((net > 0).mean()),
                      p10=float(np.percentile(r, 10)), p90=float(np.percentile(r, 90)),
                      forced_e0=int(sum(tr["forced_e0"] for tr in all_tr)))
            print(f"EVENT {label} strat n_seed_trades={ev['n_seed_trades']} "
                  f"per_seed_med={ev['trades_per_seed_med']:.1f} gross_mean={ev['gross_mean']:.4f} "
                  f"gross_med={ev['gross_med']:.4f} net05_mean={ev['net05_mean']:.4f} "
                  f"net05_med={ev['net05_med']:.4f} win_net05={ev['win_net05']:.4f} "
                  f"p10={ev['p10']:.4f} p90={ev['p90']:.4f} forced_e0={ev['forced_e0']}")
        data[kind] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])),
                          event=ev, curves=cur, trades=trs)
    # five lines per cost (0.5% main judge; other costs reported only)
    fl = []
    for ci in range(3):
        s, rd, rs = data['strat']['costs'][ci], data['rand']['costs'][ci], data['resample']['costs'][ci]
        incr = s["med"] - rd["med"]
        lines = [("L1", s["med"] > 1.44),
                 ("L2", s["segs"][0] > 1 and s["segs"][1] > 1),
                 ("L3", s["p10"] > 1), ("L4", incr > 0.2), ("L5", rs["p10"] > 1)]
        n = sum(ok for _, ok in lines)
        print(f"FIVELINE {label} cost={s['cost']} " +
              " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a, ok in lines) +
              f" TOTAL {n}/5 med={s['med']:.4f} seg1={s['segs'][0]:.4f} seg2={s['segs'][1]:.4f} "
              f"p10={s['p10']:.4f} rand_med={rd['med']:.4f} incr={incr:.4f} resample_p10={rs['p10']:.4f}")
        fl.append(dict(cost=s["cost"], lines={a: bool(ok) for a, ok in lines},
                       total=int(n), incr=float(incr)))
    STORE[label] = dict(data=data, strat_cands=strat_cands, rand_cands=rand_cands,
                        mret=mret_h)
    summary = {k: dict(costs=v["costs"], trades_med=v["trades_med"], event=v["event"])
               for k, v in data.items()}
    RESULTS["groups"][label] = dict(mid_funnel=mid_tot, kinds=summary, fiveline_by_cost=fl)
    return fl

fl_full = run_group("FULL", None)
fl_odd = run_group("ODD", last_digit % 2 == 1)
fl_even = run_group("EVEN", last_digit % 2 == 0)

# ================= 2907 attribution =================
# replication check vs 2901 (0.5% strat medians)
for lab, exp in [("FULL", 1.5580), ("ODD", 1.5357), ("EVEN", 1.7929)]:
    got = RESULTS["groups"][lab]["kinds"]["strat"]["costs"][1]["med"]
    print(f"REPL {lab} strat_med05={got:.4f} expect2901={exp:.4f} diff={got-exp:+.4f}")
    assert abs(got - exp) < 0.0006, (lab, got, exp)

def period_idx(pred):
    idx = [i for i, x in enumerate(DTS) if pred(x)]
    return idx[0], idx[-1]
def factors(cur, a, b):
    base = cur[:, a-1] if a > 0 else np.ones(len(cur))
    return cur[:, b] / base
def share_med(fac, term):
    lg, lt = np.log(fac), np.log(term)
    ok = lt > 0
    return float(np.median(lg[ok] / lt[ok])) if ok.any() else float("nan")

MONTHS = sorted(set(x[:7] for x in DTS))
ATTR = {}
for lab in ("FULL", "ODD", "EVEN"):
    cur = STORE[lab]["data"]["strat"]["curves"][:, :, 1]  # 0.5%
    term = cur[:, -1]
    trs = STORE[lab]["data"]["strat"]["trades"]
    print(f"ATTR {lab} strat05 term_med={np.median(term):.4f} logterm_med={np.median(np.log(term)):.4f}")
    ATTR[lab] = {"year": {}, "month": {}, "seg": {}}
    # yearly + segments
    periods = [(f"YEAR {y}", period_idx(lambda x, y=y: x[:4] == str(y))) for y in (2024, 2025, 2026)]
    periods += [(f"SEG{i+1} {d0}..{d1}", period_idx(lambda x, d0=d0, d1=d1: d0 <= x <= d1))
                for i, (d0, d1) in enumerate(SEG_DEFS)]
    for name, (a, b) in periods:
        fac = factors(cur, a, b)
        key = name.split()[1] if name.startswith("YEAR") else name.split()[0]
        bucket = "year" if name.startswith("YEAR") else "seg"
        ATTR[lab][bucket][key] = dict(fac_med=float(np.median(fac)),
            log_med=float(np.median(np.log(fac))), share_med=share_med(fac, term),
            fac_p10=float(np.percentile(fac, 10)), fac_p90=float(np.percentile(fac, 90)))
        print(f"{name} {lab} fac_med={np.median(fac):.4f} fac_p10={np.percentile(fac,10):.4f} "
              f"fac_p90={np.percentile(fac,90):.4f} log_med={np.median(np.log(fac)):.4f} "
              f"log_share_med={share_med(fac, term):.4f}")
    # rand yearly context
    rcur = STORE[lab]["data"]["rand"]["curves"][:, :, 1]
    for y in (2024, 2025, 2026):
        a, b = period_idx(lambda x, y=y: x[:4] == str(y))
        print(f"YEAR {y} {lab} RAND fac_med={np.median(factors(rcur, a, b)):.4f}")
    # trade attribution by entry year
    for y in (2024, 2025, 2026):
        per_seed = [sum(1 for tr in seed if days[tr["entry"]][:4] == str(y)) for seed in trs]
        pooled = [tr["r"] - 0.005 for seed in trs for tr in seed if days[tr["entry"]][:4] == str(y)]
        pooled = np.array(pooled)
        ATTR[lab]["year"][str(y)].update(trades_per_seed_med=float(np.median(per_seed)),
            net05_mean=float(pooled.mean()), net05_med=float(np.median(pooled)),
            win=float((pooled > 0).mean()), n_pooled=int(len(pooled)))
        print(f"TRADEYEAR {y} {lab} trades_per_seed_med={np.median(per_seed):.0f} n_pooled={len(pooled)} "
              f"net05_mean={pooled.mean():.4f} net05_med={np.median(pooled):.4f} win={(pooled>0).mean():.4f}")
    # monthly
    mlogs = []
    for ym in MONTHS:
        a, b = period_idx(lambda x, ym=ym: x[:7] == ym)
        fac = factors(cur, a, b); mlogs.append(np.log(fac))
        per_seed = [sum(1 for tr in seed if days[tr["entry"]][:7] == ym) for seed in trs]
        pooled = np.array([tr["r"] - 0.005 for seed in trs for tr in seed
                           if days[tr["entry"]][:7] == ym])
        ATTR[lab]["month"][ym] = dict(fac_med=float(np.median(fac)),
            log_med=float(np.median(np.log(fac))), share_med=share_med(fac, term),
            trades_per_seed_med=float(np.median(per_seed)),
            net05_mean=float(pooled.mean()) if len(pooled) else None,
            n_pooled=int(len(pooled)))
        print(f"MONTH {ym} {lab} fac_med={np.median(fac):.4f} log_med={np.median(np.log(fac)):.4f} "
              f"log_share_med={share_med(fac, term):.4f} trades_per_seed_med={np.median(per_seed):.0f} "
              f"n_pooled={len(pooled)} net05_mean={(pooled.mean() if len(pooled) else float('nan')):.4f}")
    mlogs = np.array(mlogs).T  # seeds x months
    lt = np.log(term); ok = lt > 0
    best_share = np.median(mlogs[ok].max(1) / lt[ok])
    top3_share = np.median(np.sort(mlogs[ok], 1)[:, -3:].sum(1) / lt[ok])
    pos_months = np.median((mlogs > 0).sum(1))
    hhi = []
    for row in mlogs:
        pos = row[row > 0]
        hhi.append(float(((pos / pos.sum()) ** 2).sum()) if len(pos) and pos.sum() > 0 else np.nan)
    med_fac_months = [ATTR[lab]["month"][ym]["fac_med"] for ym in MONTHS]
    best_ym = MONTHS[int(np.argmax(med_fac_months))]
    ATTR[lab]["conc"] = dict(best_month_share_med=float(best_share),
        top3_month_share_med=float(top3_share), pos_months_med=float(pos_months),
        hhi_pos_med=float(np.nanmedian(hhi)), best_month_by_medfac=best_ym,
        best_month_fac_med=float(max(med_fac_months)),
        months_medfac_gt1=int(sum(1 for v in med_fac_months if v > 1)),
        share2025_med=ATTR[lab]["year"]["2025"]["share_med"])
    print(f"CONC {lab} share2025_med={ATTR[lab]['year']['2025']['share_med']:.4f} "
          f"best_month_share_med={best_share:.4f} top3_month_share_med={top3_share:.4f} "
          f"pos_months_med={pos_months:.0f}/32 months_medfac_gt1={ATTR[lab]['conc']['months_medfac_gt1']}/32 "
          f"hhi_pos_med={np.nanmedian(hhi):.4f} best_month={best_ym} fac_med={max(med_fac_months):.4f}")

# ---- ex-2025 primary: entry-ban rerun ----
def ban2025(cands):
    out = list(cands)
    for t in range(w0, e0):
        if days[t][:4] == "2025":
            out[t] = None
    return out
a24, b24 = period_idx(lambda x: x[:4] == "2024")
a26, b26 = period_idx(lambda x: x[:4] == "2026")
EX = {}
for lab in ("FULL", "ODD", "EVEN"):
    runs = {}
    for kind, cands, seed_off in [("strat", ban2025(STORE[lab]["strat_cands"]), 0),
                                  ("rand", ban2025(STORE[lab]["rand_cands"]), 0),
                                  ("resample", ban2025(STORE[lab]["strat_cands"]), 1000)]:
        cur3, st, trs = cold_run_log(cands, seed_off=seed_off)
        runs[kind] = (cur3, st, trs)
        print(f"EX2025_BAN {lab} {kind} trades_med={np.median([x['ntr'] for x in st]):.0f} "
              f"entries_med={np.median([x['entries'] for x in st]):.0f} " +
              " ".join(f"med@{COSTS[ci]}={np.median(cur3[:, -1, ci]):.4f}" for ci in range(3)))
    EX[lab] = {"ban": {}, "splice": {}}
    for mode in ("ban", "splice"):
        for ci in range(3):
            if mode == "ban":
                sc = runs["strat"][0][:, :, ci]; rc = runs["rand"][0][:, :, ci]
                xc = runs["resample"][0][:, :, ci]
                s_term, r_term, x_term = sc[:, -1], rc[:, -1], xc[:, -1]
                segA = factors(sc, a24, b24); segB = factors(sc, a26, b26)
            else:
                sc = STORE[lab]["data"]["strat"]["curves"][:, :, ci]
                rc = STORE[lab]["data"]["rand"]["curves"][:, :, ci]
                xc = STORE[lab]["data"]["resample"]["curves"][:, :, ci]
                segA = factors(sc, a24, b24); segB = factors(sc, a26, b26)
                s_term = segA * segB
                r_term = factors(rc, a24, b24) * factors(rc, a26, b26)
                x_term = factors(xc, a24, b24) * factors(xc, a26, b26)
            med, p10 = float(np.median(s_term)), float(np.percentile(s_term, 10))
            segA_m, segB_m = float(np.median(segA)), float(np.median(segB))
            rand_m, res_p10 = float(np.median(r_term)), float(np.percentile(x_term, 10))
            incr = med - rand_m
            lines = [("L1", med > 1.44), ("L2", segA_m > 1 and segB_m > 1),
                     ("L3", p10 > 1), ("L4", incr > 0.2), ("L5", res_p10 > 1)]
            n = sum(ok for _, ok in lines)
            print(f"EX2025_{mode.upper()} FIVELINE {lab} cost={COSTS[ci]} " +
                  " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a, ok in lines) +
                  f" TOTAL {n}/5 med={med:.4f} p10={p10:.4f} seg2024={segA_m:.4f} "
                  f"seg2026={segB_m:.4f} rand_med={rand_m:.4f} incr={incr:.4f} resample_p10={res_p10:.4f}")
            EX[lab][mode][str(COSTS[ci])] = dict(med=med, p10=p10, seg2024=segA_m,
                seg2026=segB_m, rand_med=rand_m, incr=float(incr),
                resample_p10=res_p10, lines={a: bool(ok) for a, ok in lines}, total=int(n))
RESULTS["attr"] = ATTR
RESULTS["ex2025"] = EX
share25 = ATTR["FULL"]["year"]["2025"]["share_med"]
ex_totals = {lab: EX[lab]["ban"]["0.005"]["total"] for lab in ("FULL", "ODD", "EVEN")}
print(f"RELIANCE FULL_share2025_med={share25:.4f} share_gt_50pct={share25 > 0.5} "
      f"ex2025_ban_totals05={ex_totals} any_half_fail={any(v < 5 for v in ex_totals.values())}")
RESULTS["reliance"] = dict(full_share2025_med=float(share25),
    share_gt_50pct=bool(share25 > 0.5), ex2025_ban_totals05=ex_totals)


main_ok = {lab: fl[1]["total"] == 5 for lab, fl in
           [("FULL", fl_full), ("ODD", fl_odd), ("EVEN", fl_even)]}
hist_candidate = all(main_ok.values())
print(f"VERDICT 0.5% FULL={fl_full[1]['total']}/5 ODD={fl_odd[1]['total']}/5 "
      f"EVEN={fl_even[1]['total']}/5 hist_candidate_pending_paper={hist_candidate} "
      f"formal_pass=0 (paper not run; downgrade-observation if any half fails)")
RESULTS["verdict"] = dict(main_05={k: bool(v) for k, v in main_ok.items()},
                          hist_candidate_pending_paper=bool(hist_candidate),
                          formal_pass=0)

def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(clean(RESULTS), f, ensure_ascii=False, indent=1)
print(f"WROTE {out}")
print("DONE formal_pass=0")
