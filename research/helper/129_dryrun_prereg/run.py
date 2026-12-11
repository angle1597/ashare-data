#!/usr/bin/env python3
"""第129项 dry-run 预注册清单校验。

只校验 checklist.csv 的结构完整性与三链路覆盖，
不运行 63/64/120 记录器，不验证真实竞价，不下单、不改规则。
"""
import csv
import collections
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
CHECKLIST = HERE / "checklist.csv"
REQUIRED_CHAINS = ["候选生成", "竞价快照", "到期回填"]
REQUIRED_FIELDS = ["id", "chain", "recorder", "item", "input",
                   "expected_output", "pass_criteria", "result"]


def main() -> int:
    with CHECKLIST.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    print(f"checklist: {CHECKLIST.name}")
    print(f"total_items: {len(rows)}")

    by_chain = collections.Counter(r["chain"] for r in rows)
    print("by_chain:")
    for chain in sorted(by_chain):
        print(f"  {chain}: {by_chain[chain]}")

    by_result = collections.Counter(r["result"] for r in rows)
    print("by_result:")
    for result in sorted(by_result):
        print(f"  {result}: {by_result[result]}")

    problems = []

    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        problems.append("duplicate ids found")

    for r in rows:
        for field in REQUIRED_FIELDS:
            if not (r.get(field) or "").strip():
                problems.append(f"{r.get('id', '?')}: empty field {field}")

    print("required_chain_coverage:")
    for chain in REQUIRED_CHAINS:
        n = by_chain.get(chain, 0)
        status = "OK" if n > 0 else "MISSING"
        print(f"  {chain}: {n} [{status}]")
        if n == 0:
            problems.append(f"required chain missing: {chain}")

    # 预注册阶段：结果列应全部为「未核实」，防止把未跑的链路写成已通过。
    non_unverified = [r["id"] for r in rows if r["result"] != "未核实"]
    print(f"prereg_all_unverified: {'yes' if not non_unverified else 'no ' + str(non_unverified)}")

    if problems:
        print("coverage_check: FAIL")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("coverage_check: PASS (structure only; trading chains not verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
