# 4764. 评分板首采台账与选股记录对账模板预注册（续4759）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t值 | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（对账模板预注册+合成三例演练，无交易；真实台账0行） | 合成演练日2026-12-16，首采窗09:00-09:25未到、09:27/09:32真实记录未产生 | 主板、含退市、点时isST缺失fail-closed（沿用统一标准，本项未测） | 未测（只对账，不产生入场信号） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 合成三例7/7检查PASS：一致RECON_OK、选股含被排除码与门inactive未明示均FAIL_CLOSED作废paper-empty不滚动替补，评分只作排除不作买信号，formal_pass=0（4764_item） |

可复跑命令：python research/helper/4764_item/run.py

数字取自同目录 output.txt（全部合成，已标注合成非真实采集/非真实选股）；真实台账行数=0、真实评分板未打开、真实选股未做（2026-12-16 09:00-09:25首采未到，未核实），榜单覆盖范围未核实。数据缺则 HOLD 不造数。五线未测，不跑代码末位奇偶分半，不报过线候选，只写文件不打扰。trial_count_this_run=0。

## 冻结对账模板（首采前冻结，事后不得改判据救活不一致日）

- 对账记录12字段：recon_date / ledger_rows / ledger_board_dates / ledger_verdict / gate_active / exclusion_list / exclusion_count / pick_0927 / pick_0932 / discrepancies / recon_verdict / disposition。
- 选股记录（09:27与09:32各一份）6字段：pick_code（None=paper-empty）/ gate_claim / gate_inactive（布尔，门inactive时必须True明示）/ score_as_buy_signal（恒False）/ picks_from_board（恒0）/ override_reason。
- 沿用4756台账7字段与ACCEPT判据、4759门处置（<60排除/≥60仅PASS_GATE_NOT_BUY_SIGNAL/未上榜UNKNOWN_NOT_LISTED/inactive回退明示），本项只冻结三方对账，不改前序口径。

## 对账判定 R1–R9（任一不一致 → FAIL_CLOSED）

- R1：台账行数>0时 board_date 集合须恰为 {recon_date}（台账=当日）。
- R2：exclusion_list 须与台账重算的 {code: score<60} 集合完全相等，exclusion_count 随之相等。
- R3：gate_active 当且仅当 ledger_verdict=ACCEPT；门inactive时 exclusion_list 必须为空（过期/0行/缺失榜不得排除也不得放行）。
- R4：09:27与09:32的 pick_code 均不得在 exclusion_list 内。
- R5：门inactive时每份选股记录须 gate_inactive=True 明示，且 gate_claim 不得为 passed_gate/PASS_GATE_NOT_BUY_SIGNAL。
- R6：门active且选股码未上榜 → gate_claim 须为 UNKNOWN_NOT_LISTED，不得称通过评分门。
- R7：门active且选股码在榜score≥60 → gate_claim 只许 PASS_GATE_NOT_BUY_SIGNAL；score_as_buy_signal 恒False（≥65买信号已证伪）。
- R8：09:27与09:32选股码均非空且不同 → 09:32记录须带非空 override_reason，否则不一致。
- R9：picks_from_board 恒0。

不一致处置（fail-closed，冻结）：recon_verdict=FAIL_CLOSED，受影响选股作废为paper-empty、不滚动替补下一只、不回改台账救活、只写文件更正说明、次日重新采集对账；一致时 recon_verdict=RECON_OK。

## 合成三例演练（数字抄自 output.txt，合成非真实）

- 例1一致：合成台账3行（board_dates=['2026-12-16']、ACCEPT、gate_active=True），exclusion_list=['000001']、exclusion_count=1（59.9<60）；09:27与09:32均选600000（=60，claim=PASS_GATE_NOT_BUY_SIGNAL）；discrepancies=[]，recon_verdict=RECON_OK。
- 例2选股含被排除码：同台账，09:27选000001（在排除名单）、09:32 paper-empty；discrepancies=['R4_0927_pick_in_excluded:000001']，recon_verdict=FAIL_CLOSED，处置 affected_pick_void_paper_empty_no_rolling_substitute_no_ledger_retro_edit_file_only_correction_next_day_recollect。
- 例3门inactive未明示：合成台账0行（ZERO_ROW_FAIL_CLOSED、gate_active=False、exclusion_list=[]、exclusion_count=0）；09:27选600000但 gate_inactive=False 且 claim=passed_gate，09:32同码已明示 gate_inactive=True；discrepancies=['R5_0927_gate_inactive_not_explicit', 'R5_0927_claims_gate_passed_while_inactive']，recon_verdict=FAIL_CLOSED（09:32记录本身无不一致项，但整日对账仍FAIL_CLOSED）。
- 不变量检查7/7 PASS（含一致RECON_OK、排除名单=<60集合、例2/例3 FAIL_CLOSED、作废不替补、三例 score_as_buy_signal=False 且 picks_from_board=0）。

## 边界

- 本项是模板预注册+合成演练，未验证真实09:27/09:32记录的实际字段形态（真实记录尚未产生，未核实）；首采日真实对账直接套用 run.py 的 reconcile()，字段形态不符按不一致FAIL_CLOSED并另开新项修订，不临场改判据。
- 合成代码/分数为虚构，不对应真实股票状态。

结论一句：评分板首采台账与09:27/09:32选股记录三方对账模板已冻结（12+6字段、R1–R9判定、任一不一致FAIL_CLOSED作废paper-empty不滚动替补不回改台账），合成三例7/7检查PASS——一致RECON_OK、选股含被排除码与门inactive未明示均FAIL_CLOSED，评分只作排除不作买信号，真实台账0行未采集，formal_pass=0（4764_item）。
