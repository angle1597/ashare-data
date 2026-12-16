#!/usr/bin/env python3
"""5560 纸面HOLD缺口六日逐日构成复核(续5555): 只读本地, 不联网/不前填/不推仓.
先 assert 复现 5555 关键数, 再做六日逐日/逐字段构成 + 面板止日核对."""
import csv, gzip, os
from collections import Counter, defaultdict
from datetime import datetime

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
GAP_DAYS = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"]
BASE = "2026-12-08"  # 缺口前末日, 对照
WATCH = [BASE] + GAP_DAYS
st = os.stat(DATA)
print("file", DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))

total = 0; min_date = "9999"; max_date = ""
pre_amt_empty = pre_isst_empty = 0
# per watch-day: rows, empty per field, source counter, code set, dup count,
# volume/close zero-or-nonpos, isST value counter
per = {d: {"rows":0, "empty":Counter(), "source":Counter(), "codes":set(), "dup":0,
           "vol_zero":0, "close_nonpos":0, "isst_vals":Counter()} for d in WATCH}
field_empty_total = Counter()   # 全文件逐字段空
gap_field_empty = Counter()     # 六日逐字段空
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    header = r.fieldnames
    print("header", header)
    for row in r:
        total += 1; d = row["date"]
        if d < min_date: min_date = d
        if d > max_date: max_date = d
        for k in header:
            if row[k].strip() == "":
                field_empty_total[k] += 1
                if d in GAP_DAYS: gap_field_empty[k] += 1
        if d < "2026-12-09":
            pre_amt_empty += row["amount"].strip() == ""
            pre_isst_empty += row["isST"].strip() == ""
        if d in per:
            p = per[d]; p["rows"] += 1
            for k in header:
                if row[k].strip() == "": p["empty"][k] += 1
            p["source"][row["source"]] += 1
            p["isst_vals"][row["isST"]] += 1
            c = row["code"]
            if c in p["codes"]: p["dup"] += 1
            p["codes"].add(c)
            try:
                if float(row["volume"]) == 0: p["vol_zero"] += 1
            except ValueError: pass
            try:
                if float(row["close"]) <= 0: p["close_nonpos"] += 1
            except ValueError: pass

gap_rows = sum(per[d]["rows"] for d in GAP_DAYS)
gap_isst = sum(per[d]["empty"]["isST"] for d in GAP_DAYS)
gap_amt = sum(per[d]["empty"]["amount"] for d in GAP_DAYS)
gap_turn = sum(per[d]["empty"]["turnover"] for d in GAP_DAYS)
print("total_rows", total, "date_range", min_date, max_date)
print(f"gap_six_days rows={gap_rows} isST_empty={gap_isst} amount_empty={gap_amt} turnover_empty={gap_turn}")
print(f"pre_gap(<2026-12-09) amount_empty={pre_amt_empty} isST_empty={pre_isst_empty}")

# ---- assert 复现 5555 关键数 ----
assert total == 2322809, total
assert (min_date, max_date) == ("2023-12-12", "2026-12-16"), (min_date, max_date)
assert gap_rows == gap_isst == gap_amt == gap_turn == 19146
assert pre_amt_empty == 2128 and pre_isst_empty == 0
exp_rows = {"2026-12-08":3192,"2026-12-09":3192,"2026-12-10":3192,"2026-12-11":3191,
            "2026-12-14":3191,"2026-12-15":3191,"2026-12-16":3189}
for d, n in exp_rows.items():
    assert per[d]["rows"] == n, (d, per[d]["rows"], n)
print("assertions_vs_5555 OK: total=2322809 gap6d=19146 isST/amount/turnover all-empty "
      "max=2026-12-16 pre_gap_amount_empty=2128 per_day_rows_match")

# ---- 六日逐日/逐字段构成 ----
print("\n== per_day_composition (base 2026-12-08 + gap six days) ==")
for d in WATCH:
    p = per[d]
    empt = " ".join(f"{k}={p['empty'][k]}" for k in header)
    print(f"day {d} rows={p['rows']} distinct_codes={len(p['codes'])} dup_code_rows={p['dup']} "
          f"vol_zero={p['vol_zero']} close_nonpos={p['close_nonpos']}")
    print(f"  empty_by_field {empt}")
    print(f"  source {dict(p['source'])} isST_values {dict(p['isst_vals'])}")

print("\n== gap_six_days_field_empty_total ==")
for k in header:
    print(f"field {k} gap_empty={gap_field_empty[k]}/{gap_rows} "
          f"({gap_field_empty[k]/gap_rows:.4%}) whole_file_empty={field_empty_total[k]}")
other_empty = sum(gap_field_empty[k] for k in header if k not in ("isST","amount","turnover"))
print(f"gap_other_fields_empty_total={other_empty} (expect 0 if only isST/amount/turnover missing)")
assert other_empty == 0, other_empty
assert gap_field_empty["isST"] == gap_field_empty["amount"] == gap_field_empty["turnover"] == 19146

print("\n== code_set_churn_vs_prev_watch_day ==")
prev = None
for d in WATCH:
    codes = per[d]["codes"]
    if prev is not None:
        print(f"{prev_d}->{d} added={len(codes-prev)} removed={len(prev-codes)} "
              f"common={len(codes&prev)} added_sample={sorted(codes-prev)[:5]} removed_sample={sorted(prev-codes)[:5]}")
    prev, prev_d = codes, d
union_gap = set().union(*(per[d]["codes"] for d in GAP_DAYS))
inter_gap = set.intersection(*(per[d]["codes"] for d in GAP_DAYS))
print(f"gap_codes_union={len(union_gap)} gap_codes_in_all_six_days={len(inter_gap)} "
      f"base_2026-12-08_codes={len(per[BASE]['codes'])} base_not_in_gap_union={len(per[BASE]['codes']-union_gap)}")

# ---- 面板止日核对 ----
print("\n== panel_end_check ==")
import numpy as np
for name in ["bs_aligned_9y.npz", "bs_aligned_v2.npz"]:
    p = os.path.expanduser(f"~/workspace/18w-work/{name}")
    z = np.load(p, allow_pickle=True)
    days = [str(x) for x in z["days"]]; syms = [str(x) for x in z["syms"]]
    mono = all(days[i] < days[i+1] for i in range(len(days)-1))
    print(f"{name} keys={list(z.files)} days_n={len(days)} days_first={days[0]} days_last={days[-1]} "
          f"days_max={max(days)} strictly_increasing={mono} dup_days={len(days)-len(set(days))}")
    print(f"  syms_n={len(syms)} dup_syms={len(syms)-len(set(syms))} last6_days={days[-6:]}")
    print(f"  gap_days_present_in_panel={[d for d in GAP_DAYS if d in set(days)]} "
          f"base_2026-12-08_present={BASE in set(days)}")
    for k in ["isST", "amt", "close_bs"]:
        a = z[k]
        print(f"  {k} shape={a.shape} dtype={a.dtype}")
    amt_last = z["amt"][-1]; close_last = z["close_bs"][-1]; isst_last = z["isST"][-1]
    print(f"  last_day({days[-1]}) amt_nan={int(np.isnan(amt_last).sum())} amt_zero={int((amt_last==0).sum())} "
          f"close_nan={int(np.isnan(close_last).sum())} isST_true={int(isst_last.sum())}/{len(isst_last)}")
    assert days[-1] == max(days) == "2026-12-08", (name, days[-1])
    assert not any(d in set(days) for d in GAP_DAYS)
print("panel_assertions OK: both panels end 2026-12-08, none of gap six days present")

print("\nconclusion: gap is exactly isST/amount/turnover all-empty on all 19146 rows of six days, "
      "all other fields complete; panels stop at 2026-12-08 (day before gap); "
      "no PIT isST/amount truth locally -> HOLD maintained, formal_pass=0")
print("unverified: Baostock availability/isST calibre, ann feed end, 2026-12-17 rows (none in file), "
      "whether gap-day code churn is suspension/delisting/new-listing (not checked vs listings)")
