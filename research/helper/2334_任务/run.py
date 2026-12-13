# 2334 2329哈希复算独立性判据 SYNTHETIC 合成验证，只判据不下单
BASE={"recomputer":"person_B","freezer":"person_A","recompute_path_independent":True,"algo_prefrozen":True,"hash_match":True,"before_decision":True,"evidence_complete":True}
def judge(kw):
    if not kw.get("evidence_complete"): return False,"UNVERIFIED_NOT_LANDED_NO_GO_STOP"
    if not kw.get("recomputer") or kw["recomputer"]==kw.get("freezer"): return False,"SAME_SOURCE_NOT_LANDED_NO_GO_STOP"
    if not kw.get("recompute_path_independent"): return False,"PATH_NOT_INDEPENDENT_NO_GO_STOP"
    if not kw.get("algo_prefrozen"): return False,"ALGO_NOT_PREFROZEN_NO_GO_STOP"
    if not kw.get("hash_match"): return False,"HASH_MISMATCH_NO_GO_STOP"
    if not kw.get("before_decision"): return False,"AFTER_DECISION_NO_GO_STOP"
    return True,"ENABLED"
CASES=[('all_ok', {}, True, 'ENABLED'), ('all_ok_repeat', {}, True, 'ENABLED'), ('same_person', {'recomputer': 'person_A'}, False, 'SAME_SOURCE'), ('missing_recomputer', {'recomputer': ''}, False, 'SAME_SOURCE'), ('path_not_independent', {'recompute_path_independent': False}, False, 'PATH_NOT_INDEPENDENT'), ('algo_not_prefrozen', {'algo_prefrozen': False}, False, 'ALGO_NOT_PREFROZEN'), ('hash_mismatch', {'hash_match': False}, False, 'HASH_MISMATCH'), ('after_decision', {'before_decision': False}, False, 'AFTER_DECISION'), ('unverified', {'evidence_complete': False}, False, 'UNVERIFIED'), ('same_person_hash_match', {'recomputer': 'person_A', 'hash_match': True}, False, 'SAME_SOURCE'), ('unverified_and_same', {'evidence_complete': False, 'recomputer': 'person_A'}, False, 'UNVERIFIED'), ('path_and_algo_bad', {'recompute_path_independent': False, 'algo_prefrozen': False}, False, 'PATH_NOT_INDEPENDENT'), ('mismatch_after', {'hash_match': False, 'before_decision': False}, False, 'HASH_MISMATCH')]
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
