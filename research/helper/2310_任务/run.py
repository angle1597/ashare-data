# 2310 2305声明撤回判据 SYNTHETIC 合成验证，只判据不下单
def judge(decl_on_time,three_party_sep,identity_ok,withdrawn,corrected,redeclared_and_reverified):
    if withdrawn: return False,"WITHDRAWN_VOID_NO_GO_STOP"
    if corrected and not redeclared_and_reverified: return False,"CORRECTED_NOT_REDECLARED_NO_GO_STOP"
    if not(decl_on_time and three_party_sep and identity_ok): return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_DECLARATION_STANDING"

CASES=[('all_ok', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': False, 'corrected': False, 'redeclared_and_reverified': False}, True, 'ENABLED'), ('corrected_redeclared', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': False, 'corrected': True, 'redeclared_and_reverified': True}, True, 'ENABLED'), ('withdrawn_all_else_ok', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': True, 'corrected': False, 'redeclared_and_reverified': False}, False, 'WITHDRAWN_VOID'), ('withdrawn_and_corrected', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': True, 'corrected': True, 'redeclared_and_reverified': True}, False, 'WITHDRAWN_VOID'), ('corrected_not_redeclared', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': False, 'corrected': True, 'redeclared_and_reverified': False}, False, 'CORRECTED_NOT'), ('decl_late', {'decl_on_time': False, 'three_party_sep': True, 'identity_ok': True, 'withdrawn': False, 'corrected': False, 'redeclared_and_reverified': False}, False, 'GATE_MISSING'), ('not_separated', {'decl_on_time': True, 'three_party_sep': False, 'identity_ok': True, 'withdrawn': False, 'corrected': False, 'redeclared_and_reverified': False}, False, 'GATE_MISSING'), ('identity_fail', {'decl_on_time': True, 'three_party_sep': True, 'identity_ok': False, 'withdrawn': False, 'corrected': False, 'redeclared_and_reverified': False}, False, 'GATE_MISSING'), ('all_missing', {'decl_on_time': False, 'three_party_sep': False, 'identity_ok': False, 'withdrawn': False, 'corrected': False, 'redeclared_and_reverified': False}, False, 'GATE_MISSING')]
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
