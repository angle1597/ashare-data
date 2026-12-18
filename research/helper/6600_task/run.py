#!/usr/bin/env python3
"""6600: 96项16:45首查复核行落行守卫合成校验.

机制: 首查结果须落 silent-review-v1 行防口头顺延.
规则 (引用6595/6593, 不编新数):
- 6595 auc96-firstcheck-v1: now < 2026-12-18T16:45 只报未到不实查不手动触发;
  到时 dates 含 12-17+12-18 -> 触发 yes, 计数 |dates|/20;
  仍 {12-17} -> 触发 no, 顺延 2026-12-21T16:45;
  缺 12-17 -> 历史被抹 STOP 不顺延;
  落 6593 silent-review-v1 行 (line, review_at, trigger, postpone_to, basis).
- 6593: 触发不顺延; 顺延须未来时点 + 依据 (basis 非空).
只做合成校验, 只打印未到时点不实查; 不读仓库、不查今日资产 dates.
"""
from datetime import datetime

FIRST_CHECK_AT = datetime.fromisoformat("2026-12-18T16:45")
EXPECTED_POSTPONE = "2026-12-21T16:45"  # 未变厚顺延次交易日 (6595引用)
BASE_DATE = "2026-12-17"
NEW_DATE = "2026-12-18"


def validate(row, now, dates, attempted_real_check=False):
    """Return (accepted: bool, reason: str) for a silent-review-v1 row."""
    # 未到时点实查拒绝
    if now < FIRST_CHECK_AT and attempted_real_check:
        return False, "未到2026-12-18T16:45实查拒绝:只报未到不实查不手动触发"
    if now < FIRST_CHECK_AT:
        return False, "未到2026-12-18T16:45:只报未到,不落首查复核行"

    # 必备字段
    for field in ("line", "review_at", "trigger", "postpone_to", "basis"):
        if field not in row:
            return False, f"缺字段:{field}"
    trigger = row["trigger"]
    postpone_to = row["postpone_to"] or ""
    basis = (row["basis"] or "").strip()
    try:
        review_at = datetime.fromisoformat(row["review_at"])
    except (TypeError, ValueError):
        return False, "review_at格式非法"

    # 6593通用守卫: 顺延须未来时点+依据; 触发/STOP不顺延
    if postpone_to:
        try:
            postpone_dt = datetime.fromisoformat(postpone_to)
        except (TypeError, ValueError):
            return False, "postpone_to格式非法"
        if postpone_dt <= review_at:
            return False, "顺延非未来拒绝:postpone_to须晚于review_at"
        if not basis:
            return False, "缺basis拒绝:顺延须有依据"
    if trigger in ("yes", "STOP") and postpone_to:
        return False, f"trigger={trigger}却顺延拒绝:触发/STOP不顺延"

    # 6595三情形
    if BASE_DATE not in dates:
        # 历史被抹: STOP无顺延
        if trigger != "STOP":
            return False, "缺12-17历史被抹须STOP,不顺延"
        if postpone_to:
            return False, "历史被抹STOP无顺延"
        if not basis:
            return False, "缺basis拒绝:STOP须写依据"
        return True, "历史被抹STOP无顺延合法"
    if NEW_DATE in dates:
        # 变厚: 触发yes, 计数|dates|/20, 不顺延
        if trigger != "yes":
            return False, "dates含12-17+12-18须触发yes"
        if not basis:
            return False, "缺basis拒绝:触发须写依据"
        return True, f"变厚触发yes合法 计数|dates|/20={len(dates)}/20"
    # 仍{12-17}: 未变厚, 触发no, 顺延次交易日
    if trigger != "no":
        return False, "仍{12-17}未变厚须触发no"
    if postpone_to != EXPECTED_POSTPONE:
        return False, f"未变厚顺延须为{EXPECTED_POSTPONE}"
    return True, f"未变厚顺延{EXPECTED_POSTPONE}合法"


def row(trigger, postpone_to, basis, review_at="2026-12-18T16:45"):
    return {
        "line": "silent-review-v1:96",
        "review_at": review_at,
        "trigger": trigger,
        "postpone_to": postpone_to,
        "basis": basis,
    }


def main():
    at = datetime.fromisoformat("2026-12-18T16:45")
    before = datetime.fromisoformat("2026-12-18T12:17")
    print("6600 96项16:45首查复核行落行守卫合成校验")
    print("未到时点不实查: now<2026-12-18T16:45只报未到,不实查今日资产dates,不手动触发")
    print("规则: 变厚(dates含12-17+12-18)->yes计数|dates|/20不顺延; "
          "未变厚({12-17})->no顺延2026-12-21T16:45; 缺12-17->STOP不顺延; "
          "顺延须未来时点+basis")

    # (name, row, now, dates, attempted_real_check, expected_accept)
    scenarios = [
        ("S1 变厚行合法",
         row("yes", "", "dates含2026-12-17+2026-12-18"), at,
         {"2026-12-17", "2026-12-18"}, False, True),
        ("S2 未变厚顺延次交易日合法",
         row("no", "2026-12-21T16:45", "dates仍{2026-12-17}未变厚"), at,
         {"2026-12-17"}, False, True),
        ("S3 历史被抹STOP无顺延",
         row("STOP", "", "dates缺2026-12-17历史被抹"), at,
         {"2026-12-18"}, False, True),
        ("S4 触发却顺延拒绝",
         row("yes", "2026-12-21T16:45", "dates含2026-12-17+2026-12-18"), at,
         {"2026-12-17", "2026-12-18"}, False, False),
        ("S5 顺延非未来拒绝",
         row("no", "2026-12-18T16:45", "dates仍{2026-12-17}未变厚"), at,
         {"2026-12-17"}, False, False),
        ("S6 缺basis拒绝",
         row("no", "2026-12-21T16:45", ""), at,
         {"2026-12-17"}, False, False),
        ("S7 未到时点实查拒绝",
         row("yes", "", "提前实查"), before,
         {"2026-12-17", "2026-12-18"}, True, False),
    ]

    passed = 0
    for name, r, now, dates, attempted, expected in scenarios:
        accepted, reason = validate(r, now, dates, attempted)
        verdict = "PASS" if accepted else "REJECT"
        expected_verdict = "PASS" if expected else "REJECT"
        ok = accepted == expected
        passed += ok
        print(f"{name}: verdict={verdict} expected={expected_verdict} "
              f"{'OK' if ok else 'MISMATCH'} | {reason} | row={r}")
        assert ok, f"{name} 期望{expected_verdict}实得{verdict}: {reason}"

    total = len(scenarios)
    print(f"汇总: 合成校验 {passed}/{total} 通过 (期望合法3/拒绝4)")
    assert passed == total
    print("formal_pass=0 无过线 不动真钱")


if __name__ == "__main__":
    main()
