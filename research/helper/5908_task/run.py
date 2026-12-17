import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5898:["P2","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","67.80","98.40","95.36"],
 5900:["P2","0.0476","24.0000","8.000"],
 5901:["P2","58660018","43"],
 5902:["P2","6/12","0/12","0.8972","1.1045"],
 5903:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5908_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","0.0476","58660018","6/12"]:
    assert s in own,("5908",s)
print("TABLE12 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 swap {7}6/12 {1,7}0/12 rest0.8972~1.1045 ex-post(5902) paper 0/30 HOLD")
print("TABLE12 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 k3 r=+8.000 net/gross0.0476 dr/dadd=+24.0000 near-zero-denominator(5900) paper 0/30 HOLD")
print("TABLE12 632 joint@1% 1.2482 del2024-02 1.0381 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 58660018 seg95_99 rank6/5/5 n_ge=43 bonf p=1.0000(5901) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
print("DONE 5908")
