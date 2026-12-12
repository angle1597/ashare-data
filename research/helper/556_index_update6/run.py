#!/usr/bin/env python3
"""556: append 541/544/546-555 (549 un-ticked, merged into 554) one-line
conclusions verbatim from HELPER_TODO.md (after ✅) to repo 00_index.md base
(453 entries, last 466); recount; formal-pass recheck.
Inputs beside script: src_HELPER_TODO.md, src_helper_00_index.md
(pulled via gh_pat.py get-file from angle1597/ashare-data).
Writes 00_index.md beside script. Does not edit HELPER_TODO.md."""
import re
import pathlib
from collections import Counter

here = pathlib.Path(__file__).parent
idx = (here / "src_helper_00_index.md").read_text()
todo = (here / "src_HELPER_TODO.md").read_text()

nums = [541, 544] + [n for n in range(546, 556) if n != 549]
lines = []
for num in nums:
    m = re.search(rf"^{num}\..*?✅\s*(\d{{4}}-\d{{2}}-\d{{2}} \d{{2}}:\d{{2}})\s+(.+)$", todo, re.M)
    assert m, f"TODO conclusion not found for {num}"
    lines.append(f"- {num}. {m.group(1)} {m.group(2).strip()}")

# 549 must be un-ticked (merged into 554, no separate entry)
m549 = re.search(r"^549\..*$", todo, re.M)
assert m549 and "✅" not in m549.group(0) and "未打勾" in m549.group(0), "549 state changed"
assert "与549合并判定不重复打勾" in lines[-2]  # 554 line

body = re.sub(r"\n已✅条目数.*$", "\n", idx, flags=re.S)
before_entries = re.findall(r"^- (\d+)\.", body, re.M)
before = len(before_entries)
assert before == 453, f"entries_before={before}, expected 453"
assert before_entries[-1] == "466", f"last base entry={before_entries[-1]}"
assert len(before_entries) == len(set(before_entries)), "duplicate entries in base"
for num in nums:
    assert str(num) not in before_entries, f"{num} already in base"

# Update stale header line, noting this increment's scope/gap honestly
old_header = re.search(r"^来源 HELPER_TODO\.md.*$", body, re.M)
assert old_header, "header line not found"
new_header = ("来源 HELPER_TODO.md；556 增量：541/544/546–555 新增 11 条"
              "（549 未打勾、与 554 合并判定不单独入索引；467–540/542/543/545 未在本批并入）；"
              "每项一句为 TODO 原文结论截取；正式过线=0（494 判定，556 复核本批 11 项无新增过线）。")
body = body[:old_header.start()] + new_header + body[old_header.end():]

for ln in lines:
    body = body.rstrip() + "\n" + ln + "\n"

entries = re.findall(r"^- (\d+)\.", body, re.M)
assert len(entries) == 464, f"entries_after={len(entries)}, expected 464"
assert len(entries) == len(set(entries)), f"duplicates: {[k for k, v in Counter(entries).items() if v > 1]}"
for num in nums:
    assert entries.count(str(num)) == 1, f"{num} count={entries.count(str(num))}, expected 1"

# Formal-pass recheck: no added line claims a pass; explicit negatives present.
joined = "\n".join(lines)
assert "无过线" in joined and "未过门槛" in joined
for bad in ["正式过线=1", "过线候选", "已过线", "正式过线无新增"]:
    assert bad not in joined, f"unexpected pass claim: {bad}"
# Cross-check anchors in TODO: 494 formal pass = 0, 545 batch pass = 0
assert re.search(r"^494\..*正式过线=0", todo, re.M), "494 anchor missing"
assert re.search(r"^545\..*过线0", todo, re.M), "545 anchor missing"
formal_pass = 0

out = body.rstrip() + f"\n\n已✅条目数（文本计数）：{len(entries)}；未✅见 HELPER_TODO 原文。\n"
(here / "00_index.md").write_text(out)
print(f"entries_before={before} entries_after={len(entries)} added={len(lines)} range=541,544,546-555(excl549)")
print(f"formal_pass={formal_pass}")
print("last_entry=" + entries[-1])
print("duplicates=0")
print("gap_not_in_this_batch=467-540,542,543,545,549(un-ticked,merged_into_554)")
for ln in lines:
    print(ln)
