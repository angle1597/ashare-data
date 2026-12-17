import pathlib
base=pathlib.Path.home()/"workspace"
checks={
 5878:["P2","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30"],
 5880:["P2","0.667","25.0000","0.6944","5.67","1.7616"],
 5881:["P2","58660020","58660008","58660015","1.0000","93"],
 5882:["P2","0.2540","0.2828","0.7000","12.60"],
 5883:["P2","0/30","HOLD","1.0177","2.1157","1.2482"],
}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss: assert s in t,(n,s)
    assert "formal_pass=0" in t,(n,"formal_pass")
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5888_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","1.0177","2.1157","1.2482","0.9544","1.7616","1.0381","0/30"]:
    assert s in own,("5888",s)
print("TABLE10 62 joint@1% 1.0177 del-sh605058 0.9544 pct broad67.80/joint_elig70.30 second-slot A-slot0 0.2540@1% rank1-freq0.7000 B-slot6 0.2828 gap0.28pp ex-post(5882) paper 0/30 HOLD")
print("TABLE10 548 joint@1% 2.1157 delA 1.7724 delA+del2025-05-06 1.7616 broad98.40 paired98.20 del-k5k8k3k4k1k2 n=2 interaction mean-5.67 sd0.00 both-sd1.18 var-ratio-vs-inner0.6944 vs-alloc25.0000(5880) paper 0/30 HOLD")
print("TABLE10 632 joint@1% 1.2482 del2024-02 1.0381 general-pool pooled pct 95.36/95.36/95.39 extreme-pool pooled 98.53/98.54/98.53 extremes-untracked -G-share~93% bonf p=1.0000(5881) paper 0/30 HOLD")
print("formal_pass=0 summary only no new pass")
