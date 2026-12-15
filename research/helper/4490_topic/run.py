#!/usr/bin/env python3
"""4490 DAILY汇总准备版：只解析本地 HELPER_TODO.md 计数，不跑回测、不改TODO。
口径：以「行」为单位；今日打勾=含✅且含2026-12-15的行；累计打勾=含✅的行。
编号项=行首 ^<数字>. 的行；其打勾/未打勾按该行是否含✅。
4481-4485结论摘录=该行✅之后原文；4486-4490只报打勾状态（并行中，待父级补全）。
"""
import re
from collections import Counter
from pathlib import Path

TODO = Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
TODAY = "2026-12-15"

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    print(f"todo_path={TODO}")
    print(f"total_lines={len(lines)}")
    checked_lines = [ln for ln in lines if "✅" in ln]
    today_lines = [ln for ln in lines if "✅" in ln and TODAY in ln]
    print(f"checked_lines_cumulative={len(checked_lines)}")
    print(f"check_mark_occurrences_cumulative={text.count('✅')}")
    print(f"checked_lines_today_{TODAY}={len(today_lines)}")
    # 编号项
    numbered = []
    for ln in lines:
        m = re.match(r"^(\d+)\.\s", ln)
        if m:
            numbered.append((int(m.group(1)), ln))
    num_checked = [(n, ln) for n, ln in numbered if "✅" in ln]
    num_today = [(n, ln) for n, ln in numbered if "✅" in ln and TODAY in ln]
    num_unchecked = [(n, ln) for n, ln in numbered if "✅" not in ln]
    print(f"numbered_items={len(numbered)} max_number={max(n for n, _ in numbered)}")
    print(f"numbered_checked_cumulative={len(num_checked)}")
    print(f"numbered_checked_today={len(num_today)}")
    print(f"numbered_unchecked={len(num_unchecked)}")
    print("unchecked_numbers_tail=" + ",".join(str(n) for n, _ in num_unchecked[-20:]))
    # 按✅后首个日期计数（近几日）
    dates = Counter()
    for ln in checked_lines:
        m = re.search(r"✅\s*(\d{4}-\d{2}-\d{2})", ln)
        dates[m.group(1) if m else "no_date_after_check"] += 1
    for d in sorted(dates)[-7:]:
        print(f"checked_by_first_date {d}={dates[d]}")
    # 4481-4485 结论摘录（原文）
    by_num = dict(numbered)
    for n in range(4481, 4486):
        ln = by_num.get(n, "")
        concl = ln.split("✅", 1)[1].strip() if "✅" in ln else "未打勾"
        print(f"ITEM{n} checked={'✅' in ln} conclusion={concl}")
    for n in range(4486, 4491):
        ln = by_num.get(n, "")
        title = re.split(r"。统一标准", ln)[0] if ln else "未找到"
        print(f"ITEM{n} checked={'✅' in ln} title={title} status={'已打勾' if '✅' in ln else '未打勾_待父级补全'}")
    print("formal_pass=0 (DAILY汇总准备版；4486-4489并行中待父级补全，无新单票过线)")

if __name__ == "__main__":
    main()
