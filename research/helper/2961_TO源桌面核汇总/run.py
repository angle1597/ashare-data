rows=[("S1",2926,6,0,6),("S2",2931,6,0,6),("S3",2936,6,0,6),("S4",2941,6,0,6),("S5",2946,6,0,6),("S6",2951,6,0,6),("S7",2956,6,0,6)]
assert len(rows)==7 and sum(r[2] for r in rows)==42 and sum(r[3] for r in rows)==0 and sum(r[4] for r in rows)==42
for r in rows: print(r)
print("sources=7 cells=42 unverified=42 pass=0 evidence_missing=42 verified_usable=0 shadow_entry=0 MID_paper=BLOCKED formal_pass=0")
print("OK")
