# 495 纸面跟踪周报模板：固定字段定版（对齐469合并模板，不含买入指令）

## P2 固定表（历史背景沿用469/459/442，纸面示例沿用437/424/418；本项无新回测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周（469）；示例周2026-W50纸面累计7行（W4 3行closed、COLD62 4行pending），本周到期平仓2笔、新入列2行 |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08（469）；示例周2026-12-07..2026-12-11、数据截至2026-12-08（未完周），纸面累计自2026-12-01（437） |
| 宇宙与ST/退市口径 | 459/442：主板3446口径、PIT非ST（t-1判定）、前收≥3元、退市股保留面板；冷门沿424沪深主板含退市、逐日PIT isST剔除、上市≥120日、信号日收盘≥3元、近60日无\|R\|>25%、非涨停封死、最近财报不亏，本项不重筛 |
| 入场与离场时点 | EXACT/A95：t-1精确涨停/R≥9.5%、t-2无同定义涨停、rp60≤0.5，t开盘∈[0.96,0.97]×前收，en+1收盘卖；W4 legacy同带（418）；冷门：t+1开盘、持10交易日、入场+10日收盘卖（424），计划到期日未核实不猜填 |
| 成本三列（0.25%/0.5%/1%终值中位，历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423）（469）；周报收益列统一扣0.5%往返 |
| 终值中位p10p90 | 历史EXACT 0.5%：2.7787（p10 2.1006/p90 3.7106）；纸面示例事件层无终值（不复利），不适用 |
| 最大回撤 | 历史EXACT中位-0.2839/-0.3045/-0.3821（0.25%/0.5%/1%，469）；纸面示例未核实（事件层无净值序列） |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013（469） |
| 逐年 | 未核实（438/442未报逐年，沿469） |
| 周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周，469）；纸面示例未核实（未满50笔不判读） |
| 对照组及差值t | 主板等权终值1.338、MDD -0.3055（469）；同期随机对照终值/差值t未核实；冷门455对照B账10万八槽、t未核实；周报ew_weekly_ret/weekly_excess_05仅单仓账填写 |
| 滚动样本外 | 无真滚动样本外；437自2026-12-01为真样本外累计表，满50笔判读才是EXACT样本外判据（442/469） |
| 结论一句 | 周报模板定版：7段84固定字段对齐469（weekly13/judge20逐字、逐行20字段为trades67子集、count_for_judge与442判别、冷门事件层恒0），示例周W4到期2笔净均值-13.48%、累计3笔-8.16%、冷门4行未到期收益未核实，纸面only不含买入指令、自测全过、无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0807b/495_paper_weekly && python3 run.py > output.txt 2>&1`（同时重写同目录 template.md：空白模板＋示例周报）

源文件（本地读）：`helper-0737/469_ledger_merged/`（三模板）、`helper-0717/459_ledger_v2/report.md`、`helper-20261212-0707/455_cold_1slot_ledger/report.md`、`helper-loop/stage/418_w4_paper_log/`、`helper-loop/stage/424_cold_v2_paper/`、`helper-loop/stage/437_oos_paper/oos_cumulative.csv`。下文数字由 run.py 输出原样复制，见同目录 output.txt。

## 模板结构（template.md，7段84字段）

`FIELD_COUNT sections=7 weekly_fields=84 weekly13=13 judge20=20 row_fields=20 schema=v3`

- A_报头（9）：week_id/week_start/week_end/data_cutoff/week_complete/schema_version/paper_only/no_orders/source_files——未完周必须标 week_complete=0，禁止把半周当整周判读。
- B_候选与门状态（15）：strategy/arm/legacy_strategy/ledger_layer、gate_rule/gate_open_days/gate_state_by_day（逐日：冷门记门开闭与 lvl/MA20−1，W4/EXACT记预候选/入带）、pre_candidates_new/candidates_new/in_band_or_listed_new/selected_new/skipped_busy_new/not_selected_new/candidates_cum。
- C_到期与未到期（9）：open_start/entered_new/due_this_week（planned_exit_date 落入本周）/closed_this_week（exit_date 落入本周）/exit_deferred_new/pending_entry_end/pending_exit_end/open_end/next_due（计划日未核实填「未核实」，禁按持有期猜填）。
- D_收益_扣0.5%（17）：本周/累计 closed 数、毛均值、净均值/中位/合计（事件层不复利）、胜率、最好/最差；nav_025/nav_05/nav_1/weekly_ret_05/ew_weekly_ret/weekly_excess_05 与469周账13逐字对齐、仅单仓账填写，事件层填「不适用」（冷门不进周账净值，464规则1/5）。
- E_判别442（10）：count_for_judge_sum/n_exact_closed/n_a95_closed/exact_net_mean_05/exact_weekly_t_vs_ew/n_weeks/verdict/count_basis/n_exact_event_cum/n_a95_event_cum，为469判别20子集；阈值以442为准（满50笔维持净均值≥+0.40%且周t≥1.00、退役净均值≤0.00%或周t≤0.00、其余延长至100笔）。
- F_逐行明细（20）：469 trades67子集（trade_id/arm/legacy_strategy/ledger_layer/count_for_judge/code/name/lu_date/legacy_signal_date/entry_date/entry_price/planned_exit_date/exit_date/exit_price/status/skip_reason/gross_ret/net_ret_05/raw_status/schema_version），列名逐字、顺序同469；状态用459统一枚举、原状态留 raw_status。
- G_完整性与未核实（4）：checks_pass/unverified_items/no_buy_instruction/conclusion_one_line。

填写规则8条写死在 template.md：纸面only不含买入指令；count_for_judge仅 single+EXACT+selected+closed 计1，冷门事件层恒0/arm留空/永不进442判别，W4为 arm=A95 事件层计0；442判别字段不得由冷门行或 nav/total/stock_return 填充；未到期收益填「未核实」、禁浮盈/假设卖出额冒充；门关日入列必须为0；同股重复入列未去重须明示、行数≠可成交笔数。

## 示例周报（2026-W50，数据截至2026-12-08，未完周）

`EXAMPLE W4 candidates_new=0 candidates_cum=3 due=2 closed_week=2 closed_cum=3 net05_mean_week=-13.48% net05_sum_week=-26.96% net05_mean_cum=-8.16% net05_sum_cum=-24.48% pending_entry=0 pending_exit=0 count_for_judge=0`

`EXAMPLE COLD62 candidates_new=2 candidates_cum=4 due=0 closed_week=0 closed_cum=0 net05_mean_week=未核实 net05_sum_week=未核实 net05_mean_cum=未核实 net05_sum_cum=未核实 pending_entry=2 pending_exit=2 count_for_judge=0`

- 门状态：冷门2026-12-07门关（lvl/MA20-1=-0.0243、门前终选1、入列0），2026-12-08门开（+0.0089、门前终选2、入列2：泰慕士 sz001234、天禾股份 sz002999，pending_entry）；W4预候选12-07=3、12-08=14，入带0（418台账计数）。
- 到期：W4本周到期平仓2笔（12-04入场、12-07离场：红墙股份 sz002809 净-12.95%、中欣氟材 sz002915 净-14.01%，437原样），本周净均值-13.48%、合计-26.96%（事件层不复利）；累计3笔净均值-8.16%、合计-24.48%，与437一致。冷门累计4行（12-03两行 pending_exit、12-08两行 pending_entry）0笔到期，收益未核实，next_due未核实。
- 判别：count_for_judge两策略均0，n_exact_closed=0，verdict=RECORD_ONLY（未满50笔不判读），n_a95_event_cum=3。

## 自测（output.txt原样）

- `TEST field_completeness PASS sections=7 fields=84 missing=0 weekly13_judge20_verbatim=1`
- `TEST align_469 PASS nav_fields_in_weekly13=1 judge_fields_in_judge20=1 row_fields_subset_trades67=1`
- `TEST count_for_judge PASS rows=7 all_0=1 cold62_arm_blank_event=1 w4_a95_event=1 judge_n=0`
- `TEST net05_recompute PASS closed=3 net05=gross-0.005 cum_mean=-8.16% cum_sum=-24.48% pending_unverified=4`
- `TEST gate_state PASS cold_gate_closed_listed0=1 cold_gate_open_listed2=1 w4_inband_week=0 pre_candidates_week=17`
- `TEST no_buy_instruction PASS banned_hits=0 paper_only=1 no_orders=1`
- `ALL_TESTS PASS example_week=2026-W50 rows=7 paper_only=1 no_orders=1`

## 未核实与边界

1. 冷门 planned_exit_date/实际到期日、12-08入场价、真实09:25竞价指示价、单仓账周净值与等权周收益均未核实，模板相应格填「未核实/不适用」，实账填入前回源核对、禁猜填。
2. 示例为未完周（数据截至2026-12-08），后续交易日候选/到期未核实；同股重复入列未做持仓去重（泰慕士/天禾各2行，沿424/437），行数≠可成交笔数。
3. 试验计数：0新回测、0参数搜索；模板7段84字段、示例7行、自测6组。本项只定模板与示例，未改459/469/455/418/424/437源账。
4. 纸面研究，不构成投资建议；不动真钱、不下单。
