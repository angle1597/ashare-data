import pathlib
base=pathlib.Path.home()/"workspace"
checks={5920:["0.0769","formal_pass=0"],5921:["39.321","formal_pass=0"],5922:["2.2786","formal_pass=0"],5923:["0/30","formal_pass=0"]}
for n,keys in checks.items():
    t=(base/f"{n}_task/report.md").read_text()
    assert "P2 固定表" in t, n
    res={k:(k in t) for k in keys}
    assert all(res.values()), (n,res)
    print(n,"P2固定表=",True,res)
print("结论: 5920-5923全打勾,无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0")
print("DONE 5924")
