#!/usr/bin/env python3
"""468: append 462-466 one-line conclusions (verbatim from HELPER_TODO.md after ✅)
to the 463 index base (448 entries, incl. 456-461); recount; formal pass recheck.
Local only: writes 00_index.md beside this script, no repo push, no TODO edit."""
import re
import pathlib
from collections import Counter

here = pathlib.Path(__file__).parent
base_path = here / "../../helper-0727/463_index_update4/00_index.md"
todo_path = here / "../HELPER_TODO.md"
idx = base_path.read_text()
todo = todo_path.read_text()

# Extract conclusions verbatim: "<num>. ... ✅ <date time> <conclusion>"
lines = []
for num in range(462, 467):
    m = re.search(rf"^{num}\..*?✅\s*(\d{{4}}-\d{{2}}-\d{{2}} \d{{2}}:\d{{2}})\s+(.+)$", todo, re.M)
    assert m, f"TODO conclusion not found for {num}"
    lines.append(f"- {num}. {m.group(1)} {m.group(2).strip()}")

body = re.sub(r"\n已✅条目数.*$", "\n", idx, flags=re.S)
before_entries = re.findall(r"^- (\d+)\.", body, re.M)
before = len(before_entries)
assert before == 448, f"entries_before={before}, expected 448"
assert len(before_entries) == len(set(before_entries)), "duplicate entries in base"
for num in range(462, 467):
    assert str(num) not in before_entries, f"{num} already in base"

for ln in lines:
    body = body.rstrip() + "\n" + ln + "\n"

entries = re.findall(r"^- (\d+)\.", body, re.M)
assert len(entries) == 453, f"entries_after={len(entries)}, expected 453"
assert len(entries) == len(set(entries)), f"duplicates: {[k for k, v in Counter(entries).items() if v > 1]}"
for num in range(462, 467):
    assert entries.count(str(num)) == 1, f"{num} count={entries.count(str(num))}, expected 1"

# Formal pass recheck: 463 states 正式过线复核仍为0, 466 states 正式过线无;
# 462/464/465 are gap/ledger/order items, none claims a pass.
formal_pass = 0
assert "正式过线复核仍为0" in lines[1] and "正式过线无" in lines[4]

out = body.rstrip() + f"\n\n已✅条目数（文本计数）：{len(entries)}；未✅见 HELPER_TODO 原文。\n"
(here / "00_index.md").write_text(out)
print(f"entries_before={before} entries_after={len(entries)} added={len(lines)} range=462-466")
print(f"formal_pass={formal_pass}")
print("last_entry=" + entries[-1])
print("duplicates=0")
for ln in lines:
    print(ln)
