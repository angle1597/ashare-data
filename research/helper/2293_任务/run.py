# 2293 2288快照时点容差判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(diff, tolerance, hash_ok):
    if diff is None:
        return "NO_GO+STOP","missing:time_diff_seconds"
    if diff < 0:
        return "NO_GO+STOP","invalid:negative_time_diff"
    if not hash_ok:
        return "NO_GO+STOP","mismatch:snapshot_hash"
    tol = 0 if tolerance is None else tolerance
    if diff > tol:
        return "NO_GO+STOP","time_diff_exceeds_tolerance" + ("_unfrozen_zero" if tolerance is None else "")
    return "ENABLE_GATE_PASS","within_tolerance_hash_consistent"
CASES=[
 ("zero_diff_unfrozen",(0,None,True),"ENABLE_GATE_PASS"),
 ("diff1_unfrozen",(1,None,True),"NO_GO+STOP"),
 ("diff60_unfrozen",(60,None,True),"NO_GO+STOP"),
 ("diff_within_frozen",(30,60,True),"ENABLE_GATE_PASS"),
 ("diff_at_frozen_boundary",(60,60,True),"ENABLE_GATE_PASS"),
 ("diff_over_frozen",(61,60,True),"NO_GO+STOP"),
 ("hash_mismatch_zero_diff",(0,None,False),"NO_GO+STOP"),
 ("hash_mismatch_within_tol",(10,60,False),"NO_GO+STOP"),
 ("diff_missing",(None,60,True),"NO_GO+STOP"),
 ("diff_negative",(-5,60,True),"NO_GO+STOP"),
 ("frozen_zero_diff1",(1,0,True),"NO_GO+STOP"),
 ("frozen_zero_diff0",(0,0,True),"ENABLE_GATE_PASS"),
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
