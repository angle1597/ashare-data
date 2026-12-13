# 2314 2309漂移测量来源独立性判据 SYNTHETIC 合成验证，只判据不下单
def judge(source_independent,recomputable,tol_frozen,drift,tol):
    if not source_independent: return False,"SELF_MEASURED_NOT_LANDED_NO_GO_STOP"
    if not tol_frozen: return False,"TOL_UNFROZEN_NOT_LANDED_NO_GO_STOP"
    if not recomputable or drift is None or tol is None or drift>tol: return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_INDEPENDENT_MEASUREMENT"

CASES=[('all_ok', {'source_independent': True, 'recomputable': True, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0}, True, 'ENABLED'), ('self_measured', {'source_independent': False, 'recomputable': True, 'tol_frozen': True, 'drift': 0.0, 'tol': 1.0}, False, 'SELF_MEASURED'), ('tol_unfrozen', {'source_independent': True, 'recomputable': True, 'tol_frozen': False, 'drift': 0.5, 'tol': None}, False, 'TOL_UNFROZEN'), ('not_recomputable', {'source_independent': True, 'recomputable': False, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0}, False, 'GATE_MISSING'), ('drift_over', {'source_independent': True, 'recomputable': True, 'tol_frozen': True, 'drift': 2.0, 'tol': 1.0}, False, 'GATE_MISSING'), ('drift_missing', {'source_independent': True, 'recomputable': True, 'tol_frozen': True, 'drift': None, 'tol': 1.0}, False, 'GATE_MISSING')]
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
