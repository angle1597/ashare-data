# 2311 2306清单变更重冻结判据 SYNTHETIC 合成验证，只判据不下单
def judge(refrozen_after_change,rerun_complete,covers_all,no_old_ref,no_change_after_refreeze):
    if not refrozen_after_change: return False,"NOT_REFROZEN_FAIL_CLOSED"
    if not rerun_complete: return False,"NOT_RERUN_FAIL_CLOSED"
    if not(covers_all and no_old_ref and no_change_after_refreeze): return False,"GATE_MISSING_FAIL_CLOSED"
    return True,"ENABLED_REFROZEN_RERUN"

CASES=[('all_ok', {'refrozen_after_change': True, 'rerun_complete': True, 'covers_all': True, 'no_old_ref': True, 'no_change_after_refreeze': True}, True, 'ENABLED'), ('not_refrozen', {'refrozen_after_change': False, 'rerun_complete': True, 'covers_all': True, 'no_old_ref': True, 'no_change_after_refreeze': True}, False, 'NOT_REFROZEN'), ('not_rerun', {'refrozen_after_change': True, 'rerun_complete': False, 'covers_all': True, 'no_old_ref': True, 'no_change_after_refreeze': True}, False, 'NOT_RERUN'), ('not_covers_all', {'refrozen_after_change': True, 'rerun_complete': True, 'covers_all': False, 'no_old_ref': True, 'no_change_after_refreeze': True}, False, 'GATE_MISSING'), ('old_ref', {'refrozen_after_change': True, 'rerun_complete': True, 'covers_all': True, 'no_old_ref': False, 'no_change_after_refreeze': True}, False, 'GATE_MISSING'), ('change_after_refreeze', {'refrozen_after_change': True, 'rerun_complete': True, 'covers_all': True, 'no_old_ref': True, 'no_change_after_refreeze': False}, False, 'GATE_MISSING'), ('nothing', {'refrozen_after_change': False, 'rerun_complete': False, 'covers_all': False, 'no_old_ref': False, 'no_change_after_refreeze': False}, False, 'NOT_REFROZEN')]
def main():
    passed=0
    for name,kw,exp_enabled,exp_sub in CASES:
        enabled,verdict=judge(**kw)
        ok=(enabled==exp_enabled and exp_sub in verdict)
        passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()
