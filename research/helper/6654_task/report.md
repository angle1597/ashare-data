# 6654_task 本批汇总

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6650-6653四项（非交易样本） | 2026-12-18 13:57后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 6650-6653全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass 全 0。formal_pass=0。

## output.txt

```
6650|checked|合成8/8通过，INVALID只留痕不补登记，次日新行合法，重放回填改判拒绝，未到16:40不预判|formal_pass=0
6651|checked|合成8/8通过，登记键line+review_date与复核键集合一致，任一单边多出INVALID，未到16:45不实查|formal_pass=0
6652|checked|合成8/8通过，次日新行键date+valid_n+invalid_n与INVALID日隔离，回填改判拒绝，不跑收益|formal_pass=0
6653|checked|合成8/8通过，登记date集合与账本一致，trigger与在册/缺版一致，单边多出INVALID，不采集|formal_pass=0
new_pass_candidate=none formal_pass_all=0
paper_hold=62/548/632 HOLD 0/30
```
