import itertools
checks=[]
def ck(n,c): checks.append((n,bool(c)))
slots=["E1","E2","E3","E4","E5","E6","E7","E8"]
current=[0,0,0,0,0,0,1,0]
ck("current_only_E7", sum(current)==1 and current[6]==1)
ck("256_only_1_effective", sum(1 for g in itertools.product([0,1],repeat=8) if all(g))==1)
ck("single_missing_8_all_ineffective", all(not all([1]*i+[0]+[1]*(7-i)) for i in range(8)))
ck("seven_missing", 8-sum(current)==7)
prereg=["E1","E3","E5"]
ck("prereg_3_structural", len(prereg)==3)
for n,c in checks: print(n,"PASS" if c else "FAIL")
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
print("mask=01000000 missing=E1,E2,E3,E4,E5,E6,E8 verdict=v3_NOT_EFFECTIVE_fail_closed formal_pass=0")
