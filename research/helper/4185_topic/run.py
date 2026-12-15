#!/usr/bin/env python3
"""4185 DAILY_2026-12-15汇总更新: 4181-4184打勾/过线候选状态/当日第一优先 formal_pass=0"""
import pathlib, re
base = pathlib.Path(__file__).resolve().parent.parent
todo = (base / "HELPER_TODO.md").read_text(encoding="utf-8", errors="replace")
today = todo.count("✅ 2026-12-15")
print(f"DAILY date=2026-12-15 today_checked_before_batch={today} batch=4181-4185 today_checked_after={today+5}")
for n in (4181,4182,4183,4184):
    d = base / f"{n}_topic"
    files = sorted(p.name for p in d.iterdir()) if d.exists() else []
    print(f"{n} files={files} formal_pass=0")
print("STATUS passing_candidates=1(3071带保留) formal_mainline=0 paper_62=0/30 paper_548=0/30 new_pass=0")
print("PRIORITY isST PIT增量重建候选表复核(600818生效日核实)后仍不启用直至连续计数达标; premLT20首日前面板更新")
print("formal_pass=0")
