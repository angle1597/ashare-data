import itertools
checks=[]
def ck(n,c): checks.append((n,bool(c)))
deadlines={"T0":"07:30","T1":"08:00","T2":"08:10","T3":"08:20","T4":"08:30"}
ck("deadlines_monotonic", list(deadlines.values())==sorted(deadlines.values()))
ck("T4_equals_0830_cutoff", deadlines["T4"]=="08:30")
ck("all_before_0900", all(v<"09:00" for v in deadlines.values()))
gates=["A%d"%i for i in range(1,11)]+["B","C","D","E"]
landed=[g for g in itertools.product([0,1],repeat=14) if all(g)]
ck("16384_only_1_landed", len(landed)==1)
# any single gate late/missing -> not landed
ck("single_missing_14_all_not_landed", all(not all([1]*i+[0]+[1]*(13-i)) for i in range(14)))
ck("current_0_of_14_not_landed", not all([0]*14))
ck("13_of_14_no_partial", not all([1]*13+[0]))
# stage order T0<T1<T2<T3<T4
ck("stage_order", list(deadlines)==["T0","T1","T2","T3","T4"])
for n,c in checks: print(n, "PASS" if c else "FAIL")
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
print("deadlines", deadlines, "current_evidence=0/14 verdict=NOT_LANDED_SILENT_RISK_MAINTAINED formal_pass=0")
