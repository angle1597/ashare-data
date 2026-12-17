import pathlib
base=pathlib.Path.home()/"workspace"
checks={5830:["1.7616","98.40","98.20"],5831:["50.80","59.20","87.60"],5832:["1.0195","0.9938","0.9857"],5833:["0/30"],5835:["94.40","98.20"],5836:["87.60","0.9858"],5837:["74.60","78.40"]}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t
    print(n,"ok"," ".join(ss))
print("TABLE5 62 joint@1% 1.0177 del-sh605058 0.9544 pct 67.80/70.30 paper 0/30 HOLD")
print("TABLE5 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 paper 0/30 HOLD")
print("TABLE5 632 joint@1% 1.2482 del2024-02 1.0381 farthest-gap pct 50.80/59.20/87.60 paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
