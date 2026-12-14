#!/usr/bin/env python3
"""2923 门关判据台账自包含校验：字段齐、日历日期正确、formal_pass=0。不回测、不读新数据。"""
import datetime as dt
import os
import sys

# 台账字段（值转录2918）
LEDGER = {
    "对象": "门关躲跌（62单票支撑证据；gate_closed_mean对数点）",
    "状态": "暂定观察；formal_pass=0；全过不升级",
    "窗口": "2027-01-01起；2026-12残月不计",
    "冻结口径": "0.5%成本、30 seeds、FULL/奇ODD/偶EVEN代码末位奇偶分半",
    "符号线": "每新年末累计FULL/奇/偶三组全>0，任一≤0降级；不设量级线",
    "集中度线": "2027-2029最大单年占比>50%或剔最大年残差≤0降级",
    "暴露下限": "门关空仓日中位年均<30日顺延一年只一次，仍不足未核实/无结论",
    "判定动作-降级": "撤下支撑证据、只观察、不进选股理由、formal_pass维持0",
    "判定动作-维持": "只维持暂定观察、不升级、不报过线",
    "禁令": "禁调参/扫阈值/换分半/改窗口/剔年份/挑种子/改门规则拼接",
    "未核实": "2027-2029新数据、seeds清单、反事实、滑点冲击、退市覆盖、isST戳义",
}
REQUIRED_FIELDS = ["对象", "状态", "窗口", "符号线", "集中度线", "暴露下限",
                   "判定动作-降级", "判定动作-维持", "禁令", "未核实"]

# 判定日历（2918写死：2027-12-31中期、其后每年末复判、2029-12-31终判）
CALENDAR = [
    ("2027-01-01", "窗口开启"),
    ("2027-12-31", "中期判定"),
    ("2028-12-31", "年度复判"),
    ("2029-12-31", "终判"),
]
EXPECTED = [("2027-01-01", "窗口开启"), ("2027-12-31", "中期判定"),
            ("2028-12-31", "年度复判"), ("2029-12-31", "终判")]
EXPOSURE_MIN_DAYS = 30          # 引2918（历史逐年最低33日）
CONCENTRATION_MAX_SHARE = 0.50  # 引2918/2913定义
SIGN_LINE = 0                   # 三组须全>0
DEFERRAL_MAX = 1                # 暴露不足只顺延一次
FORMAL_PASS = 0


def main():
    errors = []
    # 1) 字段齐
    missing = [f for f in REQUIRED_FIELDS if f not in LEDGER or not LEDGER[f].strip()]
    if missing:
        errors.append(f"missing_fields={','.join(missing)}")
    # 2) 日历日期正确：与预期一致、均为合法日期、严格递增、判定点均为年末12-31
    if CALENDAR != EXPECTED:
        errors.append("calendar_mismatch_expected")
    dates = []
    for d, _ in CALENDAR:
        try:
            dates.append(dt.date.fromisoformat(d))
        except ValueError:
            errors.append(f"bad_date={d}")
    if dates != sorted(dates) or len(set(dates)) != len(dates):
        errors.append("calendar_not_strictly_increasing")
    for d, label in CALENDAR[1:]:
        if not d.endswith("-12-31"):
            errors.append(f"judge_date_not_year_end={d}")
    # 中期=首个完整新年末、终判=三个完整新年（2027,2028,2029）
    if dates and (dates[1].year - dates[0].year != 0 or dates[-1].year - dates[0].year != 2):
        errors.append("calendar_span_wrong")
    # 3) 阈值转录校验（只核对2918既有值，不扫描）
    if EXPOSURE_MIN_DAYS != 30 or CONCENTRATION_MAX_SHARE != 0.50 or DEFERRAL_MAX != 1:
        errors.append("threshold_transcription_wrong")
    # 4) report.md 若在同目录，核对关键字段/日期/P2/复跑命令齐全
    report = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    report_checked = 0
    if os.path.exists(report):
        text = open(report, encoding="utf-8").read()
        report_checked = 1
        for token in REQUIRED_FIELDS + [d for d, _ in CALENDAR] + \
                ["P2固定表", "formal_pass=0", "未核实",
                 "python research/helper/2923_门关判据台账/run.py"]:
            if token not in text:
                errors.append(f"report_missing={token}")

    print("item=2923")
    print("topic=门关判据台账")
    print(f"ledger_fields={len(LEDGER)}")
    print(f"required_fields={len(REQUIRED_FIELDS)}")
    print(f"missing_fields={len(missing)}")
    print(f"calendar_nodes={len(CALENDAR)}")
    print("window_start=2027-01-01")
    print("midterm_judge=2027-12-31")
    print("review_judge=2028-12-31")
    print("final_judge=2029-12-31")
    print(f"exposure_min_days={EXPOSURE_MIN_DAYS}")
    print(f"concentration_max_share={CONCENTRATION_MAX_SHARE}")
    print(f"sign_line_gt={SIGN_LINE}")
    print(f"deferral_max={DEFERRAL_MAX}")
    print(f"report_checked={report_checked}")
    print("backtest=0")
    print(f"formal_pass={FORMAL_PASS}")
    print(f"errors={len(errors)}")
    for e in errors:
        print(f"error={e}")
    print("status=" + ("ok" if not errors else "FAIL"))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
