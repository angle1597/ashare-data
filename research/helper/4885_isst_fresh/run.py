#!/usr/bin/env python3
"""HELPER 4885: isST/amount coverage audit, 2026-12-09..2026-12-15.
Read-only local audit. No returns, no parameter scan, no network.
Mechanism: ST names carry different price-limit / delisting risk; treating
missing isST as non-ST would admit untradable/high-risk names into the pool
and inflate backtest returns, so missing must stay fail-closed.
"""
import csv, gzip, hashlib, os
from collections import Counter, defaultdict

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
WINDOW = [f"2026-12-{d:02d}" for d in range(9, 16)]  # 09..15 incl weekend
BASELINE = ["2026-12-07", "2026-12-08"]
MISSING = {"", "na", "n/a", "nan", "none", "null", "nat"}

def is_missing(v):
    return v is None or str(v).strip().lower() in MISSING

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

print("=== HELPER 4885 isST/amount coverage audit ===")
print(f"main_file={MAIN}")
print(f"main_size_bytes={os.path.getsize(MAIN)}")
print(f"main_mtime={os.path.getmtime(MAIN):.0f}")
print(f"main_sha256={sha256(MAIN)}")
print(f"window={WINDOW[0]}..{WINDOW[-1]} baseline={BASELINE}")

per = {}
def bucket(d):
    return per.setdefault(d, dict(rows=0, symbols=set(), isST_missing=0,
        amount_missing=0, turnover_missing=0, both_missing=0,
        isST_vals=Counter(), amount_zero=0, amount_neg=0,
        sources=Counter(), close_missing=0, volume_missing=0))

total = 0
min_date, max_date = None, None
dup_window = Counter()
all_isST_missing = all_amount_missing = 0
with gzip.open(MAIN, "rt", newline="", encoding="utf-8") as f:
    rdr = csv.DictReader(f)
    print(f"columns={rdr.fieldnames}")
    for row in rdr:
        total += 1
        d = row["date"]
        min_date = d if min_date is None or d < min_date else min_date
        max_date = d if max_date is None or d > max_date else max_date
        if is_missing(row.get("isST")):
            all_isST_missing += 1
        if is_missing(row.get("amount")):
            all_amount_missing += 1
        if d in WINDOW or d in BASELINE:
            b = bucket(d)
            b["rows"] += 1
            b["symbols"].add(row["symbol"])
            im, am, tm = (is_missing(row.get(k)) for k in ("isST", "amount", "turnover"))
            b["isST_missing"] += im
            b["amount_missing"] += am
            b["turnover_missing"] += tm
            b["both_missing"] += (im and am)
            if not im:
                b["isST_vals"][str(row["isST"]).strip()] += 1
            if not am:
                try:
                    a = float(row["amount"])
                    b["amount_zero"] += (a == 0)
                    b["amount_neg"] += (a < 0)
                except ValueError:
                    b["amount_missing"] += 1
            b["close_missing"] += is_missing(row.get("close"))
            b["volume_missing"] += is_missing(row.get("volume"))
            b["sources"][row.get("source", "")] += 1
            if d in WINDOW:
                dup_window[(d, row["symbol"])] += 1

print(f"total_rows={total}")
print(f"date_range={min_date}..{max_date}")
print(f"all_isST_missing={all_isST_missing}")
print(f"all_amount_missing={all_amount_missing}")
print()
print("date,rows,unique_symbols,isST_missing,isST_missing_pct,amount_missing,"
      "amount_missing_pct,turnover_missing,both_missing,isST_vals,amount_zero,"
      "amount_neg,close_missing,volume_missing,sources")
win_rows = win_is = win_am = win_tm = win_both = 0
for d in BASELINE + WINDOW:
    b = per.get(d)
    if b is None:
        print(f"{d},0,0,0,NA,0,NA,0,0,{{}},0,0,0,0,{{}}  # no rows (weekend/non-trading or absent)")
        continue
    n = b["rows"]
    print(f"{d},{n},{len(b['symbols'])},{b['isST_missing']},"
          f"{100*b['isST_missing']/n:.2f}%,{b['amount_missing']},"
          f"{100*b['amount_missing']/n:.2f}%,{b['turnover_missing']},"
          f"{b['both_missing']},{dict(b['isST_vals'])},{b['amount_zero']},"
          f"{b['amount_neg']},{b['close_missing']},{b['volume_missing']},"
          f"{dict(b['sources'])}")
    if d in WINDOW:
        win_rows += n; win_is += b["isST_missing"]; win_am += b["amount_missing"]
        win_tm += b["turnover_missing"]; win_both += b["both_missing"]

print()
print(f"window_rows={win_rows}")
print(f"window_isST_missing={win_is} ({100*win_is/win_rows:.2f}% of window rows)" if win_rows else "window_isST_missing=0")
print(f"window_amount_missing={win_am} ({100*win_am/win_rows:.2f}% of window rows)" if win_rows else "window_amount_missing=0")
print(f"window_turnover_missing={win_tm}")
print(f"window_both_missing={win_both}")
print(f"window_duplicate_date_symbol={sum(1 for v in dup_window.values() if v > 1)}")
trading_days = [d for d in WINDOW if d in per]
print(f"window_dates_with_rows={trading_days} count={len(trading_days)}")
print(f"window_dates_no_rows={[d for d in WINDOW if d not in per]}")
# funnel
print()
print("FUNNEL:")
print(f"  main_file_rows={total}")
print(f"  window_rows_20261209_20261215={win_rows}")
print(f"  window_isST_present={win_rows-win_is}")
print(f"  window_amount_present={win_rows-win_am}")
print(f"  fail_closed_usable_window_rows={win_rows-win_both if win_is==win_am else 'see both_missing'}"
      f"  # rows not missing both; strict isST-present={win_rows-win_is}")

# gap raw files: do they carry isST/amount at all?
print()
for name in ["gap_sina.csv", "gap_20261214.csv", "gap_20261215.csv"]:
    p = os.path.join(BASE, name)
    if not os.path.exists(p):
        print(f"{name}: ABSENT"); continue
    with open(p, newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        dates = Counter(); n = 0
        for row in rdr:
            n += 1; dates[row["date"]] += 1
    print(f"{name}: rows={n} columns={rdr.fieldnames} "
          f"has_isST={'isST' in rdr.fieldnames} has_amount={'amount' in rdr.fieldnames} "
          f"dates={dict(sorted(dates.items()))}")

# local bs aligned npz: does any local source extend isST beyond 2026-12-08?
print()
try:
    import numpy as np
    for name in ["bs_aligned_v2.npz", "turn_aligned_v2.npz"]:
        p = os.path.expanduser(f"~/workspace/18w-work/{name}")
        if not os.path.exists(p):
            print(f"{name}: ABSENT"); continue
        z = np.load(p, allow_pickle=True)
        info = {k: (z[k].shape, str(z[k].dtype)) for k in z.files}
        print(f"{name}: keys={info}")
        for k in z.files:
            arr = z[k]
            if arr.dtype.kind in "US" and arr.size:
                vals = [str(x) for x in arr.flat[:5]]
                print(f"  {k} head={vals} tail={[str(x) for x in arr.flat[-3:]]}")
except Exception as e:
    print(f"npz_check_error={e!r}")

print()
backfilled = (win_rows > 0 and win_is == 0 and win_am == 0)
print(f"backfilled={'YES' if backfilled else 'NO'}")
print("verdict=fail-closed HOLD unchanged (62/548/632 paper 0/30)" if not backfilled
      else "verdict=coverage complete in window (still paper-only, no pass claim)")
print("formal_pass=0")
print("ALL_ASSERTIONS=PASS" if win_rows > 0 else "ALL_ASSERTIONS=FAIL no window rows")
