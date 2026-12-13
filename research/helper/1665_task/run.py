#!/usr/bin/env python3
"""1665 paper slippage preregistration checker.

Validates report.md contains all preregistered fields, formulas and the
kill line, and prints the empty per-leg CSV template header.
No external data is fetched.
"""
import os
import sys

FIELDS = [
    "trade_id", "leg_id", "strategy_id", "signal_date", "leg_date",
    "side", "code", "signal_price", "auction_price", "auction_source",
    "first_min_price", "first_min_source", "close_price", "price_source",
    "dev_auction_signal_pct", "dev_close_first_pct", "slippage_pct",
    "valid_flag", "missing_reason", "notes",
]

REQUIRED = [
    # scope / preregistration stance
    "只预注册，不判定",
    "样本=12-14起纸面逐笔",
    "判死线预先固定不许事后改",
    "无新回测",
    # evidence band numbers (1660/1661/1655, verbatim)
    "2.2633", "2.4006", "1.8616", "1.8718",
    "0.9615", "0.9957",
    "2.4260", "2.7549", "1.9305", "2.2613",
    # kill line and its relation to evidence band
    "中位>0.15%候选降级",
    "0.1%过 / 0.2%不过",
    "恰等于 0.15% 不降级",
    "不证明",
    # formulas
    "slippage_pct = (first_min_price - auction_price) / auction_price * 100",
    "slippage_pct = (auction_price - first_min_price) / auction_price * 100",
    "dev_auction_signal_pct",
    "dev_close_first_pct",
    # price definitions
    "09:25",
    "09:31",
    "不用日线 open 冒充",
    # sample-size gate and timing
    "有效腿满 30 腿",
    "买腿≥10",
    "卖腿≥10",
    "只记录不判定",
    "第 180 个交易日",
    # summary stats
    "p75", "p90",
    # missing-data handling
    "missing_auction",
    "missing_first_min",
    "sealed_limit",
    "缺失率",
    ">30%",
    "403/429",
    # no post-hoc changes
    "禁止事后改判死线",
    "禁止挑笔",
    "禁止扫阈值救活",
    "禁止提前判定",
    # unverified labels
    "未核实",
]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(here, "report.md")
    with open(report_path, encoding="utf-8") as f:
        report = f.read()

    checks = []

    for token in REQUIRED:
        checks.append((f"report_contains[{token}]", token in report))

    for field in FIELDS:
        checks.append((f"field_in_report[{field}]", field in report))

    header = ",".join(FIELDS)
    checks.append(("csv_header_field_count_20", len(FIELDS) == 20))
    checks.append(("csv_header_unique_fields", len(set(FIELDS)) == len(FIELDS)))
    checks.append(("csv_header_no_spaces", " " not in header))
    # preregistration must not claim a verdict already reached
    checks.append(("no_verdict_claimed", "只预注册，不判定" in report
                   and "判定结果：降级" not in report
                   and "判定结果：通过" not in report))

    n_pass = 0
    for name, ok in checks:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
        n_pass += int(ok)

    print(f"TEMPLATE_CSV_HEADER {header}")
    print(f"FIELD_COUNT {len(FIELDS)}")
    print(f"SUMMARY checks={len(checks)} pass={n_pass} fail={len(checks) - n_pass}")
    print("VERDICT preregistration_only sample=0 kill_line_median_gt_0.15pct "
          "min_valid_legs=30 min_buy=10 min_sell=10")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
