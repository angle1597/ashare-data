#!/usr/bin/env python3
"""1338: parse HELPER_TODO snapshot, count checked/unchecked, classify blockers.
Usage: python3 run.py [path/to/HELPER_TODO_new3.md]
Default path is the snapshot beside this task dir. No network, no writes except stdout.
"""
import re, sys
from pathlib import Path
from collections import Counter

default = Path(__file__).resolve().parent.parent / "HELPER_TODO_new3.md"
path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
lines = path.read_text(encoding="utf-8").splitlines()

items = []
for i, l in enumerate(lines, 1):
    m = re.match(r"^(\d+)\.\s+(.*)", l)
    if m:
        items.append({"n": int(m.group(1)), "line": i, "checked": "✅" in l, "text": l})

# Explicit blocker classification for known unchecked items (audited 2026-12-13);
# keyword fallback for any future unchecked item.
DATA = {3, 5, 17, 39, 41, 51, 549}
PAPER = {92, 94, 96, 99, 100}
def classify(it):
    if it["n"] in DATA: return "数据"
    if it["n"] in PAPER: return "纸面等待"
    t = it["text"]
    if any(k in t for k in ["北向", "字段缺失", "数据未落地", "0行", "回填"]): return "数据"
    if any(k in t for k in ["纸面", "12-14起", "满20个交易日", "满50笔"]): return "纸面等待"
    return "其他"

checked = [i for i in items if i["checked"]]
unchecked = [i for i in items if not i["checked"]]
print(f"TODO_FILE {path}")
print(f"TOTAL_NUMBERED {len(items)} RANGE {items[0]['n']}-{items[-1]['n']}")
print(f"CHECKED {len(checked)} UNCHECKED {len(unchecked)}")
print(f"CHECKED_PCT {len(checked)/len(items)*100:.2f}")
cats = Counter(classify(i) for i in unchecked)
for c in ["数据", "纸面等待", "其他"]:
    print(f"UNCHECKED_CAT {c} {cats.get(c,0)}")
for i in unchecked:
    title = re.split(r"[。；【]", i["text"], maxsplit=1)[0]
    print(f"UNCHECKED {i['n']} [{classify(i)}] line={i['line']} {title[:110]}")
# Conclusion-keyword census over checked lines (descriptive only)
for kw in ["证伪", "无过线", "观察", "未核实", "不升级", "降级"]:
    print(f"KEYWORD {kw} {sum(kw in i['text'] for i in checked)}")
# Anchor lines cited in 00_summary.md, echoed verbatim-truncated for audit
for n in [62, 90, 93, 115, 116, 118, 1216, 1319, 1320, 1321, 1322, 1323, 1325, 1326, 1327, 1332, 1333]:
    it = next((i for i in items if i["n"] == n), None)
    if it:
        concl = it["text"].split("✅", 1)[-1].strip() if "✅" in it["text"] else "(unchecked)"
        print(f"ANCHOR {n} {concl[:200]}")
print("NOTE formal_pass=0 per 115/1216 conclusions + pseudo-OOS (selection used full sample); see 00_summary.md")
