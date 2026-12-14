#!/usr/bin/env python3
"""2918 门关躲跌降级判据预注册校验（只预注册，不回测、不扫阈值）。

自包含：源数字逐字转录自 2913 report.md/output.txt，仅做算术一致性核对；
未来判据为本项写死的预注册要素，脚本只校验要素齐全与内部一致，
不读取任何新数据、不跑引擎、不产生过线判定。
"""
# --- 源数字（2913，原样转录，0.5%成本、30 seeds均值、对数点）---
SRC = {
    "gate_full_2021_2026": 0.2047,   # 全宇宙门关贡献全程
    "gate_2024": 0.1927,             # 2024单年，占94.1%
    "gate_2026": 0.1385,             # 2026（至11-30），占67.7%
    "gate_2024_2026": 0.3312,        # 两年合计，占161.8%
    "ex_2024": 0.0120,               # 剔2024残差
    "ex_2024_2026": -0.1265,         # 剔2024+2026残差（翻负）
    "pos_years_sum": 0.3449,
    "neg_years_sum": -0.1403,
    "hhi_abs": 0.2743,
    "eff_years": 3.65,
    "n_pos_years": 3,
    "n_years": 6,
    "gate_odd_full": 0.1991,
    "gate_even_full": 0.1434,
    "sample_end": "2026-11-30",
}
# 算术一致性（容差为4位小数舍入量级）
assert abs(SRC["gate_2024"] / SRC["gate_full_2021_2026"] - 0.941) < 0.001
assert abs(SRC["gate_2026"] / SRC["gate_full_2021_2026"] - 0.677) < 0.001
assert abs((SRC["gate_2024"] + SRC["gate_2026"]) - SRC["gate_2024_2026"]) < 5e-5
assert abs((SRC["gate_full_2021_2026"] - SRC["gate_2024"]) - SRC["ex_2024"]) < 5e-5
assert SRC["ex_2024_2026"] < 0 < SRC["ex_2024"]

# --- 预注册判据（写死，见 report.md；改任何一项须新编号新预注册）---
PREREG = {
    "prereg_date": "2026-12-15",
    # 未来新数据窗口：2913样本止于2026-11-30；2026-12残月不计入（已部分入面板、防污染）
    "new_window_start": "2027-01-01",
    "interim_eval_date": "2027-12-31",       # 首个完整新年，年末判符号线
    "final_eval_date": "2029-12-31",         # 三个完整新年（2027-2029），年末判集中度线
    "excluded_stub": "2026-12",
    # 冻结口径：与2909/2913同一62规则、同一门关分类、同一会计分解
    "frozen_rule": "62_single_stock_gate_unchanged",
    "cost": 0.005,
    "n_seeds": 30,
    "metric": "gate_closed_mean_log_points",  # FULL/奇ODD/偶EVEN，代码末位奇偶
    "split": "code_last_digit_odd_even",
    # 符号线：每个新年末看累计新窗口，三组须全>0；任一<=0即降级
    "sign_line_full_gt": 0.0,
    "sign_line_odd_gt": 0.0,
    "sign_line_even_gt": 0.0,
    "sign_eval": "cumulative_new_window_at_each_year_end",
    # 集中度线（终判2027-2029）：沿用2913写死定义，不新设优化阈值
    "conc_top1_share_max": 0.50,   # 单年占累计>50% = 量级靠单年（2913定义）
    "conc_ex_top1_gt": 0.0,        # 剔最大年残差<=0 = 符号靠单年（2913定义）
    # 暴露下限：历史门关空仓日中位逐年33..91（2913），年均<30日视为暴露不足
    "min_gate_days_med_per_year": 30,
    "insufficient_exposure_action": "defer_one_year_once_then_inconclusive_no_upgrade",
    # 判定动作
    "action_fail": "downgrade_gate_dodge_to_observation_only_not_pick_rationale",
    "action_pass": "maintain_provisional_observation_only_no_upgrade_formal_pass_stays_0",
    # 禁令
    "ban_tuning": 1,          # 禁调参/扫阈值救活
    "ban_change_split": 1,    # 禁换分半方式
    "ban_change_window": 1,   # 禁见数后改窗口起止/剔年
    "ban_change_gate_rule": 1,  # 改门规则=新试验，须新预注册
    "ban_seed_picking": 1,
}
# 要素齐全性校验
required = ["new_window_start", "interim_eval_date", "final_eval_date",
            "sign_line_full_gt", "sign_line_odd_gt", "sign_line_even_gt",
            "conc_top1_share_max", "conc_ex_top1_gt",
            "action_fail", "action_pass",
            "ban_tuning", "ban_change_split", "ban_change_window"]
for k in required:
    assert k in PREREG and PREREG[k] not in (None, ""), k
assert PREREG["new_window_start"] > SRC["sample_end"]  # 窗口严格在源样本之后
assert PREREG["interim_eval_date"] < PREREG["final_eval_date"]
assert PREREG["conc_top1_share_max"] == 0.50  # 与2913单年>50%定义一致，非本项扫出
assert PREREG["ban_tuning"] == PREREG["ban_change_split"] == 1

for k, v in SRC.items():
    print(f"src_{k}={v}")
for k, v in PREREG.items():
    print(f"prereg_{k}={v}")
print("backtest_run=0")
print("threshold_scan=0")
print("new_data_read=0")
print("formal_pass=0")
print("verdict=preregistered_only_gate_dodge_stays_provisional_until_2027_sign_and_2029_concentration_checks")
