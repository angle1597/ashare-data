# HELPER 6292 top20容量首板500日档内极值日容量与非容量首板差占首板构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日容量减非容量首板差占首板3.03%、首板max日-72.60%对1-3只日-83.78%/-91.18%未验收益,formal_pass=0（6292_task） |

可复跑：`python3 ~/workspace/6292_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 first 15 capacity 0 noncap_first 15 cap_minus_noncap -15 diff_share_first -1.0 capacity_share_first_6287 0.0 noncap_share_first_6282 1.0
cap0 days 14 first_max_day 2024-12-27 first 43 capacity 0 noncap_first 43 cap_minus_noncap -43 diff_share_first -1.0 capacity_share_first_6287 0.0 noncap_share_first_6282 1.0
cap1_3 days 106 capacity_max_day 2024-11-28 first 37 capacity 3 noncap_first 34 cap_minus_noncap -31 diff_share_first -0.8378 capacity_share_first_6287 0.0811 noncap_share_first_6282 0.9189
cap1_3 days 106 first_max_day 2025-04-14 first 68 capacity 3 noncap_first 65 cap_minus_noncap -62 diff_share_first -0.9118 capacity_share_first_6287 0.0441 noncap_share_first_6282 0.9559
cap_ge4 days 351 capacity_max_day 2026-07-21 first 66 capacity 34 noncap_first 32 cap_minus_noncap 2 diff_share_first 0.0303 capacity_share_first_6287 0.5152 noncap_share_first_6282 0.4848
cap_ge4 days 351 first_max_day 2026-07-27 first 73 capacity 10 noncap_first 63 cap_minus_noncap -53 diff_share_first -0.726 capacity_share_first_6287 0.137 noncap_share_first_6282 0.863
note: denominator bands only; diff_share_first=(capacity-noncap_first)/first on extreme days; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
