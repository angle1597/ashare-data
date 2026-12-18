# 6698_task 16:30爬取后日线/isST缺口实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 日线731个交易日/2,325,999行 | 2023-12-12~2026-12-17，实查2026-12-18 16:46北京 | 主板日线全量；isST齐全日=当日全部行isST非空（fail-closed） | 16:30后只读计数 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 日线仍最新12-17无12-18行，缺口22,336行不变，62/548/632不解封 |

可复跑命令: `python3 run.py`（只读本地日线，可用 ASHARE_DAILY 覆盖；不跑收益）

- 16:31与16:46两查一致：文件mtime 2026-12-17 17:28北京未变，总行2,325,999，date_max=2026-12-17，无12-18行——今日16:30爬取未落本地（原因未核实）。
- isST齐全724/731天，最后齐全日2026-12-08；缺口2026-12-09~12-17共7天22,336行isST/amount/turnover全空，与基线逐行相同，gap_changed=False。
- 无新源不重复验收；62/548/632维持fail-closed纸面HOLD 0/30。formal_pass=0，无过线候选。

## output.txt

```
now_shanghai=2026-12-18 16:46:59 gate=2026-12-18 16:30 gate_reached=True
data=ashare_mainboard_daily_20231212_20261211.csv.gz exists=True
file_size=88177328 mtime_shanghai=2026-12-17 17:28:57
total_rows=2325999 date_min=2023-12-12 date_max=2026-12-17 trading_days=731
has_2026-12-18=False rows_2026-12-18=0
isST_complete_days=724/731 last_complete_day=2026-12-08
gap_2026-12-09_17_days=7 gap_rows=22336 gap_isST_empty=22336 baseline_gap_empty=22336 gap_changed=False
gap_day 2026-12-09 rows=3192 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-10 rows=3192 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-11 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-14 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-15 rows=3191 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-16 rows=3189 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
gap_day 2026-12-17 rows=3190 isST_nonempty=0 amount_nonempty=0 turnover_nonempty=0
verdict=gap_unchanged_hold unlock_62_548_632=False
note=count_only no_new_source_no_repeat_acceptance returns_not_run
formal_pass=0
```
