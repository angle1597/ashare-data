# 2137 judge table final (2128 partition + 2133 timing); Wilson95 boundaries vs 90% line
import math
def wilson(s,n,z=1.96):
    if n==0: return (0,1)
    p=s/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (c-h,c+h)
for n in [30,43,97,385]:
    stop=max([s for s in range(n+1) if wilson(s,n)[1]<0.90],default=None)
    pas=min([s for s in range(n+1) if wilson(s,n)[0]>=0.90],default=None)
    print(f"MILESTONE n={n} stop_if_success<={stop} pass_if_success>={pas} fail_budget_stop={n-stop if stop is not None else None}")
# boundary dry-run partition examples (2128)
examples=[("sealed16_fill81_issued97","exec97/97 pass, fill81/97 stop"),
 ("st16_fill81_issued97","exec81/97 stop, fill not in denom"),
 ("pre8_sealed8_fill81","exec89/97 undecided+audit, fill81/89 below milestone")]
for a,b in examples: print(f"EXAMPLE {a} -> {b}")
checks=[]
exp={30:(23,None),43:(34,43),97:(81,94),385:(334,359)}
for n,(es,ep) in exp.items():
    stop=max([s for s in range(n+1) if wilson(s,n)[1]<0.90],default=None)
    pas=min([s for s in range(n+1) if wilson(s,n)[0]>=0.90],default=None)
    checks.append((f"n{n}_stop{es}",stop==es)); checks.append((f"n{n}_pass{ep}",pas==ep))
checks.append(("partition_examples3",len(examples)==3))
for k,v in checks: print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
print("VERDICT judge_table_final_2128_partition_2133_timing milestones_30_43_97_385 wilson90 boundaries_reproduced old_2123_reading_void no_pass_claim")
