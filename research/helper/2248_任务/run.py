import itertools
checks=[]
def ck(n,c): checks.append((n,bool(c)))
lines=["C1-C6","STOP","guard","announce"]
ck("24_orders", len(list(itertools.permutations(lines)))==24)
masks=list(itertools.product([0,1],repeat=4))
ck("16_masks_15_nogo_1_rejudge", sum(1 for m in masks if not all(m))==15 and sum(1 for m in masks if all(m))==1)
ck("current_0000_nogo", not all([0,0,0,0]))
ck("single_line_cleared_still_nogo", all(not all([1 if i==j else 0 for i in range(4)]) for j in range(4)))
ck("three_cleared_still_nogo", all(not all([0 if i==j else 1 for i in range(4)]) for j in range(4)))
for n,c in checks: print(n,"PASS" if c else "FAIL")
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
print("mask=0000 orders=24 verdict=NO_GO+STOP all_clear_only=REJUDGE_ONLY formal_pass=0")
