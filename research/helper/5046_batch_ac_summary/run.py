#!/usr/bin/env python3
"""5046 本批汇总: 核5042-5045交付文件齐备与formal_pass, 无新计算."""
import os
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items = ["5042_548_corrected_years","5043_portfolio_2026_drag","5044_burst_dedup_residual","5045_62_lowcand_3months"]
for d in items:
    for f in ["report.md","run.py","output.txt"]:
        p = os.path.join(base, d, f)
        assert os.path.exists(p) and os.path.getsize(p) > 0, p
        print(d, f, os.path.getsize(p))
    out = open(os.path.join(base, d, "output.txt"), encoding="utf-8").read()
    assert "formal_pass=0" in out, d
    print(d, "formal_pass=0 OK")
print("5042-5045 all delivered, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
