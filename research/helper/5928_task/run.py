import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5898:["P2","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","67.80","98.40","95.36"],
 5920:["P2","0.0769","0.0323","0.3333","3.1429","2.3846"],
 5921:["P2","39.321","35.017","30.595","6.271","1.0000"],
 5922:["P2","3.6412","2.2786","0.1125","96.86%","93.25%"],
 5923:["P2","0/30","HOLD"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5928_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","39.321","2.2786"]:
    assert s in own,("5928",s)
print("TABLE14 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 third-smallest-denominator cell A@1% G21 gap+3.6412pp cross2.2786 log-denominator-share 96.86%/93.25% ex-post(5922) paper 0/30 HOLD")
print("TABLE14 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 k8/k5 one-step mirror overshoot -0.0769/+0.0323 b both -0.3333 magnitude ratios 3.1429/1.5000/2.3846/2.6667 denominator effect(5920) paper 0/30 HOLD")
print("TABLE14 632 joint@1% 1.2482 del2024-02 1.0381 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 018/005 SSE/PRESS/Cook ratios 39.321/35.017/30.595 residual-squared driven h damping only bonf p=1.0000(5921) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
print("DONE 5928")
