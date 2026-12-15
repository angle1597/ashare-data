# 4608 62纸面滑点/可执行性台账更新（续4598）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0腿/0周 纸面0/30 | 截至2026-12-15 | 主板，点时isST fail-closed | 无新腿 | 未核实/未核实/未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 无新腿滑点未核实，kill规则不可判定HOLD，formal_pass=0 |

可复跑命令：`python research/helper/4608_topic/run.py`

一侧滑点中位>0.15%降级、满30腿（≥10买/卖）才判定；当前0腿不造数。

## output.txt（原样）

```
paper_ledger_candidates=1
/home/hatch/workspace/goals/goal-4/hidden_files/paper-548
paper_legs=0 paper=0/30 buys=0 sells=0
one_side_slippage_median=未核实 kill_rule=median>0.15%_downgrade judge_after>=30_legs
kill_judgeable=0 verdict=HOLD formal_pass=0
```
