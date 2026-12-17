# HELPER 6467 top20容量首板500日档内极值日非容量首板占当日主板池构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日非容量首板占当日非ST主板池1.0516%、首板max日2.0710%对1-3只日1.1079%/2.1138%未验收益,formal_pass=0（6467_task） |

可复跑：`python3 ~/workspace/6467_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 32 first 15 capacity 0 noncapacity_first 15 noncapacity_share_pool 0.004888 noncapacity_share_pool_pct 0.4888 capacity_share_pool_pct_6462 0.0
cap0 days 14 first_max_day 2024-12-27 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 62 first 43 capacity 0 noncapacity_first 43 noncapacity_share_pool 0.014011 noncapacity_share_pool_pct 1.4011 capacity_share_pool_pct_6462 0.0
cap1_3 days 106 capacity_max_day 2024-11-28 pool_nonST_mainboard 3069 isST_gap 0 limitup_like 82 first 37 capacity 3 noncapacity_first 34 noncapacity_share_pool 0.011079 noncapacity_share_pool_pct 1.1079 capacity_share_pool_pct_6462 0.0978
cap1_3 days 106 first_max_day 2025-04-14 pool_nonST_mainboard 3075 isST_gap 0 limitup_like 94 first 68 capacity 3 noncapacity_first 65 noncapacity_share_pool 0.021138 noncapacity_share_pool_pct 2.1138 capacity_share_pool_pct_6462 0.0976
cap_ge4 days 351 capacity_max_day 2026-07-21 pool_nonST_mainboard 3043 isST_gap 0 limitup_like 83 first 66 capacity 34 noncapacity_first 32 noncapacity_share_pool 0.010516 noncapacity_share_pool_pct 1.0516 capacity_share_pool_pct_6462 1.1173
cap_ge4 days 351 first_max_day 2026-07-27 pool_nonST_mainboard 3042 isST_gap 0 limitup_like 100 first 73 capacity 10 noncapacity_first 63 noncapacity_share_pool 0.02071 noncapacity_share_pool_pct 2.071 capacity_share_pool_pct_6462 0.3287
note: denominator bands only; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
