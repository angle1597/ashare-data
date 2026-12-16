#!/usr/bin/env python3
"""4910: top20 winners' ex-ante 5-day mean amount percentile vs 4905 single-day.
Descriptive only, no return test, no parameter scan.
Pre-window 5 trading days = 5 trading days immediately before window start,
inclusive of base date (day before window start, 4905 single-day point).
Pool: union of codes over those 5 days, require present all 5 days,
fail-closed on missing isST/amount any day, exclude point-in-time isST=1 any day.
Price filter NOT applied to pool (as 4905); price>=3 applies to top20 selection only.
"""
import gzip, csv, math, bisect
from collections import defaultdict

SRC = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

def fnum(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None

rows_by_date = defaultdict(dict)
total = 0
miss_isst = miss_amount = 0
dates = set()
with gzip.open(SRC, "rt", newline="") as f:
    for r in csv.DictReader(f):
        total += 1
        d, code = r["date"], r["code"].zfill(6)
        dates.add(d)
        isst, amount, close = fnum(r.get("isST")), fnum(r.get("amount")), fnum(r.get("close"))
        if isst is None: miss_isst += 1
        if amount is None: miss_amount += 1
        rows_by_date[d][code] = dict(close=close, amount=amount, isST=isst)

all_dates = sorted(dates)
print(f"source={SRC}")
print(f"total_rows={total}")
print(f"min_date={all_dates[0]} max_date={all_dates[-1]} n_dates={len(all_dates)}")
print(f"missing_isST_rows={miss_isst} missing_amount_rows={miss_amount}")
for d in all_dates[-15:]:
    day = rows_by_date[d]
    print(f"date={d} rows={len(day)} miss_isST={sum(1 for v in day.values() if v['isST'] is None)} "
          f"miss_amount={sum(1 for v in day.values() if v['amount'] is None)} "
          f"isST1={sum(1 for v in day.values() if v['isST']==1)}")

usable = [d for d in all_dates
          if all(v["isST"] is not None for v in rows_by_date[d].values())
          and sum(1 for v in rows_by_date[d].values() if v["amount"] is None) < len(rows_by_date[d]) / 2]
assert usable, "no usable date"
end = usable[-1]
print(f"latest_usable_date={end} max_date_in_file={all_dates[-1]} unusable_tail={[d for d in all_dates if d>end]}")
ei = all_dates.index(end)
assert ei >= 14, "not enough history for 10d window + pre5"
base = all_dates[ei - 10]
win_start = all_dates[ei - 9]
pre5_dates = all_dates[ei - 14:ei - 9]  # 5 days before window start, incl base
assert len(pre5_dates) == 5 and pre5_dates[-1] == base and pre5_dates[-1] < win_start
print(f"end_date={end} window_start={win_start} base_date(pre-window)={base} window_days={ei-(ei-9)+1}")
print(f"pre5_dates={pre5_dates}")

base_day, end_day = rows_by_date[base], rows_by_date[end]

# Top20 funnel identical to 4905
funnel = dict(both_days=0, excl_missing=0, excl_st=0, excl_price_lt3=0, eligible=0)
cands = []
for code, b in base_day.items():
    e = end_day.get(code)
    if e is None: continue
    funnel["both_days"] += 1
    if b["isST"] is None or e["isST"] is None or b["amount"] is None \
       or b["close"] is None or e["close"] is None or b["close"] <= 0:
        funnel["excl_missing"] += 1; continue
    if b["isST"] == 1 or e["isST"] == 1:
        funnel["excl_st"] += 1; continue
    if b["close"] < 3 or e["close"] < 3:
        funnel["excl_price_lt3"] += 1; continue
    funnel["eligible"] += 1
    cands.append((code, e["close"] / b["close"] - 1, b["close"], e["close"], b["amount"]))
print("top20_funnel " + " ".join(f"{k}={v}" for k, v in funnel.items()))
assert funnel["both_days"] == funnel["excl_missing"] + funnel["excl_st"] + funnel["excl_price_lt3"] + funnel["eligible"]
cands.sort(key=lambda x: -x[1])
top20 = cands[:20]
assert len(top20) == 20

def quantile(sorted_vals, q):
    i = (len(sorted_vals) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return sorted_vals[lo] if lo == hi else sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)

def pct_rank(sorted_vals, amount):
    less = bisect.bisect_left(sorted_vals, amount)
    eq = bisect.bisect_right(sorted_vals, amount) - less
    return 100.0 * (less + 0.5 * eq) / len(sorted_vals), less + 1

# --- 4905 single-day pool recomputed for side-by-side verification ---
pool1, p1_excl_missing, p1_excl_st = [], 0, 0
for code, v in base_day.items():
    if v["isST"] is None or v["amount"] is None:
        p1_excl_missing += 1; continue
    if v["isST"] == 1:
        p1_excl_st += 1; continue
    pool1.append((code, v["amount"]))
pool1_amounts = sorted(a for _, a in pool1)
print(f"pool1d_date={base} pool_rows={len(base_day)} excl_missing_failclosed={p1_excl_missing} "
      f"excl_isST1={p1_excl_st} pool_N={len(pool1_amounts)}")
assert len(base_day) == p1_excl_missing + p1_excl_st + len(pool1_amounts)

# --- 5-day mean pool ---
union_codes = set()
for d in pre5_dates:
    union_codes |= set(rows_by_date[d].keys())
pf = dict(union_codes=len(union_codes), excl_not_present_all5=0,
          excl_missing_failclosed=0, excl_isST_any5=0, pool_N=0)
pool5 = []  # (code, mean_amount)
for code in sorted(union_codes):
    recs = [rows_by_date[d].get(code) for d in pre5_dates]
    if any(r is None for r in recs):
        pf["excl_not_present_all5"] += 1; continue
    if any(r["isST"] is None or r["amount"] is None for r in recs):
        pf["excl_missing_failclosed"] += 1; continue
    if any(r["isST"] == 1 for r in recs):
        pf["excl_isST_any5"] += 1; continue
    pf["pool_N"] += 1
    pool5.append((code, sum(r["amount"] for r in recs) / 5.0))
print("pool5d_funnel " + " ".join(f"{k}={v}" for k, v in pf.items()))
assert pf["union_codes"] == pf["excl_not_present_all5"] + pf["excl_missing_failclosed"] + pf["excl_isST_any5"] + pf["pool_N"]
pool5_amounts = sorted(a for _, a in pool5)
pool5_map = dict(pool5)
N5 = len(pool5_amounts)
assert N5 == pf["pool_N"] and N5 > 0
print(f"pool5d_amount_mean_median={quantile(pool5_amounts,0.5):.2f} p25={quantile(pool5_amounts,0.25):.2f} "
      f"p75={quantile(pool5_amounts,0.75):.2f}")
top_codes = {c for c, *_ in top20}
non_top5 = sorted(a for c, a in pool5 if c not in top_codes)
print(f"non_top20_5d_N={len(non_top5)} non_top20_5d_amount_mean_median={quantile(non_top5,0.5):.2f}")
# every top20 must be in 5d pool (present, non-ST, non-missing all 5 days)
missing_top = [c for c, *_ in top20 if c not in pool5_map]
print(f"top20_in_pool5d={20-len(missing_top)} top20_not_in_pool5d={missing_top}")
assert not missing_top, f"top20 not in 5d pool: {missing_top}"

print("rank code gain10_pct base_close end_close amount1d_pre pct1d_4905 amount5d_mean_pre pct5d delta_pct5d_minus_1d rank_asc5d pool_N5d")
pcts1, pcts5, amounts5, deltas = [], [], [], []
for i, (code, gain, bc, ec, amt1) in enumerate(top20, 1):
    p1, _ = pct_rank(pool1_amounts, amt1)
    amt5 = pool5_map[code]
    # cross-check mean recomputed from raw rows
    raw_mean = sum(rows_by_date[d][code]["amount"] for d in pre5_dates) / 5.0
    assert abs(raw_mean - amt5) < 1e-6
    p5, rk5 = pct_rank(pool5_amounts, amt5)
    assert 0 <= p1 <= 100 and 0 <= p5 <= 100
    pcts1.append(p1); pcts5.append(p5); amounts5.append(amt5); deltas.append(p5 - p1)
    print(f"{i} {code} {gain*100:.2f} {bc:.2f} {ec:.2f} {amt1:.2f} {p1:.2f} {amt5:.2f} {p5:.2f} {p5-p1:+.2f} {rk5} {N5}")

for label, pcts in [("pct1d", pcts1), ("pct5d", pcts5)]:
    sp = sorted(pcts)
    buckets = [sum(1 for p in pcts if lo <= p < hi) for lo, hi in [(0,20),(20,50),(50,80),(80,100.0001)]]
    assert sum(buckets) == 20
    print(f"summary_{label} pct_median={quantile(sp,0.5):.2f} pct_mean={sum(pcts)/len(pcts):.2f} "
          f"pct_min={min(pcts):.2f} pct_max={max(pcts):.2f}")
    print(f"buckets_{label} [0,20)={buckets[0]} [20,50)={buckets[1]} [50,80)={buckets[2]} [80,100]={buckets[3]}")
    print(f"{label}_le20={sum(1 for p in pcts if p<=20)} {label}_le50={sum(1 for p in pcts if p<=50)} {label}_ge80={sum(1 for p in pcts if p>=80)}")

# verify 4905 headline reproduced
assert abs(quantile(sorted(pcts1), 0.5) - 81.66) < 0.01, quantile(sorted(pcts1), 0.5)
print(f"summary amount5d_mean_median_top20={quantile(sorted(amounts5),0.5):.2f}")
print(f"delta_pct_median={quantile(sorted(deltas),0.5):+.2f} delta_mean={sum(deltas)/len(deltas):+.2f} "
      f"n_pct5_gt_pct1={sum(1 for d in deltas if d>0)} n_pct5_lt_pct1={sum(1 for d in deltas if d<0)} n_equal={sum(1 for d in deltas if d==0)}")
print("assertions=all_pass")
print("formal_pass=0 descriptive_only=1 return_tested=0")
