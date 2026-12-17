# HELPER 6187 top20容量首板250日档内日均构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日日均首板39.99/日均容量10.75对1-3只日24.20/2.24、0只日23.33/0未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6187_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2025-11-27 2026-12-08 days 250 broad_gt100_days 16
all_days capacity_median 8.0 first_median 37.0 capacity_total 2393 first_total 9961
excl_broad capacity_median 8.0 capacity_range 0 34
excl_broad_gt100 days 234 2025-11-27 2026-12-08 capacity_total 2069 first_total 8548
cap0 days 6 avg_first_per_day 23.3333 avg_capacity_per_day 0.0 day_share 0.0256 capacity_total 0 capacity_share 0.0 first_total 140 capacity_over_first 0.0
cap1_3 days 45 avg_first_per_day 24.2 avg_capacity_per_day 2.2444 day_share 0.1923 capacity_total 101 capacity_share 0.0488 first_total 1089 capacity_over_first 0.0927
cap_ge4 days 183 avg_first_per_day 39.9945 avg_capacity_per_day 10.7541 day_share 0.7821 capacity_total 1968 capacity_share 0.9512 first_total 7319 capacity_over_first 0.2689
overall capacity_over_first 0.242
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
