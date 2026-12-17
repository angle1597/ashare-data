# HELPER 6302 top20容量首板500日档内极值日容量非容量差绝对值占首板构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4只日容量max日容量非容量差绝对值占首板3.03%、首板max日72.60%对1-3只日83.78%/91.18%未验收益,formal_pass=0（6302_task） |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-0217-1218/6302_task/run.py`（exit=0），输出存同目录 output.txt。

```text
window 2024-11-18 2026-12-08 days 500 broad_gt100_days 29 excl_broad_days 471 broad_line limitup_like>100
cap0 days 14 capacity_max_day 2024-12-25 limitup_like 32 first 15 capacity 0 noncap_first 15 cap_minus_noncap -15 abs_cap_minus_noncap 15 absdiff_share_first 1.0 absdiff_share_limitup_6297 0.4688 diff_share_first_6292 -1.0
cap0 days 14 first_max_day 2024-12-27 limitup_like 62 first 43 capacity 0 noncap_first 43 cap_minus_noncap -43 abs_cap_minus_noncap 43 absdiff_share_first 1.0 absdiff_share_limitup_6297 0.6935 diff_share_first_6292 -1.0
cap1_3 days 106 capacity_max_day 2024-11-28 limitup_like 82 first 37 capacity 3 noncap_first 34 cap_minus_noncap -31 abs_cap_minus_noncap 31 absdiff_share_first 0.8378 absdiff_share_limitup_6297 0.378 diff_share_first_6292 -0.8378
cap1_3 days 106 first_max_day 2025-04-14 limitup_like 94 first 68 capacity 3 noncap_first 65 cap_minus_noncap -62 abs_cap_minus_noncap 62 absdiff_share_first 0.9118 absdiff_share_limitup_6297 0.6596 diff_share_first_6292 -0.9118
cap_ge4 days 351 capacity_max_day 2026-07-21 limitup_like 83 first 66 capacity 34 noncap_first 32 cap_minus_noncap 2 abs_cap_minus_noncap 2 absdiff_share_first 0.0303 absdiff_share_limitup_6297 0.0241 diff_share_first_6292 0.0303
cap_ge4 days 351 first_max_day 2026-07-27 limitup_like 100 first 73 capacity 10 noncap_first 63 cap_minus_noncap -53 abs_cap_minus_noncap 53 absdiff_share_first 0.726 absdiff_share_limitup_6297 0.53 diff_share_first_6292 -0.726
note: denominator bands only; absdiff_share_first=abs(capacity-noncap_first)/first on extreme days; no forward return, no filter adopted
formal_pass=0
```
formal_pass=0。
