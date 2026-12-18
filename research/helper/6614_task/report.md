# 6614_task 本批汇总

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6610-6613四项（非交易样本） | 2026-12-18 12:38 | 见各子项 | 不适用（汇总） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 6610-6613全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass 全 0。formal_pass=0。

## output.txt

```
6610|checked|STOP告警登记键line+missing集合合成8/8重复登记拒绝告警缺登记无效未到16:45不实查|formal_pass=0
6611|checked|核对登记表与核对行逐键对账合成8/8任一单边多出INVALID未到16:40不预判|formal_pass=0
6612|checked|判定登记与积累账本逐日对账合成8/8trigger与在册缺版一致单边多出INVALID不采集|formal_pass=0
6613|checked|合并统计行四字段冻结合成8/8valid_n等于计入集合INVALID不得入集合不跑收益|formal_pass=0
new_pass_candidate=none formal_pass_all=0
paper_hold=62/548/632 0/30
formal_pass=0
```
