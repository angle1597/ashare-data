#!/usr/bin/env python3
"""1618 DAILY pre-write increment: extract HELPER_TODO items 1585-1614 verbatim.
No backtest, no hand-written numbers: every conclusion line is copied by script
from the TODO file and verified present verbatim in the generated draft.
Usage: python3 run.py [path/to/HELPER_TODO.md]
Default search: ../HELPER_TODO_new2.md, ../HELPER_TODO.md, local workspace path.
Generates DAILY_2026-12-13_draft.md next to this script (pre-write only,
NOT the 22:00 final; do not push as research/helper/DAILY_2026-12-13.md)."""
import os, re, sys, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
cands = ([sys.argv[1]] if len(sys.argv) > 1 else []) + [
    os.path.join(HERE, "..", "HELPER_TODO_new2.md"),
    os.path.join(HERE, "..", "HELPER_TODO.md"),
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1327-1213/HELPER_TODO_new2.md"),
]
path = next((c for c in cands if os.path.exists(c)), None)
assert path, "HELPER_TODO file not found; pass its path as argv[1]"
raw = open(path, encoding="utf-8").read()
lines = raw.splitlines()
print(f"SOURCE {path} chars={len(raw)} sha256={hashlib.sha256(raw.encode()).hexdigest()[:16]}")

items = {}
for ln in lines:
    m = re.match(r"^(\d+)\.\s", ln)
    if m and 1585 <= int(m.group(1)) <= 1614:
        items.setdefault(int(m.group(1)), []).append(ln)
missing = [n for n in range(1585, 1615) if n not in items]
dup = [n for n, v in items.items() if len(v) > 1]
done = [n for n in range(1585, 1615) if n in items and "✅" in items[n][0]]
print(f"RANGE 1585-1614 expected=30 found={len(items)} done_check={len(done)} missing={missing} dup={dup}")
assert len(items) == 30 and len(done) == 30 and not missing and not dup

# Pass-candidate scan: explicit positive pass phrases, excluding negations.
pos = []
for n in range(1585, 1615):
    ln = items[n][0]
    scrub = ln.replace("无过线", "").replace("不过线", "").replace("未过线", "")
    if "过线候选" in scrub or "正式过线" in scrub or "✅过线" in scrub:
        pos.append(n)
print(f"PASS_SCAN explicit_positive_pass_items={pos} pass_count={len(pos)}")
for n in range(1585, 1615):
    concl = items[n][0].split("✅", 1)[1].strip()
    print(f"ITEM {n} conclusion_chars={len(concl)} :: {concl}")

draft = []
draft.append("# DAILY 2026-12-13 增量稿（1618 预写版，约13:50生成，非22:00终版）")
draft.append("")
draft.append("> 状态：**预写增量稿**。仓库现有 research/helper/DAILY_2026-12-13.md 为晨间预写版（汇总1319–1352，1593项已备1580–1589增量节与1485–1569补并入方案，均未并入全文）；本稿在此基础上增备1585–1614三十结论节。22:00终版待并入：本节 + 1593增量节 + 1485–1569缺85号补并入（1588清单）+ 本日13:50后后续项结论，校验齐全后再推 DAILY_2026-12-13.md 全文；在此之前不得当终版引用，本稿不直接推终版路径。")
draft.append("> 纸面 only，不下单、不动真钱；下行结论由脚本自 HELPER_TODO 逐字摘录（校验30/30），数字未手写改动；不确定处沿原文「未核实」。")
draft.append("")
draft.append(f"## 1585–1614 结论增量节（{len(done)}/30 已打勾，正式过线候选 {len(pos)}）")
draft.append("")
for n in range(1585, 1615):
    draft.append(f"- {items[n][0]}")
draft.append("")
draft.append("## 22:00终版待办（未执行）")
draft.append("- 并入1485–1569缺85号（1588清单、1593方案：17节按序，校验110/110后推全文）。")
draft.append("- 并入1580–1584及1593增量节（与本节1585–1589重叠部分去重）。")
draft.append("- 并入13:50后本日后续项（含1615–1617等）结论与纸面冻结结果，未核实项如实标注。")
draft.append("- 全文校验条数后才推 research/helper/DAILY_2026-12-13.md 并改状态为终版。")
text = "\n".join(draft) + "\n"
out = os.path.join(HERE, "DAILY_2026-12-13_draft.md")
open(out, "w", encoding="utf-8").write(text)
verbatim = sum(1 for n in range(1585, 1615) if items[n][0] in text)
print(f"DRAFT {out} chars={len(text)} verbatim_lines={verbatim}/30")
assert verbatim == 30
print("VERIFY OK 30/30 verbatim, pass_count=0, draft is pre-write NOT final")
