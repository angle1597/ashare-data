import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5858:["P2","1.0177","2.1157","1.2482","0.9544","1.7724","1.7616","1.0381","67.80","70.30","98.40","98.20","50.80","59.20","87.60","97.10","98.60","0/30"],
 5860:["P2","0.373","0.264","3.72","2.02","2.33","2.81","0.7468","5/6","1.7616","98.20","0/30"],
 5861:["P2","98.20/98.20/98.20","18/18/18","0.9663","+0.0007","+0.0094","1.0000","0.8369","251","161","58","0/30"],
 5862:["P2","sz000031","1.0319","1.1013","1.0969","0.0184","0.1707","0.1720","0.5448","67.80","70.30","0/30"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
# own report carries the merged table
own=(base/"5868_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","98.20/98.20/98.20","sz000031","0.7468","0/30"]:
    assert s in own,("5868",s)
print("TABLE8 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 slot6-del-sz000031 terminal@1% 1.0177->1.0319 A1.0871->1.1013 B1.0828->1.0969 share6@1% 0.1107->0.0184 A0.3799->0.1707 B0.3867->0.1720 slot2 0.5448 ex-post(5862) paper 0/30 HOLD")
print("TABLE8 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 paired-newseeds-after 97.10-98.60 k8 a-SS 0.373 interaction-SS 0.264 del-k5k8 n=6 interaction sd3.72 5/6-cancel both-sd2.02<alloc2.33/inner2.81 var-ratio0.7468(5860) paper 0/30 HOLD")
print("TABLE8 632 joint@1% 1.2482 del2024-02 1.0381 farthest-gap pct 50.80/59.20/87.60 extreme-pool pct 98.20/98.20/98.20 n_ge18/18/18 random-median@1% 0.9663 extreme-increment +0.0007 residual +0.0094 bonf p=1.0000 basket@1% 0.8369(5861) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
