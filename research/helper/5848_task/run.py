import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5838:["1.0177","0.9544","2.1157","1.7724","1.7616","98.40","98.20","1.2482","1.0381","50.80","59.20","87.60","0/30"],
 5840:["11.33","+1.29","5.72","6/8","98.20","1.7616","97.10","98.60"],
 5841:["1.2325","1.1278","1.0928","0.0000","sh600039","sz000534"],
 5842:["1.0177","0.9544","67.80","70.30","1.4322","1.4911","0.2833","0.2868"],
 5843:["0/30","HOLD"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
print("TABLE6 62 joint@1% 1.0177(5838/5842) del-sh605058 0.9544(5838/5842) pct broad67.80/joint_elig70.30(5842) Dalloc-slot4-7 broad1.4322/joint1.4911 halfvar0.2833/0.2868(5842) paper 0/30(5843) HOLD")
print("TABLE6 548 joint@1% 2.1157(5838) delA 1.7724 delA+del2025-05-06 1.7616(5838/5840) broad98.40 paired98.20(5838) paired-sets1-8-after 97.10-98.60 M-mean+1.29 sd5.72 6/8-pos(5840) paper 0/30(5843) HOLD")
print("TABLE6 632 joint@1% 1.2482(5838) del2024-02 1.0381(5838) farthest-gap pct 50.80/59.20/87.60(5838) top2-product@1% 1.2325 pos60=0.0000x2 mechanism-fail(5841) paper 0/30(5843) HOLD")
print("formal_pass=0 summary only no new pass")
