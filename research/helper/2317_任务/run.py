# 2317 2312映射冲突消解批准判据 SYNTHETIC 合成验证，只判据不下单
def judge(submitter,approver,bijective_after,reason_logged):
    if not submitter or not approver or submitter==approver: return False,"APPROVER_CONFLICT_FAIL_CLOSED"
    if not(bijective_after and reason_logged): return False,"STILL_CONFLICT_OR_UNLOGGED_FAIL_CLOSED"
    return True,"ENABLED_CONFLICT_RESOLVED"

CASES=[('all_ok', {'submitter': 'A', 'approver': 'B', 'bijective_after': True, 'reason_logged': True}, True, 'ENABLED'), ('approver_is_submitter', {'submitter': 'A', 'approver': 'A', 'bijective_after': True, 'reason_logged': True}, False, 'APPROVER_CONFLICT'), ('approver_missing', {'submitter': 'A', 'approver': '', 'bijective_after': True, 'reason_logged': True}, False, 'APPROVER_CONFLICT'), ('still_conflict', {'submitter': 'A', 'approver': 'B', 'bijective_after': False, 'reason_logged': True}, False, 'STILL_CONFLICT'), ('reason_unlogged', {'submitter': 'A', 'approver': 'B', 'bijective_after': True, 'reason_logged': False}, False, 'STILL_CONFLICT')]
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
