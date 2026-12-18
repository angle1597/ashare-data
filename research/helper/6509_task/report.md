# HELPER 6509 本批汇总

机制：本批汇总。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 6505-6508全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0（6509_task） |

可复跑：`python3 ~/workspace/6509_task/run.py`（exit=0），输出存同目录 output.txt。

```text
6505-6508 all checked: W4 counter wiring pass (gap days count 0), auction chain diagnosed (15:36 = late collector, Release auc is 09:25 source), 62 ledger missing rows = no daily append wiring, 548 next window 2027-04-01
passing candidates: none new; 62/548/632 paper HOLD 0/30; W4 judge 0/50; auction item96 0/20 on research-collector definition, repoint pending
DAILY_2026-12-18 updated
verdict: 6505-6508全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新
formal_pass=0
```
formal_pass=0。
