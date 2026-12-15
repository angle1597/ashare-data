# 4774. 评分板首采日时间线检查表（续4769）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t值 | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（时间线合成演练，无交易；合成场景5例+负对照3例，真实台账0行） | 合成演练日2026-12-16，首采窗09:00-09:25未到（截至04:37真实台账0行） | 主板、含退市、点时isST缺失fail-closed（沿用统一标准，本项未测） | 未测（09:27/09:32只演练衔接时点与fail-closed动作，不产生入场信号） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 合成五场景10/10检查PASS：准时完成RECON_OK且评分只作<60排除，09:25未完成/榜单过期/09:27前台账未落盘/09:32复核不一致均FAIL_CLOSED作废paper-empty不滚动替补不迟到救活，评分只作排除不作买信号，formal_pass=0（4774_item） |

可复跑命令：python research/helper/4774_item/run.py

数字取自同目录 output.txt（全部合成，已逐项标 SYNTHETIC，非真实采集/非真实选股）；真实台账本地盘点（范围：~/workspace/goals/goal-4/hidden_files 深度≤3、文件名含 ledger 且含 score/board）文件数=0、行数=0，首采窗09:00未到、真实评分板未打开、真实选股未做（未核实），榜单覆盖范围未核实。数据缺则 HOLD 不造数。五线未测，不跑代码末位奇偶分半，不报过线候选，只写文件不打扰。trial_count_this_run=0。

## 口径沿用（不改前序判据）

- 4756：台账7字段 collect_time/board_date/code/score/is_lt60/stale_verdict/source；0行/过期/缺失整门 inactive_fail_closed，reason_code 枚举 {window_not_open, board_unavailable, stale_rejected, validation_failed}；0行不解读为「无股票<60」。
- 4759：<60排除、≥60仅 PASS_GATE_NOT_BUY_SIGNAL、未上榜 UNKNOWN_NOT_LISTED、门 inactive 回退硬过滤并明示不得称通过评分门；评分不作排序键/买信号（≥65买信号已证伪）。
- 4764：对账12字段、选股6字段（09:27/09:32各一份）、R1–R9任一不一致 FAIL_CLOSED、作废 paper-empty 不滚动替补不回改台账。
- 4769：三类异常（榜单打不开/字段改版/采集超时）整日拒绝、可用行0、排除名单空、不拿昨日榜顶替、不窗后救活。本项只把上述判据钉到时间线四节点，不改判据。

## 时间线检查表（四节点，合成演练冻结）

- T1 09:00:00 开采：须开始采集、预期 board_date=当日；窗内未启动→门 inactive_fail_closed，reason_code 落4756枚举。
- T2 09:25:00 截止：须数据包完整到达+4756验收 ACCEPT+台账落盘；未完成/迟到/过期/验收不过→整日拒绝、门 inactive、exclusion_list=[]、不用部分包、不拿昨日榜顶替、迟到数据不救活当日（4769 A3）。
- T3 09:27:00 选股衔接：须台账已落盘（落盘时刻<09:27）且选股记录明示门状态；台账未落盘→不得凭内存中 ACCEPT 声称过门、不等待，FAIL_CLOSED paper-empty；09:27后落盘不回溯救活09:27记录。
- T4 09:32:00 复核衔接：按4764 R1–R9对账台账 vs 09:27 vs 09:32 记录；任一不一致→FAIL_CLOSED、作废 paper-empty、不滚动替补下一只、不回改台账、只写文件、次日重新采集。

## 合成五场景结果（数字抄自 output.txt，合成非真实）

- S0 准时完成：SYNTHETIC 09:12完成、board_date=2026-12-16、validation=ACCEPT、台账09:13落盘；gate_active=True、exclusion_list=['000001']、exclusion_count=1；09:27与09:32均选600000、gate_claim=PASS_GATE_NOT_BUY_SIGNAL；discrepancies=[]、recon_verdict=RECON_OK。
- S1 09:25未完成：SYNTHETIC 09:25截止未完整、09:26才完成（reason_code=board_unavailable）；gate_active=False、exclusion_list=[]；discrepancies=['T2_not_complete_by_0925']、recon_verdict=FAIL_CLOSED，09:27/09:32均 pick_code=None、gate_claim=FAIL_CLOSED_paper_empty、gate_inactive=True，迟到包不救活当日。
- S2 榜单日期过期：SYNTHETIC 09:10准时到达但 board_date=2026-12-15、validation=REJECT_WHOLE_DAY（reason_code=stale_rejected）；gate_active=False、exclusion_list=[]（过期榜不得排除也不得放行）；discrepancies=['T2_stale_board_date:2026-12-15', 'T2_validation_not_accept:REJECT_WHOLE_DAY']、recon_verdict=FAIL_CLOSED，选股作废 paper-empty。
- S3 09:27前台账未落盘：SYNTHETIC 09:12内存 ACCEPT 但台账09:28才落盘（reason_code=validation_failed）；gate_active=False、exclusion_list=[]；discrepancies=['T3_ledger_not_persisted_before_0927']、recon_verdict=FAIL_CLOSED，09:27不得声称过门、迟落盘不回溯救活。
- S4 09:32复核不一致：SYNTHETIC 准时 ACCEPT+09:13落盘、gate_active=True、exclusion_list=['000001']，但09:27选600000、09:32改选000002且无 override_reason（4764 R8）；discrepancies=['R8_0932_pick_changed_without_override_reason']、recon_verdict=FAIL_CLOSED，两份选股均作废 paper-empty、不滚动替补。
- 负对照3例（SYNTHETIC，禁止的救活方式必须被校验抓住）：N1用09:26迟到包开门→violations=['gate_active_on_late_payload']；N2门 inactive 时声称过门选600000→['pick_0927_not_paper_empty:600000', 'pick_0927_not_marked_fail_closed']；N3作废后滚动替补600001→['pick_0932_not_paper_empty:600001', 'pick_0932_not_marked_fail_closed']。
- 不变量检查10/10 PASS（含S0 RECON_OK、S1–S4 各节点 FAIL_CLOSED、作废记录全标 FAIL_CLOSED_paper_empty、五场景 validate_violations=[]、负对照全抓住、score_as_buy_signal=False 且 picks_from_board=0、真实台账本地盘点0文件0行）。

## 边界

- 本项是合成演练，未验证真实09:00开采/09:25截止/09:27与09:32衔接的实际时序与数据到达（首采未到，未核实）；各场景时刻为演练冻结值，非实测参数。真实首采日直接套用 run.py 的 TIMELINE/evaluate()/validate() 逐节点核对，形态不符另开新项修订，不临场改判据。
- 真实台账盘点范围限本地 goal hidden_files 深度≤3 的 ledger+(score|board) 文件名；范围外是否存在台账未核实，不以0行解读为「无股票<60」。
- 合成代码/分数为虚构，不对应真实股票状态。

结论一句：评分板首采日时间线四节点（09:00开采/09:25截止/09:27选股/09:32复核）fail-closed检查表合成演练10/10检查PASS——准时完成RECON_OK且评分只作<60排除，09:25未完成/榜单过期/09:27前台账未落盘/09:32复核不一致均FAIL_CLOSED作废paper-empty不滚动替补不迟到救活不回改台账，评分只作排除不作买信号，真实台账本地盘点0行未采集，formal_pass=0（4774_item）。
