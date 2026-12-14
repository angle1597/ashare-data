#!/usr/bin/env python3
"""2862 台账定版 BLOCKED 六项处置方案 — 清单生成与完整性校验。
只读校验 report.md：六项齐全、每项四字段（默认建议/确认方/不确认后果/启用顺序）、
启用总顺序与纪律声明在位、formal_pass=0。生成 output.txt 清单。不启用、不写正式台账、不推仓库。
"""
import pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ITEMS = ["C02", "C04", "C11", "C12", "C13", "C14"]
FIELDS = ["默认建议", "确认方", "不确认后果", "启用顺序"]
ORDER = {"C02": 1, "C04": 1, "C12": 2, "C14": 2, "C11": 3, "C13": 4}  # 启用批次

def main():
    report = (HERE / "report.md").read_text(encoding="utf-8")
    lines, fails = [], []

    def check(name, ok, detail=""):
        lines.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())
        if not ok:
            fails.append(name)

    # 六项分节 + 每项四字段
    sections = re.split(r"^### ", report, flags=re.M)[1:]
    by_item = {}
    for s in sections:
        m = re.match(r"(C\d\d)\b", s)
        if m:
            by_item[m.group(1)] = s
    check("six_items_present", sorted(by_item) == sorted(ITEMS), f"found={sorted(by_item)}")
    for it in ITEMS:
        sec = by_item.get(it, "")
        for f in FIELDS:
            check(f"{it}.{f}", f"- {f}：" in sec)
        check(f"{it}.order_batch", f"第 {ORDER[it]} 位" in sec, f"batch={ORDER[it]}")

    # 总顺序与纪律
    check("total_order_section", "## 启用总顺序" in report)
    check("no_confirm_consequence", "## 不确认的总后果" in report)
    check("formal_pass_0", "formal_pass=0" in report)
    check("not_enabled_declared", "不启用" in report and "不写正式台账" in report)
    check("unverified_marked", "未核实" in report)
    check("no_formal_ledger_file", not list(HERE.glob("paper_ledger.csv")))

    lines.append(f"items={len(by_item)} fields_per_item={len(FIELDS)} "
                 f"checks={len(lines)} fails={len(fails)} formal_pass=0")
    lines.append("RESULT " + ("ALL_PASS" if not fails else f"FAIL {fails}"))
    out = "\n".join(lines) + "\n"
    (HERE / "output.txt").write_text(out, encoding="utf-8")
    print(out, end="")
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())
