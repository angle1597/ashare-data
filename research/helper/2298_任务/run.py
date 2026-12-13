# 2298 2293容差冻结程序判据：容差冻结须事前记录数值与理由处置，事后补冻结不追认维持NO_GO+STOP，只判据不下单（合成用例验证判据逻辑，SYNTHETIC）
FIELDS=['tolerance_value_recorded_before_snapshot', 'rationale_recorded', 'frozen_before_judgement', 'approver_independent']
def decide(rec):
    reasons=[]
    for f in FIELDS:
        v=rec.get(f)
        if v is None: reasons.append("missing_or_unverified:"+f)
        elif v is not True: reasons.append("fail:"+f)
    if reasons: return "NO_GO+STOP", ";".join(reasons)
    return "ENABLE_GATE_PASS","all_gates_pass"
cases=[("all_pass",{f:True for f in FIELDS},"ENABLE_GATE_PASS")]
for f in FIELDS:
    r={x:True for x in FIELDS}; r[f]=False; cases.append(("fail_"+f,r,"NO_GO+STOP"))
r={x:True for x in FIELDS}; r.pop(FIELDS[0]); cases.append(("missing_"+FIELDS[0],r,"NO_GO+STOP"))
r={x:True for x in FIELDS}; r[FIELDS[-1]]=None; cases.append(("unverified_"+FIELDS[-1],r,"NO_GO+STOP"))
r={f:False for f in FIELDS}; cases.append(("all_fail",r,"NO_GO+STOP"))
passed=0
for i,(name,rec,exp) in enumerate(cases,1):
    d,reasons=decide(rec); ok=(d==exp); passed+=ok
    print(f"CHECK{i} {name} decision={d} reasons={reasons} expected={exp} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS {passed}/{len(cases)} PASS")
print("FORMAL_PASS_CANDIDATES 0")
