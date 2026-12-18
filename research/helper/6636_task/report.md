# 6636_task STOP复核登记表与复核行对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:27后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键line+review_date与复核键集合一致，任一单边多出INVALID，未到16:45不实查 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
全一致|got=VALID|want=VALID|PASS
登记单边多出|got=INVALID|want=INVALID|PASS
复核单边多出|got=INVALID|want=INVALID|PASS
双空集合|got=VALID|want=VALID|PASS
登记重复键|got=INVALID_DUP|want=INVALID_DUP|PASS
复核重复键|got=INVALID_DUP|want=INVALID_DUP|PASS
line错位|got=INVALID|want=INVALID|PASS
review_date错位|got=INVALID|want=INVALID|PASS
cases=8/8 formal_pass=0
```
