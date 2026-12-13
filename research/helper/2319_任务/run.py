# 2319 2314测量工具链独立性判据 SYNTHETIC 合成验证，只判据不改代码不下单
# 核心逻辑: 测量与时钟源共用工具链时误差同源、可能互相抵消, 实测再小也不是独立证据,
# 故共用检查先于容差检查; 未核实一律 fail-closed 维持未落地 NO_GO+STOP。

def judge(meas_components, clock_components, meas_version, clock_version,
          meas_calib, clock_calib, independence_verified, reproducible,
          tolerance_prefrozen, measured, tolerance):
    # 1. 证据未齐/未核实: 组件清单、版本指纹、校准源、实测、容差任一缺失即未落地
    if (not independence_verified or not meas_components or not clock_components
            or not meas_version or not clock_version
            or not meas_calib or not clock_calib
            or measured is None or tolerance is None or tolerance <= 0):
        return False, "UNVERIFIED_NOT_LANDED_NO_GO_STOP"
    # 2. 共用关键组件 = 同源, 先于容差判定 (同源抵消下实测≤容差不构成证据)
    if set(meas_components) & set(clock_components):
        return False, "SHARED_COMPONENT_SAME_SOURCE_NO_GO_STOP"
    # 3. 版本指纹相同 = 共用同一版本谱系的关键组件, 视为同源
    if meas_version == clock_version:
        return False, "SHARED_VERSION_SAME_SOURCE_NO_GO_STOP"
    # 4. 校准源相同 = 两边锚定同一基准, 偏差同向, 视为同源
    if meas_calib == clock_calib:
        return False, "SHARED_CALIBRATION_SAME_SOURCE_NO_GO_STOP"
    # 5. 不可复算: 第三方无法用独立路径重算, 结论不可采信
    if not reproducible:
        return False, "NOT_REPRODUCIBLE_NO_GO_STOP"
    # 6. 容差须事前冻结: 事后按实测反推容差为循环论证
    if not tolerance_prefrozen:
        return False, "TOLERANCE_NOT_PREFROZEN_NO_GO_STOP"
    # 7. 独立性齐备后才看数值: 实测须 ≤ 事前冻结容差 (等于容差为通过边界)
    if measured > tolerance:
        return False, "MEASURED_EXCEEDS_TOLERANCE_NO_GO_STOP"
    return True, "ENABLED_INDEPENDENT_MEASUREMENT"


BASE = dict(meas_components=("meas_lib_a", "meas_parser_b"),
            clock_components=("clock_lib_c", "clock_sync_d"),
            meas_version="meas-v3.1-fpA", clock_version="clock-v2.4-fpC",
            meas_calib="calib_src_X", clock_calib="calib_src_Y",
            independence_verified=True, reproducible=True,
            tolerance_prefrozen=True, measured=0.3, tolerance=1.0)

def case(**over):
    kw = dict(BASE); kw.update(over); return kw

CASES = [
    ("all_ok_independent", case(), True, "ENABLED"),
    ("boundary_measured_eq_tolerance", case(measured=1.0), True, "ENABLED"),
    # 共用组件时即使实测远小于容差也同源否决: 同源误差抵消, 小实测非证据
    ("shared_component_small_measured",
     case(clock_components=("meas_lib_a", "clock_sync_d"), measured=0.01),
     False, "SHARED_COMPONENT"),
    ("shared_version", case(clock_version="meas-v3.1-fpA"), False, "SHARED_VERSION"),
    ("shared_calibration", case(clock_calib="calib_src_X"), False, "SHARED_CALIBRATION"),
    ("independence_unverified", case(independence_verified=False), False, "UNVERIFIED"),
    ("missing_measured", case(measured=None), False, "UNVERIFIED"),
    ("not_reproducible", case(reproducible=False), False, "NOT_REPRODUCIBLE"),
    ("tolerance_not_prefrozen", case(tolerance_prefrozen=False, measured=0.9),
     False, "TOLERANCE_NOT_PREFROZEN"),
    ("measured_exceeds_tolerance", case(measured=1.2), False, "MEASURED_EXCEEDS"),
]

def main():
    passed = 0
    for name, kw, exp_enabled, exp_sub in CASES:
        enabled, verdict = judge(**kw)
        ok = (enabled == exp_enabled and exp_sub in verdict)
        passed += ok
        print(f"{name} enabled={enabled} verdict={verdict} "
              f"expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed == len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")

if __name__ == "__main__":
    main()
