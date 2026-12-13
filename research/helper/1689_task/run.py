#!/usr/bin/env python3
"""1689 DAILY_2026-12-13增量1680-1684校验: 本地HELPER_TODO逐字抽✅结论,
与1680-1684各report.md关键读数核对, 核过线计数/非终版标注. 只读本地文件,
不推仓库、不改HELPER_TODO."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TODO_PATH = os.path.join(HERE, "..", "HELPER_TODO.md")
SRC_BASE = os.path.join(HERE, "..", "..", "helper-1507-1213")

todo = open(TODO_PATH, encoding="utf-8").read()
reports = {n: open(os.path.join(SRC_BASE, f"{n}_task", "report.md"),
                   encoding="utf-8").read() for n in range(1680, 1685)}

# 关键读数: 均须在对应源report.md中逐字可查(1681的checks23/23在源report为
# "checks 23/23 PASS", 按23/23核; 1682的29/61月在源report为29个月/61/71)
KEY = {1680: ["-0.0440", "+0.0450", "-0.0263", "+0.1097", "-0.0664",
              "+0.1741", "+0.1920", "+0.3567", "不报过线"],
       1681: ["映射错位4→0", "完全消除1", "残余明标3", "23/23",
              "close_price", "signal", "first_min", "slippage", "只记录"],
       1682: ["空仓614日", "-27.17%", "gate开817日", "+87.17%",
              "29个月", "61/71", "不报过线"],
       1683: ["60.58%", "736/1215", "49.55%", "75.11%",
              "479日", "81日", "不报过线"],
       1684: ["新增过线宣称0项", "无新过线升级", "checks=56",
              "增量稿，非22:00终版", "1675-1679"]}

checks = fails = 0
def ck(name, ok):
    global checks, fails
    checks += 1
    if not ok:
        fails += 1
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")

concl = {}
overline = 0
for n in range(1680, 1685):
    lines = [l for l in todo.splitlines() if re.match(rf"^{n}\.", l)]
    ck(f"{n}_todo_line_unique", len(lines) == 1)
    line = lines[0] if lines else ""
    ck(f"{n}_has_checkmark", "✅" in line)
    c = line.split("✅", 1)[1].strip() if "✅" in line else ""
    concl[n] = c
    print(f"CONCL {n}: {c}")
    ck(f"{n}_concl_verbatim_in_todo", bool(c) and c in todo)
    for k in KEY[n]:
        ck(f"{n}_report_key[{k}]", k in reports[n])
    pos = bool(re.search(r"过线候选|新增过线宣称[1-9]", c)) or \
        bool(re.search(r"(?<!不)报过线", c.replace("不报过线", "")))
    overline += int(pos)
    ck(f"{n}_no_positive_overline_claim", not pos)

ck("overline_claim_count_eq_0", overline == 0)
print(f"OVERLINE_CLAIM_COUNT {overline}")
ck("1684_increment_not_final_marked",
   "增量稿非22:00终版" in concl[1684]
   and "增量稿，非22:00终版" in reports[1684])

rp = os.path.join(HERE, "report.md")
if os.path.exists(rp):
    rep = open(rp, encoding="utf-8").read()
    for n in range(1680, 1685):
        ck(f"{n}_concl_verbatim_in_1689_report", concl[n] in rep)
    ck("1689_report_increment_not_final", "增量稿，非22:00终版" in rep)
    ck("1689_report_no_new_overline", "新增过线宣称0项" in rep)
else:
    print("NOTE report.md not yet written, report checks skipped this run")

print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
