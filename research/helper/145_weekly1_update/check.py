#!/usr/bin/env python3
"""145 WEEKLY_1 更新预备: 机械计数 1-140 / 141-145 单列, 核对更新稿关键行.
用法: python3 check.py [HELPER_TODO.md路径] [WEEKLY_1_updated.md路径]
默认: 仓库内 ../../HELPER_TODO.md 与同目录 WEEKLY_1_updated.md"""
import re, sys, pathlib
here = pathlib.Path(__file__).resolve().parent
todo_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / ".." / ".." / "HELPER_TODO.md"
upd_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else here / "WEEKLY_1_updated.md"
todo = todo_path.read_text(encoding="utf-8")
upd = upd_path.read_text(encoding="utf-8")
items = {}
for ln in todo.splitlines():
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        n = int(m.group(1))
        assert n not in items, f"duplicate item {n}"
        items[n] = ln
def stats(lo, hi):
    c = [i for i in range(lo, hi + 1) if "✅" in items[i]]
    u = [i for i in range(lo, hi + 1) if "✅" not in items[i]]
    return c, u
for lo, hi in [(1, 135), (1, 140), (141, 145)]:
    c, u = stats(lo, hi)
    print(f"{lo}-{hi}: total={hi-lo+1} checked={len(c)} unchecked={len(u)} unchecked_list={u}")
c140, u140 = stats(1, 140)
assert len(c140) == 128 and u140 == [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]
c141, u141 = stats(141, 145)
assert len(c141) == 0 and u141 == [141, 142, 143, 144, 145]
# 91 / 145 原文核对
assert "WEEKLY_1初版已推" in items[91] and "正式过线无" in items[91]
assert "WEEKLY_1更新预备" in items[145]
for i in range(136, 141):
    assert "✅" in items[i], i
    print(f"item{i}: checked")
# 更新稿关键行
for s in ["打勾（1–140） | 128", "未打勾（1–140） | 12",
          "3、5、17、39、41、51、92、94、96、99、100、124",
          "续写 141–145（单列）", "正式过线", "：无。",
          "2026-12-17 前", "不覆盖", "136–140"]:
    assert s in upd, f"missing in updated draft: {s}"
    print(f"draft contains: {s}")
print("ALL CHECKS PASS")
