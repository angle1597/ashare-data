#!/usr/bin/env python3
"""127 纸面台账校验：表头与冻结阈值常量。打印 OK / FAIL，FAIL 时退出码 1。"""
import csv
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "ledger_template.csv")

EXPECTED_HEADER = [
    "date", "discrimination_id", "rule_version", "candidate_count",
    "gate_state", "signal_code", "fill_status", "fill_price",
    "open_ratio", "rp60", "pledge_ratio_total", "notional_cny",
    "auction_snapshot_0925", "slippage_bps", "cost_assumption",
    "net_return_after_0p5pct", "weekly_t", "terminal_value",
    "max_drawdown", "notes",
]

# 冻结阈值（与 report.md 冻结表一致，改动即 FAIL）
START_DATE = date(2026, 12, 14)
DISCRIMINATION_IDS = {92, 94, 96, 99}
COST = 0.005                     # 四项共同扣费假设
# 92 W4 固定中心格
W4_OPEN_BAND = (0.96, 0.97)
W4_RP60_MAX = 0.5
W4_HOLD_DAYS = 1
W4_MIN_TRADES = 50
W4_RETIRE_NET_MEAN_LT = 0.005
W4_KEEP_NET_MEAN_GE = 0.01
W4_KEEP_WEEKLY_T_GT = 2
# 94 62 基线仅剔总质押一格
PLEDGE_EXCLUDE_GT = 0.30
P94_TERMINAL_EXCL = 1.0839       # 2018-20 简报给定，未核实
P94_TERMINAL_BASE = 1.0315
P94_DRAWDOWN_EXCL = -0.1845
P94_DRAWDOWN_BASE = -0.2142
P94_INCREMENTAL_WEEKLY_T = 0.476  # 不显著
P94_MIN_TERMINAL_DIFF = 0.0       # 纸面期终值差 >= 0
# 96 真实 9:25 快照
AUCTION_MIN_TRADING_DAYS = 20
AUCTION_NOTIONALS_CNY = (50000, 200000)
COST_RAISE_PERCENTILE = 95
BREAKEVEN_COST_DOWNGRADE_LT = 0.01
# 99 62 规则冻结纸面 3 个月
P99_PAPER_MONTHS = 3
P99_DOWNGRADE_CUM_NET_LE = 0.0
P99_DOWNGRADE_EXHAUSTED_RATIO_GE = 0.50


def check_thresholds():
    errs = []
    if not (W4_OPEN_BAND[0] < W4_OPEN_BAND[1]):
        errs.append("W4 open band inverted")
    if W4_RETIRE_NET_MEAN_LT >= W4_KEEP_NET_MEAN_GE:
        errs.append("92 retire/keep lines overlap")
    if P94_TERMINAL_EXCL - P94_TERMINAL_BASE < P94_MIN_TERMINAL_DIFF:
        errs.append("94 2018-20 terminal diff negative")
    if P94_DRAWDOWN_EXCL < P94_DRAWDOWN_BASE:
        errs.append("94 2018-20 drawdown worse than baseline")
    if COST != 0.005:
        errs.append("cost assumption drifted from 0.5%")
    return errs


def main():
    errors = check_thresholds()
    if not os.path.exists(LEDGER):
        errors.append(f"missing {LEDGER}")
        rows = []
    else:
        with open(LEDGER, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        if not rows:
            errors.append("ledger empty: no header")
        elif rows[0] != EXPECTED_HEADER:
            errors.append(f"header mismatch: {rows[0]}")
        # 数据行（模板应为 0 行；有行时做基本口径校验）
        for i, row in enumerate(rows[1:], start=2):
            if len(row) != len(EXPECTED_HEADER):
                errors.append(f"line {i}: {len(row)} cols != {len(EXPECTED_HEADER)}")
                continue
            rec = dict(zip(EXPECTED_HEADER, row))
            try:
                d = date.fromisoformat(rec["date"])
                if d < START_DATE:
                    errors.append(f"line {i}: date {d} before start {START_DATE}")
            except ValueError:
                errors.append(f"line {i}: bad date {rec['date']!r}")
            try:
                if int(rec["discrimination_id"]) not in DISCRIMINATION_IDS:
                    errors.append(f"line {i}: bad discrimination_id {rec['discrimination_id']!r}")
            except ValueError:
                errors.append(f"line {i}: bad discrimination_id {rec['discrimination_id']!r}")

    data_rows = max(len(rows) - 1, 0) if rows else 0
    print(f"ledger: {LEDGER}")
    print(f"header cols: {len(EXPECTED_HEADER)}, data rows: {data_rows}")
    print(f"start_date={START_DATE} cost={COST} ids={sorted(DISCRIMINATION_IDS)}")
    print(f"92: band={W4_OPEN_BAND} rp60<={W4_RP60_MAX} hold={W4_HOLD_DAYS}d "
          f"n>={W4_MIN_TRADES} retire_mean<{W4_RETIRE_NET_MEAN_LT} "
          f"keep_mean>={W4_KEEP_NET_MEAN_GE} & weekly_t>{W4_KEEP_WEEKLY_T_GT}")
    print(f"94: pledge>{PLEDGE_EXCLUDE_GT} excl, 2018-20 terminal "
          f"{P94_TERMINAL_EXCL} vs {P94_TERMINAL_BASE}, drawdown "
          f"{P94_DRAWDOWN_EXCL} vs {P94_DRAWDOWN_BASE}, incr weekly_t="
          f"{P94_INCREMENTAL_WEEKLY_T} (ns, unverified)")
    print(f"96: >={AUCTION_MIN_TRADING_DAYS} trading days, notionals="
          f"{AUCTION_NOTIONALS_CNY}, cost->p{COST_RAISE_PERCENTILE}, "
          f"breakeven<{BREAKEVEN_COST_DOWNGRADE_LT} downgrade")
    print(f"99: paper {P99_PAPER_MONTHS} months, downgrade if cum_net<="
          f"{P99_DOWNGRADE_CUM_NET_LE} or exhausted_ratio>="
          f"{P99_DOWNGRADE_EXHAUSTED_RATIO_GE}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        print("FAIL")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
