#!/usr/bin/env python3
"""5939 summary: verify 5935-5938 reports exist with P2/formal_pass=0 and key strings."""
import pathlib
W = pathlib.Path.home() / "workspace"
checks = {5935: ["10/6", "11/2", "6/5"], 5936: ["49.11%", "47.44%", "1.0000"],
          5937: ["1.0883", "9.0227"], 5938: ["总表15", "0/30", "HOLD"]}
for n, keys in checks.items():
    r = (W / f"{n}_task/report.md").read_text()
    assert "P2 固定表" in r and "formal_pass=0" in r, n
    for k in keys:
        assert k in r, (n, k)
    assert (W / f"{n}_task/run.py").exists()
    assert (W / f"{n}_task/output.txt").stat().st_size > 0
    print(n, "OK keys", keys)
print("5935-5938 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
print("DONE 5939")
