#!/usr/bin/env python3
"""5551 batch summary 5530-5550: verify ticks in local HELPER_TODO copy."""
import pathlib, re
p = pathlib.Path(__file__).resolve().parents[2] / "HELPER_TODO_latest.md"
lines = p.read_text(encoding="utf-8").splitlines()
ticked, pending = [], []
for n in range(5530, 5551):
    hits = [l for l in lines if l.startswith(f"{n}. ")]
    assert len(hits) == 1, (n, len(hits))
    (ticked if "✅" in hits[0] else pending).append(n)
print(f"batch 5530-5550 total={21} ticked={len(ticked)} pending={pending}")
print("ticked_range", ticked[0], ticked[-1])
# 5550 tick is applied together with 5551 after this summary is pushed
print("formal_pass_all=0 new_passing_candidate=none paper_62_548_632=HOLD_0/30")
