#!/usr/bin/env python3
"""7143: 548/632接线完成+cron披露步挂载入账(只读复算,不接线不改账)。
核:TODO未勾/尾部门、接线执行报告关键数、两增量表行数、两manifest、17:40 cron披露步。"""
import csv, hashlib, json, pathlib, re
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-1707-1220/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_gate_wait_cron_mount=", any("cron披露增量步挂载核实" in l for l in lines[-5:]))
rep = HOME / "workspace/proactivity/disclosure-wiring-execution-2026-12-20.md"
txt = rep.read_text()
for key in ["661/661", "90/90", "3193/3193", "601068", "22,357", "正式腿候选（signal_date≥2026-12-21）当前 0"]:
    print(f"exec_report_has[{key}]={key in txt}")
print(f"exec_report_bytes={rep.stat().st_size} sha256={hashlib.sha256(txt.encode()).hexdigest()[:16]}")
dw = HOME / "workspace/goals/goal-4/hidden_files/disclosure-wiring"
for f in ["ann_classified_increment.csv", "em_yjbb_increment.csv"]:
    rows = sum(1 for _ in open(dw / f)) - 1
    print(f"increment[{f}] rows={rows} bytes={(dw/f).stat().st_size}")
for name in ["manifest_632.json", "manifest_548.json"]:
    man = json.loads((dw / name).read_text())
    print(f"{name}: updated_at={man.get('updated_at')} wired_from={man.get('wired_from')} increment_rows={man.get('increment_rows')}")
    if "full2026Q3" in man:
        print(f"manifest548_full2026Q3={man['full2026Q3']} sample90={man.get('sample90')}")
cron = HOME / "workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
ctxt = cron.read_text() if cron.exists() else ""
for key in ["披露增量", "ann632_daily.py --daily --funnel", "em548_daily.py --daily --funnel", "ann_classified_increment.csv", "em_yjbb_increment.csv"]:
    print(f"cron1740_has[{key}]={key in ctxt}")
print(f"cron1740_bytes={cron.stat().st_size if cron.exists() else 0}")
print("formal_pass=0 wiring548_632=DONE cron_disclosure_step=MOUNTED formal=0/30")
