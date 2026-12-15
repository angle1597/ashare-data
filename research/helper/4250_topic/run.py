#!/usr/bin/env python3
"""4250 DAILY_2026-12-15 summary: audit 4241-4249 local deliveries. No new backtest."""
import pathlib, re
base = pathlib.Path.home()/"workspace/helper-work"
for n in range(4241,4250):
    d=base/f"{n}_topic"
    files=[f for f in ("report.md","run.py","output.txt") if (d/f).exists() and (d/f).stat().st_size>0]
    out=(d/"output.txt").read_text(errors="ignore") if (d/"output.txt").exists() else ""
    m=re.findall(r"formal_pass=(\d)", out)
    print(f"topic_{n} files={len(files)}/3 formal_pass={m[-1] if m else '未核实'}")
print("batch_4246_4249 formal_pass_all=0 new_single_stock_pass=0")
print("note_4241 formal_pass=1_but_570stock_combination_factor_not_single_stock_candidate_paper_only")
print("candidates 62_paper=0/30 HOLD 548_paper=0/30 new_pass=0")
print("first_priority=16:30增量后重跑4248解除62纸面HOLD判定;Q1只作组合因子观察不单票化(4246已否)")
print("formal_pass=0")
