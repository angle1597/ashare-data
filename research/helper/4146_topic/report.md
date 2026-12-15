# 4146 评分板排除记录续：评分<60排除后对照组收益差（无可核实数据、差值未核实）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实积累0日；排除/保留/对照样本数均未核实；trials=0 | 2026-12-15单日续跑 | 评分板首板（仅首板进分母、非首板忽略；ST口径随板，未核实） | N/A（无入场/离场，纯排除过滤纸面记录；评分只作排除、禁用作买入信号） | N/A | N/A | N/A | N/A | N/A | N/A | 未核实（对照=同池不排除基线，数据未到位未测，diff_t=未核实） | N/A（逐日积累仍0日） | 无可核实评分板数据fail-closed，<60排除后对照组收益差未核实不造数，formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4146_topic && python3 run.py > output.txt`（只查本地板文件与4139 output，network_requests=0；数字从output.txt复制）

- 口径（4107预注册冻结）：仅首板进分母；评分严格<60排除、=60保留，阈值60不扫邻域；缺分标未核实不计排除/保留；陈旧板整行未核实；421代理评分禁用冒充真实板分。
- 漏斗：`FUNNEL board_input_candidates=0 board_2026-12-15_exists=0`；`PRIOR_4139 output_exists=1 contains_真实积累仍0日=1 contains_无可核实当日数据=1`，与4139一致。
- 门槛：`GATE_4107 required_days>=60 required_first_board_events>=500 accumulated_days=0 accumulated_events=未核实 gate_met=0`；未达门槛只积累、不出收益差结论。
- 对照差：`CONTROL_DIFF excluded_n=未核实 kept_n=未核实 control_n=未核实 excluded_ret=未核实 kept_ret=未核实 control_ret=未核实 diff_kept_minus_control=未核实 diff_t=未核实 reason=no_verifiable_board_data_fail_closed`。
- 汇总：`SUMMARY accumulated_days=0 gate_met=0 diff=未核实 network_requests=0 triggered_403_429=0 formal_pass=0`；只写本地、不推仓库、不下单、不拿旧板/代理分顶替。

formal_pass=0
