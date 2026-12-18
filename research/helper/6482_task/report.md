# HELPER 6482 top20容量首板500日档内极值日非首板涨停样占当日主板池构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日非首板涨停样占当日非ST主板池0.5587%、首板max日0.8876%对1-3只日1.4663%/0.8455%未验收益,formal_pass=0（6482_task） |

可复跑：`python3 ~/workspace/6482_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 32 first 15 capacity 0 noncapacity_first 15 nonfirst_limitup 17 nonfirst_share_pool 0.005539 nonfirst_share_pool_pct 0.5539 limitup_share_pool_pct_6477 1.0427 first_share_pool_pct_6472 0.4888
cap0 days 14 first_max_day 2024-12-27 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 62 first 43 capacity 0 noncapacity_first 43 nonfirst_limitup 19 nonfirst_share_pool 0.006191 nonfirst_share_pool_pct 0.6191 limitup_share_pool_pct_6477 2.0202 first_share_pool_pct_6472 1.4011
cap1_3 days 106 capacity_max_day 2024-11-28 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 82 first 37 capacity 3 noncapacity_first 34 nonfirst_limitup 45 nonfirst_share_pool 0.014663 nonfirst_share_pool_pct 1.4663 limitup_share_pool_pct_6477 2.6719 first_share_pool_pct_6472 1.2056
cap1_3 days 106 first_max_day 2025-04-14 pool_nonST_mainboard 3075 isST_gap 0 limitup_like 94 first 68 capacity 3 noncapacity_first 65 nonfirst_limitup 26 nonfirst_share_pool 0.008455 nonfirst_share_pool_pct 0.8455 limitup_share_pool_pct_6477 3.0569 first_share_pool_pct_6472 2.2114
cap_ge4 days 351 capacity_max_day 2026-07-21 pool_nonST_mainboard 3043 isST_gap 0 limitup_like 83 first 66 capacity 34 noncapacity_first 32 nonfirst_limitup 17 nonfirst_share_pool 0.005587 nonfirst_share_pool_pct 0.5587 limitup_share_pool_pct_6477 2.7276 first_share_pool_pct_6472 2.1689
cap_ge4 days 351 first_max_day 2026-07-27 pool_nonST_mainboard 3042 isST_gap 0 limitup_like 100 first 73 capacity 10 noncapacity_first 63 nonfirst_limitup 27 nonfirst_share_pool 0.008876 nonfirst_share_pool_pct 0.8876 limitup_share_pool_pct_6477 3.2873 first_share_pool_pct_6472 2.3997
note: denominator bands only; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
