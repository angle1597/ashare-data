# HELPER 6503 评分榜URL恢复判定

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定进度实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 无新增完整评分榜URL落盘排除线维持HOLD旧版禁用停逐轮重复只在URL出现时重开,formal_pass=0（6503_task） |

可复跑：`python3 ~/workspace/6503_task/run.py`（exit=0），输出存同目录 output.txt。

```text
scope /home/hatch/workspace/6495_task/output.txt exists True
scope /home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt exists True
recent_task_outputs_checked 75
workbuddy_url_hits []
sharecode_hits 2
editions_on_disk 2026-12-16 only (42 rows, lt60_mainboard 26 per 6495); 12-17/12-18 missing
verdict: 无新增完整分享URL落盘,评分榜排除线维持HOLD旧版禁用缺版不补,停逐轮重复只在URL出现时重开
formal_pass=0
```
formal_pass=0。
