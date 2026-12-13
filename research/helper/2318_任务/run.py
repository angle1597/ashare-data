# 2318 2313新复核结论复核人判据 SYNTHETIC 合成验证，只判据不下单
def judge(old_reviewer,new_reviewer,freezer,recorder,before_judgment,reason_and_prefrozen):
    if not new_reviewer or new_reviewer==old_reviewer: return False,"SAME_REVIEWER_NO_GO_STOP"
    if new_reviewer in (freezer,recorder): return False,"REVIEWER_CONFLICT_NO_GO_STOP"
    if not(before_judgment and reason_and_prefrozen): return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_NEW_INDEPENDENT_REVIEW"

CASES=[('all_ok', {'old_reviewer': 'R1', 'new_reviewer': 'R2', 'freezer': 'F', 'recorder': 'L', 'before_judgment': True, 'reason_and_prefrozen': True}, True, 'ENABLED'), ('same_reviewer', {'old_reviewer': 'R1', 'new_reviewer': 'R1', 'freezer': 'F', 'recorder': 'L', 'before_judgment': True, 'reason_and_prefrozen': True}, False, 'SAME_REVIEWER'), ('new_is_freezer', {'old_reviewer': 'R1', 'new_reviewer': 'F', 'freezer': 'F', 'recorder': 'L', 'before_judgment': True, 'reason_and_prefrozen': True}, False, 'REVIEWER_CONFLICT'), ('new_is_recorder', {'old_reviewer': 'R1', 'new_reviewer': 'L', 'freezer': 'F', 'recorder': 'L', 'before_judgment': True, 'reason_and_prefrozen': True}, False, 'REVIEWER_CONFLICT'), ('late_conclusion', {'old_reviewer': 'R1', 'new_reviewer': 'R2', 'freezer': 'F', 'recorder': 'L', 'before_judgment': False, 'reason_and_prefrozen': True}, False, 'GATE_MISSING'), ('reason_missing', {'old_reviewer': 'R1', 'new_reviewer': 'R2', 'freezer': 'F', 'recorder': 'L', 'before_judgment': True, 'reason_and_prefrozen': False}, False, 'GATE_MISSING')]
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
