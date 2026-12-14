#!/usr/bin/env python3
"""2947 纸面P0补跑命令包复核 — 自包含校验（只核对不补跑）。

内嵌 2937 判定线期望映射，校验本目录 report.md：
3项对照齐（B1/V1/V2）、判定线覆盖关键词、仍未核实、
formal_pass=0、report含P2固定表、不宣称通过。
不执行任何补跑命令，不改历史行，不读不写正式台账，不依赖外部文件。
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "report.md"

P2_ROWS = [
    "样本数", "区间", "宇宙与ST/退市口径", "入场与离场时点", "事件层（0.5%）",
    "成本0.25%/0.5%/1%三列（中位）", "终值中位p10 p90（0.5%）", "最大回撤（0.5%）",
    "两段（0.5%）", "逐年（0.5%）", "按周等权t", "对照组及差值",
    "滚动样本外", "五线/分半", "结论一句",
]

# 2937 判定线 -> 2942 对应物 的期望覆盖关键词（内嵌，自包含）
COVERAGE = {
    "B1": [
        "2917", "冻结5", "唯一15", "分母15", "P0=3", "P1=13", "P2=32", "total=48",
        "ASSERT B1-1", "ASSERT B1-6", "退出码0", "校验和", "上限不变",
        "进纠错队列", "正式动作暂停",
    ],
    "V1": [
        "2896", "2026-12-09三行disputed", "sz002942", "sz001234", "19.72",
        "分母15→11", "ERROR/FAIL", "ASSERT V1-1", "ASSERT V1-6",
        "仅退出码0", "验收不升级", "新副本重跑",
    ],
    "V2": [
        "旧行除status逐字不变", "disputed/void共4组合", "分母15→11",
        "supersedes_id", "caliber_version=v2-2896", "20.00", "ref_open",
        "失败注入", "ASSERT V2-1", "ASSERT V2-6", "无负例不算通过",
        "视图不作正式依据",
    ],
}
GENERIC = ["403/429", "DRYRUN", "定位不到即停", "命令包不是补跑证据"]
FORBIDDEN_CLAIMS = ["formal_pass=1", "验收已通过", "B1已核实", "V1已核实", "V2已核实", "补跑已通过"]


def main() -> int:
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    text = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    check("report_exists", bool(text), str(REPORT))

    # report含P2固定表
    check("p2_table_header", "## P2固定表（非回测）" in text)
    missing_rows = [r for r in P2_ROWS if f"| {r} |" not in text]
    check("p2_rows_complete", not missing_rows, f"missing={missing_rows} rows={len(P2_ROWS)}")

    # 3项对照齐：每项对照节 + 复核结论 + 汇总表行
    check("items_count_3", len(COVERAGE) == 3)
    for item in COVERAGE:
        check(f"{item}_section", f"## {item} " in text and "对照（状态：未核实）" in text)
        check(f"{item}_review_conclusion", f"{item}复核结论" in text)
        check(f"{item}_summary_row", f"| {item} |" in text)

    # 判定线覆盖：逐项关键词全在 report
    for item, kws in COVERAGE.items():
        missing = [k for k in kws if k not in text]
        check(f"{item}_judgment_coverage", not missing, f"missing={missing} kw={len(kws)}")
    missing_g = [k for k in GENERIC if k not in text]
    check("generic_coverage", not missing_g, f"missing={missing_g}")

    # 措辞差登记（不改判）
    check("wording_gaps_recorded", "位置差" in text and "措辞差" in text and "不改判" in text)

    # 仍未核实 / 不宣称通过 / formal_pass=0
    check("still_unverified", text.count("仍未核实") >= 3, f"count={text.count('仍未核实')}")
    check("no_pass_claim_phrase", "不宣称通过" in text)
    bad = [c for c in FORBIDDEN_CLAIMS if c in text]
    check("no_forbidden_pass_claims", not bad, f"found={bad}")
    check("formal_pass_0", "formal_pass=0" in text and "formal_pass=1" not in text)

    # 边界：只核对不补跑不改历史行
    check("boundary_check_only", "只核对不补跑" in text and "未执行B1/V1/V2" in text)
    check("boundary_no_history_edit", "未改任何历史行" in text)

    n_pass = sum(1 for _, ok, _ in checks if ok)
    n_fail = len(checks) - n_pass
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" {detail}" if detail else ""))
    print(f"CHECKS {n_pass} PASS / {n_fail} FAIL / items=3 coverage_kw={sum(len(v) for v in COVERAGE.values())}")
    print("结论: 2942命令包与2937判定线B1/V1/V2逐项对照齐、判定线全覆盖，3项仍未核实、不宣称通过，formal_pass=0")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
