# HELPER 6147 top20容量首板60日档内日均构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日日均首板38.63/日均容量7.56对1-3只日23.28/2.24、0只日23.25/0未验收益，formal_pass=0 |

可复跑：`python3 ~/workspace/6147_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/6132_task/output.txt sha256 7d31837b8cc4be457cf95bdb71b458757fe27c18221ba6b448a6751e5b298b5b
source_days 60 excl_broad_gt100_days 56 2026-09-08 2026-12-08
cap0 days 4 first_board_total 93 avg_first_board_per_day 23.25 capacity_total 0 avg_capacity_per_day 0.0
cap1_3 days 25 first_board_total 582 avg_first_board_per_day 23.28 capacity_total 56 avg_capacity_per_day 2.24
cap_ge4 days 27 first_board_total 1043 avg_first_board_per_day 38.6296 capacity_total 204 avg_capacity_per_day 7.5556
overall_avg_first_board_per_day 30.6786 overall_avg_capacity_per_day 4.6429
note: denominator only; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
