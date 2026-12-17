import pathlib
base=pathlib.Path.home()/"workspace"
checks={5925:["0.5385","0.7097","0.1712"],5926:["39.321","10.95%","1.0000"],5927:["6.3612","1.4076","100.29%"],5928:["1.0177","2.1157","1.2482","0/30"]}
for n,ss in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for s in ss+["P2","formal_pass=0"]: assert s in t,(n,s)
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok"," ".join(ss))
own=(base/"5929_task"/"report.md").read_text()
for s in ["P2","formal_pass=0","5925-5928","0/30"]: assert s in own,s
print("5925-5928 all checked no new pass 62/548/632 paper HOLD 0/30 DAILY updated")
print("formal_pass=0")
print("DONE 5929")
