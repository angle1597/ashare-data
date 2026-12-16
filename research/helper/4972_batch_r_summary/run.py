#!/usr/bin/env python3
"""4972 batch summary: verify 4968-4971 delivery files exist locally."""
import os
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1037")
for n in ["4968","4969","4970","4971"]:
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(base,n,f); print(n,f,os.path.getsize(p)); assert os.path.getsize(p)>0
print("4968-4971 delivery complete; no new passing candidate; 62/548/632 paper 0/30; formal_pass=0")
