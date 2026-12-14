"""2899 turnover-MID PIT-executable preregistration: feasibility counts ONLY.

No returns, no tier performance, no threshold/window scan. Counts turnover
coverage 2024-26, candidate signal-day (t-1) turnover coverage, rolling
bounds availability under the frozen 2899-v1 rule, and MID candidate counts.
Candidate engine features verbatim from 2893/2885 (1645 frozen 62).
Frozen rule (2899-v1): entry day t, signal day s=t-1; value=TO[s,i];
bounds q33/q67 from candidate stock-days of entry days u in [t-120, t-1]
(values TO[u-1,.], finite only); require pool>=100 finite and >=20 entry
days with candidates, else no MID judgement that day; MID iff q33<TO<=q67;
missing TO[s,i] excluded, never imputed. formal_pass=0.
"""
import os, warnings, json, csv, gzip
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import defaultdict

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
bad = np.abs(R) > 0.25
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# features verbatim 2893
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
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
def setup(hm):
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([np.where(bad[t], 0.0, R[t])[m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t-1]: continue
        idx = np.where(mask[t-1] & traded[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    return above, elig, mask, cands

# turnover panel load (data-3y, percent units per 2851/2893)
PANEL3Y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
day_idx = {x: i for i, x in enumerate(days)}; sym_idx = {s: i for i, s in enumerate(syms)}
TO = np.full((T, N), np.nan)
rows = matched = blank = unmatched_day = unmatched_sym = 0
yr_rows = defaultdict(int); yr_finite = defaultdict(int)
with gzip.open(PANEL3Y, "rt", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        rows += 1; y = row["date"][:4]; yr_rows[y] += 1
        v = row.get("turnover", "")
        if v not in ("", None):
            try:
                fv = float(v)
                if np.isfinite(fv): yr_finite[y] += 1
            except ValueError:
                pass
        t = day_idx.get(row["date"]); i = sym_idx.get(row["symbol"])
        if t is None: unmatched_day += 1; continue
        if i is None: unmatched_sym += 1; continue
        if v in ("", None): blank += 1; continue
        TO[t, i] = float(v); matched += 1
print(f"TO_PANEL rows={rows} matched_finite={matched} blank={blank} "
      f"unmatched_day={unmatched_day} unmatched_sym={unmatched_sym}")
for y in sorted(yr_rows):
    print(f"TO_COVERAGE year={y} rows={yr_rows[y]} finite={yr_finite[y]} "
          f"finite_rate={yr_finite[y]/yr_rows[y]:.4f}")
fin_days = [days[t] for t in range(T) if np.isfinite(TO[t]).any()]
print(f"TO_RANGE first={fin_days[0]} last={fin_days[-1]} ndays_with_finite={len(fin_days)}")

WIN, MIN_POOL, MIN_DAYS = 120, 100, 20
def feasibility(label, hm):
    above, elig, mask, cands = setup(hm)
    # candidate signal-day TO values per entry day
    cand_val = {}
    for t in range(s0, e0):
        if cands[t] is not None:
            cand_val[t] = TO[t-1, cands[t]]
    per_year = {}
    bounds_q33, bounds_q67, pool_ns = [], [], []
    first_bounds_day = first_mid_day = None
    tot = dict(cand_days=0, cand_stockdays=0, sig_finite=0, bounds_days=0,
               mid_stockdays=0, mid_days=0, low=0, high=0, miss_on_bounds_days=0)
    for t in range(s0, e0):
        if cands[t] is None: continue
        y = days[t][:4]
        py = per_year.setdefault(y, dict(cand_days=0, cand_stockdays=0, sig_finite=0,
                                         bounds_days=0, mid_stockdays=0, mid_days=0))
        vals = cand_val[t]; fin = np.isfinite(vals)
        tot["cand_days"] += 1; tot["cand_stockdays"] += len(vals); tot["sig_finite"] += int(fin.sum())
        py["cand_days"] += 1; py["cand_stockdays"] += len(vals); py["sig_finite"] += int(fin.sum())
        pool, pool_days = [], 0
        for u in range(max(s0, t-WIN), t):
            if u in cand_val:
                pv = cand_val[u]; pf = pv[np.isfinite(pv)]
                if len(pf): pool_days += 1; pool.extend(pf.tolist())
        if len(pool) >= MIN_POOL and pool_days >= MIN_DAYS:
            q33, q67 = np.quantile(pool, [1/3, 2/3])
            bounds_q33.append(q33); bounds_q67.append(q67); pool_ns.append(len(pool))
            tot["bounds_days"] += 1; py["bounds_days"] += 1
            if first_bounds_day is None: first_bounds_day = days[t]
            v = vals
            is_mid = np.isfinite(v) & (v > q33) & (v <= q67)
            tot["low"] += int((np.isfinite(v) & (v <= q33)).sum())
            tot["high"] += int((np.isfinite(v) & (v > q67)).sum())
            tot["miss_on_bounds_days"] += int((~np.isfinite(v)).sum())
            tot["mid_stockdays"] += int(is_mid.sum()); py["mid_stockdays"] += int(is_mid.sum())
            if is_mid.any():
                tot["mid_days"] += 1; py["mid_days"] += 1
                if first_mid_day is None: first_mid_day = days[t]
    print(f"FEAS {label} cand_days={tot['cand_days']} cand_stockdays={tot['cand_stockdays']} "
          f"sigTO_finite={tot['sig_finite']} sigTO_rate={tot['sig_finite']/max(tot['cand_stockdays'],1):.4f} "
          f"bounds_days={tot['bounds_days']} first_bounds={first_bounds_day} first_mid={first_mid_day} "
          f"mid_stockdays={tot['mid_stockdays']} mid_days={tot['mid_days']} "
          f"low={tot['low']} high={tot['high']} miss_on_bounds_days={tot['miss_on_bounds_days']}")
    if bounds_q33:
        print(f"BOUNDS {label} pool_n med={np.median(pool_ns):.0f} min={min(pool_ns)} max={max(pool_ns)} "
              f"q33 med={np.median(bounds_q33):.4f} range={min(bounds_q33):.4f}..{max(bounds_q33):.4f} "
              f"q67 med={np.median(bounds_q67):.4f} range={min(bounds_q67):.4f}..{max(bounds_q67):.4f}")
    for y in sorted(per_year):
        py = per_year[y]
        print(f"FEAS_YEAR {label} {y} cand_days={py['cand_days']} cand_stockdays={py['cand_stockdays']} "
              f"sig_finite={py['sig_finite']} bounds_days={py['bounds_days']} "
              f"mid_stockdays={py['mid_stockdays']} mid_days={py['mid_days']}")
    return dict(label=label, totals=tot, per_year=per_year,
                first_bounds_day=first_bounds_day, first_mid_day=first_mid_day,
                bounds=dict(pool_n_med=float(np.median(pool_ns)) if pool_ns else None,
                            pool_n_min=int(min(pool_ns)) if pool_ns else None,
                            pool_n_max=int(max(pool_ns)) if pool_ns else None,
                            q33_med=float(np.median(bounds_q33)) if bounds_q33 else None,
                            q33_min=float(min(bounds_q33)) if bounds_q33 else None,
                            q33_max=float(max(bounds_q33)) if bounds_q33 else None,
                            q67_med=float(np.median(bounds_q67)) if bounds_q67 else None,
                            q67_min=float(min(bounds_q67)) if bounds_q67 else None,
                            q67_max=float(max(bounds_q67)) if bounds_q67 else None))

res = {"item": 2899, "version": "2899-v1", "formal_pass": 0,
       "rule": {"signal_day": "s=t-1, value=TO[s,i] (percent units), known at s close",
                "bounds_window_entry_days": WIN, "bounds_pool": "candidate stock-days of entry days u in [t-120,t-1], values TO[u-1,.] finite only",
                "min_pool_finite": MIN_POOL, "min_pool_entry_days": MIN_DAYS,
                "mid": "q33 < TO[s,i] <= q67", "missing": "excluded, no imputation, no fallback",
                "no_bounds": "no MID judgement / no entry that day (cash)"},
       "to_panel": {"rows": rows, "matched_finite": matched, "blank": blank,
                    "unmatched_day": unmatched_day, "unmatched_sym": unmatched_sym,
                    "first_finite_day": fin_days[0], "last_finite_day": fin_days[-1],
                    "coverage_by_year": {y: {"rows": yr_rows[y], "finite": yr_finite[y],
                                             "rate": yr_finite[y]/yr_rows[y]} for y in sorted(yr_rows)}},
       "returns_computed": False, "trials_this_item_return": 0}
res["full"] = feasibility("FULL", np.ones(N, bool))
res["odd"] = feasibility("ODD", last_digit % 2 == 1)
res["even"] = feasibility("EVEN", last_digit % 2 == 0)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(f"WROTE {out}")
print("NO_RETURNS_COMPUTED formal_pass=0")
