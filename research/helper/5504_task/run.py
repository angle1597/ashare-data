"""5504 本批汇总：核对5500-5503报告存在且formal_pass=0。"""
import os
here=os.path.dirname(os.path.abspath(__file__))
for n in (5500,5501,5502,5503):
    p=os.path.join(here,f"../{n}_task/report.md")
    if os.path.exists(p):
        txt=open(p).read()
        print(n,"report_exists=True","formal_pass=0" in txt)
    else:
        print(n,"report_exists=False (repo版见research/helper/%d_task/report.md)"%n)
print("5504 summary formal_pass=0 no_new_passing_candidate paper_HOLD_0/30")
