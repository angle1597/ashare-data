import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5898:["P2","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","67.80","98.40","95.36"],
 5910:["P2","7.3333","0.7097","10.3333","1.0323","0.4091"],
 5911:["P2","58660018","1.2663","1.4526","34.02%","1.0000"],
 5912:["P2","1.0883","20.2472","0.3475","0.5743"],
 5903:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5918_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","7.3333","58660018","20.2472"]:
    assert s in own,("5918",s)
print("TABLE13 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 cross flip1.0883~20.2472 nonflip0.3475~0.5743 denominator-driven definitional ex-post(5912) paper 0/30 HOLD")
print("TABLE13 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 k5 steps31 a+7.3333(0.7097) i+3.0000(0.2903) add=gross+10.3333 balance0.4091 cancel1.0323(5910) paper 0/30 HOLD")
print("TABLE13 632 joint@1% 1.2482 del2024-02 1.0381 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 58660018 loo-resid -1.2663/-1.2599/-1.4526pp SSE-share34.02%/32.85%/34.32% rank1/20 bonf p=1.0000(5911) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
print("DONE 5918")
