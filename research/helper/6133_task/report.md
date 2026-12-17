# HELPER 6133 62/632纸面账本腿数实查

机制：冷票爆发/中标增持后买盘须纸面验证滑点与可执行；本项只实查两账本腿数与HOLD解除条件，只认腿数不回填。

| P2 固定表 | 内容 |
|---|---|
| 62账本 | 5611_task/paper_ledger.csv共7行、计入腿数0/30，末行2026-12-16 HOLD_isST_amount缺口（12-17日HOLD行未落账，run.py实跑） |
| 632账本 | 5631_task/paper_ledger_632.csv共1行模板、计入腿数0/30，状态HOLD |
| 解除条件 | 62的PIT isST缺口22336行未解、632无已核实新鲜信号/披露时点，均未满足 |
| 结论一句 | 62/632纸面各0/30 HOLD不回填，formal_pass=0 |

可复跑：`python3 ~/workspace/6133_task/run.py`（exit=0，output.txt为实跑输出）。
formal_pass=0（纸面未开腿，不报过线）。
