import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5848:["P2","1.0177","2.1157","1.2482","0.9544","1.7724","1.7616","1.0381","98.40","98.20","67.80","70.30","50.80","59.20","87.60","97.10","98.60","0/30"],
 5850:["P2","7/8","0.387","5.06","98.20","1.7616"],
 5851:["P2","+0.0048","+0.0089","+0.0088","0.8369","113","58"],
 5852:["P2","0.4462","0.1272","0.0921","1.0177","1.0871","1.0828"],
 5853:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
print("TABLE7 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 slot2-worst-third halfvar-share@1% 0.4462->A0.1272/B0.0921 terminal@1% 1.0177->A1.0871/B1.0828 ex-post-accounting(5852) paper 0/30(5853) HOLD")
print("TABLE7 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 paired-newseeds-after 97.10-98.60 D-interaction 7/8 anti-sign-cancel k5 SS-share 0.387 sd5.06(5850) paper 0/30(5853) HOLD")
print("TABLE7 632 joint@1% 1.2482 del2024-02 1.0381 farthest-gap pct 50.80/59.20/87.60 extreme-low mean-log@1% dedup113 +0.0048 cluster58 +0.0089 vs far>180 +0.0088 daily-basket@1% 0.8369(5851) paper 0/30(5853) HOLD")
print("formal_pass=0 summary only no new pass")
