# 2320 2315撤回通知迟到判据 SYNTHETIC 合成验证，只判据不下单
# 撤回判定前到达且证据齐备->作废NO_GO+STOP；判定后迟到->本轮作废维持NO_GO+STOP不得追认启用；
# 无撤回且其余门齐备才启用；时戳/接收证据缺失未核实维持NO_GO+STOP。
def judge(has_withdrawal, arrival_before_judgment, timestamp_ok, receipt_ok, other_gates_ok):
    # 时戳/接收证据缺失或到达时序不明:未核实,fail-closed
    if not (timestamp_ok and receipt_ok) or arrival_before_judgment is None:
        return False, "EVIDENCE_UNVERIFIED_NO_GO_STOP"
    if has_withdrawal and arrival_before_judgment:
        return False, "WITHDRAWAL_BEFORE_JUDGMENT_VOID_NO_GO_STOP"
    if has_withdrawal and not arrival_before_judgment:
        return False, "LATE_WITHDRAWAL_THIS_ROUND_VOID_NO_GO_STOP_NO_RETROACTIVE_ENABLE"
    if not other_gates_ok:
        return False, "GATE_MISSING_NO_GO_STOP"
    return True, "ENABLED_NO_WITHDRAWAL_GATES_OK"

CASES=[
 ('no_withdrawal_all_ok', dict(has_withdrawal=False, arrival_before_judgment=True, timestamp_ok=True, receipt_ok=True, other_gates_ok=True), True, 'ENABLED'),
 ('withdrawal_before_evidence_ok', dict(has_withdrawal=True, arrival_before_judgment=True, timestamp_ok=True, receipt_ok=True, other_gates_ok=True), False, 'WITHDRAWAL_BEFORE_JUDGMENT_VOID'),
 ('withdrawal_late_no_retroactive', dict(has_withdrawal=True, arrival_before_judgment=False, timestamp_ok=True, receipt_ok=True, other_gates_ok=True), False, 'LATE_WITHDRAWAL_THIS_ROUND_VOID'),
 ('withdrawal_before_timestamp_missing', dict(has_withdrawal=True, arrival_before_judgment=True, timestamp_ok=False, receipt_ok=True, other_gates_ok=True), False, 'EVIDENCE_UNVERIFIED'),
 ('withdrawal_late_receipt_missing', dict(has_withdrawal=True, arrival_before_judgment=False, timestamp_ok=True, receipt_ok=False, other_gates_ok=True), False, 'EVIDENCE_UNVERIFIED'),
 ('timing_unknown', dict(has_withdrawal=True, arrival_before_judgment=None, timestamp_ok=True, receipt_ok=True, other_gates_ok=True), False, 'EVIDENCE_UNVERIFIED'),
 ('no_withdrawal_gates_missing', dict(has_withdrawal=False, arrival_before_judgment=True, timestamp_ok=True, receipt_ok=True, other_gates_ok=False), False, 'GATE_MISSING'),
 ('no_withdrawal_evidence_missing', dict(has_withdrawal=False, arrival_before_judgment=True, timestamp_ok=False, receipt_ok=False, other_gates_ok=True), False, 'EVIDENCE_UNVERIFIED'),
]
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
