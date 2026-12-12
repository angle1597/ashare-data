# 纸面跟踪周报模板（495 定版，固定字段）

纸面 only，不含买入指令、不下单、不动真钱。无数据填「未核实」，结构上没有填「不适用」；字段顺序固定，不得增删改名。

## A_报头

| 字段 | 值 |
|---|---|
| week_id |  |
| week_start |  |
| week_end |  |
| data_cutoff |  |
| week_complete |  |
| schema_version |  |
| paper_only |  |
| no_orders |  |
| source_files |  |

## B_候选与门状态

| 字段 | 值 |
|---|---|
| strategy |  |
| arm |  |
| legacy_strategy |  |
| ledger_layer |  |
| trading_days_covered |  |
| gate_rule |  |
| gate_open_days |  |
| gate_state_by_day |  |
| pre_candidates_new |  |
| candidates_new |  |
| in_band_or_listed_new |  |
| selected_new |  |
| skipped_busy_new |  |
| not_selected_new |  |
| candidates_cum |  |

## C_到期与未到期

| 字段 | 值 |
|---|---|
| open_start |  |
| entered_new |  |
| due_this_week |  |
| closed_this_week |  |
| exit_deferred_new |  |
| pending_entry_end |  |
| pending_exit_end |  |
| open_end |  |
| next_due |  |

## D_收益_扣0.5%

| 字段 | 值 |
|---|---|
| closed_n_week |  |
| gross_mean_week |  |
| net05_mean_week |  |
| net05_median_week |  |
| net05_sum_week_event_layer |  |
| win_rate_week |  |
| best_net05_week |  |
| worst_net05_week |  |
| closed_n_cum |  |
| net05_mean_cum |  |
| net05_sum_cum_event_layer |  |
| nav_025 |  |
| nav_05 |  |
| nav_1 |  |
| weekly_ret_05 |  |
| ew_weekly_ret |  |
| weekly_excess_05 |  |

## E_判别442

| 字段 | 值 |
|---|---|
| count_for_judge_sum |  |
| n_exact_closed |  |
| n_a95_closed |  |
| exact_net_mean_05 |  |
| exact_weekly_t_vs_ew |  |
| n_weeks |  |
| verdict |  |
| count_basis |  |
| n_exact_event_cum |  |
| n_a95_event_cum |  |

## F_逐行明细

| 字段 | 值 |
|---|---|
| trade_id |  |
| arm |  |
| legacy_strategy |  |
| ledger_layer |  |
| count_for_judge |  |
| code |  |
| name |  |
| lu_date |  |
| legacy_signal_date |  |
| entry_date |  |
| entry_price |  |
| planned_exit_date |  |
| exit_date |  |
| exit_price |  |
| status |  |
| skip_reason |  |
| gross_ret |  |
| net_ret_05 |  |
| raw_status |  |
| schema_version |  |

## G_完整性与未核实

| 字段 | 值 |
|---|---|
| checks_pass |  |
| unverified_items |  |
| no_buy_instruction |  |
| conclusion_one_line |  |

## 填写规则

1. 纸面 only：本模板只汇总已定稿规则的纸面候选、到期与收益，不含买入指令、不下单、不动真钱。
2. count_for_judge：仅 single+EXACT+selected=1+closed 计 1（459/469）；冷门 COLD62 事件层恒 0、arm 留空、永不进 442 判别；W4 为 legacy_strategy=W4、arm=A95、ledger_layer=event、count_for_judge=0。
3. 442 判别字段（net_ret_025/05/1、prev_close、open_ratio、rp60、is_st_tminus1、lu_def、seed、in_band、lu_date、signal_id）不得由冷门行或 nav/total/stock_return 填充（469）；判别阈值以 442 为准：满50笔维持=净均值(0.5%)≥+0.40%且周t≥1.00，退役=净均值≤0.00%或周t≤0.00，其余延长至100笔。
4. 周账13/判别20字段与 469 逐字对齐，冷门行不进周账净值、不进判别表；事件层收益只报均值/合计（不复利），nav_* 仅单仓账填写，事件层填「不适用」。
5. 收益统一扣 0.5% 往返（net05=gross−0.005，由真实入场/离场价重算）；未到期行收益填「未核实」，禁止以浮盈或假设卖出额冒充到期收益。
6. 到期以 planned_exit_date 落入本周计 due_this_week，实际离场 exit_date 计 closed_this_week，顺延记 exit_deferred_new；计划日未核实的行 next_due 填「未核实」，禁止按持有期猜填日期。
7. 门状态逐日记录：冷门记 gate_open 与 lvl/MA20−1，W4/EXACT 记预候选数与入带数；门关日入列必须为 0。
8. 同一股票重复入列不去重时必须在 unverified_items 明示，行数≠可成交笔数。

## 469 对齐字段（逐字）

- weekly13：`week_end,arm,nav_025,nav_05,nav_1,weekly_ret_05,ew_weekly_ret,weekly_excess_05,n_closed_cum,n_open,n_event_cum,n_single_closed_cum,schema_version`
- judge20：`read_stage,read_date,n_exact_closed,n_a95_closed,exact_net_mean_05,exact_weekly_t_vs_ew,n_weeks,exact_nav_05,a95_nav_05,nav_ratio_exact_a95,net_mean_diff_exact_a95,weekly_excess_diff_t,a95_only_n,a95_only_net_mean_05,verdict,disadvantage_flag,n_exact_event_cum,n_a95_event_cum,count_basis,schema_version`
- 逐行明细（469 trades67 子集）：`trade_id,arm,legacy_strategy,ledger_layer,count_for_judge,code,name,lu_date,legacy_signal_date,entry_date,entry_price,planned_exit_date,exit_date,exit_price,status,skip_reason,gross_ret,net_ret_05,raw_status,schema_version`

---

# 示例周报 2026-W50（2026-12-07..2026-12-11，数据截至 2026-12-08，未完周）

纸面 only，不含买入指令。源：437 oos_cumulative.csv 7行、424 funnel_20d.csv、418 w4_paper_log.csv 漏斗计数。

## A_报头

| 字段 | 值 |
|---|---|
| week_id/week_start/week_end | 2026-W50 / 2026-12-07 / 2026-12-11 |
| data_cutoff/week_complete | 2026-12-08 / 0（未完周，后续交易日未核实） |
| schema_version/paper_only/no_orders | v3 / 1 / 1 |

## B/C/D 汇总（按策略）

| 字段 | W4（arm=A95，事件层） | COLD62（arm 留空，事件层） |
|---|---|---|
| gate_rule | 开盘∈[0.96,0.97]×前收入带（418） | 主板等权 lvl>MA20（424） |
| gate_state_by_day | 2026-12-07 预候选3/入带0；2026-12-08 预候选14/入带0 | 2026-12-07 门关 lvl/MA20-1=-0.0243 入列0；2026-12-08 门开 lvl/MA20-1=+0.0089 入列2 |
| pre_candidates_new | 17 | 3（门前终选 12-07=1、12-08=2） |
| candidates_new / candidates_cum | 0 / 3 | 2 / 4 |
| due_this_week / closed_this_week | 2 / 2 | 0 / 0（计划到期日未核实） |
| pending_entry_end / pending_exit_end / open_end | 0 / 0 / 0 | 2 / 2 / 4 |
| next_due | 不适用（无未到期行） | 未核实（planned_exit_date 未核实，禁猜填） |
| closed_n_week / net05_mean_week / net05_median_week | 2 / -13.48% / -13.48% | 0 / 未核实 / 未核实 |
| net05_sum_week（事件层，不复利）/ win_rate_week | -26.96% / 0.0% | 未核实 / 未核实 |
| best/worst net05_week | -12.95% / -14.01% | 未核实 |
| closed_n_cum / net05_mean_cum / net05_sum_cum | 3 / -8.16% / -24.48% | 0 / 未核实 / 未核实 |
| nav_025/nav_05/nav_1/weekly_ret_05/ew_weekly_ret/weekly_excess_05 | 不适用（事件层，469 周账净值仅单仓账） | 不适用（冷门不进周账净值） |

## E_判别442

| 字段 | 值 |
|---|---|
| count_for_judge_sum（W4/COLD62） | 0 / 0（事件层恒0） |
| n_exact_closed / n_a95_closed | 0 / 0（单仓计数，count_basis=single_selected_closed_only） |
| exact_net_mean_05 / exact_weekly_t_vs_ew / n_weeks | 未核实 / 未核实 / 未核实（未满50笔不判读） |
| verdict | RECORD_ONLY（未满50笔；维持≥+0.40%且周t≥1.00、退役≤0.00%或周t≤0.00 以442为准） |
| n_exact_event_cum / n_a95_event_cum | 0 / 3（W4 legacy 事件行） |

## F_逐行明细（累计7行）

| trade_id | arm | legacy_strategy | ledger_layer | count_for_judge | code | name | lu_date | legacy_signal_date | entry_date | entry_price | planned_exit_date | exit_date | exit_price | status | skip_reason | gross_ret | net_ret_05 | raw_status | schema_version |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W4_2026-12-02_sz001318 | A95 | W4 | event | 0 | sz001318 | 阳光乳业 | 2026-12-01 | 2026-12-02 | 2026-12-02 | 12.75 | 2026-12-03 | 2026-12-03 | 13.13 | closed |  | 0.0298 | 0.0248 | closed | v3 |
| W4_2026-12-04_sz002809 | A95 | W4 | event | 0 | sz002809 | 红墙股份 | 2026-12-03 | 2026-12-04 | 2026-12-04 | 6.91 | 2026-12-07 | 2026-12-07 | 6.05 | closed |  | -0.1245 | -0.1295 | closed | v3 |
| W4_2026-12-04_sz002915 | A95 | W4 | event | 0 | sz002915 | 中欣氟材 | 2026-12-03 | 2026-12-04 | 2026-12-04 | 14.43 | 2026-12-07 | 2026-12-07 | 12.48 | closed |  | -0.1351 | -0.1401 | closed | v3 |
| COLD62_2026-12-03_sz001234 |  | COLD62 | event | 0 | sz001234 | 泰慕士 |  | 2026-12-03 | 2026-12-04 | 20.23 | 未核实 | 未核实 | 未核实 | open |  | 未核实 | 未核实 | pending_exit | v3 |
| COLD62_2026-12-03_sz002999 |  | COLD62 | event | 0 | sz002999 | 天禾股份 |  | 2026-12-03 | 2026-12-04 | 5.34 | 未核实 | 未核实 | 未核实 | open |  | 未核实 | 未核实 | pending_exit | v3 |
| COLD62_2026-12-08_sz001234 |  | COLD62 | event | 0 | sz001234 | 泰慕士 |  | 2026-12-08 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | candidate |  | 未核实 | 未核实 | pending_entry | v3 |
| COLD62_2026-12-08_sz002999 |  | COLD62 | event | 0 | sz002999 | 天禾股份 |  | 2026-12-08 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | candidate |  | 未核实 | 未核实 | pending_entry | v3 |

## G_完整性与未核实

- unverified_items：冷门 planned_exit_date/到期日、12-08 入场价、真实竞价指示价、周账净值与等权周收益（事件层不适用）、同股重复入列未去重（泰慕士/天禾各2行，行数≠可成交笔数）。
- no_buy_instruction：1（本报只记录纸面候选/到期/收益）。
- conclusion_one_line：本周 W4 到期平仓2笔扣0.5%净均值-13.48%、累计3笔净均值-8.16%，冷门新入列2行、累计4行全未到期收益未核实，判别计数0、无过线候选。
