# 4307 评分板<60台账近5日连续性与换手重叠度审计（无台账fail-closed，连续性/重叠度未核实不造数）

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4307 | 评分板<60台账近5日连续性与换手重叠度审计：本地可核实源审计，无结构化台账时连续性/重叠度标未核实 | 2026-12-15 | 0 | 本地仍无评分板结构化台账（named_files=13=single_day_snapshots 1+other_docs 12、structured_ledger_files=0、ledger_rows=0、collect_days=0、判定样本排除组/对照组均0，与4254/4259/4283一致），故近5日连续性与<60换手重叠度均未核实（无collect_date/逐日code集合不可算，不记0冒充实测、不回填、不拿单日快照或421代理分凑集合），三档成本/两段/对照组同标未核实，verdict=FAIL_CLOSED_NO_LEDGER_CONTINUITY_OVERLAP_UNVERIFIED，formal_pass=0 | `cd ~/workspace/helper-work/4307_topic && python3 run.py > output.txt` |

## 方法（口径）

- 只审计本地可核实源：解析 `~/workspace/helper-work/{4254,4259,4283}_topic/output.txt` 的台账计数与verdict，并按4254/4259/4283同一有界搜索口径复核（`~/workspace`深度1、`~/workspace/helper-work`深度2、`~/workspace/goals/goal-4/hidden_files`深度1、`~/workspace/18w-work`深度1，文件名匹配`score[-_]?board|评分|workbuddy`，路径去重；结构化台账=数据扩展名csv/tsv/json/ndjson/parquet且表头含`collect_date/t_date/code/score/is_first_board`，单日快照`score-board-YYYYMMDD.md`与复刻/预注册文档不计台账）。
- 不联网、不打开浏览器（browser_opened=0）、不补采（backfill_attempted=0）、不读行情、不跑回测（backtest_run=0）；trial_count=1（审计一格），不跑五线与奇偶分半、不产生候选、不推仓库。<60只作排除假设、永不买入（沿4254，本项不重跑421/424）。
- 指标定义写死（有台账后照此算，本项只写定义不算数）：近5日连续性=近5个交易日中`collect_date`去重天数/5，另报相邻采集日间隔与missing/stale_rejected计数，交易日历须窗前核对；换手重叠度=相邻两采集日<60排除组code集合Jaccard=|A∩B|/|A∪B|、换手=1-Jaccard，另报新进/退出/留存只数，对照组≥60同口径。

## 漏斗（数字复制自output.txt）

- 执行时刻now_cst=2026-12-15 15:22:55 CST，today_cst=2026-12-15（Tuesday）。
- 前任三源一致：4254/4259/4283的output与report均存在（exists=1），三者structured_ledger_files=0、ledger_rows=0、judgement_sample_excluded_lt60=0、judgement_sample_control_ge60=0、named_files=13、single_day_snapshots=1、other_docs=12、formal_pass=0；4259/4283另有collect_days=0、rows_collected_today=0。verdict分别为FAIL_CLOSED_NO_LEDGER、FAIL_CLOSED_WINDOW_MISSED_ZERO_ROWS、FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS。
- 本项复核：scoreboard_named_files=13（single_day_snapshots=1即`score-board-20261214.md`，只证明采集入口存在；other_docs=12为421/424复刻脚本/日志/预注册/报告），structured_ledger_files=0、ledger_present_unparsed=0、ledger_rows=0、collect_days=0、judgement_sample_excluded_lt60=0、judgement_sample_control_ge60=0。
- 近5日连续性：recent5_collect_days=未核实（collect_days=0、无collect_date可数，分母近5交易日亦未核实），recent5_continuity_rate=未核实（无数据不可算，不记0冒充连续性=0的实测，亦不回填），adjacent_gap_days/missing_days_recent5/stale_rejected_recent5均未核实。
- 换手重叠度：lt60_jaccard_adjacent=未核实（无逐日code集合），lt60_turnover_adjacent、lt60_new_exit_retained、control_ge60_jaccard、control_ge60_turnover均未核实；单日快照不构成逐日集合、不得与空集算重叠，421代理分集合不得冒充原榜<60集合。
- verdict=FAIL_CLOSED_NO_LEDGER_CONTINUITY_OVERLAP_UNVERIFIED。

## 三档成本/两段/对照组（未核实说明）

- 三档成本：未核实——无判定样本与收益，任何三档成本（如0.1%/0.5%/1.0%）净值均不可算，不造数；4254写死的判定成本口径（扣0.5%往返）未改，本项不产生新成本结论。
- 两段：未核实——无采集日序列，前后两半/代码末位奇偶分半均不可分，不跑五线、不报过线候选。
- 对照组：未核实——judgement_sample_control_ge60=0，无对照组收益差/t值可算；≥60组只作未来对照、永不转买入池（沿4254硬guard）。
- 首采窗：first_collect_window=2026-12-16 09:00-09:25 Asia/Shanghai（4259/4283口径，交易日历未核实，窗未到不提前采）；连续性/重叠度须积累到≥2个采集日后才有第一对相邻集合可算，近5日连续性须满5个交易日窗口后才可报率，判定仍须4254门槛（采集≥60日且排除组可买≥200且对照组可买≥100）。

## 未核实

- 有界搜索面之外（更深目录/仓库内/其他命名）是否存在评分板逐日积累文件未核实；本项只证明搜索面内structured_ledger_files=0、ledger_rows=0。
- 近5个交易日的具体日期与交易日历未核实（本项未查交易日历），故连续性分母亦未核实；2026-12-16是否为交易日未核实，首采窗前须核对。
- 原榜真分分布、<60逐日集合构成、真封板/首封/炸板字段页面是否逐股给出均未核实，须首采成功后以台账原文为准，不用421代理分冒充。
- 本项为审计类，不报过线候选、不改任何主线规格与仓位；台账积累与采集自动化不在本项执行范围。

formal_pass=0
