import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ["5047_548_2022_distortion","5048_portfolio_2026_monthly","5049_burst_20250217_day","5050_62_loss_path_late"]:
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(base,d,f); print(d,f,os.path.getsize(p))
    assert "formal_pass=0" in open(os.path.join(base,d,"report.md")).read()
    print(d,"formal_pass=0 OK")
print("5047-5050 all delivered, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
