#!/usr/bin/env python3
"""HELPER 4900: 2026-12-15 top20 winners, pre-window turnover percentile.
Descriptive only. No return test, no buy signal.
Percentile = 100*(#eligible turnover < x + 0.5*#eligible turnover == x)/N_eligible.
Eligible on pre-window day: main-board file rows, point-in-time isST=='0'
(missing/other fail-closed excluded), turnover parseable.
"""
import csv, gzip, json, statistics
from pathlib import Path

HOME = Path.home()
TOP = HOME / "workspace/goals/goal-4/hidden_files/top20_20261215.json"
DAILY = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
END = "2026-12-15"

top20 = json.loads(TOP.read_text())["top30"][:20]
codes = [t["code"] for t in top20]

# Load only recent rows (>=2026-11-20) to determine trading calendar + base date.
rows_by_date = {}
with gzip.open(DAILY, "rt", newline="") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-11-20":
            rows_by_date.setdefault(r["date"], []).append(r)

cal = sorted(d for d in rows_by_date if d <= END)
assert cal[-1] == END, cal[-1]
# 10-trading-day window ending END: window = cal[-10:], base/pre day = cal[-11]
window = cal[-10:]
pre_day = cal[-11]
print(f"end={END} window_start={window[0]} window_end={window[-1]} window_days={len(window)}")
print(f"pre_window_day={pre_day} (window start minus 1 trading day)")
print("calendar_tail=" + ",".join(cal[-13:]))

# Verify pre_day is indeed the base_close date in the top20 file.
by_code_pre = {r["code"]: r for r in rows_by_date[pre_day]}
match = 0
for t in top20:
    r = by_code_pre.get(t["code"])
    ok = r is not None and abs(float(r["close"]) - t["base_close"]) < 1e-9
    match += ok
    print(f"base_check {t['code']} base_close={t['base_close']} close_{pre_day}="
          f"{r['close'] if r else 'MISSING'} match={ok}")
print(f"base_close_matches={match}/20")
assert match == 20, "pre_day is not base_close date; HOLD"

# Funnel on pre_day
day = rows_by_date[pre_day]
funnel = {"rows_pre_day": len(day)}
eligible = []
excl_st = excl_isst_missing = excl_turn_missing = 0
for r in day:
    if r["isST"] == "1":
        excl_st += 1; continue
    if r["isST"] != "0":  # missing/other: fail-closed
        excl_isst_missing += 1; continue
    try:
        turn = float(r["turnover"])
    except (TypeError, ValueError):
        excl_turn_missing += 1; continue
    eligible.append((r["code"], turn))
funnel.update(excluded_isST1=excl_st, excluded_isST_missing_failclosed=excl_isst_missing,
              excluded_turnover_missing=excl_turn_missing, eligible=len(eligible))
print("funnel=" + json.dumps(funnel, ensure_ascii=False))

turns_sorted = sorted(t for _, t in eligible)
import bisect
def pct(x):
    lo = bisect.bisect_left(turns_sorted, x)
    hi = bisect.bisect_right(turns_sorted, x)
    return 100.0 * (lo + 0.5 * (hi - lo)) / len(turns_sorted), lo + 1  # pct, rank_asc(1=lowest)

print(f"eligible_turnover_median={statistics.median(turns_sorted):.4f} "
      f"p25={turns_sorted[len(turns_sorted)//4]:.4f} p75={turns_sorted[3*len(turns_sorted)//4]:.4f}")

print("\n| # | code | name | gain10% | turnover_pre | pct | rank_asc/N | isST_pre |")
print("|---|---|---|---|---|---|---|---|")
pcts, turns20 = [], []
for i, t in enumerate(top20, 1):
    r = by_code_pre[t["code"]]
    assert r["isST"] == "0", (t["code"], r["isST"])  # else HOLD, do not fabricate
    x = float(r["turnover"]); p, rank = pct(x)
    pcts.append(p); turns20.append(x)
    print(f"| {i} | {t['code']} | {t['name']} | {t['gain10']*100:.2f} | {x:.4f} | "
          f"{p:.2f} | {rank}/{len(eligible)} | {r['isST']} |")

def bucket(lo, hi):
    return sum(1 for p in pcts if lo <= p < hi) if hi <= 100 else sum(1 for p in pcts if lo <= p <= 100)
print("\nsummary_top20:")
print(f"pct_median={statistics.median(pcts):.2f} pct_mean={statistics.mean(pcts):.2f} "
      f"pct_min={min(pcts):.2f} pct_max={max(pcts):.2f}")
print(f"turnover_median={statistics.median(turns20):.4f} turnover_mean={statistics.mean(turns20):.4f}")
print(f"buckets pct[0,20)={bucket(0,20)} [20,50)={bucket(20,50)} [50,80)={bucket(50,80)} [80,100]={bucket(80,101)}")
print(f"count_pct_le20={sum(1 for p in pcts if p<=20)} count_pct_le50={sum(1 for p in pcts if p<=50)} "
      f"count_pct_ge80={sum(1 for p in pcts if p>=80)}")
# Descriptive control: eligible non-top20 median turnover (percentiles uniform by construction)
rest = [t for c, t in eligible if c not in set(codes)]
print(f"control_non_top20_n={len(rest)} turnover_median={statistics.median(rest):.4f}")
print("formal_pass=0 descriptive_only=1 return_test=N/A")
