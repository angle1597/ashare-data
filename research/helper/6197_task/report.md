# HELPER 6197 top20容量首板500日低容量日构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 剔普涨471日容量0只14日/1-3只106日/≥4只351日后者占容量3378/3615=93.44%未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6197_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29
all_days capacity_median 7.0 first_median 34.0 capacity_total 4039 first_total 18822
excl_broad capacity_median 6 capacity_range 0 34
excl_broad_gt100 days 471 2024-11-18 2026-12-08 capacity_total 3615 first_total 16497
cap0 days 14 avg_first_per_day 23.4286 avg_capacity_per_day 0.0 day_share 0.0297 capacity_total 0 capacity_share 0.0 first_total 328 capacity_over_first 0.0
cap1_3 days 106 avg_first_per_day 24.9717 avg_capacity_per_day 2.2358 day_share 0.2251 capacity_total 237 capacity_share 0.0656 first_total 2647 capacity_over_first 0.0895
cap_ge4 days 351 avg_first_per_day 38.5242 avg_capacity_per_day 9.6239 day_share 0.7452 capacity_total 3378 capacity_share 0.9344 first_total 13522 capacity_over_first 0.2498
overall capacity_over_first 0.2191
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
