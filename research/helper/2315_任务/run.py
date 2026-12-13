# 2315 2310撤回通知证据判据 SYNTHETIC 合成验证，只判据不下单
def judge(withdrawal_claimed,notice_ts,notice_recipient,decl_on_time,three_party_sep,identity_ok):
    if withdrawal_claimed and notice_ts and notice_recipient: return False,"WITHDRAWN_VOID_NO_GO_STOP"
    if withdrawal_claimed: return False,"WITHDRAWAL_UNVERIFIED_NO_GO_STOP"
    if not(decl_on_time and three_party_sep and identity_ok): return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_NO_WITHDRAWAL"

CASES=[('no_withdrawal_ok', {'withdrawal_claimed': False, 'notice_ts': False, 'notice_recipient': False, 'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True}, True, 'ENABLED'), ('withdrawal_evidenced', {'withdrawal_claimed': True, 'notice_ts': True, 'notice_recipient': True, 'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True}, False, 'WITHDRAWN_VOID'), ('withdrawal_no_ts', {'withdrawal_claimed': True, 'notice_ts': False, 'notice_recipient': True, 'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True}, False, 'WITHDRAWAL_UNVERIFIED'), ('withdrawal_no_recipient', {'withdrawal_claimed': True, 'notice_ts': True, 'notice_recipient': False, 'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True}, False, 'WITHDRAWAL_UNVERIFIED'), ('decl_late', {'withdrawal_claimed': False, 'notice_ts': False, 'notice_recipient': False, 'decl_on_time': False, 'three_party_sep': True, 'identity_ok': True}, False, 'GATE_MISSING'), ('identity_fail', {'withdrawal_claimed': False, 'notice_ts': False, 'notice_recipient': False, 'decl_on_time': True, 'three_party_sep': True, 'identity_ok': False}, False, 'GATE_MISSING')]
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
