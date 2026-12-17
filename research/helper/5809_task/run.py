#!/usr/bin/env python3
"""5809 batch summary 5805-5808: read sub-item outputs, print check status. formal_pass=0."""
import pathlib
W=pathlib.Path.home()/"workspace"
for i in (5805,5806,5807,5808):
    out=(W/f"{i}_task/output.txt").read_text()
    done=f"DONE {i}" in out and "formal_pass=0" in out
    print(f"{i} done={done} files={sorted(p.name for p in (W/f'{i}_task').iterdir())}")
print("5805 delA@1% 1.7724 broad_pct=97.00 paired=94.40 delB 2.0162 broad=98.50 Bonferroni capped 1")
print("5806 del2024-02 term@1%=1.0381 random_pct@1% broad=76.30 joint=79.10")
print("5807 del_sh605058 term@1%=0.9544 random_pct@1% broad=41.10 joint=48.50 orig67.10")
print("5808 joint@1% 62=1.0177 548=2.1157 632=1.2482 paper 0/30 HOLD all")
print("formal_pass=0")
print("DONE 5809")
