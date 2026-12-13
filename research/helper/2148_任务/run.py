#!/usr/bin/env python3
"""2148 机检：总览每条有报告路径、正式过线0、2139-2143五条齐备、无新判定词。"""
import pathlib, re, sys

here = pathlib.Path(__file__).resolve().parent
text = (here / "report.md").read_text(encoding="utf-8")
checks = []

def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

# 总览表行：以 | 开头、含状态列的行（排除表头/分隔/P2表）
lines = text.splitlines()
overview_rows = []
in_overview = False
for ln in lines:
    if ln.startswith("## 总览"):
        in_overview = True
        continue
    if in_overview and ln.startswith("## "):
        in_overview = False
    if in_overview and ln.startswith("|") and "---" not in ln and "条目" not in ln:
        overview_rows.append(ln)
print(f"overview_rows={len(overview_rows)}")
for r in overview_rows:
    print("ROW", r)

check("overview_rows>=10", len(overview_rows) >= 10, f"n={len(overview_rows)}")
check("every_row_has_report_path",
      all(re.search(r"research/helper/\d+_任务/report\.md", r) for r in overview_rows))
check("formal_pass_zero", "正式过线0" in text and "| 正式过线候选 | **0**" in text)
for n in (2139, 2140, 2141, 2142, 2143):
    check(f"entry_{n}_present", f"research/helper/{n}_任务/report.md" in text)
check("base_2138_present", "research/helper/2138_任务/report.md" in text)
# 刷新五主题关键词
for kw in ("ISST_BLANK_1209_1211", "双账", "48字段", "空账", "09:25"):
    check(f"keyword_{kw}", kw in text)
# 无新判定词：不得新报过线/改判
forbidden = ["新报过线", "新增过线", "正式过线1", "正式过线：1", "过线候选为",
             "判定过线", "宣布过线", "改判为过线", "新判定：过线"]
hits = [w for w in forbidden if w in text]
check("no_new_verdict_words", not hits, f"hits={hits}")
check("summary_only_declared", "只汇总不新判" in text or "只汇总、不新判" in text)
check("p2_table_present", "P2固定表" in text and "结论一句" in text)
check("rerun_command_present", "python3 run.py" in text)

passed = sum(1 for _, ok, _ in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
sys.exit(0 if passed == len(checks) else 1)
