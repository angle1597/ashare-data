# 2289 2284追溯根节点变更判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(root_id, root_verified, root_changed, refrozen_rerun):
    if root_id is None or str(root_id).strip()=="":
        return "NO_GO+STOP","missing:root_id"
    if not root_verified:
        return "NO_GO+STOP","root_unverified"
    if root_changed and not refrozen_rerun:
        return "NO_GO+STOP","root_changed_without_refreeze"
    if root_changed and refrozen_rerun:
        return "ENABLE_GATE_PASS","root_changed_refrozen_rerun_verified"
    return "ENABLE_GATE_PASS","root_unchanged_verified"
CASES=[
 ("unchanged_verified",("R1",True,False,False),"ENABLE_GATE_PASS"),
 ("changed_no_refreeze",("R2",True,True,False),"NO_GO+STOP"),
 ("changed_refrozen",("R2",True,True,True),"ENABLE_GATE_PASS"),
 ("root_unverified",("R1",False,False,False),"NO_GO+STOP"),
 ("root_missing",("",True,False,False),"NO_GO+STOP"),
 ("root_none",(None,True,False,False),"NO_GO+STOP"),
 ("root_blank",("  ",True,False,False),"NO_GO+STOP"),
 ("unverified_and_changed",("R2",False,True,True),"NO_GO+STOP"),
 ("changed_refrozen_but_unverified",("R2",False,True,True),"NO_GO+STOP"),
 ("unchanged_verified_no_refreeze_needed",("R9",True,False,True),"ENABLE_GATE_PASS"),
]
def main():
    passed=0
    for i,(name,args,expected) in enumerate(CASES,1):
        decision,reasons=decide(*args)
        ok = decision==expected
        passed+=ok
        print(f"CHECK{i} {name} decision={decision} reasons={reasons} expected={expected} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__":
    main()
