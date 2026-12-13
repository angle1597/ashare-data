# 2291 2286归一版本升级判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(baseline_ver, current_ver, migrated_rerun):
    if baseline_ver is None or str(baseline_ver).strip()=="":
        return "NO_GO+STOP","missing:baseline_norm_version"
    if current_ver is None or str(current_ver).strip()=="":
        return "NO_GO+STOP","missing:current_norm_version"
    if str(baseline_ver).strip()==str(current_ver).strip():
        return "ENABLE_GATE_PASS","norm_version_aligned"
    if migrated_rerun:
        return "NO_GO+STOP","version_mismatch_migration_claim_unverified_baseline_not_updated"
    return "NO_GO+STOP","norm_upgraded_baseline_not_migrated_fail_closed"
CASES=[
 ("versions_aligned",("v3","v3",False),"ENABLE_GATE_PASS"),
 ("upgraded_not_migrated",("v2","v3",False),"NO_GO+STOP"),
 ("upgraded_claim_migrated_baseline_stale",("v2","v3",True),"NO_GO+STOP"),
 ("migrated_baseline_updated",("v3","v3",True),"ENABLE_GATE_PASS"),
 ("baseline_missing",("","v3",False),"NO_GO+STOP"),
 ("current_missing",("v3","",False),"NO_GO+STOP"),
 ("baseline_none",(None,"v3",False),"NO_GO+STOP"),
 ("both_missing",("","",False),"NO_GO+STOP"),
 ("downgrade_mismatch",("v3","v2",False),"NO_GO+STOP"),
 ("whitespace_trimmed_aligned",(" v3 ","v3",False),"ENABLE_GATE_PASS"),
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
