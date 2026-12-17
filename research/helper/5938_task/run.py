#!/usr/bin/env python3
"""5938 total table 15: verify 5930-5933 reports + key strings, print table rows."""
import pathlib
W = pathlib.Path.home() / "workspace"
checks = {5930: ["0.7647", "0.7097", "0.5455", "0.5385", "72.59%"],
          5931: ["39.321", "12.257", "20.421", "49.11%", "47.44%"],
          5932: ["1.4402", "1.4076", "7.1992", "50.93%"],
          5933: ["0/30", "HOLD"]}
for n, keys in checks.items():
    r = (W / f"{n}_task/report.md").read_text()
    assert "P2 固定表" in r and "formal_pass=0" in r, n
    for k in keys:
        assert k in r, (n, k)
    assert (W / f"{n}_task/run.py").exists()
    assert (W / f"{n}_task/output.txt").stat().st_size > 0
    print(n, "OK keys", keys)
print("TABLE15 62 joint@1%=1.0177 del_sh605058=0.9544 broad67.80/joint_elig70.30 "
      "new5932 fifth_den_cell_B@0.5%_G9 cross=1.4402>fourth=1.4076 paper=0/30 HOLD")
print("TABLE15 548 joint@1%=2.1157 delA=1.7724 delA_20250506=1.7616 broad98.40/paired98.20 "
      "new5930 same_sign_order k6=0.7647>k5=0.7097>k7=0.5455>k8=0.5385 gaps=+0.0550/+0.1642/+0.0070 paper=0/30 HOLD")
print("TABLE15 632 joint@1%=1.2482 del202402=1.0381 general95.36/95.36/95.39 extreme98.53/98.54/98.53 "
      "new5931 R_sse=39.321/12.257/20.421 Cpos_PRESS=49.11/49.10/49.64 Cook=47.44/47.28/48.76 bonf_p=1.0000 paper=0/30 HOLD")
print("formal_pass=0")
print("DONE 5938")
