#!/usr/bin/env python3
"""7136: killer100终局入账 + 队列暂停门复核 (2026-12-20 02:27轮).
只读本地证据: HELPER_TODO副本 / killer100 state+SUMMARY / 本地日线csv.gz.
不抓源站, 不回填, 不解HOLD, formal_pass恒0(本项非策略回测).
"""
import csv, gzip, json, pathlib, re

HOME = pathlib.Path.home()
BASE = HOME / "workspace/goals/goal-4/hidden_files"
todo = (BASE / "helper-0227-1220/HELPER_TODO.md").read_text()
lines = todo.splitlines()
unchecked = [int(m.group(1)) for l in lines
             if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked_numbered={len(unchecked)} {unchecked}")
print(f"todo_has_killer={'killer' in todo} todo_tail_pause={'队列再暂停' in todo}")

state = json.loads((BASE / "killer100/state.json").read_text())
summary = (BASE / "killer100/SUMMARY.md").read_text()
trials = state["trials_base_before_campaign"] + state["total_rounds"]
print(f"killer_status={state['status']} rounds={len(state['completed_rounds'])}/"
      f"{state['total_rounds']} killed={state['killed']} near_pass={state['near_pass']} "
      f"passing={state['passing_candidates']} trials_cumulative={trials}")
print(f"summary_bytes={len(summary.encode())} summary_zero_pass={'0过线候选' in summary}")

daily = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows = latest = 0
latest = ""
gap = {"isST": 0, "amount": 0, "turnover": 0}
gap_rows = 0
with gzip.open(daily, "rt", newline="") as f:
    for r in csv.DictReader(f):
        rows += 1
        if r["date"] > latest:
            latest = r["date"]
        if r["date"] >= "2026-12-09":
            gap_rows += 1
            for k in gap:
                if r[k] in ("", "nan", "NaN", None):
                    gap[k] += 1
print(f"daily_rows={rows} daily_latest={latest} gap_window_rows={gap_rows} gap={gap}")
print("gate_1221_reached=False (today=2026-12-20) paper_HOLD_62_548_632=0/30 formal_pass=0")
