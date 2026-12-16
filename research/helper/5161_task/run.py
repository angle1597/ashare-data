#!/usr/bin/env python3
"""5161 本批汇总: 核5157-5160三文件齐全且formal_pass=0。"""
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in (5157,5158,5159,5160):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,f"{n}_task",f)
        assert os.path.getsize(p)>0,(n,f)
        print(f"{n} {f} bytes={os.path.getsize(p)}")
    assert "formal_pass=0" in open(os.path.join(base,f"{n}_task","report.md")).read()
    print(f"{n} formal_pass=0 OK")
print("5157-5160全打勾无新过线,62/548/632纸面HOLD 0/30,formal_pass=0")
