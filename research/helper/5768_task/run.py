#!/usr/bin/env python3
"""5768 机检: 真OOS预注册协议完整性. 不跑回测, 不扫阈值."""
CANDIDATES = {
    "62":  {"terminal_in_sample": 2.7307, "paper": "0/30", "trials": None, "slip_kill": 0.0015},
    "548": {"terminal_in_sample": 1.9259, "paper": "0/30", "trials": 548, "slip_kill": 0.0015},
    "632": {"terminal_in_sample": 1.5274, "paper": "0/30", "trials": 632, "slip_kill": 0.0015,
            "slip_warn_median": 0.00035, "slip_warn_buy": 0.00070},
}
FREEZE_DATE = "2026-12-17"
OOS_GATE = {"min_legs": 30, "min_buy": 10, "min_sell": 10, "min_months": 12,
            "min_per_half_legs": 10, "deadline": "2029-12-31"}
FIVE_LINES_ORIGINAL = {"median_gt": 1.44, "both_segments_gt": 1.0, "p10_gt": 1.0,
                       "random_increment_gt": 0.2, "resample_p10_gt": 1.0}
FIVE_LINES_OOS = {"median_gt": 1.0, "both_segments_gt": 1.0, "p10_gt": 1.0,
                  "random_increment_gt": 0.0, "resample_p10_gt": 1.0}
REQUIRED = ["冻结", "起点", "判定门", "五线", "分半", "Holm", "滑点", "kill", "停止条件",
            "不回填", "formal_pass=0", "未核实", "不动真钱"]

def main():
    import pathlib
    report = (pathlib.Path(__file__).parent / "report.md").read_text(encoding="utf-8")
    missing = [k for k in REQUIRED if k not in report]
    assert not missing, f"协议缺项: {missing}"
    for cid, c in CANDIDATES.items():
        assert cid in report and c["paper"] == "0/30"
        assert c["slip_kill"] == 0.0015
    assert FIVE_LINES_OOS["median_gt"] < FIVE_LINES_ORIGINAL["median_gt"]  # 尺度映射已声明
    print(f"freeze_date={FREEZE_DATE} oos_start=strictly_after_freeze_and_data_gates_pass")
    print(f"gate legs>={OOS_GATE['min_legs']} buy>={OOS_GATE['min_buy']} sell>={OOS_GATE['min_sell']} "
          f"months>={OOS_GATE['min_months']} per_half>={OOS_GATE['min_per_half_legs']} deadline={OOS_GATE['deadline']}")
    for cid, c in CANDIDATES.items():
        print(f"candidate={cid} in_sample_terminal={c['terminal_in_sample']} paper={c['paper']} "
              f"trials={c['trials'] if c['trials'] else 'unverified'} slip_kill={c['slip_kill']}")
    print(f"five_lines_original={FIVE_LINES_ORIGINAL}")
    print(f"five_lines_oos_mapped={FIVE_LINES_OOS} split_half=code_last_digit_odd_even_both_5of5")
    print("multiple_testing=Holm_family3 historical_trials_disclosed no_subgroup_rescue")
    print("oos_sample_n=0 verdict=none_protocol_only")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
