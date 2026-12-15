# 4588 62纸面滑点/可执行性台账（续4578）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0腿/0周 | 纸面期至今 | 主板，62冻结规则 | 无新腿 | 未核实/未核实/未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 无新腿HOLD，滑点未核实，formal_pass=0 |

可复跑命令：`python research/helper/4588_topic/run.py`

paper_legs=0（0/30），一侧滑点中位未核实；kill规则不变：中位>0.15%降级、满30腿判定。

## output.txt（原样）

```
paper_legs=0 buys=0 sells=0 paper=0/30
one_side_slippage_median=未核实(无腿) kill_rule=median>0.15% downgrade, judge_at>=30 legs
new_legs_this_round=0 verdict=HOLD formal_pass=0
```
