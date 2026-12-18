# 6645_task 双时点次日新行登记表与执行记录对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:47后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键date+step与执行键集合一致，任一单边多出INVALID，未到16:40不预判 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
全一致|got=VALID|want=VALID|PASS
登记单边多出|got=INVALID|want=INVALID|PASS
执行单边多出|got=INVALID|want=INVALID|PASS
双空集合|got=VALID|want=VALID|PASS
登记重复键|got=INVALID_DUP|want=INVALID_DUP|PASS
执行重复键|got=INVALID_DUP|want=INVALID_DUP|PASS
step错位|got=INVALID_DUP|want=INVALID_DUP|PASS
date错位|got=INVALID|want=INVALID|PASS
cases=8/8 formal_pass=0
```
