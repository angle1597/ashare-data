# HELPER 6507 62账本缺行守卫实查

机制：62规则冻结纸面验证须逐日留痕；不回填只留痕。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 62账本止于12-16缺行系逐日落行未接线不回填纸面HOLD 0/30,formal_pass=0（6507_task） |

可复跑：`python3 ~/workspace/6507_task/run.py`（exit=0），输出存同目录 output.txt。

```text
2026-12-08 HOLD_未计入纸面计数 counted 0 code sz001234
2026-12-09 HOLD_isST_amount缺口 counted 0 code -
2026-12-10 HOLD_isST_amount缺口 counted 0 code -
2026-12-11 HOLD_isST_amount缺口 counted 0 code -
2026-12-14 HOLD_isST_amount缺口 counted 0 code -
2026-12-15 HOLD_isST_amount缺口 counted 0 code -
2026-12-16 HOLD_isST_amount缺口 counted 0 code -
ledger_last_date 2026-12-16 has_2026-12-17 False has_2026-12-18 False
guard: date-level, blank HOLD rows never backfilled (audit 2026-12-17); missing 12-17/18 rows = no daily append job wired to ledger, not a data verdict
wiring_next: daily 16:40 job appends one row per trading day: isST gap unresolved -> HOLD blank counted=0; resolved -> candidate row; never rewrite past rows
verdict: 62账本止于12-16无12-17/18行系逐日落行未接线不回填,后续16:40逐日落HOLD行接线,纸面HOLD 0/30
formal_pass=0
```
formal_pass=0。
