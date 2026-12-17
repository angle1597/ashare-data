# HELPER 6157 top20容量首板120日低容量日构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 剔普涨109日容量0只5日/1-3只38日/≥4只66日后者占容量632/717=88.15%未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6157_task/run.py`（exit=0），输出存同目录 output.txt。

```text
excl_broad_gt100 days 109 2026-06-17 2026-12-08 capacity_total 717 first_total 3921
cap0 days 5 day_share 0.0459 capacity_total 0 capacity_share 0.0 first_total 112
cap1_3 days 38 day_share 0.3486 capacity_total 85 capacity_share 0.1185 first_total 972
cap_ge4 days 66 day_share 0.6055 capacity_total 632 capacity_share 0.8815 first_total 2837
note: denominator bands only; no forward return, no threshold selected, no filter adopted
formal_pass=0
```
formal_pass=0。
