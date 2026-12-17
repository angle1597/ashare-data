# HELPER 6262 top20容量首板500日档内极值日非首板涨停样构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日非首板涨停样17占20.48%、首板max日27占27.00%对1-3只日54.88%/27.66%未验收益,formal_pass=0（6262_task） |

可复跑：`python3 ~/workspace/6262_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 capacity 0 first 15 limitup_like 32 nonfirst_limitup 17 nonfirst_share_limitup 0.5312
cap0 first_max_day 2024-12-27 first 43 capacity 0 limitup_like 62 nonfirst_limitup 19 nonfirst_share_limitup 0.3065
cap1_3 days 106 capacity_max_day 2024-11-28 capacity 3 first 37 limitup_like 82 nonfirst_limitup 45 nonfirst_share_limitup 0.5488
cap1_3 first_max_day 2025-04-14 first 68 capacity 3 limitup_like 94 nonfirst_limitup 26 nonfirst_share_limitup 0.2766
cap_ge4 days 351 capacity_max_day 2026-07-21 capacity 34 first 66 limitup_like 83 nonfirst_limitup 17 nonfirst_share_limitup 0.2048
cap_ge4 first_max_day 2026-07-27 first 73 capacity 10 limitup_like 100 nonfirst_limitup 27 nonfirst_share_limitup 0.27
note: denominator bands only; nonfirst_share_limitup=(limitup_like-first)/limitup_like on extreme days; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
