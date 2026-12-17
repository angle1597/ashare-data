#!/usr/bin/env python3
"""5814 batch summary 5810-5813. formal_pass=0."""
import pathlib
W=pathlib.Path.home()/"workspace"
for i in (5810,5811,5812,5813):
    out=(W/f"{i}_task/output.txt").read_text()
    print(f"{i} formal_pass0={'formal_pass=0' in out} files={sorted(p.name for p in (W/f'{i}_task').iterdir())}")
print("5810 paired94.40 vs median97.00 diff26/1000 all from 15 below-median tables, entry-date sets identical, variance 99.98% same-day substitutes")
print("5811 632 del2024-02 21 trades term@1%=1.0381 top3 log share0.6565 deltop3=0.7887 post2024=0.9279")
print("5812 62 orig322 term@1%=1.0177 random broad67.80 joint70.30 pct not significant")
print("5813 paper legs 62/548/632 = 0/30 each HOLD, no release condition met")
print("formal_pass=0")
print("DONE 5814")
