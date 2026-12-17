import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5888:["P2","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","67.80","98.40","95.36"],
 5890:["P2","+4.33","0.773","1.3889","25.0000","0.6944","1.7616"],
 5891:["P2","58660008","58660015","1.0000","0.2251","0.8721","95.36"],
 5892:["P2","sh605198","sh603299","1.5576","0.4006","0.1343","0.3118"],
 5893:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5898_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30","1.5576","25.0000","58660008"]:
    assert s in own,("5898",s)
print("TABLE11 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 G21/G9 21/9 fork-slots0/1/3/7 hv_total-ratio1.5576 slot0-swap G21 0.2843->0.1343 rank1->5 G9 0.1438->0.3118 rank3->2 ex-post(5892) paper 0/30 HOLD")
print("TABLE11 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 endpoint k6 offset1.000 k7 0.773 var_b1.3889 var-ratio25.0000/0.6944 sd_a-narrow(5890) paper 0/30 HOLD")
print("TABLE11 632 joint@1% 1.2482 del2024-02 1.0381 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 G-extremes58660008/58660015 D+13.0/-14.0@0.25% R2-0.2251 bonf p=1.0000(5891) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
