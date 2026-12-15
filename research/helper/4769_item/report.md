# 4769. 评分板首采日异常处置演练（续4764）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t值 | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（异常处置合成演练，无交易；合成异常3类+负对照3例，真实台账0行） | 合成演练日2026-12-16，首采窗09:00-09:25未到（截至04:30真实台账0行） | 主板、含退市、点时isST缺失fail-closed（沿用统一标准，本项未测） | 未测（异常日选股FAIL_CLOSED作废paper-empty，不产生入场信号） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 合成三类异常9/9检查PASS：榜单打不开/字段改版/采集超时均整日拒绝、可用行0、排除名单空、选股FAIL_CLOSED paper-empty不滚动替补不拿昨日榜顶替，评分只作排除不作买信号，formal_pass=0（4769_item） |

可复跑命令：python research/helper/4769_item/run.py

数字取自同目录 output.txt（全部合成，已逐项标 SYNTHETIC，非真实采集/非真实选股）；真实台账截至2026-12-16 04:30为0行、首采窗09:00未到、真实评分板未打开、真实选股未做（未核实），榜单覆盖范围未核实。数据缺则 HOLD 不造数。五线未测，不跑代码末位奇偶分半，不报过线候选，只写文件不打扰。trial_count_this_run=0。

## 口径沿用（不改前序判据）

- 4756：台账7字段 collect_time/board_date/code/score/is_lt60/stale_verdict/source；0行记录 {date, rows:0, reason_code, gate_status:"inactive_fail_closed", picks_from_board:0}，reason_code 枚举 {window_not_open, board_unavailable, stale_rejected, validation_failed}；过期/缺失/0行整门 inactive，不得排除也不得放行，0行不解读为「无股票<60」。
- 4759：门 inactive 回退硬过滤并明示，不得声称通过评分门；≥60仅 PASS_GATE_NOT_BUY_SIGNAL，未上榜 UNKNOWN_NOT_LISTED，评分不作排序键/买信号（≥65买信号已证伪）。
- 4764：对账记录12字段、选股记录6字段（09:27/09:32各一份）、R1–R9任一不一致 FAIL_CLOSED、作废 paper-empty 不滚动替补不回改台账。本项只补三类首采异常的触发/记录/处置/恢复，不改上述判据；更细的异常分类记 anomaly_type，reason_code 仍落在4756枚举内。

## 三类异常（触发与恢复，合成演练冻结）

- A1 榜单打不开（anomaly_type=A1_board_unavailable，reason_code=board_unavailable）：触发=SYNTHETIC 09:02/09:10/09:20三次尝试榜单不可达、09:25截止仍无数据包（raw_rows_quarantined=0，observed_fields=[]）。恢复：榜单恢复且在09:00-09:25窗内完成一次完整新采集并通过4756验收（ACCEPT）才可启用评分门；窗后恢复不救活当日，次一交易日重新采集。
- A2 字段改版（anomaly_type=A2_schema_change，reason_code=validation_failed）：触发=SYNTHETIC 数据包字段与冻结7字段不一致，observed_fields=[collect_time, board_date, code, rating_SYNTHETIC, source]，score/is_lt60不可识别（raw_rows_quarantined=3，原始行隔离不入台账）。处置要点：不猜字段映射、不按新名临场对齐。恢复：另开预注册项冻结新字段映射后才可使用，最早次一交易日生效；异常日维持整日拒绝，不回溯重映射救活。
- A3 采集超时（anomaly_type=A3_collection_timeout，reason_code=board_unavailable）：触发=SYNTHETIC 09:24开始采集、09:25:00截止仍未完整到达（raw_rows_quarantined=1，observed_fields为冻结7字段，部分包整包丢弃）。恢复：仅当窗内一次完整新采集+验收完成才可启用，不做部分包拼接/补齐；截止后到达的数据不用于当日，次一交易日重新采集。

## 异常日台账记录格式（字段逐项，合成值标 SYNTHETIC；三类共同值，差异见上）

- 异常簿记：synthetic=SYNTHETIC / anomaly_type=A1|A2|A3（见上）/ trigger_SYNTHETIC=见上 / raw_rows_quarantined_SYNTHETIC=0|3|1 / observed_fields_SYNTHETIC=见上 / expected_ledger_fields=冻结7字段 / used_board_date=None（严禁用昨日2026-12-15榜顶替）/ recovery_condition=见上。
- 4756零行记录：date=2026-12-16 / rows=0 / reason_code=board_unavailable（A1、A3）或 validation_failed（A2）/ gate_status=inactive_fail_closed / picks_from_board=0。可用台账行数恒0：A2/A3的原始行只隔离计数，绝不写入台账。
- 4764对账12字段：recon_date=2026-12-16 / ledger_rows=0 / ledger_board_dates=[] / ledger_verdict=ZERO_ROW_FAIL_CLOSED / gate_active=False / exclusion_list=[] / exclusion_count=0 / pick_0927、pick_0932见下 / discrepancies=['anomaly:<anomaly_type>'] / recon_verdict=FAIL_CLOSED / disposition=whole_day_reject_zero_usable_rows_pick_fail_closed_void_paper_empty_no_rolling_substitute_no_yesterday_board_no_same_day_rescue_next_day_recollect。
- 4764选股6字段（09:27与09:32相同）：pick_code=None（paper-empty）/ gate_claim=FAIL_CLOSED_paper_empty / gate_inactive=True（明示）/ score_as_buy_signal=False / picks_from_board=0 / override_reason=None。

处置统一（fail-closed）：整日拒绝、可用行0、排除名单为空、选股记录标 FAIL_CLOSED 作废 paper-empty、不滚动替补下一只、不拿昨日榜顶替、不窗后救活/不猜映射、只写文件记录、按恢复条件次日（A2为新预注册生效后）重新采集。

## 合成校验结果（数字抄自 output.txt，合成非真实）

- 三类异常记录 validate_violations 均为 []：可用行0、exclusion_list=[]、exclusion_count=0、gate_active=False、ledger_board_dates=[]、used_board_date=None、09:27/09:32均 pick_code=None 且 gate_claim=FAIL_CLOSED_paper_empty、gate_inactive=True。
- 负对照3例（SYNTHETIC，禁止的救活方式必须被校验抓住）：N1拿昨日榜顶替→violations=[ledger_board_dates_not_empty, stale_board_substituted:2026-12-15]；N2滚动替补选股600000→[pick_0927_not_paper_empty:600000, pick_0927_not_marked_fail_closed]；N3用被拒数据包生成排除名单并开门→[exclusion_list_not_empty, gate_not_inactive_fail_closed]。
- 不变量检查9/9 PASS（含三类记录校验干净、可用行0、排除名单空、选股FAIL_CLOSED paper-empty、无过期榜日期、reason_code在4756枚举内、原始包隔离不入台账、负对照全抓住、score_as_buy_signal=False且picks_from_board=0）。

## 边界

- 本项是合成演练，未验证真实榜单打不开/改版/超时的实际形态（首采未到，未核实）；A3的09:25:00截止与A1三次尝试时刻为演练冻结值，非实测参数。真实异常发生时直接套用 run.py 的 anomaly_record()/validate() 记录与校验，形态不符另开新项修订，不临场改判据。
- 合成代码/字段名（rating_SYNTHETIC等）为虚构，不对应真实榜单状态。

结论一句：评分板首采日三类异常（榜单打不开/字段改版/采集超时）fail-closed记录格式合成演练9/9检查PASS——均整日拒绝、可用行0、排除名单空、选股FAIL_CLOSED作废paper-empty不滚动替补不拿昨日榜顶替，恢复须窗内完整重采ACCEPT（字段改版另需新预注册映射），评分只作排除不作买信号，真实台账0行未采集，formal_pass=0（4769_item）。
