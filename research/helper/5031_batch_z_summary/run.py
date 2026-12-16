import pathlib
base=pathlib.Path(__file__).parent.parent
for d in ["5027_62_2026_loss_depth","5028_portfolio_weight_fix","5029_62_w4_shared_timing","5030_burst_skip_counterfactual"]:
    for f in ["report.md","run.py","output.txt"]:
        p=base/d/f
        print(d,f,p.stat().st_size if p.exists() else "MISSING")
print("formal_pass=0")
