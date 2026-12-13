# 2299 2294重冻结时点截止判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(refrozen_at, full_chain):
    if refrozen_at is None or str(refrozen_at).strip()=="":
        return "NO_GO+STOP","missing:refrozen_at"
    t=str(refrozen_at).strip()
    if len(t)!=5 or t[2]!=":" or not t.replace(":","").isdigit():
        return "NO_GO+STOP","invalid:refrozen_at_format"
    if not full_chain:
        return "NO_GO+STOP","full_chain_rerun_incomplete"
    if t>"08:30":
        return "NO_GO+STOP","refrozen_after_deadline_0830"
    return "ENABLE_GATE_PASS","refrozen_by_deadline_full_chain"
CASES=[
 ("before_deadline",("07:00",True),"ENABLE_GATE_PASS"),
 ("at_deadline",("08:30",True),"ENABLE_GATE_PASS"),
 ("after_deadline",("08:31",True),"NO_GO+STOP"),
 ("late_evening",("20:00",True),"NO_GO+STOP"),
 ("missing",("",True),"NO_GO+STOP"),
 ("none",(None,True),"NO_GO+STOP"),
 ("bad_format",("830",True),"NO_GO+STOP"),
 ("incomplete_before",("07:00",False),"NO_GO+STOP"),
 ("incomplete_after",("09:00",False),"NO_GO+STOP"),
 ("early",("00:01",True),"ENABLE_GATE_PASS"),
]
def main():
    passed=0
    for i,(name,args,expected) in enumerate(CASES,1):
        decision,reasons=decide(*args)
        ok=decision==expected; passed+=ok
        print(f"CHECK{i} {name} decision={decision} reasons={reasons} expected={expected} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__":
    main()
