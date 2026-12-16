#!/usr/bin/env python3
"""4977 batch summary: verify 4973-4976 delivery files exist locally."""
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in (4973,4974,4975,4976):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,str(n),f); print(n,f,os.path.getsize(p)); assert os.path.getsize(p)>0
print("formal_pass=0 no_new_candidate=1 paper_62_548_632=0/30")
