# 4904 batch summary check: verify 4900-4903 local deliverables exist
import os
base=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(base)
for d in ["4900_top20_turnover_pct","4901_isst_gap_daily","4902_ann_dec_daily","4903_paper_readiness"]:
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(root,d,f); print(d,f,os.path.exists(p),os.path.getsize(p) if os.path.exists(p) else 0)
print("scoreboard_first_collection=PENDING_0900_0925_window_not_yet_open_at_0842")
print("new_formal_pass_candidates=0 paper_62_548_632=0/30 formal_pass=0")
