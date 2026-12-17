# HELPER 6217 top20容量首板500日档内首板四分位构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日首板p25/p75=29/47(IQR18)对1-3只日18.25/29(IQR10.75)、0只日16.75/27.75未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6217_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29
all_days capacity_median 7.0 first_median 34.0 capacity_total 4039 first_total 18822
excl_broad capacity_median 6 capacity_range 0 34
excl_broad_gt100 days 471 2024-11-18 2026-12-08 capacity_total 3615 first_total 16497
cap0 days 14 median_first_per_day 23.0 median_capacity_per_day 0.0 avg_first_per_day 23.4286 avg_capacity_per_day 0.0 day_share 0.0297 capacity_total 0 capacity_share 0.0 first_total 328 capacity_over_first 0.0
cap1_3 days 106 median_first_per_day 23.0 median_capacity_per_day 2.0 avg_first_per_day 24.9717 avg_capacity_per_day 2.2358 day_share 0.2251 capacity_total 237 capacity_share 0.0656 first_total 2647 capacity_over_first 0.0895
cap_ge4 days 351 median_first_per_day 37 median_capacity_per_day 8 avg_first_per_day 38.5242 avg_capacity_per_day 9.6239 day_share 0.7452 capacity_total 3378 capacity_share 0.9344 first_total 13522 capacity_over_first 0.2498
overall capacity_over_first 0.2191
cap0 first_p25 16.75 first_median 23.0 first_p75 27.75 first_iqr 11.0 method linear_interpolation
cap1_3 first_p25 18.25 first_median 23.0 first_p75 29.0 first_iqr 10.75 method linear_interpolation
cap_ge4 first_p25 29.0 first_median 37 first_p75 47.0 first_iqr 18.0 method linear_interpolation
compare_6212_median_ge4 first 37 capacity 8 vs 1_3 first 23 capacity 2 vs cap0 first 23 capacity 0
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
