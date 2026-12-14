#!/usr/bin/env python3
"""2956 TO伴随源桌面核对自包含校验（只桌面、不抓取、不启动纸面）。

校验：6门齐、判定全unverified、pass=0、fail=0、证据缺失6、
fail-closed不得进影子、S7未通则TO全过也不启动、MID纸面BLOCKED、
formal_pass=0，并核report.md含P2固定表。实际运行生成同目录output.txt。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

# S7 伴随isST/amount逐日源（绑定伴随、不入梯队，非TO替代源）逐门桌面核对
ROWS = [
    {"source_id": "S7", "gate_id": "G1", "gate_name": "可得性",
     "evidence_present": 0, "verdict": "unverified"},
    {"source_id": "S7", "gate_id": "G2", "gate_name": "口径可对齐",
     "evidence_present": 0, "verdict": "unverified"},
    {"source_id": "S7", "gate_id": "G3", "gate_name": "重叠段可回补",
     "evidence_present": 0, "verdict": "unverified"},
    {"source_id": "S7", "gate_id": "G4", "gate_name": "时点可留痕",
     "evidence_present": 0, "verdict": "unverified"},
    {"source_id": "S7", "gate_id": "G5", "gate_name": "合规纪律",
     "evidence_present": 0, "verdict": "unverified"},
    {"source_id": "S7", "gate_id": "G6", "gate_name": "伴随同步",
     "evidence_present": 0, "verdict": "unverified"},
]

TIER = "paired"  # 绑定伴随、不入梯队（2921）
IS_TO_SUBSTITUTE = 0  # 非TO替代源，与任一TO源绑定
PAIRED_TO_SOURCE = "未核实"  # 所绑定TO源未选定
SHADOW_STARTED = 0
PAPER_STARTED = 0
MID_PAPER_STATUS = "BLOCKED"

P2_REQUIRED = [
    "## P2固定表",
    "| 样本数 |",
    "| 区间 |",
    "| 宇宙与ST口径 |",
    "| 入场与离场 |",
    "| 成本三档（0.25%/0.5%/1%） |",
    "| 终值中位/p10/p90 |",
    "| 最大回撤 |",
    "| 两段 |",
    "| 逐年 |",
    "| 周t（按周等权t） |",
    "| 对照组 |",
    "| 滚动样本外 |",
    "| 结论一句 |",
    "formal_pass=0",
]


def main() -> None:
    gates = [r["gate_id"] for r in ROWS]
    verdicts = [r["verdict"] for r in ROWS]
    pass_count = verdicts.count("pass")
    fail_count = verdicts.count("fail")
    unverified_count = verdicts.count("unverified")
    evidence_present = sum(r["evidence_present"] for r in ROWS)
    evidence_missing = len(ROWS) - evidence_present
    shadow_eligible = 1 if pass_count == 6 else 0
    # S7未通（未六门全pass）则任一TO源全过也不启动
    paper_blocked_by_s7 = 1 if pass_count != 6 else 0
    formal_pass = 0

    report_path = HERE / "report.md"
    report_text = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    p2_missing = [s for s in P2_REQUIRED if s not in report_text]
    report_has_p2 = 1 if not p2_missing else 0

    checks = {
        "gates_complete_G1_G6": gates == ["G1", "G2", "G3", "G4", "G5", "G6"],
        "all_verdict_unverified": unverified_count == 6 and pass_count == 0 and fail_count == 0,
        "pass_zero": pass_count == 0,
        "fail_zero": fail_count == 0,
        "evidence_missing_6": evidence_missing == 6 and evidence_present == 0,
        "fail_closed_no_shadow": shadow_eligible == 0 and SHADOW_STARTED == 0,
        "s7_unverified_blocks_paper": paper_blocked_by_s7 == 1 and PAPER_STARTED == 0,
        "mid_paper_blocked": MID_PAPER_STATUS == "BLOCKED" and PAPER_STARTED == 0,
        "formal_pass_zero": formal_pass == 0,
        "report_has_p2_fixed_table": report_has_p2 == 1,
    }
    all_ok = all(checks.values())

    lines = [
        "item=2956",
        "source_id=S7",
        "source_name=伴随isST/amount逐日源",
        f"is_to_substitute={IS_TO_SUBSTITUTE}",
        f"paired_to_source={PAIRED_TO_SOURCE}",
        f"tier={TIER}",
        f"gates={','.join(gates)}",
        f"cells={len(ROWS)}",
        f"pass={pass_count}",
        f"fail={fail_count}",
        f"unverified={unverified_count}",
        f"evidence_present={evidence_present}",
        f"evidence_missing={evidence_missing}",
        f"shadow_eligible={shadow_eligible}",
        f"shadow_started={SHADOW_STARTED}",
        f"paper_started={PAPER_STARTED}",
        f"paper_blocked_by_s7={paper_blocked_by_s7}",
        f"mid_paper_status={MID_PAPER_STATUS}",
        f"formal_pass={formal_pass}",
        f"report_has_p2_fixed_table={report_has_p2}",
    ]
    for name, ok in checks.items():
        lines.append(f"CHECK {name}={'OK' if ok else 'FAIL'}")
    lines.append(f"CHECKS={'ALL_OK' if all_ok else 'FAILED'}")
    if p2_missing:
        lines.append(f"p2_missing={';'.join(p2_missing)}")

    out = "\n".join(lines) + "\n"
    (HERE / "output.txt").write_text(out, encoding="utf-8")
    print(out, end="")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
