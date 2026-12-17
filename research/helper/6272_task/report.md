# HELPER 6272 top20容量首板500日档内极值日首板容量合计构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日首板加容量100容量占合计34.00%、首板max日83占12.05%对1-3只日7.50%/4.23%未验收益,formal_pass=0（6272_task） |

可复跑：`python3 ~/workspace/6272_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 capacity 0 first 15 first_plus_capacity 15 capacity_share_sum 0.0
cap0 first_max_day 2024-12-27 first 43 capacity 0 first_plus_capacity 43 capacity_share_sum 0.0
cap1_3 days 106 capacity_max_day 2024-11-28 capacity 3 first 37 first_plus_capacity 40 capacity_share_sum 0.075
cap1_3 first_max_day 2025-04-14 first 68 capacity 3 first_plus_capacity 71 capacity_share_sum 0.0423
cap_ge4 days 351 capacity_max_day 2026-07-21 capacity 34 first 66 first_plus_capacity 100 capacity_share_sum 0.34
cap_ge4 first_max_day 2026-07-27 first 73 capacity 10 first_plus_capacity 83 capacity_share_sum 0.1205
note: denominator bands only; capacity_share_sum=capacity/(first+capacity) on extreme days; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
