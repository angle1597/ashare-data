# HELPER 6502 冷门纸面判别进度实查

注：62账本HOLD行止于2026-12-16，无12-17行；按日期级守卫不回填，缺行本身留痕。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定进度实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 99项62纸面0计入候选数与枯竭占比因isST缺口不可判未满3个月只报进度,formal_pass=0（6502_task） |

可复跑：`python3 ~/workspace/6502_task/run.py`（exit=0），输出存同目录 output.txt。

```text
2026-12-08 HOLD_未计入纸面计数 counted 0 code sz001234
2026-12-09 HOLD_isST_amount缺口 counted 0 code -
2026-12-10 HOLD_isST_amount缺口 counted 0 code -
2026-12-11 HOLD_isST_amount缺口 counted 0 code -
2026-12-14 HOLD_isST_amount缺口 counted 0 code -
2026-12-15 HOLD_isST_amount缺口 counted 0 code -
2026-12-16 HOLD_isST_amount缺口 counted 0 code -
ledger_rows_from_1214 3 counted_sum 0
daily_max_date 2026-12-17 isST_gap_from_1209 22336
window 2026-12-14..~2027-03-14 (3 months); elapsed trading days on disk 12-14,15,16,17 =4, 12-18 in progress no daily row
candidate_count unverified (isST/amount gap, HOLD rows blank, not backfilled); exhaustion_ratio unverified (HOLD day != exhausted day)
verdict: 99项62纸面0计入,候选数/枯竭占比因isST缺口不可判,未满3个月只报进度不改规则
formal_pass=0
```
formal_pass=0。
