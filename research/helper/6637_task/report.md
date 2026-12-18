# 6637_task 冲突统计次日新行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:27后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键date+valid_n+invalid_n唯一，重复登记拒绝，统计缺登记无效，不跑收益 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
次日新行登记|got=ALLOW|want=ALLOW|PASS
同键重复登记|got=REJECT_DUP|want=REJECT_DUP|PASS
统计缺登记|got=INVALID_NO_REG|want=INVALID_NO_REG|PASS
同日改数新键|got=ALLOW|want=ALLOW|PASS
统计重复行|got=REJECT_DUP|want=REJECT_DUP|PASS
空登记空统计|got=ALLOW|want=ALLOW|PASS
仅登记未统计|got=ALLOW|want=ALLOW|PASS
INVALID日键隔离|got=ALLOW|want=ALLOW|PASS
cases=8/8 formal_pass=0
```
