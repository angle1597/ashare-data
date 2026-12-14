#!/usr/bin/env python3
"""2825 DAILY夜间十二更本地准备：解析本地TODO副本，只统计不改文件。"""
import re
from collections import Counter
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-2147/HELPER_TODO.md"
TODAY = "2026-12-14"
BATCH = list(range(2821, 2826))
HIST = [3, 5, 17, 39, 41, 51]
FUTURE = [92, 94, 96, 99, 100]

lines = TODO.read_text(encoding="utf-8", errors="replace").splitlines()
pat = re.compile(r"^(\d+)\.\s")
rows = []
for ln in lines:
    m = pat.match(ln)
    if m:
        rows.append((int(m.group(1)), ln))

nums = [n for n, _ in rows]
cnt = Counter(nums)
unique = sorted(set(nums))
checked = sorted({n for n, ln in rows if "✅" in ln})
today_checked = sorted({n for n, ln in rows if f"✅ {TODAY}" in ln})
unchecked = sorted(set(unique) - set(checked))
hist = [n for n in unchecked if n in HIST]
future = [n for n in unchecked if n in FUTURE]
batch_un = [n for n in unchecked if n in BATCH]
other_un = [n for n in unchecked if n not in HIST + FUTURE + BATCH]
dups = {n: c for n, c in sorted(cnt.items()) if c > 1}
missing = [n for n in range(1, max(unique) + 1) if n not in set(unique)]

# 本批前一段 2816-2820 与更早 2791-2820 的 formal_pass 标记（只数行内字面）
seg = [(n, ln) for n, ln in rows if 2791 <= n <= 2820]
fp0 = sum(1 for _, ln in seg if "formal_pass=0" in ln)
fp1 = sum(1 for _, ln in seg if "formal_pass=1" in ln)
line2820 = next((ln for n, ln in rows if n == 2820), "")
line2814 = next((ln for n, ln in rows if n == 2814), "")

proj_today = len(today_checked) + len(batch_un)
proj_unchecked = len(unchecked) - len(batch_un)

print(f"todo_path={TODO}")
print(f"numbered_lines={len(rows)} unique_numbers={len(unique)} max_number={max(unique)} dup_numbers={dups} missing_numbers={missing}")
print(f"today_{TODAY}_checked_unique={len(today_checked)} today_min={min(today_checked)} today_max={max(today_checked)}")
print(f"checked_unique_total={len(checked)}")
print(f"unchecked_unique={len(unchecked)} unchecked={unchecked}")
print(f"unchecked_hist_stuck={len(hist)} {hist}")
print(f"unchecked_future_judge={len(future)} {future}")
print(f"unchecked_this_batch_2821_2825={len(batch_un)} {batch_un}")
print(f"unchecked_other={len(other_un)} {other_un}")
print(f"projected_today_checked_if_2821_2825_all_checked={proj_today} (投影非实测)")
print(f"projected_unchecked_after_batch={proj_unchecked} (投影非实测)")
print(f"seg2791_2820_lines={len(seg)} formal_pass0_lines={fp0} formal_pass1_lines={fp1} formal_pass=0")
print("paper_settled=0/30 fail_closed=1 (2814/2815/2820结论, 见下)")
print(f"line2814_tail={line2814[-180:]}")
print(f"line2820_tail={line2820[-180:]}")
print("tomorrow_first_priority=isST延段补数 + fail-closed纸面BLOCKED记录(承2820; 依据2814: 出具条件1/9,双轨不出信号,只记BLOCKED不补填; 2816: 延段12766行isST/amount/turnover全0,六项验收全过才解除)")

assert fp1 == 0
assert set(batch_un) == set(BATCH), batch_un
assert hist == HIST and future == FUTURE and other_un == []
print("ASSERT OK formal_pass=0 paper_only=1 no_repo_push=1")
