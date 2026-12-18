# HELPER 6511 62账本逐日落行接线dry-run

机制：62纸面验证须逐日留痕。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 62账本逐日落行dry-run通过不写账不回填接线16:40当日append,formal_pass=0（6511_task） |

可复跑：`python3 ~/workspace/6511_task/run.py`（exit=0），输出存同目录 output.txt。

```text
ledger_last 2026-12-16 rows 7
dry_run would_append 2026-12-17 HOLD_isST_amount缺口 counted=0 blank_candidate
dry_run would_append 2026-12-18 HOLD_isST_amount缺口 counted=0 blank_candidate
dry_run would_append 2026-12-19 HOLD_isST_amount缺口 counted=0 blank_candidate
dry_run only: ledger not written, past missing rows not backfilled; wiring = daily 16:40 append-if-absent for that trading day only
verdict: 62账本逐日落行dry-run通过只打印不写账不回填,接线口径16:40当日append-if-absent
formal_pass=0
```
formal_pass=0。
