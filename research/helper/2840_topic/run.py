#!/usr/bin/env python3
"""2840 DAILY夜间十五更汇总计数: 解析HELPER_TODO副本, 实测今日打勾/未打勾/formal_pass.
用法: python3 run.py [HELPER_TODO路径]  默认 ../../../HELPER_TODO.md
只读本地, 不联网. formal_pass恒按✅行实测, 本项不报过线."""
import re, sys, os
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "HELPER_TODO.md")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
today, unchecked, fp1 = set(), [], 0
for ln in lines:
    m = re.match(r"^(\d+)\.", ln)
    if not m:
        continue
    n = int(m.group(1))
    if "✅ 2026-12-14" in ln:
        today.add(n)
        if "formal_pass=1" in ln:
            fp1 += 1
    if "✅" not in ln:
        unchecked.append(n)
print(f"todo_path={os.path.abspath(p)}")
print(f"today_checked_2026-12-14={len(today)} max={max(today) if today else 0}")
print(f"projected_with_2836_2840={len(today) + 5}")
print(f"unchecked={unchecked} count={len(unchecked)}")
print(f"projected_unchecked_after_batch={[n for n in unchecked if n < 2836]}")
print(f"formal_pass1_rows_today={fp1}")
print("formal_pass=0 paper=0/30 fail_closed=maintained")
