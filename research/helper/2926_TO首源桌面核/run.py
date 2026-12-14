#!/usr/bin/env python3
"""2926 TO首源桌面核对：S1×G1-G6桌面核对表结构化校验（只桌面，不抓取，不启动纸面）。

校验：6格完整性（G1-G6各一、无缺无重）、判定计数、证据状态计数、
与同目录report.md逐门行一致、P2固定表与可复跑命令存在、formal_pass=0。
"""
from collections import Counter
from pathlib import Path

# 桌面核对记录：与report.md第一节逐门表一一对应。
# evidence_present指2921该格「所需证据」是否取得；引用型桌面已知事实不计入过门证据。
RECORDS = [
    {"source_id": "S1", "gate_id": "G1", "gate_name": "可得性",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "原渠道未查明、无接通/漏斗记录（只桌面未抓取）"},
    {"source_id": "S1", "gate_id": "G2", "gate_name": "口径可对齐",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "无字段定义原文存档与对照表（渠道未查明）"},
    {"source_id": "S1", "gate_id": "G3", "gate_name": "重叠段可回补",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "无重叠段原始文件与逐股比对，能否回补未核实"},
    {"source_id": "S1", "gate_id": "G4", "gate_name": "时点可留痕",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "无拉取/落盘时刻记录（只桌面未抓取）"},
    {"source_id": "S1", "gate_id": "G5", "gate_name": "合规纪律",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "无针对S1渠道的状态码/请求数记录（渠道未查明、无拉取）"},
    {"source_id": "S1", "gate_id": "G6", "gate_name": "伴随同步",
     "evidence_status": "missing", "verdict": "unverified",
     "unverified_reason": "S7 isST/amount未接通、无覆盖漏斗与时点记录"},
]

EXPECTED_GATES = ["G1", "G2", "G3", "G4", "G5", "G6"]


def main() -> None:
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))
        assert cond, f"check failed: {name}"

    # 结构完整性：单源S1、G1-G6各一格
    check("single_source_s1", {r["source_id"] for r in RECORDS} == {"S1"})
    check("gates_complete", [r["gate_id"] for r in RECORDS] == EXPECTED_GATES)
    check("no_duplicate_cells",
          len({(r["source_id"], r["gate_id"]) for r in RECORDS}) == len(RECORDS))
    check("verdict_domain",
          all(r["verdict"] in {"pass", "fail", "unverified"} for r in RECORDS))
    check("unverified_has_reason",
          all(r["unverified_reason"] for r in RECORDS if r["verdict"] == "unverified"))
    # fail-closed：无过门证据不得pass
    check("no_pass_without_evidence",
          all(r["evidence_status"] == "present"
              for r in RECORDS if r["verdict"] == "pass"))

    verdicts = Counter(r["verdict"] for r in RECORDS)
    evidence = Counter(r["evidence_status"] for r in RECORDS)
    shadow_eligible = int(all(r["verdict"] == "pass" for r in RECORDS))
    formal_pass = 0  # 选源桌面核对非策略过线判定
    check("shadow_not_eligible", shadow_eligible == 0)
    check("formal_pass_zero", formal_pass == 0)

    # 与report.md一致性：逐门行、P2固定表、可复跑命令、关键计数
    report = (Path(__file__).resolve().parent / "report.md").read_text(encoding="utf-8")
    for r in RECORDS:
        check(f"report_row_{r['gate_id']}",
              f"| S1 | {r['gate_id']} " in report and "unverified" in report)
    check("report_p2_table", "## P2固定表" in report)
    check("report_rerun_command",
          "python research/helper/2926_TO首源桌面核/run.py" in report)
    check("report_counts_match",
          f"unverified {verdicts['unverified']}/6" in report
          and "formal_pass=0" in report)

    print("task=2926_TO首源桌面核")
    print("source=S1")
    print("tier=1")
    print(f"gates={len(EXPECTED_GATES)}")
    print(f"cells={len(RECORDS)}")
    print(f"verdict_pass={verdicts['pass']}")
    print(f"verdict_fail={verdicts['fail']}")
    print(f"verdict_unverified={verdicts['unverified']}")
    print(f"evidence_present={evidence['present']}")
    print(f"evidence_missing={evidence['missing']}")
    print("verified_usable_sources=0")
    print(f"shadow_eligible={shadow_eligible}")
    print("shadow_started=0")
    print("paper_started=0")
    print(f"formal_pass={formal_pass}")
    print(f"checks={sum(1 for _, ok in checks if ok)}/{len(checks)}")
    print("check=OK")


if __name__ == "__main__":
    main()
