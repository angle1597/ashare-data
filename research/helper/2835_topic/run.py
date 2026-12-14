#!/usr/bin/env python3
"""2835 DAILY夜间十四更: 统计 HELPER_TODO 今日(2026-12-14)打勾数.
口径: 编号行 ^N. 且含 '✅ 2026-12-14', 按唯一编号计数.
本批2831-2835并行交付中, TODO副本尚无其✅, 故实测数不含本批; 本批后投影=实测+5.
formal_pass=0 纪律: 只统计, 不报过线.
用法: python3 run.py [HELPER_TODO.md路径]
"""
import re, sys
from pathlib import Path

CANDIDATES = [
    Path(__file__).resolve().parents[3] / "HELPER_TODO.md",
    Path.home() / "workspace/goals/goal-4/hidden_files/helper-2207-1214/HELPER_TODO.md",
]
path = Path(sys.argv[1]) if len(sys.argv) > 1 else next((p for p in CANDIDATES if p.exists()), CANDIDATES[0])
lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

item = re.compile(r"^(\d+)\.\s")
today, all_items, checked_any = {}, {}, {}
for ln in lines:
    m = item.match(ln)
    if not m:
        continue
    n = int(m.group(1))
    all_items.setdefault(n, []).append(ln)
    if "✅" in ln:
        checked_any.setdefault(n, []).append(ln)
    if "✅ 2026-12-14" in ln:
        today.setdefault(n, []).append(ln)

measured = len(today)
max_today = max(today) if today else 0
batch = [2831, 2832, 2833, 2834, 2835]
batch_checked = [n for n in batch if n in today]
projected = measured + (5 - len(batch_checked))
unhooked_le_2835 = sorted(n for n in all_items if n <= 2835 and n not in checked_any)
today_lines = [ln for v in today.values() for ln in v]
fp1 = sum(1 for ln in today_lines if "formal_pass=1" in ln)
fp0 = sum(1 for ln in today_lines if "formal_pass=0" in ln)
dup = sorted(n for n, v in today.items() if len(v) > 1)
# 2826-2830 上批结论行(供DAILY十三更补记核对)
prev = {n: today[n][0].split("✅", 1)[1].strip() for n in range(2826, 2831) if n in today}

print(f"todo_path={path}")
print(f"today_checked_unique_measured={measured}  # 含✅ 2026-12-14唯一编号, 不含本批未打勾项")
print(f"max_today_checked={max_today}")
print(f"batch_2831_2835_already_checked={batch_checked}")
print(f"today_checked_projected_after_batch={projected}  # 实测+本批未打勾{5-len(batch_checked)}项, 投影非实测")
print(f"unhooked_le_2835={unhooked_le_2835} count={len(unhooked_le_2835)}")
print(f"unhooked_projected_after_batch={[n for n in unhooked_le_2835 if n not in batch]}")
print(f"today_duplicate_numbers={dup}")
print(f"today_formal_pass1_lines={fp1} today_formal_pass0_lines={fp0}")
print("formal_pass=0")
print("formal_pass_count=0  # 正式过线0")
print("paper_fail_closed=0/30")
for n in sorted(prev):
    print(f"prev_{n}={prev[n]}")
print("batch_2831_2834=本批2831-2834并行交付中, 结论未核实不编")
print("tomorrow_first_priority=isST补数+BLOCKED台账首行")
