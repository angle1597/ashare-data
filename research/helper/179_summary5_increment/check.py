#!/usr/bin/env python3
"""179 SUMMARY_5增量预览核对：计数/结论/原稿差异。只读，不跑回测。"""
import re, sys, pathlib
todo_path = sys.argv[1] if len(sys.argv) > 1 else "research/HELPER_TODO.md"
summary_path = sys.argv[2] if len(sys.argv) > 2 else "research/helper/SUMMARY_5.md"
todo = pathlib.Path(todo_path).read_text(encoding="utf-8")
summary = pathlib.Path(summary_path).read_text(encoding="utf-8")
items = {}
for line in todo.splitlines():
    m = re.match(r"^(\d+)\.\s", line)
    if m:
        items[int(m.group(1))] = line.strip()
def stat(lo, hi):
    ids = [n for n in items if lo <= n <= hi]
    chk = [n for n in ids if "✅" in items[n]]
    unc = sorted(set(ids) - set(chk))
    print(f"range_{lo}_{hi}_total={len(ids)} checked={len(chk)} unchecked={len(unc)} unchecked_ids={unc}")
    return ids, chk, unc
stat(166, 170)
ids171, chk171, _ = stat(171, 175)
stat(166, 175)
stat(1, 170)
stat(1, 175)
# 原稿自称计数与复算对账
print(f"summary5_title_166_170={'yes' if 'SUMMARY_5 预备稿（166–170）' in summary else 'no'}")
print(f"summary5_claim_1_170={'yes' if 'range_1_170_total=170 checked=158 unchecked=12' in summary else 'no'}")
missing = [n for n in range(171, 176) if items.get(n, "") not in summary]
print(f"summary5_missing_171_175={missing}")
print(f"increment_lines={len(chk171)}")
for n in range(171, 176):
    print(f"item_{n}_checked={'yes' if '✅' in items.get(n,'') else 'no'}")
print("formal_passing=none backtest_run=no")
assert len(ids171) == 5 and len(chk171) == 5, "171-175 not all checked"
assert missing == [171, 172, 173, 174, 175], "increment expectation changed; re-check SUMMARY_5"
