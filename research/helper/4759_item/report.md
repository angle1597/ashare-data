# 4759. 评分板<60排除门与09:27选股流程联调演练（续4756）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t值 | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（合成联调演练，无交易；合成候选7只×合成台账四例，真实台账0行） | 合成演练日2026-12-16，首采窗09:00-09:25未到、09:27真实流程未跑 | 主板、含退市、点时isST缺失fail-closed（硬过滤合成演练，非主板/isST缺失/价<3均硬排除） | 未测（09:27流程演练只到候选处置，不产生入场信号） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 合成四例联调15/15检查PASS：正常<60排除/≥60仅PASS_GATE_NOT_BUY_SIGNAL/未上榜UNKNOWN，过期/0行/字段缺失整门inactive fail-closed回退硬过滤并明示，评分不作买信号，formal_pass=0（4759_item） |

可复跑命令：python research/helper/4759_item/run.py

数字取自同目录 output.txt（全部合成，已标注合成非真实采集/非真实选股）；真实台账行数=0、真实评分板未打开、真实选股未做（2026-12-16 09:00-09:25首采未到，未核实），榜单覆盖范围未核实。数据缺则 HOLD 不造数。五线未测，不跑代码末位奇偶分半，不报过线候选，只写文件不打扰。trial_count_this_run=0。

## 演练设计

- 沿用4756冻结判据不改：7字段（collect_time/board_date/code/score/is_lt60/stale_verdict/source）、关键字段完整率须1.0、整体≥0.99、过期整日拒、0行fail-closed。
- 合成候选7只：硬过滤通过4只（000001/600000/000002/600001，价格等均为合成值）+ 硬排除3只（300001非主板、600002点时isST缺失fail-closed、000003价2.5<3）；硬过滤独立于评分门、四例一致先行。
- 合成台账四例：正常3行（59.9/60.0/88.0，600001未上榜）、过期3行（board_date=2026-12-15）、0行、字段缺失3行（score缺1、source缺1）。
- 流程终点只到候选处置：最终选股须非评分的策略信号，本演练无此信号，故四例 pick=None、picks_from_board=0；评分最高者（88.0）不自动入选，评分不作排序键/买信号（≥65买信号已证伪）。

## 合成联调结果（数字抄自 output.txt）

- 正常例：verdict=ACCEPT、完整率1.0000、gate_active=True；000001(<60)→EXCLUDE_LT60 排除，600000(=60)与000002(88.0)→PASS_GATE_NOT_BUY_SIGNAL（仅未被排除、待非评分复核），600001未上榜→UNKNOWN_NOT_LISTED（明示评分未知、不得称通过评分门）；eligible=[600000, 000002, 600001]，score_excluded=[000001]。
- 过期例：verdict=REJECT_WHOLE_DAY、gate_active=False、reason_code=stale_rejected；硬过滤通过的4只全部 GATE_INACTIVE_FAIL_CLOSED，eligible 回退为硬过滤口径 [000001, 600000, 000002, 600001]，score_excluded=[]（过期榜不得排除也不得放行任何候选）。
- 0行例：verdict=ZERO_ROW_FAIL_CLOSED、完整率=None、reason_code=window_not_open；处置同过期例，0行不解读为「无股票<60」。
- 字段缺失例：verdict=REJECT_WHOLE_DAY、完整率0.9048、reason_code=validation_failed；处置同过期例，整门inactive。
- 三个 inactive 例均输出明示 notice：score_gate_unavailable_fail_closed_fallback_hard_filters_only_do_not_claim_score_gate_passed——回退无评分门流程且当日选股不得声称通过评分门。
- 硬排除3只四例一致（非主板/isST缺失fail-closed/价<3），不因评分门状态改变。
- 不变量检查15/15 PASS（含正常排除/等于60放行非买信号/最高分不自动入选/未上榜UNKNOWN、三inactive例整门inactive+回退明示+无评分排除或放行、硬过滤独立、评分永不作买信号）；四例 score_used_as_buy_signal=False。

## 边界

- 本项是合成演练，未验证真实09:27流程的时序/数据到达（首采09:00-09:25→09:27选股的真实衔接未核实，待首采日实测）；合成候选的价格/ST标记为虚构，不对应真实股票状态。
- UNKNOWN 候选在真实流程中如何处置（保留待复核 vs 剔除）4756只冻结了「明示未知、不得称通过」，本演练按保留并明示执行；如需改口径须另开新项预注册。

结论一句：评分板<60排除门与09:27选股流程合成联调四例15/15检查PASS——正常时<60排除、≥60仅PASS_GATE_NOT_BUY_SIGNAL、未上榜UNKNOWN明示，过期/0行/字段缺失时整门inactive fail-closed回退硬过滤并明示不得称通过评分门，评分只作排除不作买信号，真实台账0行未采集，formal_pass=0（4759_item）。
