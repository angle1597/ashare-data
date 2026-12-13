#!/usr/bin/env python3
"""2014 诚实总结:解析 /tmp/HELPER_TODO.md 计数与关键结论行,只汇总不新跑策略。"""
import re, collections, pathlib
p = pathlib.Path("/tmp/HELPER_TODO.md")
lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
num = re.compile(r"^(\d+)\.\s")
items = [(int(m.group(1)), i + 1, ln) for i, ln in enumerate(lines) if (m := num.match(ln))]
checked = [x for x in items if "✅" in x[2]]
unchecked = [x for x in items if "✅" not in x[2]]
print(f"file={p} lines={len(lines)} bytes={p.stat().st_size}")
print(f"numbered_items={len(items)} checked={len(checked)} unchecked={len(unchecked)}")
print(f"check_mark_lines={sum('✅' in ln for ln in lines)}")
print(f"max_item_no={max(n for n, _, _ in items)} unique_item_no={len(set(n for n, _, _ in items))}")
print("unchecked_nos=" + ",".join(str(n) for n, _, _ in unchecked))
for kw in ["正式过线0", "正式过线无", "无过线", "未过线", "过线候选", "分半", "奇偶", "降级观察", "观察未过线", "证伪"]:
    print(f"kw[{kw}] lines={sum(kw in ln for ln in lines)} checked_items={sum(kw in ln for _, _, ln in checked)}")
# 过线候选宣称行(编号)
print("\n-- 过线候选宣称编号 --")
for n, ln_no, ln in checked:
    if "过线候选" in ln and "无过线候选" not in ln and "无过线" not in ln.split("✅")[-1][:6]:
        print(n, ln.split("✅")[-1].strip()[:160])
print("\n-- 关键编号结论(✅后) --")
want = [10, 16, 20, 44, 47, 58, 90, 113, 292, 1627, 1629, 1635, 1636, 1637, 1641, 1643, 1645, 1646, 1647, 1656, 1657, 1660, 1661, 1666, 1846, 1860, 1939, 1995, 1996, 1997, 1998, 1999]
by = collections.defaultdict(list)
for n, ln_no, ln in items:
    by[n].append(ln)
for n in want:
    for ln in by.get(n, []):
        tail = ln.split("✅")[-1].strip() if "✅" in ln else "(未✅) " + ln[:120]
        print(f"{n}: {tail[:220]}")
print("\nformal_pass_under_2014_criteria=0  # 见 report.md 候选表逐项裁定,脚本不做策略判定")
print("checks: counts printed, key lines extracted, no new backtest run")
