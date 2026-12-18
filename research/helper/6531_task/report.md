# 6531_task W4账本isST齐全天数销账

机制=判别计数须知可判天数分母。实查本地日线isST齐全交易日数与缺口起止，补6526首行未核实项，只报计数不看收益。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 日线731个交易日/2325999行 | 2023-12-12~2026-12-17 | 主板日线全量；isST齐全日=当日全部行isST非空（100%严格口径，fail-closed） | 不适用（只报计数） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | isST齐全724/731天，缺口仅2026-12-09~12-17共7天22336行全空，W4判别期12-14起4天可判0天 |

可复跑命令: python research/helper/6531_task/run.py

## 对账（只报计数，不跑收益）
- 数据源：本地日线 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（脚本默认此路径，可用环境变量 `ASHARE_DAILY` 覆盖），实查总行数 2,325,999、日期 2023-12-12~2026-12-17、交易日 731 天。
- 定义：isST齐全日 = 当日全部行 isST 非空（占比100%）；可判只认100%档（fail-closed，同6526信号日isST缺失不计入）。漏斗：总交易日731 → isST非空占比>0%的天724 → ≥99%的天724 → =100%齐全724 → 不齐全7。即不存在部分缺失日：要么全齐、要么全空，阈值取99%与100%结果相同。
- 缺口：仅1段，2026-12-09~2026-12-17 共7个交易日（12-09/10/11/14/15/16/17），合计22,336行，isST/amount/turnover 三字段全部为空（逐日行数3192/3192/3191/3191/3191/3189/3190，见output.txt），与已知缺口22336行完全对上。最后齐全日=2026-12-08。
- 6526销账：6526账本首行（checkpoint_date=2026-12-17，n=0/50）isST_complete_days=未核实，现核实为 724/731（截至2026-12-17）；账本本身append-only不回改，本项只补计数分母。
- W4判别期：2026-12-14起至日线最大日2026-12-17共4个交易日，全部落在缺口内，可判（齐全）天数=0，与6526首行 n_counted=0/50 一致——不是无信号，是分母为0、fail-closed不可判。缺口补齐前W4计数无法推进。
- formal_pass=0。

## output.txt
```
data=ashare_mainboard_daily_20231212_20261211.csv.gz
definition=isST_complete_day: all rows that day isST non-empty (100%); judgeable only at 100% (fail-closed)
total_rows=2325999
date_min=2023-12-12 date_max=2026-12-17
funnel_total_trading_days=731
funnel_days_any_isST_gt0pct=724
funnel_days_isST_ge99pct=724
funnel_days_isST_complete_100pct=724
funnel_days_incomplete=7
isST_complete_days=724/731
gap_rows_isST_empty=22336
gap_segments=1
gap_segment_1=2026-12-09..2026-12-17 trading_days=7 rows_total=22336 rows_isST_empty=22336
incomplete_day 2026-12-09 rows=3192 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-10 rows=3192 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-11 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-14 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-15 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-16 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
incomplete_day 2026-12-17 rows=3190 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
last_complete_day=2026-12-08
w4_period=2026-12-14..2026-12-17 trading_days=4 judgeable_complete_days=0
w4_days_detail=2026-12-14:incomplete(0/3191),2026-12-15:incomplete(0/3191),2026-12-16:incomplete(0/3189),2026-12-17:incomplete(0/3190)
note=6526_first_row_isST_complete_days_未核实 -> now verified above; count_only returns_not_run
formal_pass=0
```
