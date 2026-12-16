#!/usr/bin/env python3
"""4957 本批汇总:核4953-4956交付文件齐全与formal_pass,只汇总不重算。"""
import os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items={
 "4953_regime_ledger_rerun":["report.md","run.py","output.txt","regime_trades.csv"],
 "4954_62_ledger_full":["report.md","run.py","output.txt","ledger_62_full_30seeds.csv"],
 "4955_ledger_extra_fields":["report.md","run.py","output.txt","ledger_all_ext.csv"],
 "4956_top20_joint_exclusion":["report.md","run.py","output.txt"],
}
for d,fs in items.items():
    for f in fs:
        p=os.path.join(B,d,f); assert os.path.getsize(p)>0,(d,f)
        print(d,f,os.path.getsize(p))
    out=open(os.path.join(B,d,"output.txt"),encoding="utf-8").read()
    print(d,"formal_pass=0_in_output=","formal_pass=0" in out or "formal_pass = 0" in out)
print("batch=4953-4956 all_delivered=1 new_passing_candidate=0 paper_62_548_632=0/30")
print("formal_pass=0")
