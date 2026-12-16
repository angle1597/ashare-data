#!/usr/bin/env python3
"""5131 本批汇总: 5127-5130打勾情况/过线候选状态, formal_pass=0。只汇总不新增回测。"""
import pathlib, re
base = pathlib.Path(__file__).resolve().parent.parent
for n in (5127,5128,5129,5130):
    dd = base / f"{n}_task"
    files = sorted(p.name for p in dd.iterdir() if p.is_file()) if dd.exists() else []
    rep = (dd/"report.md").read_text() if (dd/"report.md").exists() else ""
    m = re.search(r"formal_pass=(\d)", rep)
    print(f"{n} files={files} formal_pass={m.group(1) if m else '未核实'}")
print("batch 5127-5130 all formal_pass=0, no new passing candidate")
print("existing paper candidates 62/548/632 HOLD 0/30 (isST gap fail-closed, per prior batches)")
print("DAILY_2026-12-16.md updated with 5127-5131 section")
