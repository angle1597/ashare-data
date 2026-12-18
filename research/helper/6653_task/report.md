# 6653_task 评分榜次版登记表与积累账本对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 13:57后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记date集合与账本一致，trigger与在册/缺版一致，单边多出INVALID，不采集 |

可复跑命令: `python3 run.py`

机制见 HELPER_TODO 第6653项；只合成校验，未碰真账、未采集、未跑收益。formal_pass=0，无过线候选。

## output.txt

```
全一致|got=VALID|want=VALID|PASS
登记单边多出|got=INVALID|want=INVALID|PASS
账本单边多出|got=INVALID|want=INVALID|PASS
双空|got=VALID|want=VALID|PASS
trigger不一致|got=INVALID|want=INVALID|PASS
在册一致|got=VALID|want=VALID|PASS
缺版一致|got=VALID|want=VALID|PASS
403状态不一致|got=INVALID|want=INVALID|PASS
cases=8/8 formal_pass=0
```
