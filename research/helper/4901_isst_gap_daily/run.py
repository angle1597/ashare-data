#!/usr/bin/env python3
"""HELPER 4901: data-3y isST/amount gap daily recheck 2026-12-09..12-15 vs 12-08.
Coverage audit only: no backfill, no returns, no parameter scan (1 frozen audit).
Missing = empty or NA/nan/none placeholder. Fail-closed: missing isST row unusable.
"""
import csv, gzip, hashlib, os
from collections import Counter, defaultdict

PATH = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
DATES = ["2026-12-08","2026-12-09","2026-12-10","2026-12-11",
         "2026-12-12","2026-12-13","2026-12-14","2026-12-15"]
WINDOW = DATES[1:]
MISSING = {"", "na", "n/a", "nan", "none", "null", "-"}
def miss(v): return v is None or str(v).strip().lower() in MISSING

h = hashlib.sha256()
with open(PATH, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
print(f"file={PATH}")
print(f"bytes={os.path.getsize(PATH)} sha256={h.hexdigest()}")

per = {d: Counter() for d in DATES}
syms = defaultdict(set); sources = defaultdict(Counter)
seen = set(); dup_window = 0
total = 0; dmin = dmax = None
file_miss = Counter()
with gzip.open(PATH, "rt", newline="") as f:
    r = csv.DictReader(f)
    print("columns=" + ",".join(r.fieldnames))
    for row in r:
        total += 1
        d = row["date"].strip()
        dmin = d if dmin is None or d < dmin else dmin
        dmax = d if dmax is None or d > dmax else dmax
        for c in ("isST", "amount", "turnover"):
            if miss(row.get(c)): file_miss[c] += 1
        if d not in per: continue
        c = per[d]; c["rows"] += 1
        syms[d].add(row["symbol"].strip())
        sources[d][row.get("source", "").strip()] += 1
        for col in ("isST", "amount", "turnover", "close", "volume"):
            if miss(row.get(col)): c[f"miss_{col}"] += 1
        if not miss(row.get("isST")) and str(row["isST"]).strip() in ("1", "1.0", "True", "true"):
            c["isST1"] += 1
        if d in WINDOW:
            key = (d, row["symbol"].strip())
            if key in seen: dup_window += 1
            seen.add(key)
            if not miss(row.get("isST")): c["isST_present"] += 1
            if not miss(row.get("amount")): c["amount_present"] += 1
            if not miss(row.get("isST")) and not miss(row.get("amount")):
                c["usable_failclosed"] += 1

print(f"total_rows={total} date_range={dmin}..{dmax}")
print(f"file_missing isST={file_miss['isST']} amount={file_miss['amount']} turnover={file_miss['turnover']}")
print("date rows uniq_sym miss_isST miss_isST_pct miss_amount miss_amount_pct miss_turnover miss_close miss_volume isST1 source")
for d in DATES:
    c = per[d]; n = c["rows"]
    pct = lambda k: f"{100.0*c[k]/n:.2f}" if n else "NA"
    src = ";".join(f"{k}:{v}" for k, v in sorted(sources[d].items())) or "none"
    print(f"{d} {n} {len(syms[d])} {c['miss_isST']} {pct('miss_isST')} "
          f"{c['miss_amount']} {pct('miss_amount')} {c['miss_turnover']} "
          f"{c['miss_close']} {c['miss_volume']} {c['isST1']} {src}")

win = Counter()
for d in WINDOW: win.update(per[d])
n = win["rows"]
print(f"WINDOW 2026-12-09..2026-12-15 rows={n} trading_days_with_rows="
      f"{sum(1 for d in WINDOW if per[d]['rows']>0)} "
      f"miss_isST={win['miss_isST']} ({100.0*win['miss_isST']/n:.2f}%) "
      f"miss_amount={win['miss_amount']} ({100.0*win['miss_amount']/n:.2f}%) "
      f"miss_turnover={win['miss_turnover']} isST_present={win['isST_present']} "
      f"amount_present={win['amount_present']} usable_failclosed={win['usable_failclosed']} "
      f"dup_date_symbol={dup_window}")
print(f"FUNNEL total={total} -> window={n} -> isST_present={win['isST_present']} "
      f"-> amount_present={win['amount_present']} -> usable_failclosed={win['usable_failclosed']}")
b = per["2026-12-08"]
print(f"BASELINE 2026-12-08 rows={b['rows']} miss_isST={b['miss_isST']} "
      f"miss_amount={b['miss_amount']} miss_turnover={b['miss_turnover']} isST1={b['isST1']}")
gap_cleared = n > 0 and win["miss_isST"] == 0 and win["miss_amount"] == 0
print(f"gap_cleared={gap_cleared}")
print("conclusion=" + ("gap cleared" if gap_cleared else
      "gap NOT cleared; 62/548/632 paper HOLD continues (fail-closed)"))
# Assertions: internal consistency only (no hard-coded expected counts)
assert sum(per[d]["rows"] for d in WINDOW) == n
assert win["miss_isST"] + win["isST_present"] == n
assert win["miss_amount"] + win["amount_present"] == n
assert dup_window == 0
print("ALL_ASSERTIONS=PASS")
