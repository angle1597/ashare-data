#!/usr/bin/env python3
"""1633 DAILY_2026-12-13 final-prep-2 increment: extract items 1615-1628 verbatim.
No backtest, no hand-written numbers: conclusions are copied by script from
HELPER_TODO_new5.md; 1629 must be unchecked at source time and is noted 待补.
Usage: python3 run.py [path/to/HELPER_TODO.md]
Default search: ../HELPER_TODO_new5.md, ../HELPER_TODO.md, local workspace path.
Prints the increment draft (to be embedded in report.md); does NOT write or
push research/helper/DAILY_2026-12-13.md (22:00 final, 待填)."""
import os, re, sys, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
cands = ([sys.argv[1]] if len(sys.argv) > 1 else []) + [
    os.path.join(HERE, "..", "HELPER_TODO_new5.md"),
    os.path.join(HERE, "..", "HELPER_TODO.md"),
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1327-1213/HELPER_TODO_new5.md"),
]
path = next((c for c in cands if os.path.exists(c)), None)
assert path, "HELPER_TODO file not found; pass its path as argv[1]"
raw = open(path, encoding="utf-8").read()
print(f"SOURCE {path} chars={len(raw)} sha256_16={hashlib.sha256(raw.encode()).hexdigest()[:16]}")

items = {}
for ln in raw.splitlines():
    m = re.match(r"^(\d+)\.\s", ln)
    if m and 1615 <= int(m.group(1)) <= 1629:
        items.setdefault(int(m.group(1)), []).append(ln)
missing = [n for n in range(1615, 1630) if n not in items]
dup = [n for n, v in items.items() if len(v) > 1]
done = [n for n in range(1615, 1629) if n in items and "✅" in items[n][0]]
pending = [n for n in range(1615, 1630) if n in items and "✅" not in items[n][0]]
print(f"FUNNEL range=1615-1629 expected=15 found={len(items)} missing={missing} dup={dup}")
print(f"FUNNEL checked_1615_1628={len(done)}/14 pending={pending}")
assert len(items) == 15 and not missing and not dup
assert len(done) == 14 and pending == [1629], "source state changed; re-check before use"

# Pass-candidate scan: explicit positive pass phrases, excluding negations/zero counts.
scrub_phrases = ["无过线", "不过线", "未过线", "不作过线", "正式过线名单为空",
                 "过线0", "过线/证伪/未定", "过线候选0"]
pos = []
for n in range(1615, 1629):
    scrub = items[n][0]
    for p in scrub_phrases:
        scrub = scrub.replace(p, "")
    if "过线" in scrub:
        pos.append(n)
print(f"PASS_SCAN explicit_positive_pass_items={pos} pass_count={len(pos)}")

for n in range(1615, 1629):
    concl = items[n][0].split("✅", 1)[1].strip()
    print(f"ITEM {n} conclusion_chars={len(concl)} :: {concl}")
print(f"ITEM 1629 PENDING_NO_CHECK :: {items[1629][0]}")

print("INCREMENT_DRAFT_BEGIN")
print("## 1615–1629 结论增量节（1633 增量稿，非22:00终版；1615–1628已打勾14/14，1629待补）")
print()
for n in range(1615, 1629):
    print(f"- {items[n][0]}")
print(f"- {items[1629][0]}（未打勾，结论待补：22:00终版并入时以届时打勾结论为准，未核实）")
print("INCREMENT_DRAFT_END")

report = os.path.join(HERE, "report.md")
if os.path.exists(report):
    text = open(report, encoding="utf-8").read()
    verbatim = sum(1 for n in range(1615, 1630) if items[n][0] in text)
    print(f"REPORT {report} chars={len(text)} verbatim_lines={verbatim}/15")
    assert verbatim == 15, "report.md does not contain all source lines verbatim"
else:
    print("REPORT not present yet; verbatim check pending")
print(f"VERIFY OK checked=14/14 pending=[1629] pass_count={len(pos)} increment_only_NOT_daily_final")
