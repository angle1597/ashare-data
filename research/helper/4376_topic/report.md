# 4376 评分板<60台账12-16首采执行（续4371）：首采窗未到不提前采，fail-closed标0行

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4376 | 评分板<60台账12-16首采执行（续4371）：09:00-09:25只读采集全榜，过期版整日拒绝、无可核实数据fail-closed标0行 | 2026-12-15 | 0 | 执行时刻now_cst=2026-12-15 17:09:13 CST，目标首采日2026-12-16（Wednesday）09:00-09:25采集窗未到（target_window_open_cst=2026-12-16 09:00:00 CST、in_collect_window=0、collection_status=TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT），按4254规格不提前采、不打开浏览器、不回填（browser_opened=0、collection_attempted=0、backfill_attempted=0、stale_substitution_attempted=0、stale_check_performed=0），复用4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4371有界搜索口径实测本地结构化台账仍为0（named_files=13=single_day_snapshots 1+other_docs 12，structured_ledger_files=0、ledger_rows=0、rows_collected_today=0、rows_collected_target_day=0、collect_days=0，判定样本排除组/对照组均0，verdict=FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS），12-16首采待窗内按写死条件执行，formal_pass=0 | `cd ~/workspace/helper-work/4376_topic && python3 run.py > output.txt` |

## 方法（口径）

- 规格来源：`~/workspace/helper-work/4254_topic/report.md` 与其 `run.py` 的 `SPEC`，前任 `~/workspace/helper-work/4371_topic/{report.md,run.py,output.txt}`；本项核对4254 output中规格指纹存在（spec_4254_output_exists=1、spec_sha256_in_4254_output=1，spec_sha256_4254=daec4715d638a7573fd1d8749f137bb747ab00f1ccadc58c2ce8ced940295823）、4371交付存在（prev_4371_report_exists=1、prev_4371_output_exists=1），执行口径未改格。
- 窗口判定：4254写死每交易日09:00后、09:25前（Asia/Shanghai）只读采集Workbuddy评分板（sharecode=MIJLZYVWFW）全榜，collect_ts须在窗内。本项执行时为2026-12-15 17:09:13 CST，距2026-12-16首采窗开启尚早，提前采集违反规格，故不打开浏览器、不拿单日快照或昨日版顶替、不回填；榜单新旧未核实（stale_check_performed=0，不对未打开的页面下过期判定），只记窗未到、0行。
- 本地台账复核复用4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4371有界搜索口径：搜索面 `~/workspace` 深度1、`~/workspace/helper-work` 深度2、`~/workspace/goals/goal-4/hidden_files` 深度1、`~/workspace/18w-work` 深度1，文件名匹配 `score[-_]?board|评分|workbuddy`；结构化台账判定=数据扩展名（csv/tsv/json/ndjson/parquet）且表头含最低字段 `collect_date/t_date/code/score/is_first_board`，复刻/预注册/单日快照不计台账。搜索面外是否存在台账未核实（见未核实）。
- 不联网、不读行情、不跑回测、不产生买入信号；<60只作排除假设、永不买入（4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4371已引421/424证伪买入用法，本项不重跑）。试验计数=1（窗未到fail-closed执行核查），不跑五线与奇偶分半、不产生候选、不推GitHub（父级统一推）。

## 漏斗（数字复制自output.txt）

- 窗口：today_cst=2026-12-15（Tuesday）、target_collect_date=2026-12-16（Wednesday）、collect_window=09:00-09:25 Asia/Shanghai、target_window_open_cst=2026-12-16 09:00:00 CST、in_collect_window=0、collection_status=TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT。
- 动作：browser_opened=0、collection_attempted=0、backfill_attempted=0、stale_substitution_attempted=0、stale_check_performed=0。
- 台账：named_files=13，single_day_snapshots=1（`score-board-20261214.md`，只证明采集入口存在，不计判定样本），other_docs=12（421/424复刻脚本/日志/预注册/报告），structured_ledger_files=0，ledger_rows=0。
- 结果：rows_collected_today=0，rows_collected_target_day=0，collect_days=0，collect_days_accumulated=0，judgement_sample_excluded_lt60=0，judgement_sample_control_ge60=0，verdict=FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS。不预建空台账冒充积累、不造数。

## 2026-12-16首采窗执行条件（4254规格，全部满足才入账）

- 时机：next_calendar_day=2026-12-16（Wednesday）09:00-09:25 Asia/Shanghai，且仅当次日为交易日才采集（交易日历未核实，须窗前核对）；非交易日不采，窗外不补采、窗前不提前采。
- 来源与方式：Workbuddy个股评分排行榜（无名游资涨停复盘板，sharecode=MIJLZYVWFW）只读打开，不登录提交、不购买；全榜先入账、不预筛。
- 版本字段必填齐全：page_title_date、t_date、t_plus_1_date、edition、preopen_increment_asof、ruler_version；尺子版本变更须分段，不跨版拼接凑样本。
- 过期版整日拒绝（任一命中0行入账、记stale_rejected=1）：页眉T日≠最近一个已收盘交易日；T+1日≠采集日；edition/盘前增量asof缺失或asof日期≠采集日；与上一采集日排名逐行完全相同且T日未推进。
- 缺采处理：页面打不开/字段缺失当日记missing=1跳过，不用昨日版顶替、不事后回填；过期/缺采只计数不补数。
- 入账字段：按4254 daily_fields逐行入账（collect_ts须在窗内，code为6位字符串保前导零，score缺失记空不填0，board_count/is_first_board未给记空，seal_time_first/seal_amount/break_board_count页面给才记、禁止用日线推测回填，excluded_lt60仅首板行记1/0其余记空）。
- 建账：首采成功日才按4254表头建逐日追加csv台账；判定门槛不变——采集交易日≥60且排除组可买≥200且对照组可买≥100才许按4254采纳/否决线判定，未满只报积累进度，<60只排除永不买入。

## 未核实

- 评分板页面内容、版本与是否过期未核实：窗未到未打开浏览器系规格要求，不是页面不可用证据；0行只证明未在窗内采集，不证明榜单不存在。
- 2026-12-16是否为交易日未核实（本项未查交易日历），首采窗前须核对；09:00更新时点逐日稳定性未核实，靠过期版拒绝规则兜底。
- 有界搜索面之外（更深目录/仓库内/其他命名）是否存在评分板逐日积累文件未核实；本项只证明搜索面内structured_ledger_files=0、ledger_rows=0。
- 原榜真分分布、<60在原榜首板中的占比、真封板/首封/炸板字段页面是否逐股给出均未核实，须首采成功后以台账原文为准，不用421代理分冒充。

formal_pass=0
