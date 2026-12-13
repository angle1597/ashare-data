# 2301 2296迁移覆盖清单冻结判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(list_frozen, all_covered, old_ref):
    if not list_frozen:
        return "NO_GO+STOP","coverage_list_unfrozen_unjudgeable_fail_closed"
    if old_ref:
        return "NO_GO+STOP","old_baseline_referenced_fail_closed"
    if not all_covered:
        return "NO_GO+STOP","migration_coverage_incomplete"
    return "ENABLE_GATE_PASS","coverage_list_frozen_full_no_old_ref"
CASES=[
 ("frozen_full", (True,True,False),"ENABLE_GATE_PASS"),
 ("unfrozen_full",(False,True,False),"NO_GO+STOP"),
 ("unfrozen_partial",(False,False,False),"NO_GO+STOP"),
 ("frozen_partial",(True,False,False),"NO_GO+STOP"),
 ("frozen_old_ref",(True,True,True),"NO_GO+STOP"),
 ("unfrozen_old_ref",(False,True,True),"NO_GO+STOP"),
 ("frozen_partial_old",(True,False,True),"NO_GO+STOP"),
 ("unfrozen_all_bad",(False,False,True),"NO_GO+STOP"),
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
