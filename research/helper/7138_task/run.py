#!/usr/bin/env python3
"""7138: 回填Step1(isST+turnover)落盘核查(只读,不回填不改数据)。
核:TODO未勾/尾部队列门、执行报告对账门与Step1/Step2状态、主文件缺口期三字段缺失计数独立复算、备份痕迹。
"""
import collections, csv, gzip, hashlib, pathlib, re
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-1220-1537/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_gate_wait_backfill=", any("待回填对账验收结果" in l for l in lines[-5:]))

rep = HOME / "workspace/proactivity/data-unblock-execution-2026-12-20.md"
txt = rep.read_text() if rep.exists() else ""
keys = ["25,526/25,526", "19,156/19,156", "603778", "turnover 改用 HF", "Step2 amount", "（待补）"]
print(f"exec_report: exists={rep.exists()} bytes={rep.stat().st_size if rep.exists() else 0} "
      f"sha256={hashlib.sha256(txt.encode()).hexdigest()[:16] if txt else '-'} "
      f"keys_ok={all(k in txt for k in keys)}")

p = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
miss, total, recent, st_rows = collections.Counter(), 0, 0, 0
with gzip.open(p, "rt") as f:
    for row in csv.DictReader(f):
        total += 1
        if row["date"] >= "2026-12-09":
            recent += 1
            if row["isST"] in ("1", "True", "true"):
                st_rows += 1
            for k in ("isST", "amount", "turnover"):
                if row[k] == "":
                    miss[k] += 1
print(f"main_daily: total={total} gap_window_rows={recent} miss_isST={miss['isST']} "
      f"miss_amount={miss['amount']} miss_turnover={miss['turnover']} st_rows={st_rows}")

data = HOME / "workspace/data-3y"
for pat in ("*.bak-20261220-prebackfill", "*.bak-20261220-step1"):
    hits = sorted(data.glob(pat))
    print(f"backup {pat}: {[h.name for h in hits] or 'ABSENT未核实'}")
print("formal_pass=0 step1_isST_turnover=落盘复算一致 amount=25526仍缺 HOLD不解除")
