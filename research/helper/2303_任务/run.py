# 2303 2298容差理由复核判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(frozen_before, rationale, reviewed):
    if not frozen_before:
        return "NO_GO+STOP","tolerance_not_frozen_beforehand"
    if not rationale:
        return "NO_GO+STOP","rationale_not_recorded"
    if not reviewed:
        return "NO_GO+STOP","rationale_not_independently_reviewed"
    return "ENABLE_GATE_PASS","frozen_rationale_independently_reviewed"
CASES=[
 ("all_true",(True,True,True),"ENABLE_GATE_PASS"),
 ("unreviewed",(True,True,False),"NO_GO+STOP"),
 ("no_rationale",(True,False,True),"NO_GO+STOP"),
 ("not_frozen_before",(False,True,True),"NO_GO+STOP"),
 ("none_true",(False,False,False),"NO_GO+STOP"),
 ("only_frozen",(True,False,False),"NO_GO+STOP"),
 ("reviewed_no_freeze",(False,True,False),"NO_GO+STOP"),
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
