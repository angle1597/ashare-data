# 4468 评分板<60台账12-16首采执行：首采窗未到不提前采，fail-closed标0行

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组 | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ledger_rows=0，rows_collected_today=0，rows_collected_target_day=0，collect_days=0 | 执行日2026-12-15，目标首采日2026-12-16 09:00-09:25 Asia/Shanghai | 无判定样本；本地有界搜索 structured_ledger_files=0，ST/退市口径未适用（未核实） | 无入场/离场；browser_opened=0，collection_attempted=0 | 未适用（0行，无交易） | 未核实（0行不计算） | 未核实 | 未核实 | 未核实 | 未核实 | judgement_sample_control_ge60=0，judgement_sample_excluded_lt60=0 | 未核实（collect_days_accumulated=0） | now_cst=2026-12-15 19:09:17 CST，12-16 09:00-09:25采集窗未到（in_collect_window=0，collection_status=TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT），不提前采、不回填，verdict=FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS，formal_pass=0 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1857/4468_topic && python3 run.py > output.txt` |

## 方法（口径）

- 规格来源：4254规格（spec_4254_output_exists=1，spec_sha256_in_4254_output=1，spec_sha256_4254=daec4715d638a7573fd1d8749f137bb747ab00f1ccadc58c2ce8ced940295823）与前任4463交付（prev_4463_report_exists=1，prev_4463_output_exists=1；prev_4458_report_exists=1，prev_4458_output_exists=1；prev_4443_report_exists=1，prev_4443_output_exists=1；prev_4438_report_exists=1，prev_4438_output_exists=1；prev_4433_report_exists=1，prev_4433_output_exists=1；prev_4428_report_exists=1，prev_4428_output_exists=1；prev_4376_report_exists=1，prev_4376_output_exists=1），口径未改格。
- 窗口判定：每交易日09:00-09:25（Asia/Shanghai）只读采集Workbuddy评分板（sharecode=MIJLZYVWFW）全榜，过期版整日拒绝。本项执行时2026-12-15 19:09:17 CST，距target_window_open_cst=2026-12-16 09:00:00 CST尚早，提前采集违反规格，故browser_opened=0、collection_attempted=0、backfill_attempted=0、stale_substitution_attempted=0、stale_check_performed=0。
- 本地台账只读复核复用既有有界搜索口径：`~/workspace`深度1、`~/workspace/helper-work`深度2、`~/workspace/goals/goal-4/hidden_files`深度1、`~/workspace/18w-work`深度1，文件名匹配`score[-_]?board|评分|workbuddy`；结构化台账=数据扩展名且表头含`collect_date/t_date/code/score/is_first_board`，单日快照/复刻/预注册不计台账。搜索面外是否存在台账未核实。
- 不联网、不读行情、不跑回测、不产生买入信号；<60只作排除假设、永不买入。试验计数=1（窗未到fail-closed执行核查），不跑五线与奇偶分半、不产生候选。

## 漏斗（数字复制自output.txt）

- 窗口：today_cst=2026-12-15 weekday=Tuesday，target_collect_date=2026-12-16 weekday=Wednesday，collect_window=09:00-09:25 Asia/Shanghai，in_collect_window=0，collection_status=TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT。
- 台账：named_files=13，single_day_snapshots=1（`score-board-20261214.md`，不计判定样本），other_docs=12，structured_ledger_files=0，ledger_rows=0。
- 结果：rows_collected_today=0，rows_collected_target_day=0，collect_days=0，collect_days_accumulated=0，judgement_sample_excluded_lt60=0，judgement_sample_control_ge60=0，verdict=FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS。不预建空台账冒充积累、不造数。

## 2026-12-16首采窗执行条件（4254规格，全部满足才入账）

- 时机：2026-12-16（Wednesday）09:00-09:25 Asia/Shanghai，且仅当次日为交易日才采集（交易日历未核实，须窗前核对）；非交易日不采，窗外不补采、窗前不提前采。
- 来源：Workbuddy个股评分排行榜（无名游资涨停复盘板，sharecode=MIJLZYVWFW）只读打开，全榜先入账、不预筛。
- 版本字段必填：page_title_date、t_date、t_plus_1_date、edition、preopen_increment_asof、ruler_version；过期版整日拒绝（stale_rejected=1，0行入账），缺采记missing=1跳过，不用昨日版顶替、不事后回填。
- 判定门槛：采集交易日≥60且排除组可买≥200且对照组可买≥100才许判定，未满只报积累进度。

## 未核实

- 评分板页面内容、版本与是否过期未核实（窗未到未打开系规格要求，不是页面不可用证据）；2026-12-16是否为交易日未核实；有界搜索面之外是否存在逐日台账未核实；原榜真分分布与真封板/首封/炸板字段未核实。

formal_pass=0
