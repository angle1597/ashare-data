#!/usr/bin/env python3
"""5210 全部已完成项过线审计: parse HELPER_TODO.md, audit formal_pass=1 items.

Usage: python3 run.py [path/to/HELPER_TODO.md] > output.txt
Default search: argv, ./HELPER_TODO_snapshot.md, ../../HELPER_TODO.md,
../HELPER_TODO.md, /tmp/h5210/HELPER_TODO.md.
No rerun of backtests; numbers for 62/548/632/Q1 are copied from existing
TODO lines / topic reports cited in report.md, unverified items labelled.
"""
import re, sys
from pathlib import Path

def find_todo():
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    for p in ["HELPER_TODO_snapshot.md", "../../HELPER_TODO.md",
              "../HELPER_TODO.md", "/tmp/h5210/HELPER_TODO.md"]:
        if Path(p).exists():
            return Path(p)
    raise SystemExit("HELPER_TODO.md not found; pass path as argv[1]")

path = find_todo()
lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
items = []
for ln in lines:
    m = re.match(r"\s*(\d+)[\.、]\s*(.*)", ln)
    if m:
        items.append((int(m.group(1)), ln))
# done = check mark followed by a date (5210's own text contains a bare check)
done = [(n, l) for n, l in items if re.search(r"✅\s*2026-", l)]
not_done = [n for n, l in items if not re.search(r"✅\s*2026-", l)]
fp1 = [(n, l) for n, l in done if re.search(r"formal_pass\s*=\s*1(?![0-9])", l)]
fp0 = [(n, l) for n, l in done if re.search(r"formal_pass\s*=\s*0(?![0-9])", l)]

print(f"todo_path={path}")
print(f"numbered_items={len(items)} done={len(done)} not_done={len(not_done)} {not_done}")
print(f"formal_pass_1={len(fp1)} formal_pass_0={len(fp0)} "
      f"no_formal_pass_label={len(done)-len(fp1)-len(fp0)}")
for kw in ["终值", "中位", "两段", "两半", "五线", "奇偶", "分半",
           "OOS", "滚动", "未核实", "纸面", "HOLD"]:
    print(f"done_mention_{kw}={sum(kw in l for _, l in done)}")
print()
print("== formal_pass=1 items in TODO (verbatim conclusion after check) ==")
for n, l in fp1:
    print(f"{n}: {l[l.find('✅'):][:320]}")
print()
# Candidate audit: values copied from TODO lines / topic reports (see report.md).
# truly_qualified requires ALL: five-line+odd/even split pass, tradable
# single-name/small portfolio, true (non-pseudo) rolling OOS pass,
# not in-sample-inspired/post-hoc layer selection, paper validation done.
cands = [
    # name, terminal@0.5%, two-seg, odd/even halves, rolling OOS, verdict
    ("62爆发日不进槽(3071/3076/3081同族3项)", "2.7307/2.9234/2.3442",
     "1.5217/1.7074", "2.0166/2.3861", "伪OOS连乘1.8088中位1.9905 t不显著;2026段0.8494<1;近12月0.9476",
     "纸面候选HOLD 0/30,样本内启发,无真OOS"),
    ("548季报epsTTM负转正x低位冷票(topic报告)", "1.9259",
     "1.3065/1.4433", "1.6201/1.9091", "真滚动OOS未核实;4479重选1.3323<冻结1.4856,2026<1",
     "纸面候选0/30冻结,10日+50%命中0.65%"),
    ("632中标后增持x低位冷票(topic报告)", "1.5274",
     "1.1941/1.2830", "1.4446/1.5616", "真滚动OOS未核实",
     "纸面候选0/30,10日+50%命中0/35,滑点容忍薄"),
    ("小市值Q1组合(4241/4324/4329同族3项)", "2.4461/2.5973/3.1386",
     "未核实(TODO行未给两段)", "2.2826/2.6158等", "60窗中位1.2476 p10=0.9459,10窗<1,非真OOS",
     "457-571只组合因子非单票,冲击未核实,不报单票过线"),
]
print("== candidate audit (terminal median @0.5% cost) ==")
for c in cands:
    print(" | ".join(c))
print()
print("five_line_plus_split_half_families=3 (62 / 548+632公告 / Q1组合)")
print("truly_qualified=0  # none has true rolling OOS + non-in-sample + paper validation")
print("formal_pass=0  # this audit item itself; no new passing candidate")
assert len(fp1) == 6, fp1
assert len(done) > 4000
print("checks_ok=1")
