steps=[(f"S{s}",f"G{g}") for s in range(1,8) for g in range(1,7)]
assert len(steps)==42 and steps[0]==("S1","G1") and steps[-1]==("S7","G6")
print("order=S1G1..S7G6 steps=42 evidenced=0 pass=0 MID_paper=BLOCKED formal_pass=0");print("OK")
