# 2309 2304时钟源漂移容差判据 SYNTHETIC 合成验证，只判据不下单
def judge(tz_frozen,clock_frozen,tol_frozen,drift,tol,refreeze_by_0830,rerun_complete):
    if not tol_frozen: return False,"TOL_UNFROZEN_NOT_LANDED_NO_GO_STOP"
    if drift is None or tol is None or drift>tol: return False,"DRIFT_EXCEEDS_TOL_NO_GO_STOP"
    if not(tz_frozen and clock_frozen and refreeze_by_0830 and rerun_complete): return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_DRIFT_WITHIN_TOL"

CASES=[('all_ok', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, True, 'ENABLED'), ('drift_eq_tol', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': 1.0, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, True, 'ENABLED'), ('tol_unfrozen_small_drift', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': False, 'drift': 0.0, 'tol': None, 'refreeze_by_0830': True, 'rerun_complete': True}, False, 'TOL_UNFROZEN'), ('drift_over', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': 1.1, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, False, 'DRIFT_EXCEEDS'), ('drift_unmeasured', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': None, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, False, 'DRIFT_EXCEEDS'), ('tz_unfrozen', {'tz_frozen': False, 'clock_frozen': True, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, False, 'GATE_MISSING'), ('clock_unfrozen', {'tz_frozen': True, 'clock_frozen': False, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': True}, False, 'GATE_MISSING'), ('refreeze_late', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0, 'refreeze_by_0830': False, 'rerun_complete': True}, False, 'GATE_MISSING'), ('rerun_incomplete', {'tz_frozen': True, 'clock_frozen': True, 'tol_frozen': True, 'drift': 0.5, 'tol': 1.0, 'refreeze_by_0830': True, 'rerun_complete': False}, False, 'GATE_MISSING'), ('all_missing', {'tz_frozen': False, 'clock_frozen': False, 'tol_frozen': False, 'drift': None, 'tol': None, 'refreeze_by_0830': False, 'rerun_complete': False}, False, 'TOL_UNFROZEN')]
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
