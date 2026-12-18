# HELPER 6487 top20容量首板500日档内极值日非涨停样占当日主板池构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日非涨停样占当日非ST主板池97.2724%、首板max日96.7127%对1-3只日97.3281%/96.9431%未验收益,formal_pass=0（6487_task） |

可复跑：`python3 ~/workspace/6487_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 32 first 15 capacity 0 noncapacity_first 15 non_limitup 3037 non_limitup_share_pool 0.989573 non_limitup_share_pool_pct 98.9573 limitup_share_pool_pct_6477 1.0427 nonfirst_share_pool_pct_6482 0.5539
cap0 days 14 first_max_day 2024-12-27 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 62 first 43 capacity 0 noncapacity_first 43 non_limitup 3007 non_limitup_share_pool 0.979798 non_limitup_share_pool_pct 97.9798 limitup_share_pool_pct_6477 2.0202 nonfirst_share_pool_pct_6482 0.6191
cap1_3 days 106 capacity_max_day 2024-11-28 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 82 first 37 capacity 3 noncapacity_first 34 non_limitup 2987 non_limitup_share_pool 0.973281 non_limitup_share_pool_pct 97.3281 limitup_share_pool_pct_6477 2.6719 nonfirst_share_pool_pct_6482 1.4663
cap1_3 days 106 first_max_day 2025-04-14 pool_nonST_mainboard 3075 isST_gap 0 limitup_like 94 first 68 capacity 3 noncapacity_first 65 non_limitup 2981 non_limitup_share_pool 0.969431 non_limitup_share_pool_pct 96.9431 limitup_share_pool_pct_6477 3.0569 nonfirst_share_pool_pct_6482 0.8455
cap_ge4 days 351 capacity_max_day 2026-07-21 pool_nonST_mainboard 3043 isST_gap 0 limitup_like 83 first 66 capacity 34 noncapacity_first 32 non_limitup 2960 non_limitup_share_pool 0.972724 non_limitup_share_pool_pct 97.2724 limitup_share_pool_pct_6477 2.7276 nonfirst_share_pool_pct_6482 0.5587
cap_ge4 days 351 first_max_day 2026-07-27 pool_nonST_mainboard 3042 isST_gap 0 limitup_like 100 first 73 capacity 10 noncapacity_first 63 non_limitup 2942 non_limitup_share_pool 0.967127 non_limitup_share_pool_pct 96.7127 limitup_share_pool_pct_6477 3.2873 nonfirst_share_pool_pct_6482 0.8876
note: denominator bands only; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
