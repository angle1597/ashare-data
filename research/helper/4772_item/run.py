import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in (4768,4769,4770,4771):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,f"{n}_item",f)
        print(f"item={n} file={f} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else 0}")
    t=open(os.path.join(base,f"{n}_item","report.md")).read()
    print(f"item={n} formal_pass_0={'formal_pass=0' in t} p2_table={'样本数' in t}")
print("passing_candidates_new=0 paper_62=0/30 paper_548=0/30 formal_pass=0 trial=0 score_first_collect=pending_0900")
