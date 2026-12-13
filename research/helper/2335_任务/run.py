# 2335 2330重判新证据判据 SYNTHETIC 合成验证，只判据不下单
BASE={"evidence_fresh":True, "evidence_before_decision":True, "all_gates_covered":True, "old_approval_reused":False, "per_gate_trace":True, "evidence_complete":True}
def judge(kw):
    if kw.get("evidence_fresh") is not True: return False,"STALE_EVIDENCE_REUSED_NO_GO_STOP"
    if kw.get("evidence_before_decision") is not True: return False,"AFTER_DECISION_NO_GO_STOP"
    if kw.get("all_gates_covered") is not True: return False,"GATES_NOT_COVERED_NO_GO_STOP"
    if kw.get("old_approval_reused") is not False: return False,"OLD_APPROVAL_REUSED_NO_GO_STOP"
    if kw.get("per_gate_trace") is not True: return False,"NO_TRACE_NO_GO_STOP"
    if kw.get("evidence_complete") is not True: return False,"UNVERIFIED_NO_GO_STOP"
    return True,"ENABLED"
CASES=[('all_ok', {}, True, 'ENABLED'), ('all_ok_repeat', {}, True, 'ENABLED'), ('evidence_fresh_bad', {'evidence_fresh': False}, False, 'STALE_EVIDENCE_REUSED'), ('evidence_before_decision_bad', {'evidence_before_decision': False}, False, 'AFTER_DECISION'), ('all_gates_covered_bad', {'all_gates_covered': False}, False, 'GATES_NOT_COVERED'), ('old_approval_reused_bad', {'old_approval_reused': True}, False, 'OLD_APPROVAL_REUSED'), ('per_gate_trace_bad', {'per_gate_trace': False}, False, 'NO_TRACE'), ('evidence_complete_bad', {'evidence_complete': False}, False, 'UNVERIFIED'), ('combo0_evidence_fresh', {'evidence_fresh': False, 'evidence_before_decision': False}, False, 'STALE_EVIDENCE_REUSED'), ('combo1_evidence_before_decision', {'evidence_before_decision': False, 'all_gates_covered': False}, False, 'AFTER_DECISION'), ('combo2_all_gates_covered', {'all_gates_covered': False, 'old_approval_reused': True}, False, 'GATES_NOT_COVERED'), ('combo3_old_approval_reused', {'old_approval_reused': True, 'per_gate_trace': False}, False, 'OLD_APPROVAL_REUSED'), ('combo4_per_gate_trace', {'per_gate_trace': False, 'evidence_complete': False}, False, 'NO_TRACE')]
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
