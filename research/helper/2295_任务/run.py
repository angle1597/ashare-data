# 2295 2290别名重新冻结判据：晚登记别名在新冻结后身份再核验处置，未再核验维持NO_GO+STOP，只判据不下单（合成用例验证判据逻辑，SYNTHETIC）
FIELDS=['alias_registered_before_new_freeze', 'identity_reverified_after_freeze', 'unique_id_matches', 'reverifier_independent']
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
