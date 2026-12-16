# 5061 summary: check 5057-5060 deliverables exist locally
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items=["5057_548_2021_underestimate","5058_portfolio_doubleneg_months","5059_burst_residual53","5060_62_late_argmin_depth"]
for it in items:
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(base,it,f); print(it,f,os.path.exists(p),os.path.getsize(p) if os.path.exists(p) else 0)
print("formal_pass=0 no_new_passing_candidate paper 62/548/632 HOLD 0/30")
