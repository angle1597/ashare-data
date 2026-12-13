# 2304 2299截止时区口径判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(tz_frozen, clock_frozen, refreeze_by_0830, full_chain_complete):
    if not tz_frozen:
        return "NO_GO+STOP","timezone_basis_not_frozen"
    if not clock_frozen:
        return "NO_GO+STOP","clock_basis_not_frozen"
    if not refreeze_by_0830:
        return "NO_GO+STOP","refreeze_after_0830_cutoff"
    if not full_chain_complete:
        return "NO_GO+STOP","full_chain_rerun_incomplete"
    return "ENABLE_GATE_PASS","tz_clock_frozen_refreeze_by_0830_full_chain_complete"
CASES=[
 ("all_true",(True,True,True,True),"ENABLE_GATE_PASS"),
 ("tz_unfrozen",(False,True,True,True),"NO_GO+STOP"),
 ("clock_unfrozen",(True,False,True,True),"NO_GO+STOP"),
 ("both_unfrozen",(False,False,True,True),"NO_GO+STOP"),
 ("refreeze_late",(True,True,False,True),"NO_GO+STOP"),
 ("rerun_incomplete",(True,True,True,False),"NO_GO+STOP"),
 ("none_true",(False,False,False,False),"NO_GO+STOP"),
 ("only_tz_frozen",(True,False,False,False),"NO_GO+STOP"),
 ("only_clock_frozen",(False,True,False,False),"NO_GO+STOP"),
 ("late_and_incomplete",(True,True,False,False),"NO_GO+STOP"),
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
