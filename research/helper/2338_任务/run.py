# 2338 2333差异清单冻结判据 SYNTHETIC 合成验证，只判据不下单
BASE={"list_prefrozen":True, "list_complete":True, "hash_recorded":True, "no_untraced_change":True, "review_full_coverage":True, "evidence_complete":True}
def judge(kw):
    if kw.get("list_prefrozen") is not True: return False,"LIST_NOT_PREFROZEN_NO_GO_STOP"
    if kw.get("list_complete") is not True: return False,"LIST_INCOMPLETE_NO_GO_STOP"
    if kw.get("hash_recorded") is not True: return False,"NO_HASH_NO_GO_STOP"
    if kw.get("no_untraced_change") is not True: return False,"UNTRACED_CHANGE_NO_GO_STOP"
    if kw.get("review_full_coverage") is not True: return False,"REVIEW_INCOMPLETE_NO_GO_STOP"
    if kw.get("evidence_complete") is not True: return False,"UNVERIFIED_NO_GO_STOP"
    return True,"ENABLED"
CASES=[('all_ok', {}, True, 'ENABLED'), ('all_ok_repeat', {}, True, 'ENABLED'), ('list_prefrozen_bad', {'list_prefrozen': False}, False, 'LIST_NOT_PREFROZEN'), ('list_complete_bad', {'list_complete': False}, False, 'LIST_INCOMPLETE'), ('hash_recorded_bad', {'hash_recorded': False}, False, 'NO_HASH'), ('no_untraced_change_bad', {'no_untraced_change': False}, False, 'UNTRACED_CHANGE'), ('review_full_coverage_bad', {'review_full_coverage': False}, False, 'REVIEW_INCOMPLETE'), ('evidence_complete_bad', {'evidence_complete': False}, False, 'UNVERIFIED'), ('combo0_list_prefrozen', {'list_prefrozen': False, 'list_complete': False}, False, 'LIST_NOT_PREFROZEN'), ('combo1_list_complete', {'list_complete': False, 'hash_recorded': False}, False, 'LIST_INCOMPLETE'), ('combo2_hash_recorded', {'hash_recorded': False, 'no_untraced_change': False}, False, 'NO_HASH'), ('combo3_no_untraced_change', {'no_untraced_change': False, 'review_full_coverage': False}, False, 'UNTRACED_CHANGE'), ('combo4_review_full_coverage', {'review_full_coverage': False, 'evidence_complete': False}, False, 'REVIEW_INCOMPLETE')]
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
