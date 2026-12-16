#!/usr/bin/env python3
"""4905: top20 winners' ex-ante amount percentile. Descriptive only, no return test."""
import gzip, csv, math
from collections import defaultdict

SRC = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

def fnum(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None

rows_by_date = defaultdict(dict)  # date -> code -> row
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
# missing by recent dates (fail-closed relevance)
for d in all_dates[-15:]:
    day = rows_by_date[d]
    print(f"date={d} rows={len(day)} miss_isST={sum(1 for v in day.values() if v['isST'] is None)} "
          f"miss_amount={sum(1 for v in day.values() if v['amount'] is None)} "
          f"isST1={sum(1 for v in day.values() if v['isST']==1)}")

# Latest usable day: last date; window = 10 trading days ending there,
# base = trading day before window start (=10 intervals before end), as in 4895/4900.
# Latest USABLE day: isST fully present and amount not systematically missing.
# (2026-12-09..12-15 isST/amount are 100% missing in this file -> fail-closed, not usable.)
usable = [d for d in all_dates
          if all(v["isST"] is not None for v in rows_by_date[d].values())
          and sum(1 for v in rows_by_date[d].values() if v["amount"] is None) < len(rows_by_date[d]) / 2]
end = usable[-1]
print(f"latest_usable_date={end} max_date_in_file={all_dates[-1]} unusable_tail={[d for d in all_dates if d>end]}")
ei = all_dates.index(end)
base = all_dates[ei - 10]
win_start = all_dates[ei - 9]
print(f"end_date={end} window_start={win_start} base_date(pre-window)={base} window_days={ei-(ei-9)+1}")

base_day, end_day = rows_by_date[base], rows_by_date[end]

# Funnel for top20 selection: present both days, fail-closed on missing isST/amount/close,
# point-in-time isST!=1 at base AND end, price>=3 at base AND end.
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
cands.sort(key=lambda x: -x[1])
top20 = cands[:20]

# Amount percentile pool on base date: all main-board rows that day,
# fail-closed missing isST/amount, exclude point-in-time isST=1 (price filter NOT applied to pool,
# matching 4900 turnover pool; price>=3 applies to top20 selection only).
pool, p_excl_missing, p_excl_st = [], 0, 0
for code, v in base_day.items():
    if v["isST"] is None or v["amount"] is None:
        p_excl_missing += 1; continue
    if v["isST"] == 1:
        p_excl_st += 1; continue
    pool.append((code, v["amount"]))
pool_amounts = sorted(a for _, a in pool)
N = len(pool_amounts)
print(f"pool_date={base} pool_rows={len(base_day)} excl_missing_failclosed={p_excl_missing} "
      f"excl_isST1={p_excl_st} pool_N={N}")

def pct_rank(amount):
    less = sum(1 for a in pool_amounts if a < amount)
    eq = sum(1 for a in pool_amounts if a == amount)
    return 100.0 * (less + 0.5 * eq) / N, less + 1  # rank_asc, 1=lowest

def quantile(sorted_vals, q):
    i = (len(sorted_vals) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return sorted_vals[lo] if lo == hi else sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)

print(f"pool_amount_median={quantile(pool_amounts,0.5):.2f} p25={quantile(pool_amounts,0.25):.2f} "
      f"p75={quantile(pool_amounts,0.75):.2f}")
top_codes = {c for c, *_ in top20}
non_top = sorted(a for c, a in pool if c not in top_codes)
print(f"non_top20_N={len(non_top)} non_top20_amount_median={quantile(non_top,0.5):.2f}")

print("rank code gain10_pct base_close end_close amount_pre pct rank_asc pool_N isST_pre")
pcts, amounts = [], []
for i, (code, gain, bc, ec, amt) in enumerate(top20, 1):
    p, rk = pct_rank(amt)
    pcts.append(p); amounts.append(amt)
    print(f"{i} {code} {gain*100:.2f} {bc:.2f} {ec:.2f} {amt:.2f} {p:.2f} {rk} {N} {int(base_day[code]['isST'])}")

sp = sorted(pcts)
buckets = [sum(1 for p in pcts if lo <= p < hi) for lo, hi in [(0,20),(20,50),(50,80),(80,100.0001)]]
print(f"summary pct_median={quantile(sp,0.5):.2f} pct_mean={sum(pcts)/len(pcts):.2f} "
      f"pct_min={min(pcts):.2f} pct_max={max(pcts):.2f}")
print(f"summary amount_median={quantile(sorted(amounts),0.5):.2f}")
print(f"buckets [0,20)={buckets[0]} [20,50)={buckets[1]} [50,80)={buckets[2]} [80,100]={buckets[3]}")
print(f"le20={sum(1 for p in pcts if p<=20)} le50={sum(1 for p in pcts if p<=50)} ge80={sum(1 for p in pcts if p>=80)}")
print("formal_pass=0 descriptive_only=1 return_tested=0")
