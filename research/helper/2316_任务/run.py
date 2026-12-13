# 2316 2311重冻结版本递增判据 SYNTHETIC 合成验证，只判据不下单
def judge(new_version,old_version,old_voided_logged,rerun_complete,covers_all):
    if new_version is None or old_version is None or new_version<=old_version: return False,"VERSION_NOT_INCREMENTED_FAIL_CLOSED"
    if not(old_voided_logged and rerun_complete and covers_all): return False,"GATE_MISSING_FAIL_CLOSED"
    return True,"ENABLED_VERSION_INCREMENTED"

CASES=[('all_ok', {'new_version': 3, 'old_version': 2, 'old_voided_logged': True, 'rerun_complete': True, 'covers_all': True}, True, 'ENABLED'), ('same_version', {'new_version': 2, 'old_version': 2, 'old_voided_logged': True, 'rerun_complete': True, 'covers_all': True}, False, 'VERSION_NOT'), ('version_backwards', {'new_version': 1, 'old_version': 2, 'old_voided_logged': True, 'rerun_complete': True, 'covers_all': True}, False, 'VERSION_NOT'), ('version_missing', {'new_version': None, 'old_version': 2, 'old_voided_logged': True, 'rerun_complete': True, 'covers_all': True}, False, 'VERSION_NOT'), ('old_not_voided', {'new_version': 3, 'old_version': 2, 'old_voided_logged': False, 'rerun_complete': True, 'covers_all': True}, False, 'GATE_MISSING'), ('not_rerun', {'new_version': 3, 'old_version': 2, 'old_voided_logged': True, 'rerun_complete': False, 'covers_all': True}, False, 'GATE_MISSING')]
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
