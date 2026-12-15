#!/usr/bin/env python3
"""4870 纸面跟踪台账日更: 62候选当日名单/入场价口径/持有天数/累计纸面收益.
0/30计数不变则不入账. 今日2026-12-16盘前, 本地日线至2026-12-15,
12-09..15 isST缺失fail-closed (4688双门HOLD), 当日名单HOLD, 不编名单/收益.
台账规格: 4851 v2 20字段. 只核对计数, 不入账.
"""
import csv, gzip, os
from collections import Counter

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
TODAY = "2026-12-16"
WINDOW = ["2026-12-09","2026-12-10","2026-12-11","2026-12-12","2026-12-13","2026-12-14","2026-12-15","2026-12-16"]

rows_by_date = Counter(); isst_missing = Counter(); total = 0; max_date = ""
codes = set()
with gzip.open(DATA, "rt", newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)
    header = r.fieldnames
    for row in r:
        total += 1
        d = row["date"]; codes.add(row["code"])
        if d > max_date: max_date = d
        if d in WINDOW:
            rows_by_date[d] += 1
            if (row.get("isST") or "").strip() == "":
                isst_missing[d] += 1

print(f"data={DATA}")
print(f"header={','.join(header)}")
print(f"total_rows={total}")
print(f"max_date={max_date}")
print(f"distinct_codes={len(codes)}")
for d in WINDOW:
    print(f"date={d} rows={rows_by_date[d]} isST_missing={isst_missing[d]}")
win_rows = sum(rows_by_date[d] for d in WINDOW if d <= "2026-12-15")
win_missing = sum(isst_missing[d] for d in WINDOW if d <= "2026-12-15")
print(f"window_20261209_20261215_rows={win_rows}")
print(f"window_20261209_20261215_isST_missing={win_missing}")
print(f"today_{TODAY}_rows={rows_by_date[TODAY]}")

# 台账状态: 源自4688 (双门HOLD, booked=0, 0/30) + 4851 (booked_real=0, paper_62=0/30)
# 本项无新入账事件: 当日无数据 + isST缺口未清 => 计数不变
paper_before = 0; paper_target = 30; booked_today = 0
paper_after = paper_before + booked_today
print(f"paper_62_before={paper_before}/{paper_target}")
print(f"booked_today={booked_today}")
print(f"paper_62_after={paper_after}/{paper_target}")
print(f"count_unchanged={paper_after == paper_before}")
print("today_candidate_list=HOLD_no_data_preopen_2026-12-16")
print("entry_price_caliber=4851_v2_p0927_signal_fill_price_slippage_vs_p0927_no_fill_today")
print("holding_days=NA_no_position")
print("cumulative_paper_return=NA_no_booked_legs")
print("dual_gate_4688=HOLD_isST_missing_and_scaled_price_unverifiable")
print("ledger_version=4851-62v2-20col")
print("formal_pass=0")

assert max_date == "2026-12-15", max_date
assert rows_by_date[TODAY] == 0
assert win_rows == 15957 and win_missing == 15957, (win_rows, win_missing)
assert paper_after == 0 and booked_today == 0
print("ALL_ASSERTIONS=PASS")
