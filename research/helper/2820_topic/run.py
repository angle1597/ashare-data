#!/usr/bin/env python3
"""2820 DAILY夜间十一更与明日交接: 解析本地HELPER_TODO副本计数(只读,不推仓库不改TODO/DAILY)。
口径: 编号行 ^N. ; 今日打勾=含'✅ 2026-12-14'的唯一编号; 未打勾=编号行无✅的唯一编号。
formal_pass: 扫2791-2815编号行 formal_pass=1 计数(应为0), 并核2814/2815结论行。
"""
import pathlib, re
from collections import Counter

TODO = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/helper-2137/HELPER_TODO.md"
DAILY = pathlib.Path.home() / "workspace/helper2811_2815/DAILY_2026-12-14.md"

lines = TODO.read_text(errors="replace").splitlines()
items = []
for l in lines:
    m = re.match(r"(\d+)\.\s*(.*)", l)
    if m:
        items.append((int(m.group(1)), l))

nums = [i for i, _ in items]
dup = {k: v for k, v in Counter(nums).items() if v > 1}
today = sorted({i for i, l in items if "✅ 2026-12-14" in l})
checked = sorted({i for i, l in items if "✅" in l})
unchecked = sorted({i for i, l in items if "✅" not in l})
missing = [i for i in range(1, max(nums) + 1) if i not in set(nums)]

# 未打勾分类(按条目原文性质, 见report): 历史数据卡点 / 未来判别(纸面期/排期) / 本批2816-2820
hist_stuck = [3, 5, 17, 39, 41, 51]        # HF全量/北向0行/回购激励字段缺等数据卡点
future_judge = [92, 94, 96, 99, 100]       # 50笔/纸面期/20日快照/3个月/周月复核, 未到期
this_batch = [2816, 2817, 2818, 2819, 2820]
assert sorted(hist_stuck + future_judge + this_batch) == unchecked, unchecked

seg = [l for i, l in items if 2791 <= i <= 2815]
fp1 = sum("formal_pass=1" in l for l in seg)
fp0 = sum("formal_pass=0" in l for l in seg)
formal_pass = 1 if fp1 else 0
assert formal_pass == 0

daily_heads = [l for l in DAILY.read_text(errors="replace").splitlines()
               if l.startswith("# ") or l.startswith("## 夜间")]
line2814 = next(l for i, l in items if i == 2814)
line2815 = next(l for i, l in items if i == 2815)

print(f"todo_path={TODO}")
print(f"numbered_lines={len(items)} unique_numbers={len(set(nums))} max_number={max(nums)} dup_numbers={dup} missing_numbers={missing}")
print(f"today_2026-12-14_checked_unique={len(today)} today_min={min(today)} today_max={max(today)}")
print(f"checked_unique_total={len(checked)}")
print(f"unchecked_unique={len(unchecked)} unchecked={unchecked}")
print(f"unchecked_hist_stuck={len(hist_stuck)} {hist_stuck}")
print(f"unchecked_future_judge={len(future_judge)} {future_judge}")
print(f"unchecked_this_batch_2816_2820={len(this_batch)} {this_batch}")
print(f"projected_today_checked_if_2816_2820_all_checked={len(today) + len(this_batch)} (投影非实测)")
print(f"projected_unchecked_after_batch={len(unchecked) - len(this_batch)} (投影非实测)")
print(f"seg2791_2815_lines={len(seg)} formal_pass0_lines={fp0} formal_pass1_lines={fp1} formal_pass={formal_pass}")
print("paper_settled=0/30 fail_closed=1 (2814/2815结论, 见下)")
print(f"line2814_tail={line2814[-120:]}")
print(f"line2815_tail={line2815[-120:]}")
print("daily_structure_heads:")
for h in daily_heads:
    print(f"  {h}")
print("tomorrow_first_priority=isST延段补数 + fail-closed纸面BLOCKED记录(依据2814: 出具条件1/9,双轨不出信号,只记BLOCKED不补填)")
print("ASSERT OK formal_pass=0 paper_only=1 no_repo_push=1")
