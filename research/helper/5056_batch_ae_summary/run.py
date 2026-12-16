import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ["5052_548_blocking_years","5053_portfolio_negmonth_overlap","5054_burst_residual63","5055_62_loss_argmin_months"]:
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(base,d,f); print(d,f,os.path.getsize(p))
    assert "formal_pass=0" in open(os.path.join(base,d,"report.md")).read()
    print(d,"formal_pass=0 OK")
print("5052-5055 all delivered, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
