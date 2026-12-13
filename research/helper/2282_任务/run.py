"""2282: 2277新证据独立性复核人判据（合成用例，非回测，只判据不下单）。

规则：
- 复核人须 != 淘汰判定人，且 != 证据提交人（身份归一化后比较：去空白、大小写不敏感）。
- 任一身份冲突，或任一关键身份未核实（空/未验证标记）=> 入队作废，维持 fail-closed
  （即保持淘汰/不入队状态，不因冲突复核而放行）。
- 重新入队须三齐：新证据（证据ID不同于淘汰时证据集）+ 新时戳（严格晚于淘汰时戳）
  + 独立复核（复核人独立、身份已核实、且复核结论为通过）。缺一不可。
- 重新入队仅指回到待判队列，不等于过线、不等于下单；正式过线计数恒为0（本项不判定策略）。
全部用例为合成（synthetic），不读真实数据、不联网、不下单。trials=1（单一判据，零扫描）。
"""

def norm(x):
    return str(x).strip().lower() if x is not None else ""

def decide(case):
    """返回 (status, reason)。status: VOID_FAIL_CLOSED / NO_REQUEUE / REQUEUE_ALLOWED。"""
    judge = norm(case.get("judge"))          # 淘汰判定人
    submitter = norm(case.get("submitter"))  # 证据提交人
    reviewer = norm(case.get("reviewer"))    # 复核人
    verified = case.get("identity_verified") is True
    # 1) 身份未核实：任一关键身份为空或未验证 => 作废 fail-closed
    if not judge or not submitter or not reviewer or not verified:
        return "VOID_FAIL_CLOSED", "identity_unverified"
    # 2) 独立性冲突：复核人=淘汰判定人 或 复核人=证据提交人 => 作废 fail-closed
    if reviewer == judge:
        return "VOID_FAIL_CLOSED", "reviewer_equals_judge"
    if reviewer == submitter:
        return "VOID_FAIL_CLOSED", "reviewer_equals_submitter"
    # 3) 三齐才可重新入队
    old_ids = set(case.get("old_evidence_ids") or [])
    new_id = case.get("new_evidence_id")
    has_new_evidence = bool(new_id) and new_id not in old_ids
    ts_new = case.get("evidence_ts")
    ts_elim = case.get("elimination_ts")
    has_new_ts = ts_new is not None and ts_elim is not None and ts_new > ts_elim
    independent_review_pass = case.get("review_pass") is True  # 独立性已由上面保证
    if has_new_evidence and has_new_ts and independent_review_pass:
        return "REQUEUE_ALLOWED", "new_evidence+new_ts+independent_review"
    missing = []
    if not has_new_evidence:
        missing.append("new_evidence")
    if not has_new_ts:
        missing.append("new_ts")
    if not independent_review_pass:
        missing.append("independent_review_pass")
    return "NO_REQUEUE", "missing:" + "+".join(missing)

BASE = dict(judge="judge_A", submitter="submitter_B", reviewer="reviewer_C",
            identity_verified=True, old_evidence_ids=["ev_old_1"],
            new_evidence_id="ev_new_2", evidence_ts=200, elimination_ts=100,
            review_pass=True)

CASES = [
    # (name, overrides, expected_status)
    ("reviewer_equals_judge", dict(reviewer="judge_A"), "VOID_FAIL_CLOSED"),
    ("reviewer_equals_submitter", dict(reviewer="submitter_B"), "VOID_FAIL_CLOSED"),
    ("reviewer_alias_of_judge_case_space", dict(reviewer="  JUDGE_a "), "VOID_FAIL_CLOSED"),
    ("identity_unverified_flag", dict(identity_verified=False), "VOID_FAIL_CLOSED"),
    ("reviewer_identity_missing", dict(reviewer=""), "VOID_FAIL_CLOSED"),
    ("judge_identity_missing", dict(judge=None), "VOID_FAIL_CLOSED"),
    ("no_new_evidence_same_id", dict(new_evidence_id="ev_old_1"), "NO_REQUEUE"),
    ("no_new_evidence_none", dict(new_evidence_id=None), "NO_REQUEUE"),
    ("ts_not_new_equal", dict(evidence_ts=100), "NO_REQUEUE"),
    ("ts_not_new_earlier", dict(evidence_ts=99), "NO_REQUEUE"),
    ("review_not_pass", dict(review_pass=False), "NO_REQUEUE"),
    ("all_three_independent", dict(), "REQUEUE_ALLOWED"),
]

def main():
    print("TASK2282 synthetic_cases_only=1 backtest=0 orders=0 trials=1 formal_pass=0")
    print("RULE reviewer!=judge and reviewer!=submitter; conflict_or_unverified=VOID_FAIL_CLOSED; "
          "requeue_requires=new_evidence+new_ts+independent_review")
    n_pass = 0
    counts = {"VOID_FAIL_CLOSED": 0, "NO_REQUEUE": 0, "REQUEUE_ALLOWED": 0}
    for i, (name, over, expected) in enumerate(CASES, 1):
        case = dict(BASE); case.update(over)
        status, reason = decide(case)
        ok = status == expected
        n_pass += ok
        counts[status] += 1
        print(f"CHECK2282 {i:02d} {name} status={status} reason={reason} expected={expected} ok={int(ok)}")
    # 冲突处置不变式：所有冲突/未核实样本不得出现 REQUEUE_ALLOWED（fail-closed）
    conflict_ok = all(decide({**BASE, **over})[0] == "VOID_FAIL_CLOSED"
                      for name, over, exp in CASES if exp == "VOID_FAIL_CLOSED")
    print(f"INVARIANT2282 conflict_or_unverified_never_requeues={int(conflict_ok)}")
    print(f"SUM2282 checks={len(CASES)} passed={n_pass} failed={len(CASES)-n_pass} "
          f"void_fail_closed={counts['VOID_FAIL_CLOSED']} no_requeue={counts['NO_REQUEUE']} "
          f"requeue_allowed={counts['REQUEUE_ALLOWED']} formal_pass=0 orders=0")
    assert n_pass == len(CASES) and conflict_ok, "2282 checks failed"

if __name__ == "__main__":
    main()
