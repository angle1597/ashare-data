# 4601 62纸面信号isST缺口复核（续4596）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（HOLD） | 2026-12-09至12-15 | 主板含退市，点时isST缺失fail-closed | 未入场 | 未核实/未核实/未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | isST缺口未关闭，HOLD不入账，formal_pass=0 |

可复跑命令：`python research/helper/4601_topic/run.py`

isST 5日15957行全缺（今日0/3191），五门1/5 unchanged，booked=0，纸面0/30。缺口关闭前不重跑五门、不造数。

## output.txt（原样）

```
max_date=2026-12-15
2026-12-09 rows=3192 isST_missing=3192 isST_present=0
2026-12-10 rows=3192 isST_missing=3192 isST_present=0
2026-12-11 rows=3191 isST_missing=3191 isST_present=0
2026-12-14 rows=3191 isST_missing=3191 isST_present=0
2026-12-15 rows=3191 isST_missing=3191 isST_present=0
gap_days=5 gap_rows=15957 isST_missing_total=15957
isST_gap_closed=0 gates_passed=1/5 booked=0 paper=0/30 formal_pass=0
verdict=HOLD
```
