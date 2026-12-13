# 2336 2331枚举变更留痕判据 SYNTHETIC 合成验证，只判据不下单
BASE={"change_traced":True, "refrozen_after_change":True, "rescan_full_coverage":True, "zero_old_ref":True, "zero_unresolved":True, "evidence_complete":True}
def judge(kw):
    if kw.get("change_traced") is not True: return False,"CHANGE_NOT_TRACED_NO_GO_STOP"
    if kw.get("refrozen_after_change") is not True: return False,"NOT_REFROZEN_NO_GO_STOP"
    if kw.get("rescan_full_coverage") is not True: return False,"RESCAN_INCOMPLETE_NO_GO_STOP"
    if kw.get("zero_old_ref") is not True: return False,"OLD_REF_REMAINS_NO_GO_STOP"
    if kw.get("zero_unresolved") is not True: return False,"UNRESOLVED_REMAINS_NO_GO_STOP"
    if kw.get("evidence_complete") is not True: return False,"UNVERIFIED_NO_GO_STOP"
    return True,"ENABLED"
CASES=[('all_ok', {}, True, 'ENABLED'), ('all_ok_repeat', {}, True, 'ENABLED'), ('change_traced_bad', {'change_traced': False}, False, 'CHANGE_NOT_TRACED'), ('refrozen_after_change_bad', {'refrozen_after_change': False}, False, 'NOT_REFROZEN'), ('rescan_full_coverage_bad', {'rescan_full_coverage': False}, False, 'RESCAN_INCOMPLETE'), ('zero_old_ref_bad', {'zero_old_ref': False}, False, 'OLD_REF_REMAINS'), ('zero_unresolved_bad', {'zero_unresolved': False}, False, 'UNRESOLVED_REMAINS'), ('evidence_complete_bad', {'evidence_complete': False}, False, 'UNVERIFIED'), ('combo0_change_traced', {'change_traced': False, 'refrozen_after_change': False}, False, 'CHANGE_NOT_TRACED'), ('combo1_refrozen_after_change', {'refrozen_after_change': False, 'rescan_full_coverage': False}, False, 'NOT_REFROZEN'), ('combo2_rescan_full_coverage', {'rescan_full_coverage': False, 'zero_old_ref': False}, False, 'RESCAN_INCOMPLETE'), ('combo3_zero_old_ref', {'zero_old_ref': False, 'zero_unresolved': False}, False, 'OLD_REF_REMAINS'), ('combo4_zero_unresolved', {'zero_unresolved': False, 'evidence_complete': False}, False, 'UNRESOLVED_REMAINS')]
def main():
    passed=0
    for name,over,exp,sub in CASES:
        kw=dict(BASE); kw.update(over)
        enabled,verdict=judge(kw)
        ok=(enabled==exp and sub in verdict); passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()
