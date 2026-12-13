#!/usr/bin/env python3
"""1694 DAILY_2026-12-13增量1685-1689校验.

只读本地文件: todo.md/daily.md 为本轮 PAT get-file 拉取的仓库快照
(research/HELPER_TODO.md sha e3a56662..., research/helper/DAILY_2026-12-13.md
sha ecce8d6c..., 快照只留本地不推送), 源项 report/output 在
../../helper-1517-1213/{1685..1689}_task/. 不改 HELPER_TODO, 不写 DAILY 终版.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "helper-1517-1213")
todo = open(os.path.join(HERE, "todo.md"), encoding="utf-8").read()
daily = open(os.path.join(HERE, "daily.md"), encoding="utf-8").read()
reports = {n: open(os.path.join(SRC, f"{n}_task", "report.md"), encoding="utf-8").read()
           for n in range(1685, 1690)}
outputs = {n: open(os.path.join(SRC, f"{n}_task", "output.txt"), encoding="utf-8").read()
           for n in range(1685, 1690)}

# 关键读数须在对应源 report.md / output.txt 中逐字可查
# (1686 output 为小数形 0.2443/-0.5728/0.7320/0.7046, 与 report 百分形同值;
#  1687 output 为小数形 mean=-0.0003/-0.0019/0.0066/-0.0032, 与 report %形同值)
RKEY = {1685: ["-0.1956", "+0.1320", "+0.2235", "+0.1244", "+0.1119",
               "-0.0395", "+0.8966", "-0.0448", "负共动", "不报过线"],
        1686: ["150个空仓日", "24.43%", "-57.28%", "73.20%", "51个月",
               "464", "+70.46%", "不改gate", "不报过线"],
        1687: ["479日", "-0.03%", "-0.19%", "+0.66%", "-0.32%",
               "-0.02%", "不立规则", "不报过线"],
        1688: ["24条", "1663六源6条", "1668五时点11行", "1681修复/冻结7条",
               "只记录不判定", "不宣称就绪"],
        1689: ["新增过线宣称0项", "无新过线升级", "checks=66",
               "增量稿，非22:00终版", "1680-1684"]}
OKEY = {1685: ["hold_mean_vs_pre_days pearson=0.8966", "pearson=-0.0448",
               "no passing verdict"],
        1686: ["closed_n=150", "closed_n_share_of_614=0.2443",
               "combined_closed_comp=-0.5728", "share_gross_neg=0.7320",
               "months=51", "closed_n=464", "combined_closed_comp=0.7046",
               "no passing verdict"],
        1687: ["mean=-0.0003", "mean=-0.0019", "mean=0.0066",
               "daymean_unweighted=0.0047", "pooled_count_weighted=-0.0032",
               "mean=-0.0002", "no passing verdict"],
        1688: ["合并条目总数=24", "1663=6 1668=11 1681=7",
               "checks 12/12 PASS", "不宣称就绪"],
        1689: ["SUMMARY checks=66 fails=0", "OVERLINE_CLAIM_COUNT 0"]}

checks = fails = 0
def ck(name, ok):
    global checks, fails
    checks += 1
    if not ok:
        fails += 1
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")

concl, overline = {}, 0
for n in range(1685, 1690):
    lines = [l for l in todo.splitlines() if re.match(rf"^{n}\.\s", l)]
    ck(f"{n}_todo_line_unique", len(lines) == 1)
    line = lines[0] if lines else ""
    ck(f"{n}_has_checkmark", "✅" in line)
    c = line.split("✅", 1)[1].strip() if "✅" in line else ""
    concl[n] = c
    print(f"CONCL {n}: {c}")
    ck(f"{n}_concl_verbatim_in_todo", bool(c) and c in todo)
    for k in RKEY[n]:
        ck(f"{n}_report_key[{k}]", k in reports[n])
    for k in OKEY[n]:
        ck(f"{n}_output_key[{k}]", k in outputs[n])
    pos = bool(re.search(r"过线候选|新增过线宣称[1-9]", c)) or \
        bool(re.search(r"(?<!不)报过线", c.replace("不报过线", "")))
    overline += int(pos)
    ck(f"{n}_no_positive_overline_claim", not pos)

# 仓库 DAILY 现状: 预写版, 并入至1479, 1685-1689 尚未并入(缺口如实记)
ck("daily_is_prewrite_not_final", "预写版" in daily and "22:00" in daily)
ck("daily_formal_overline_zero", "正式过线候选仍为 0" in daily)
ck("daily_coverage_upto_1479", "1475–1479" in daily)
ck("daily_pending_1480_1483", "1480–1483 待填" in daily)
ck("daily_title_prewrite", daily.splitlines()[0].endswith("（预写版，22:00 前终版更新）"))
for n in range(1685, 1690):
    ck(f"daily_not_yet_contains_{n}", str(n) not in daily)

ck("overline_claim_count_eq_0", overline == 0)
print(f"OVERLINE_CLAIM_COUNT {overline}")

rep = open(os.path.join(HERE, "report.md"), encoding="utf-8").read()
for n in range(1685, 1690):
    ck(f"{n}_concl_verbatim_in_1694_report", concl[n] in rep)
ck("1694_report_increment_not_final", "增量稿，非22:00终版" in rep)
ck("1694_report_no_new_overline", "新增过线宣称0项" in rep)
ck("1694_report_daily_gap_marked", "尚未并入" in rep and "未核实" in rep)

print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
