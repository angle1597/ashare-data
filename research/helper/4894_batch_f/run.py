# 4894 batch summary: verify 4890-4893 local deliverables exist and carry formal_pass=0
import os
base = os.path.expanduser("~/workspace")
items = {4890:"ann_paper_cal",4891:"scoreboard_preflight",4892:"ann_narrow_baseline",4893:"62_burst_dist"}
for n,name in items.items():
    for f in ("report.md","run.py","output.txt"):
        p=f"{base}/helper_{n}/{f}"
        assert os.path.isfile(p) and os.path.getsize(p)>0, p
        print(n,name,f,os.path.getsize(p))
    txt=open(f"{base}/helper_{n}/report.md").read()
    assert "formal_pass=0" in txt, n
    print(n,"formal_pass=0 OK")
print("scoreboard_first_collection: pending 09:00-09:25 window, 4880 etc unchecked")
print("new_passing_candidates: 0 ; paper 62/548/632 = 0/30")
print("ASSERTIONS: PASS")
