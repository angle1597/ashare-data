# 6633_task 评分榜次版登记表与积累账本对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:17后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记date集合与账本一致，trigger与在册/缺版一致，单边多出INVALID，不采集 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰。

## output.txt

```
在册一致|got=VALID|want=VALID|PASS
缺版一致|got=VALID|want=VALID|PASS
两日一致|got=VALID|want=VALID|PASS
登记单边多出|got=INVALID|want=INVALID|PASS
账本单边多出|got=INVALID|want=INVALID|PASS
trigger不一致|got=INVALID_TRIGGER|want=INVALID_TRIGGER|PASS
登记重复date|got=INVALID_DUP|want=INVALID_DUP|PASS
双空|got=VALID|want=VALID|PASS
cases=8/8 formal_pass=0
```
