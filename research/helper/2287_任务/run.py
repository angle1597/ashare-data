#!/usr/bin/env python3
"""2287 复核人轮换判据 (SYNTHETIC, 只判据不下单).

规则: 同一复核人全程完成全部复核步骤, 或复核人更换后由接替者完整重跑
全部步骤, 才 ENABLE_GATE_PASS (判据层). 更换未重核/只接部分/复核人缺失/
同缺一律作废 fail-closed NO_GO+STOP 并列原因. 正式过线 0.
"""
REQUIRED = ["scope", "data", "code", "result", "signoff"]


def _clean(v):
    return v.strip() if isinstance(v, str) else ""


def evaluate(required, stints):
    """stints: [{reviewer, steps:[...]}, ...] 按时间顺序的复核人任期段."""
    reasons = []
    req = [_clean(s) for s in (required or [])]
    if not req or any(not s for s in req):
        return "NO_GO+STOP", ["missing:required_steps"]
    req_set = set(req)
    if not stints:
        return "NO_GO+STOP", ["missing:reviewer"]
    # 任一段复核人缺失/空/纯空白/None -> 记录不可证明, 作废 (含双方同缺)
    if any(not _clean(s.get("reviewer")) for s in stints):
        return "NO_GO+STOP", ["missing:reviewer"]
    reviewers = [_clean(s.get("reviewer")) for s in stints]
    if len(set(reviewers)) == 1:
        # 同一复核人全程 (可分段), 并集须覆盖全部步骤
        done = set()
        for s in stints:
            done |= {_clean(x) for x in (s.get("steps") or [])}
        missing = sorted(req_set - done)
        if missing:
            return "NO_GO+STOP", ["incomplete_steps:" + ",".join(missing)]
        return "ENABLE_GATE_PASS", ["same_reviewer_full"]
    # 发生更换: 末尾连续同一接替者的步骤须单独完整覆盖全部 (完整重跑),
    # 与前任步骤拼凑的并集不算数.
    last = reviewers[-1]
    trailing_done = set()
    for s in reversed(stints):
        if _clean(s.get("reviewer")) != last:
            break
        trailing_done |= {_clean(x) for x in (s.get("steps") or [])}
    missing = sorted(req_set - trailing_done)
    if missing:
        reasons.append("successor_not_full_rerun")
        reasons.append("missing_steps:" + ",".join(missing))
    if reasons:
        return "NO_GO+STOP", reasons
    return "ENABLE_GATE_PASS", ["successor_full_rerun"]


def stint(reviewer, steps):
    return {"reviewer": reviewer, "steps": list(steps)}


CASES = [
    ("same_reviewer_full", REQUIRED,
     [stint("A", REQUIRED)], "ENABLE_GATE_PASS"),
    ("same_reviewer_split_segments", REQUIRED,
     [stint("A", REQUIRED[:2]), stint("A", REQUIRED[2:])], "ENABLE_GATE_PASS"),
    ("change_successor_full_rerun", REQUIRED,
     [stint("A", REQUIRED[:3]), stint("B", REQUIRED)], "ENABLE_GATE_PASS"),
    ("change_successor_partial_only_rest", REQUIRED,
     [stint("A", REQUIRED[:3]), stint("B", REQUIRED[3:])], "NO_GO+STOP"),
    ("change_successor_no_rerun", REQUIRED,
     [stint("A", REQUIRED), stint("B", [])], "NO_GO+STOP"),
    ("change_successor_missing_one_step", REQUIRED,
     [stint("A", REQUIRED[:2]), stint("B", REQUIRED[:-1])], "NO_GO+STOP"),
    ("reviewer_missing_blank", REQUIRED,
     [stint("  ", REQUIRED)], "NO_GO+STOP"),
    ("reviewer_missing_no_history", REQUIRED,
     [], "NO_GO+STOP"),
    ("both_reviewers_missing_same_gap", REQUIRED,
     [stint(None, REQUIRED[:3]), stint("", REQUIRED[3:])], "NO_GO+STOP"),
    ("same_reviewer_incomplete", REQUIRED,
     [stint("A", REQUIRED[:-1])], "NO_GO+STOP"),
    ("double_change_final_full_rerun", REQUIRED,
     [stint("A", REQUIRED[:2]), stint("B", REQUIRED[:4]),
      stint("C", REQUIRED)], "ENABLE_GATE_PASS"),
    ("double_change_final_partial", REQUIRED,
     [stint("A", REQUIRED), stint("B", REQUIRED), stint("C", ["signoff"])],
     "NO_GO+STOP"),
    ("required_steps_missing", [],
     [stint("A", REQUIRED)], "NO_GO+STOP"),
    ("successor_full_but_reviewer_missing", REQUIRED,
     [stint("A", REQUIRED[:2]), stint(None, REQUIRED)], "NO_GO+STOP"),
]


def main():
    passed = 0
    for i, (name, req, stints, expect) in enumerate(CASES, 1):
        decision, reasons = evaluate(req, stints)
        ok = decision == expect
        passed += ok
        print(f"CHECK{i} {name} decision={decision} expect={expect} "
              f"reasons={','.join(reasons)} {'PASS' if ok else 'FAIL'} SYNTHETIC")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")


if __name__ == "__main__":
    main()
