#!/usr/bin/env python3
"""1016 DAILY_20261212深夜终版:从本地PAT拉取文件复核计数。

输入(同目录,父级统一推送前本地件):
  HELPER_TODO.md            PAT拉取 research/HELPER_TODO.md 解包
  DAILY_20261212_current.md PAT拉取 research/helper/DAILY_20261212.md 解包(现版)
  DAILY_20261212.md         更新版(现版原文+文末深夜终版节)
只计数/整理,不跑回测,不改规则。
"""
import collections
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
todo = (HERE / "HELPER_TODO.md").read_text(encoding="utf-8")
daily_cur = (HERE / "DAILY_20261212_current.md").read_text(encoding="utf-8")
daily_new = (HERE / "DAILY_20261212.md").read_text(encoding="utf-8")
todo_sha = json.loads((HERE / "TODO_raw.txt").read_text(encoding="utf-8"))["sha"]
daily_sha = json.loads((HERE / "DAILY_raw.txt").read_text(encoding="utf-8"))["sha"]

items = []
for line in todo.splitlines():
    m = re.match(r"^-?\s*(\d+)\.\s", line)
    if m:
        items.append((int(m.group(1)), line))

numbered = len(items)
checked = [(n, l) for n, l in items if "✅" in l]
unchecked = [n for n, l in items if "✅" not in l]
today = [n for n, l in checked if "✅ 2026-12-12" in l]
yesterday = [n for n, l in checked if "✅ 2026-12-11" in l]
counter = collections.Counter(n for n, _ in items)
dups = sorted(n for n, c in counter.items() if c > 1)
missing = [i for i in range(1, max(counter) + 1) if i not in counter]

seg = [(n, l) for n, l in items if 997 <= n <= 1011]
seg_checked = [(n, l) for n, l in seg if "✅" in l]
seg_nonpass = [
    n for n, l in seg_checked
    if ("无过线" in l.split("✅", 1)[1])
    or ("正式过线0" in l.split("✅", 1)[1])
    or ("正式过线复核仍0" in l.split("✅", 1)[1])
]
# 正式过线:997-1011全非过线,且最新索引项1011注记明示仍0
formal_pass = 0 if len(seg_nonpass) == len(seg) == 15 else -1

data_block = [3, 5, 17, 39, 41, 51]
conditional = [549]
pending = [92, 94, 96, 99, 100, 124]
in_progress = [1012, 1013, 1014, 1015, 1016]

assert numbered == 1016, numbered
assert len(checked) == 998, len(checked)
assert unchecked == data_block + pending + conditional + in_progress or \
    sorted(unchecked) == sorted(data_block + conditional + pending + in_progress), unchecked
assert len(unchecked) == 18
assert len(today) == 855, len(today)
assert len(yesterday) == 143, len(yesterday)
assert len(today) + len(yesterday) == len(checked)
assert dups == [761, 762, 763, 764, 765], dups
assert missing == [781, 782, 783, 784, 785], missing
assert len(seg) == 15 and len(seg_checked) == 15, (len(seg), len(seg_checked))
assert formal_pass == 0
# 现版DAILY已有991/1001节、无1016节;更新版=现版原文前缀+深夜终版节,旧文零改动
assert "## 夜间终版（1001项" in daily_cur
assert "深夜终版（1016项" not in daily_cur
assert daily_new.startswith(daily_cur), "updated DAILY must keep current text as exact prefix"
added = daily_new[len(daily_cur):]
for token in ["深夜终版（1016项", "编号项1016行打勾998/未打勾18",
              "当日打勾编号项855行", "正式过线候选：0",
              "124明日2026-12-13执行", "12-14起92/96/99"]:
    assert token in added, token

print(f"todo_sha={todo_sha}")
print(f"daily_current_sha={daily_sha}")
print(f"numbered_lines={numbered} checked={len(checked)} unchecked={len(unchecked)}")
print(f"today_checked={len(today)} yesterday_checked={len(yesterday)}")
print(f"dup_numbers={dups} missing_numbers={missing}")
print(f"seg_997_1011={len(seg_checked)}/{len(seg)} checked, nonpass_notes={len(seg_nonpass)}")
print(f"formal_pass={formal_pass}")
print(f"unchecked={unchecked}")
print(f"unchecked_partition=data{data_block}+conditional{conditional}"
      f"+pending{pending}+in_progress{in_progress} (blockers/pending=13)")
print("daily_prefix_unchanged=OK daily_added_section=1016_daily-late-final")
print("assertions=ALL_PASS")
