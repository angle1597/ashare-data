# HELPER 6167 top20容量首板120日档内日均构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日日均首板42.98/日均容量9.58对1-3只日25.58/2.24、0只日22.40/0未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6167_task/run.py`（exit=0），输出存同目录 output.txt。

```text
excl_broad_gt100 days 109 2026-06-17 2026-12-08 capacity_total 717 first_total 3921
cap0 days 5 avg_first_per_day 22.4 avg_capacity_per_day 0.0 day_share 0.0459 capacity_total 0 capacity_share 0.0 first_total 112 capacity_over_first 0.0
cap1_3 days 38 avg_first_per_day 25.5789 avg_capacity_per_day 2.2368 day_share 0.3486 capacity_total 85 capacity_share 0.1185 first_total 972 capacity_over_first 0.0874
cap_ge4 days 66 avg_first_per_day 42.9848 avg_capacity_per_day 9.5758 day_share 0.6055 capacity_total 632 capacity_share 0.8815 first_total 2837 capacity_over_first 0.2228
overall capacity_over_first 0.1829
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
