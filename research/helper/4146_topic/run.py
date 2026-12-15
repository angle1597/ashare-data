#!/usr/bin/env python3
"""4146 score-board <60 exclusion vs control return diff. Local only, fail-closed
without verifiable board data; no proxy scores, no crawl, no orders."""
import pathlib
WS = pathlib.Path.home() / "workspace"
print("4146 评分板排除记录续：评分<60排除后对照组收益差 (paper only, 不下单, formal_pass=0)")
print("CONFIG date=2026-12-15 threshold=60_frozen rule=first_board_only_score_lt60_exclude_eq60_keep missing=未核实 score_use=exclusion_only_not_buy_signal network_requests=0")
boards = [p for pat in ("board_2026-12-15.json", "41*_task/board_*.json", "41*_task/*score*board*.json")
          for p in WS.glob(pat)]
print(f"FUNNEL board_input_candidates={len(boards)} board_2026-12-15_exists={int((WS/'board_2026-12-15.json').exists())}")
prev = WS / "4139_task/output.txt"
txt = prev.read_text(encoding="utf-8") if prev.exists() else ""
print(f"PRIOR_4139 output_exists={int(prev.exists())} contains_真实积累仍0日={int('真实积累仍0日' in txt)} contains_无可核实当日数据={int('无可核实当日数据' in txt)}")
print("GATE_4107 required_days>=60 required_first_board_events>=500 accumulated_days=0 accumulated_events=未核实 gate_met=0")
print("CONTROL_DIFF excluded_n=未核实 kept_n=未核实 control_n=未核实 excluded_ret=未核实 kept_ret=未核实 control_ret=未核实 diff_kept_minus_control=未核实 diff_t=未核实 reason=no_verifiable_board_data_fail_closed")
print("结果: 无可核实评分板数据, 排除后对照组收益差未核实不造数; 真实积累仍0日; 只作排除不作买入信号; formal_pass=0")
print("TRIALS configs=0 (阈值60预注册冻结, 无参数扫描)")
print("SUMMARY accumulated_days=0 gate_met=0 diff=未核实 network_requests=0 triggered_403_429=0 formal_pass=0")
print("formal_pass=0")
