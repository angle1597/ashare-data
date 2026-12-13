#!/usr/bin/env python3
"""1703: record fields + missing-annotation method for 1698's 4 same-day
non-reconstructable items (E5/E6/E8/E10). Record only: no capture, no
backfill, no readiness judgement; source reachability stays 未核实."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent

COMMON = ["item_id", "trade_date", "capture_window", "captured_at(Asia/Shanghai)",
          "source_route", "raw_ref", "status", "missing_reason",
          "substitute_used", "recorded_at"]

# (id, window, item_fields, missing_status, missing_rule)
ROWS = [
    ("E5-0925", "2026-12-14 09:25当日",
     ["snapshot_status", "route_id(三路线哪条未核实)", "row_count", "universe_covered"],
     "missing",
     "snapshot记missing,不插补;2026-12-11测试快照不替代;数值字段留空不填0"),
    ("E6-0932", "脚本盘前就绪;数据09:31后、09:32汇总截止前",
     ["script_ready_at", "first_min_status", "extracted_at", "row_count"],
     "missing_first_min",
     "记missing_first_min;脚本未盘前就绪与数据未到分别写missing_reason,不以09:32后数据冒充首分钟"),
    ("E8-close-daily", "快照09:25当日;计数汇总收盘后",
     ["snapshot_ref(E5状态)", "daily_ref", "count_value", "count_computed_at"],
     "missing",
     "无09:25快照则count_value留空、status记missing,不编计数;与日线缺失分开记missing_reason"),
    ("E10-close-W4", "快照/首分钟当日上午;成交汇总收盘后",
     ["auction_snapshot_ref(E5状态)", "first_min_price_ref(E6状态)", "fill_summary_status"],
     "missing",
     "竞价/首分钟任一缺失则只记缺失因,fill_summary_status记missing,不编成交价"),
]

REASON_CODES = ["not_captured(当日未采到)", "route_unverified(路线未验证可达)",
                "script_not_ready(脚本未盘前就绪)", "upstream_missing(上游E5/E6缺失传导)"]

def main():
    print(f"当日不可补造项总数={len(ROWS)}(1698当日快照/首分钟4项=E5/E6/E8/E10)")
    print("公共记录字段=" + ",".join(COMMON))
    for r in ROWS:
        print(f"{r[0]} 窗口={r[1]} | 专属字段={','.join(r[2])} | 缺失status={r[3]} | 缺失标注={r[4]} | 来源可达性=未核实")
    print("missing_reason码(本项拟定,非既有证据)=" + ";".join(REASON_CODES))
    print("通则:status=missing/missing_first_min时数值字段留空(空≠0);substitute_used恒记false,禁止插补/替代/事后补造;迟到采集如实记captured_at,不改标为窗口内")
    report = (HERE / "report.md").read_text(encoding="utf-8") if (HERE / "report.md").exists() else ""
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("总数4且id=E5/E6/E8/E10", len(ROWS) == 4 and [r[0] for r in ROWS] ==
        ["E5-0925", "E6-0932", "E8-close-daily", "E10-close-W4"])
    chk("每项窗口/字段/缺失标注非空", all(r[1] and r[2] and r[4] for r in ROWS))
    chk("缺失status仅missing/missing_first_min", {r[3] for r in ROWS} == {"missing", "missing_first_min"})
    chk("E6缺失status=missing_first_min", ROWS[1][3] == "missing_first_min")
    chk("公共字段含status/missing_reason/substitute_used",
        all(k in COMMON for k in ["status", "missing_reason", "substitute_used"]))
    chk("report含全部条目id", report and all(r[0] in report for r in ROWS))
    chk("report含P2固定表", "P2固定表" in report)
    chk("report含空≠0与禁止替代", "空≠0" in report and "不替代" in report)
    chk("report不判定就绪", report and "已就绪" not in report)
    chk("report保留未核实", report.count("未核实") >= 8)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
