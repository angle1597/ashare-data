# 2300 2295再核验人独立性判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(reverifier, registrant, freezer, passed):
    for name,val in [("reverifier",reverifier),("alias_registrant",registrant),("freezer",freezer)]:
        if val is None or str(val).strip()=="":
            return "NO_GO+STOP",f"missing:{name}"
    r=str(reverifier).strip()
    if r==str(registrant).strip():
        return "NO_GO+STOP","conflict:reverifier_is_registrant"
    if r==str(freezer).strip():
        return "NO_GO+STOP","conflict:reverifier_is_freezer"
    if not passed:
        return "NO_GO+STOP","identity_reverification_failed"
    return "ENABLE_GATE_PASS","independent_reverifier_passed"
CASES=[
 ("independent_pass",("A","B","C",True),"ENABLE_GATE_PASS"),
 ("is_registrant",("B","B","C",True),"NO_GO+STOP"),
 ("is_freezer",("C","B","C",True),"NO_GO+STOP"),
 ("is_both",("B","B","B",True),"NO_GO+STOP"),
 ("missing_reverifier",("","B","C",True),"NO_GO+STOP"),
 ("missing_registrant",("A","","C",True),"NO_GO+STOP"),
 ("missing_freezer",("A","B","",True),"NO_GO+STOP"),
 ("failed_check",("A","B","C",False),"NO_GO+STOP"),
 ("independent_pass2",("D","B","C",True),"ENABLE_GATE_PASS"),
 ("none_reverifier",(None,"B","C",True),"NO_GO+STOP"),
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
