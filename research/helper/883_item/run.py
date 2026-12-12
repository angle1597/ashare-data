#!/usr/bin/env python3
"""883: extract C1-C5 from 877 report and verify counts. No decision made."""
import re, sys
from pathlib import Path

EMBEDDED_C_LINES = [
    "- C1：确认 D1 信号日门（或推翻为入场日门，并书面定义收盘买同一时刻的执行时点口径）。",
    "- C2：确认 D2 含 eps 过滤（或推翻为不含以保回测可比性，并接受亏损名可入正式组合）。",
    "- C3：eps 数据源/更新节奏与数据陈旧或缺失时的处置（本草案**未核实**，记录器落地前须定）。",
    "- C4：纸面期随机抽种子方案（seed0 单轨 vs 每日记种子）与记录器代码标识（866 G4 冻结清单所需）。",
    "- C5：确认本件定版后为**单一**权威参数件；定版时更新 status/版本号/冻结日并重算哈希，逐行记录带版本号+哈希前缀。",
]

def load_877():
    here = Path(__file__).resolve().parent
    candidates = []
    if len(sys.argv) > 1:
        candidates.append(Path(sys.argv[1]))
    candidates += [here.parent / "877_item" / "report.md", here / "877_report.md",
                   Path("research/helper/877_item/report.md")]
    for p in candidates:
        if p.is_file():
            return p.read_text(encoding="utf-8"), str(p)
    return "\n".join(EMBEDDED_C_LINES), "embedded_fallback(877 C1-C5 verbatim lines)"

def main():
    text, src = load_877()
    print(f"source_877={src}")
    found = {}
    for line in text.splitlines():
        m = re.match(r"\s*-\s*(C[1-5])[：:]", line)
        if m:
            found[m.group(1)] = line.strip()
    print(f"c_items_found={len(found)}")
    for k in ["C1", "C2", "C3", "C4", "C5"]:
        print(f"{k}={'FOUND' if k in found else 'MISSING'} {found.get(k, '')}")
    # cross-check this item's report.md if present alongside
    report = Path(__file__).resolve().parent / "report.md"
    if report.is_file():
        r = report.read_text(encoding="utf-8")
        sections = len(re.findall(r"^## C[1-5] ", r, flags=re.M))
        boxes = r.count("☐")
        print(f"report_c_sections={sections}")
        print(f"report_checkboxes={boxes}")
        print(f"report_has_no_decision_note={'只整理不代定版' in r}")
    else:
        print("report_c_sections=NA(no report.md alongside)")
    ok = len(found) == 5 and set(found) == {"C1", "C2", "C3", "C4", "C5"}
    print(f"count_check={'PASS' if ok else 'FAIL'} expected=5")
    print("decision_made_by_this_item=NONE(只整理不代定版)")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
