import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5868:["P2","1.0177","2.1157","1.2482","0.9544","1.7724","1.7616","1.0381","67.80","70.30","98.40","98.20","50.80","59.20","87.60","97.10","98.60","0/30"],
 5870:["P2","4.1186","0.4718","4.25","1.69","4/4","0.751","0.642","+2.33","1.7616","0/30"],
 5871:["P2","95.36","+3.18","95.39","98.53","20/20","1.0000","+0.0006","0/30"],
 5872:["P2","sh603983","0.1763","0.1791","0.0129","1.0432","1.1126","0.6226","67.80","70.30","0/30"],
 5873:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
# own report carries the merged table
own=(base/"5878_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","4.1186","95.36","+3.18","0.1763","0/30"]:
    assert s in own,("5878",s)
print("TABLE9 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 slot3-del-sh603983 share3@1% orig0.0708->0.0129 A0.3645->0.1763 B0.3734->0.1791 terminal@1% orig1.0432 A1.1126 B1.1083 maxslot orig-slot2 0.6226 A-slot6 0.2757 B-slot0 0.2856 ex-post(5872) paper 0/30 HOLD")
print("TABLE9 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 paired-newseeds-after 97.10-98.60 del-k5k8k3k4 n=4 interaction mean-4.25 sd1.69 4/4-neg 4/4-cancel both-sd1.50<inner2.18 var-ratio0.4718 but >alloc0.74 var-ratio4.1186 flip(5870) paper 0/30 HOLD")
print("TABLE9 632 joint@1% 1.2482 del2024-02 1.0381 farthest-gap pct 50.80/59.20/87.60 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 paired-diff +3.18/+3.19/+3.14pp 20/20-positive increment +0.0006..+0.0007 bonf p=1.0000(5871) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
