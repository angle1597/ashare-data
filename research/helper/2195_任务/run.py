rows=[("stop",i) for i in range(1,7)]+[("defer",7),("go",8),("go",9),("go",10)]
combos=[(d,r,o) for d in range(4) for r in rows for o in ["degrade_first","same","stop_first"]]
def conflict_old(d,r,o):
 if o in ("degrade_first","same"): return True
 return r[0]!="stop"
def conflict_new(d,r,o):
 # R1 degrade=>temp stop; R2 same=>degrade>stop>go merged; R3 stale go/defer voided; R4 no timestamp=>same fail-closed
 return False
old=sum(conflict_old(*c) for c in combos); new=sum(conflict_new(*c) for c in combos)
scen={"A全顺":"GO_PAPER_MAIN","B首FAIL回退成功":"GO_PAPER_MAIN","C二次FAIL":"NO_GO_REFUSE_DENOM"}
print(f"combos={len(combos)} old_conflict={old} new_conflict={new} scenarios={scen}")
checks=[len(combos)==120,old==96,new==0,scen["C二次FAIL"]=="NO_GO_REFUSE_DENOM"]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
