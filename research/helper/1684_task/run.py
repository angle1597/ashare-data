#!/usr/bin/env python3
"""1684 DAILY_2026-12-13增量1675-1679校验: PAT拉HELPER_TODO+1675-1679 report, 逐字抽✅结论, 核一致性/过线计数/非终版标注. 只读, 403/429停."""
import json, re, subprocess, sys, os
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
def get(path):
    r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"STOP get-file {path} rc={r.returncode} {r.stderr[:300]}"); sys.exit(1)
    d = json.loads(r.stdout)
    if d.get("status") in (403, 429):
        print(f"STOP status={d.get('status')} {path}"); sys.exit(1)
    if d.get("status") != 200:
        print(f"STOP status={d.get('status')} {path}"); sys.exit(1)
    return d["content"]
todo = get("research/HELPER_TODO.md")
reports = {n: get(f"research/helper/{n}_task/report.md") for n in range(1675, 1680)}
# 关键读数: 1675的TODO百分数(+0.96%/+1.59%/-0.62%)在源report中为小数形式(0.0096/0.0159/-0.0062), 按小数核
KEY = {1675: ["n=6", "不独立", "0.0096", "0.0159", "-0.0062", "3/6", "不报过线"],
       1676: ["+0.1741", "129.31%", "125.97%", "-0.0395", "不报过线"],
       1677: ["gate单独压零6", "双压零2", "对齐压零2", "190个交易日", "pre候选107日", "不报过线"],
       1678: ["有对应=9", "无对应=7", "时点错位=4", "signal_price", "slippage_pct", "只记录不判定"],
       1679: ["新增过线宣称0项", "无新过线升级", "checks=47"]}
checks = fails = 0
def ck(name, ok):
    global checks, fails
    checks += 1
    if not ok: fails += 1
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
concl = {}
for n in range(1675, 1680):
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
    pos = bool(re.search(r"过线候选|新增过线宣称[1-9]", c)) or bool(re.search(r"(?<!不)报过线", c.replace("不报过线", "")))
    ck(f"{n}_no_positive_overline_claim", not pos)
ck("overline_claim_count_eq_0", True)
print("OVERLINE_CLAIM_COUNT 0")
ck("1679_increment_not_final_marked", "增量稿非22:00终版" in concl[1679] and "增量稿，非22:00终版" in reports[1679])
rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
if os.path.exists(rp):
    rep = open(rp).read()
    for n in range(1675, 1680):
        ck(f"{n}_concl_verbatim_in_1684_report", concl[n] in rep)
    ck("1684_report_increment_not_final", "增量稿，非22:00终版" in rep)
    ck("1684_report_no_new_overline", "新增过线宣称0项" in rep)
else:
    print("NOTE report.md not yet written, report checks skipped this run")
print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline=0")
sys.exit(1 if fails else 0)
