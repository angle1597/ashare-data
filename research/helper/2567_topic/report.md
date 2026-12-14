# 2567 09:32信号记录系统补齐（只方案，不改cron/不改规则）

## P2固定表

| 项目 | 内容 |
|---|---|
| 样本数 | 真实09:32入场1只（2543锚点）+纸面空仓1日；A日志4节（2026-12-11..12-14）；B对账17行；C W4日志1191行；D paper json 6文件 |
| 区间 | A 2026-12-11..2026-12-14；B信号2026-12-01..2026-12-11；C信号2026-09-09..2026-12-09；D日期2026-12-08/2026-12-09 |
| 宇宙/ST/退市 | 不适用（记录系统盘点，非回测）；各源原口径未在本项重核，未核实 |
| 入场/离场 | 真实入场2026-12-11 002197，记录价11.36（2026-12-08收盘）、开盘10.60、偏差-6.69%（2543）；实际成交/离场回填缺失，未核实 |
| 成本三列（0.1%/0.5%/1%） | 不适用（非回测，未计成本） |
| 终值中位 | 不适用 |
| 最大回撤 | 不适用 |
| 两段（奇偶分半） | 不适用（真实入场n=1，不分半、不外推） |
| 逐年 | 不适用 |
| 周收益t | 不适用 |
| 对照 | B 947对账行、C 763 W4日志、D cold/w4 json为替代/旁路记录，非正式09:32信号（2543口径） |
| 滚动样本外 | 不适用；本项只给落盘与回填方案 |
| 结论一句 | 09:32真实记录只有1只入场且为自由文本、无结构化信号行与成交/离场回填，须按下方每日一文件+总账格式补齐（只方案，本项不改cron、不改规则，正式过线仍0） |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1327/2567_topic && python3 run.py`（只读盘点，写output.txt+results.json，exit0；数字只从output.txt复制）

## 盘点结果（output.txt原样）

| 来源 | 文件/行 | 日期覆盖 | 字段完整性缺口 |
|---|---|---|---|
| A `daily-pick-log.md`（goal-4本地） | 4节、33行、5449字节 | 2026-12-11..12-14（含12-12/13非交易日） | 自由文本；关键词：强制票7、纸面空仓2、非交易日2、买入价带1、离场2、数据缺口1；缺结构化字段signal_id/entry_open_actual/fill_price/fill_shares/exit_date_actual/exit_price_actual/slippage_bps/status_enum/rules_version_id/data_through_structured |
| B `helper947/paper_log_recon_20261201_1211.csv` | 17行、26字段 | 信号2026-12-01..12-11 | SIGNAL13+NO_SIGNAL_DAY4；exit_price/ret_gross/ret_net缺17/17；sym/slot_id等缺4（无信号日）；assumed_exec_open未核实4 |
| C `helper763/paper_log.csv`（W4） | 1191行、20字段 | 信号2026-09-09..12-09 | status：not_in_band1152/completed_sim23/pending_entry14/pending_exit2；entry_open缺14；sim_buy_price缺1166；actual_buy_price/actual_sell_price全1191为「未核实」 |
| D cold/w4 json | 6文件（剔rerun副本/helper861摘录后） | 2026-12-08、2026-12-09 | schema互异（cold含funnel/prior_positions/cumulative，w4含candidates/auction_data，418汇总仅6键）；散落多目录、无统一去重键；同日cold/cold_auction各有两份同字节副本（1946/2167字节），有重复计数风险 |

缺口归纳：①信号层：09:32无结构化行，空仓/非交易日/护栏跳过与入场混在散文里，机器无法数分母；②价格层：记录价与data_through未结构化绑定，2543已现记录价隔2交易日（11.36为12-08收盘、12-11开盘10.60、-6.69%）无陈旧标记字段；③成交层：无实际开盘/成交价/股数/滑点回填，C的actual_*全未核实、B的exit/ret全缺；④离场层：离场规则有文字、无触发日/离场价/状态机；⑤版本层：策略版本散文描述、无rules_version_id，事后无法按版本切分样本；⑥漏斗层：宇宙→非ST→价≥3→候选→入选各段计数未结构化落盘（12-14日志有散文漏斗、其余日未核实）。

## 每日落盘格式（方案，待批准后才实施）

落盘位置建议（不改cron前提下由09:32任务顺带写、或独立补写任务写，二选一需批准）：`research/helper/paper_ledger/YYYY-MM-DD.json` 每日一文件（不可变，修正用`_v2`并留supersedes）+ `research/helper/paper_ledger/ledger.csv` 总账一行一信号（由每日文件生成、可重建）。敏感字段禁入：邮箱、持仓、令牌、密码一律不落盘。

每日文件顶层：`date, is_trading_day, run_time, rules_version_id, data_through, data_sources[], funnel{}, signals[], empty_reason, notes`。`funnel`固定键：`universe, main_board, non_st_pit, price_ge_3, has_tminus10, pool_n, selected_n`（缺数写null+`funnel_gap`原因，不填0冒充）。

signals[]每行字段表：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| signal_id | str | 是 | `YYYYMMDD-<seq>-<code>`，全局唯一、去重键 |
| signal_type | enum | 是 | `strategy/forced/w4/cold/no_signal/empty_guard/non_trading` |
| code / name | str | 入场必填 | 空仓行code=null |
| rank_basis / rank / prior10_ret_pct | str/int/float | 强制票必填 | 排名口径与窗口写明（如T-10收盘→T收盘） |
| record_price / record_price_date | float/date | 入场必填 | 记录价与其日期分开，防2543式隔日误读 |
| data_through / staleness_trading_days | date/int | 是 | 数据截止与陈旧交易日数，>0必须显式标记 |
| entry_plan_date / entry_window / price_band_low/high | date/str/float | 入场必填 | 计划入场与价带 |
| entry_open_actual / fill_price / fill_shares / fill_amount | float/int | 回填 | 未回填写null，禁止用记录价冒充 |
| slippage_bps | float | 回填 | (fill/record-1)*1e4，口径写notes |
| exit_rule / planned_exit_date | str/date | 入场必填 | 规则原文+版本 |
| exit_date_actual / exit_price_actual / exit_reason | date/float/enum | 回填 | `trailing/max_hold/manual/limit_down_defer/...` |
| cost_assumed_pct / ret_gross_pct / ret_net_pct | float | 回填后 | 成本口径固定标注，纸面/实际分列`sim_`/`actual_`前缀 |
| status | enum | 是 | `pending_entry/filled/not_in_band/skipped_guard/empty/pending_exit/closed/unverified` |
| unverified_fields[] | list | 是 | 哪些字段未核实，逐项列名，不许整行含糊 |

空仓日也必须落一行`signal_type=empty_guard/no_signal/non_trading`（分母完整）；非交易日可只落顶层`is_trading_day=false`+空signals，但日期文件不缺席。

## 回填方案

步骤：①T日09:32落信号行（status=pending_entry/empty/skipped_guard），当日文件只写信号层、不等成交；②T日收盘后回填entry_open_actual（独立日线源核对，源与日期写`fill_source`）、按价带判定filled/not_in_band/skipped，fill_price口径预先定死（开盘价或竞价价，二选一写rules_version_id，事后不换）；③持仓期每日只更新`latest_close/latest_date`（可选），触发离场规则当日回填exit_*并置closed，跌停/停牌顺延写exit_reason=defer+原因；④历史回填（存量）：A的1只入场+1空仓按上表手工转结构化行，record_price_date=2026-12-08、staleness=2、entry_open_actual=10.60（2543已核），fill_*/exit_*无据写null+unverified_fields列明，不倒推；B/C/D只作旁路对照、不并入正式总账（口径不同，2543已注明），如需并入须新开`source`字段并分开统计。

校验（每次回填跑，失败不落盘）：signal_id唯一；日期单调（record_price_date≤data_through≤signal_date≤entry≤exit）；价带包含判定与status一致；fill_shares为100整数倍且金额≤纸面资金（口径以规则为准，未核实不假设）；ret与价格复算差<1e-6；null与「未核实」二选一统一用null+unverified_fields；每日文件与ledger.csv行数/主键一致；敏感词扫描（邮箱正则/令牌样式）命中即拒绝推送。

失败处理：数据源缺失/403/429→该字段null+unverified_fields+notes写原因，停推不重试风暴，次日补回填并留`backfilled_at`；校验失败→整日文件隔离为`.reject`、不进总账、日志写明哪条校验；已落盘文件发现错误→新版`_v2`+supersedes指向旧版，总账重建，不原地改历史行；连续2个交易日无每日文件→视为记录系统故障，先补文件再谈策略样本（分母缺失期间样本不计数）。

## 边界

只方案：本项未改任何cron、未改选股/护栏/离场规则、未动真钱未下单；实施需另行批准（改09:32任务写文件或新增补写任务）。正式过线仍0；真实入场n=1不外推、不判五线。敏感字段未抄入本报告。
