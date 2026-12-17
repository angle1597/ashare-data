# HELPER 6237 top20容量首板500日档内极值日期构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max34于2026-07-21同日首板66、首板max73于2026-07-27同日容量10对1-3只日3/68未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6237_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471
cap0 days 14 capacity_max 0 on 2024-12-25 same_day_first 15 limitup_like 32
cap0 first_max 43 on 2024-12-27 same_day_capacity 0 limitup_like 62
cap1_3 days 106 capacity_max 3 on 2024-11-28 same_day_first 37 limitup_like 82
cap1_3 first_max 68 on 2025-04-14 same_day_capacity 3 limitup_like 94
cap_ge4 days 351 capacity_max 34 on 2026-07-21 same_day_first 66 limitup_like 83
cap_ge4 first_max 73 on 2026-07-27 same_day_capacity 10 limitup_like 100
compare_6232_capacity_extremes ge4 4/34 vs 1_3 1/3 vs cap0 0/0; first extremes ge4 12/73 vs 1_3 7/68 vs cap0 12/43
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
