#!/usr/bin/env python3
"""5934 summary: verify 5930-5933 reports exist with P2/formal_pass=0 and key strings."""
import pathlib
W=pathlib.Path.home()/"workspace"
checks={5930:["0.7647","0.7097","0.5455","0.5385"],5931:["39.321","12.257","20.421"],
5932:["1.4402","1.4076"],5933:["0/30","HOLD"]}
for n,keys in checks.items():
    r=(W/f"{n}_task/report.md").read_text()
    assert "P2 固定表" in r and "formal_pass=0" in r, n
    for k in keys: assert k in r,(n,k)
    assert (W/f"{n}_task/run.py").exists() and (W/f"{n}_task/output.txt").stat().st_size>0
    print(n,"OK keys",keys)
print("5930-5933 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
