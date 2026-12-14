#!/usr/bin/env python3
"""2928 门关台账值班清单完整性校验：节点/动作/归档字段/FAIL分支齐、formal_pass=0。
只清单不回测、不读新数据、不改2923/2918判据。校验对象为同目录 report.md。"""
import datetime as dt
import os
import sys

# 年度判定节点（转录2923台账日历，不新设、不改值）
NODES = [
    ("2027-12-31", "中期判定", [f"D27-{i}" for i in range(1, 7)]),   # 6项动作
    ("2028-12-31", "年度复判", [f"D28-{i}" for i in range(1, 7)]),   # 6项动作
    ("2029-12-31", "终判",     [f"D29-{i}" for i in range(1, 8)]),   # 7项动作（多集中度）
]
WINDOW_START = "2027-01-01"       # 2026-12残月不计（引2923/2918）
EXPOSURE_MIN_DAYS = 30            # 门关空仓日中位年均下限（引2923/2918）
CONCENTRATION_MAX_SHARE = 0.50    # 2029终判最大单年占比线（引2923/2918）
SIGN_LINE_GT = 0                  # FULL/奇/偶三组累计须全>0
DEFERRAL_MAX = 1                  # 暴露不足只顺延一次
FORMAL_PASS = 0                   # 全过也只维持暂定观察、不升级

# 证据归档字段（12项，report归档表逐项对应）
ARCHIVE_FIELDS = [
    "node_id", "judge_date", "window_start_end", "data_cutoff_and_source",
    "input_files_and_sha256", "script_and_version_sha256", "seed_list_sha256",
    "frozen_params", "results_full_odd_even", "exposure_and_concentration",
    "verdict_and_branch", "operator_time_and_next_node",
]
# FAIL分支（4项：符号线/集中度/暴露不足/证据口径不一致）
FAIL_BRANCHES = ["F1", "F2", "F3", "F4"]
# 每分支必须写明的处置词
FAIL_DISPOSITIONS = ["停", "人工核", "不出信号"]


def main():
    errors = []
    # 1) 节点日期合法、严格递增、均为年末；中期2027/终判2029不漂移
    dates = []
    for d, _, _ in NODES:
        try:
            dates.append(dt.date.fromisoformat(d))
        except ValueError:
            errors.append(f"bad_date={d}")
        if not d.endswith("-12-31"):
            errors.append(f"judge_date_not_year_end={d}")
    if dates != sorted(dates) or len(set(dates)) != len(dates):
        errors.append("nodes_not_strictly_increasing")
    if [d for d, _, _ in NODES] != ["2027-12-31", "2028-12-31", "2029-12-31"]:
        errors.append("node_dates_drifted_from_2923")
    # 2) 动作计数：2027=6、2028=6、2029=7、合计19，ID无重复
    all_actions = [a for _, _, acts in NODES for a in acts]
    if [len(acts) for _, _, acts in NODES] != [6, 6, 7]:
        errors.append("action_counts_wrong")
    if len(all_actions) != 19 or len(set(all_actions)) != 19:
        errors.append("action_ids_duplicated_or_missing")
    # 3) 归档字段12项、FAIL分支4项，无重复
    if len(ARCHIVE_FIELDS) != 12 or len(set(ARCHIVE_FIELDS)) != 12:
        errors.append("archive_fields_wrong")
    if len(FAIL_BRANCHES) != 4 or len(set(FAIL_BRANCHES)) != 4:
        errors.append("fail_branches_wrong")
    # 4) 阈值只核对2923转录值，不扫描、不改判据
    if (EXPOSURE_MIN_DAYS, CONCENTRATION_MAX_SHARE, SIGN_LINE_GT, DEFERRAL_MAX) != (30, 0.50, 0, 1):
        errors.append("threshold_transcription_wrong")
    if FORMAL_PASS != 0:
        errors.append("formal_pass_not_zero")
    # 5) report.md 同目录逐项核对：节点/动作ID/归档字段/FAIL分支/处置词/P2/复跑命令
    report = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    report_checked = 0
    missing_tokens = []
    if os.path.exists(report):
        text = open(report, encoding="utf-8").read()
        report_checked = 1
        tokens = ([d for d, _, _ in NODES] + [WINDOW_START] + all_actions
                  + ARCHIVE_FIELDS + FAIL_BRANCHES + FAIL_DISPOSITIONS
                  + ["P2固定表", "不适用（只值班清单）", "formal_pass=0",
                     "只维持暂定观察", "sha256", "未核实",
                     "python research/helper/2928_门关台账值班/run.py"])
        missing_tokens = [t for t in tokens if t not in text]
        for t in missing_tokens:
            errors.append(f"report_missing={t}")
    else:
        errors.append("report_md_not_found")

    print("item=2928")
    print("topic=门关台账值班")
    print(f"judge_nodes={len(NODES)}")
    print("midterm_judge=2027-12-31")
    print("review_judge=2028-12-31")
    print("final_judge=2029-12-31")
    print(f"window_start={WINDOW_START}")
    print(f"actions_2027={len(NODES[0][2])}")
    print(f"actions_2028={len(NODES[1][2])}")
    print(f"actions_2029={len(NODES[2][2])}")
    print(f"actions_total={len(all_actions)}")
    print(f"archive_fields={len(ARCHIVE_FIELDS)}")
    print(f"fail_branches={len(FAIL_BRANCHES)}")
    print(f"exposure_min_days={EXPOSURE_MIN_DAYS}")
    print(f"concentration_max_share={CONCENTRATION_MAX_SHARE}")
    print(f"sign_line_gt={SIGN_LINE_GT}")
    print(f"deferral_max={DEFERRAL_MAX}")
    print(f"report_checked={report_checked}")
    print(f"missing_tokens={len(missing_tokens)}")
    print("backtest=0")
    print(f"formal_pass={FORMAL_PASS}")
    print(f"errors={len(errors)}")
    for e in errors:
        print(f"error={e}")
    print("status=" + ("ok" if not errors else "FAIL"))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
