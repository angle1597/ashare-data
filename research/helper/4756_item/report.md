# 4756. 评分板<60排除台账首采后判据预注册（续4689/4703）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t值 | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（判据预注册项，无交易；真实台账0行未采集） | 冻结于2026-12-16约04:05 CST，首采窗09:00-09:25未到 | 主板、含退市、点时isST缺失fail-closed（沿用统一标准，本项未测） | 未测（只排除，不产生入场信号） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 验收清单首采前冻结：合成四例正常ACCEPT/过期整日拒/0行fail-closed/字段缺失整日拒，评分只作排除不作买信号，formal_pass=0（4756_item） |

可复跑命令：python research/helper/4756_item/run.py

数字取自同目录 output.txt（合成自测，已标注合成非真实采集）；真实台账行数=0/未采集（未到2026-12-16 09:00首采窗，未核实），数据缺则 HOLD 不造数。五线未测，不跑代码末位奇偶分半，不报过线候选，只写文件不打扰。trial_count_this_run=0。

## 前序核对

- 4652 已冻结台账7字段：collect_time / board_date / code / score / is_lt60 / stale_verdict / source，本项沿用不改字段。
- 4642 已打勾（首采窗未到 fail-closed 0行）；4647/4689 首采、4703 首采后复核均待 2026-12-16 09:00-09:25，本项不打开评分板采集、不伪造台账。
- 评分板=Workbuddy个股评分排行榜（无名游资涨停复盘板），约09:00更新；评分只作排除（<60剔除），≥65作买信号已证伪，不得用作买入依据。

## 冻结声明

- 冻结时点：2026-12-16 约04:05 CST，首采（09:00-09:25）之前。
- 首采后不得改判据救活失败日；判据如需变更，须另开新项预注册并注明生效日期，已失败日维持原判据结论。
- 判据全部可执行可判定：实现即同目录 run.py 的 accept()/gate()/zero_row_record()，首采后复核（4703）直接套用，不临场解释。

## 验收清单（冻结版）

### 1. 字段完整率
- 计算式：单字段完整率 = 该字段有效单元格数 / 台账行数；整体完整率 = 7字段完整率均值（等价于有效单元格 / (行数×7)）。0行时完整率未定义（None），禁止报100%。
- 有效单元格：非空且类型/取值合法（code为6位数字串；score为数值且0≤score≤100，实际榜单分值域未核实，越界按无效计；is_lt60为布尔；stale_verdict∈{fresh, stale_rejected}）。
- 阈值：关键字段（collect_time/board_date/code/score/is_lt60/stale_verdict）完整率必须=1.0000；非关键字段 source ≥0.95；整体 ≥0.99。任一不达标 → 整日拒绝。
- 字段集必须恰为7字段（多/少字段整日拒绝）；code 重复 → 整日拒绝；is_lt60 与 score<60 不一致 → 整日拒绝。

### 2. 过期判定（任一命中 → 整日拒绝，可用行数记0）
- board_date ≠ 当日（采集日）；
- collect_time 日期 ≠ 当日，或时刻不在 09:00-09:25 窗内；
- stale_verdict ≠ fresh。
- 过期版不得部分使用、不得沿用昨日榜单凑数；拒绝后当日排除门状态=inactive_fail_closed。

### 3. 0行 fail-closed 记录格式
- 记录字段固定：{date, rows:0, reason_code, gate_status:"inactive_fail_closed", picks_from_board:0}。
- reason_code 枚举：window_not_open / board_unavailable / stale_rejected / validation_failed。
- 0行禁止解读为「无股票评分<60」；当日选股不得声称通过评分门，只能标注评分门不可用。

### 4. <60排除如何落到选股门（仅 ACCEPT 日生效）
- 候选代码在台账且 is_lt60=true → EXCLUDE_LT60，剔除；
- 在台账且 score≥60 → PASS_GATE_NOT_BUY_SIGNAL，仅表示未被排除，绝非买信号（≥65买信号已证伪）；
- 不在台账 → UNKNOWN_NOT_LISTED（榜单覆盖范围未核实），禁止描述为「通过评分门」；当日若引用评分门须显式标注该候选评分未知，其余硬过滤（主板/点时非ST/价≥3/非封死涨停等）照常独立执行；
- 非 ACCEPT 日（过期/缺失/0行）→ GATE_INACTIVE_FAIL_CLOSED，评分门整体不可用，不产生任何排除或放行结论。

### 5. 验收分支
- ACCEPT：完整率达标、无过期、无重复、无不一致 → 台账可用，<60排除门按第4条生效，记录行数/完整率/<60行数供4703复核。
- REJECT_WHOLE_DAY：任一校验失败 → 可用行数0，按0行格式记录（reason_code=stale_rejected 或 validation_failed），当日不重采救活、不改判据；次日重新采集。
- ZERO_ROW_FAIL_CLOSED：未采到/窗未开 → 按0行格式记录，评分门不可用。

## 合成自测结果（数字抄自 output.txt，合成非真实采集）

- 正常例：3行 verdict=ACCEPT，整体完整率1.0000，7字段各1.0000；门判定 <60→EXCLUDE_LT60、=60→PASS_GATE_NOT_BUY_SIGNAL、未上榜→UNKNOWN_NOT_LISTED。
- 过期例：board_date=2026-12-15 的3行 verdict=REJECT_WHOLE_DAY（3条 stale 原因），门=GATE_INACTIVE_FAIL_CLOSED，可用行数0。
- 0行例：verdict=ZERO_ROW_FAIL_CLOSED，完整率=None，记录含 reason_code=window_not_open、gate_status=inactive_fail_closed、picks_from_board=0。
- 字段缺失例：score缺1/3、source缺1/3，整体完整率0.9048、score完整率0.6667、source完整率0.6667，verdict=REJECT_WHOLE_DAY。
- 真实台账行数=0（首采窗未开，未核实）；trial_count_this_run=0，formal_pass=0。

结论一句：评分板<60排除台账验收清单已于首采前冻结（关键字段完整率须1.0000/整体≥0.99、过期整日拒、0行fail-closed记录、<60只排除未上榜记UNKNOWN），合成四例自测正常ACCEPT而过期/0行/字段缺失均fail-closed，真实台账0行未采集，formal_pass=0（4756_item）。
