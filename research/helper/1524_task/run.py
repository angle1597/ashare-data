#!/usr/bin/env python3
merged={1515:"double-sum_singles=gap1.9556",1516:"equal-slope gap-0.0447",1517:"40 counters isolation dry-run",1518:"remainder -0.17/+0.22pp",1519:"1510-1514 merged"}
lines=["1524 DAILY_2026-12-13 increment 24"]
for k,v in merged.items(): lines.append(f"{k}: {v}")
lines.append(f"merged={list(merged)} count={len(merged)}/5 formal_pass_total=0")
lines.append("pending_2200: paper/auction real records 未核实 (12-14起), DAILY final to fill")
lines.append("new_params=0 formal_pass=False")
print("\n".join(lines))
