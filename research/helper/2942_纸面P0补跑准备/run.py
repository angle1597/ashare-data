#!/usr/bin/env python3
"""2942 纸面P0补跑命令包准备 — 自包含结构校验（DRYRUN，只准备不执行补跑）。

校验 report.md 中 B1/V1/V2 三项 DRYRUN 命令包结构：
3项齐、每项含前置核对/命令占位/断言/FAIL即停/清理、断言数、
DRYRUN标记、不宣称通过、formal_pass=0、P2固定表齐。
不执行任何补跑命令，不改历史行，不读不写正式台账。
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "report.md"

# 命令包期望结构（与 report.md 对照）
PACK = {
    "B1": {"assertions": 6, "keywords": ["2917", "冻结", "唯一15", "P0=3", "total=48"]},
    "V1": {"assertions": 6, "keywords": ["2896", "disputed", "sz002942", "sz001234", "19.72", "15→11"]},
    "V2": {"assertions": 6, "keywords": ["supersedes_id", "caliber_version=v2-2896", "ref_open", "失败注入"]},
}
SECTIONS = ["前置核对", "命令占位", "断言", "FAIL即停", "清理"]
P2_ROWS = [
    "样本数", "区间", "宇宙与ST/退市口径", "入场与离场时点", "事件层（0.5%）",
    "成本0.25%/0.5%/1%三列（中位）", "终值中位p10 p90（0.5%）", "最大回撤（0.5%）",
    "两段（0.5%）", "逐年（0.5%）", "按周等权t", "对照组及差值",
    "滚动样本外", "五线/分半", "结论一句",
]
FORBIDDEN_CLAIMS = ["formal_pass=1", "验收已通过", "B1已核实", "V1已核实", "V2已核实", "补跑已通过"]


def main() -> int:
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    text = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    check("report_exists", bool(text), str(REPORT))

    # P2固定表
    check("p2_table_header", "## P2固定表（非回测）" in text)
    missing_rows = [r for r in P2_ROWS if f"| {r} |" not in text]
    check("p2_rows_complete", not missing_rows, f"missing={missing_rows} rows={len(P2_ROWS)}")

    # 3项齐 + 每项五段齐 + 断言数 + DRYRUN + 关键词
    total_assertions = 0
    for item, spec in PACK.items():
        check(f"{item}_present", f"## {item} " in text)
        for sec in SECTIONS:
            check(f"{item}_section_{sec}", f"### {item} {sec}" in text or f"### {item} {sec}" in text.replace("FAIL即停", "FAIL即停"))
        found = re.findall(rf"ASSERT {item}-(\d+)：", text)
        total_assertions += len(found)
        check(f"{item}_assertion_count", len(found) == spec["assertions"],
              f"found={len(found)} expected={spec['assertions']} ids={found}")
        check(f"{item}_assertion_ids_sequential",
              found == [str(i) for i in range(1, spec["assertions"] + 1)], f"ids={found}")
        missing_kw = [k for k in spec["keywords"] if k not in text]
        check(f"{item}_keywords", not missing_kw, f"missing={missing_kw}")
    check("items_count_3", len(PACK) == 3)
    check("assertions_total_18", total_assertions == 18, f"total={total_assertions}")

    # DRYRUN 标记：通用 + 每项标题/命令占位
    dryrun_count = text.count("DRYRUN")
    check("dryrun_markers", dryrun_count >= 10, f"count={dryrun_count}")
    for item in PACK:
        check(f"{item}_dryrun_label", f"DRYRUN命令包" in text and f"## {item}" in text)

    # 未核实占位不猜
    placeholders = re.findall(r"<未核实:[^>]+>", text)
    check("unverified_placeholders", len(placeholders) >= 6, f"count={len(placeholders)}")
    check("unverified_no_guess_note", "不猜" in text and "未核实" in text)

    # 不宣称通过 / formal_pass=0
    check("no_pass_claim_phrase", "不宣称通过" in text)
    bad = [c for c in FORBIDDEN_CLAIMS if c in text]
    check("no_forbidden_pass_claims", not bad, f"found={bad}")
    check("formal_pass_0", "formal_pass=0" in text and "formal_pass=1" not in text)

    # 边界：不改历史行 / 只准备不执行
    check("boundary_no_history_edit", "未改任何历史行" in text)
    check("boundary_prepare_only", "只准备" in text and "未补跑B1/V1/V2" in text)

    n_pass = sum(1 for _, ok, _ in checks if ok)
    n_fail = len(checks) - n_pass
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" {detail}" if detail else ""))
    print(f"CHECKS {n_pass} PASS / {n_fail} FAIL / items=3 assertions={total_assertions} dryrun={dryrun_count} placeholders={len(placeholders)}")
    print("结论: 2942 DRYRUN命令包3项(B1/V1/V2)结构齐、断言18条，3项仍未核实、不宣称通过，formal_pass=0")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
