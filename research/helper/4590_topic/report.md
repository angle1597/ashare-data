# 4590 DAILY汇总更新（4586-4589）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4586-4589四项 | 2026-12-15晚 | 主板，点时isST fail-closed | 无入场 | 未核实/未核实/未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 无新过线，62/548纸面0/30，formal_pass=0 |

可复跑命令：`python research/helper/4590_topic/run.py`

四项全formal_pass=0；次日第一优先：12-16 09:00评分板首采，isST缺口关闭后重跑62五门。DAILY_2026-12-16.md已推。

## output.txt（原样）

```
4586 isST_gap_closed=0 gates_passed=1/5 booked=0 paper=0/30 formal_pass=0
4587 state=TARGET_WINDOW_NOT_YET_OPEN collected_rows=0 collect_days=0 score_use=exclusion_only formal_pass=0
4588 new_legs_this_round=0 verdict=HOLD formal_pass=0
4589 hypotheses_H1_H4=同日一致性不算验证 oos_judgeable=0/4 trials_added=0 verdict=OBSERVE_ONLY formal_pass=0
new_passing_candidate=0 paper_62=0/30 paper_548=0/30 formal_pass=0
next_priority=12-16 09:00评分板首采+isST缺口关闭后重跑62五门
```
