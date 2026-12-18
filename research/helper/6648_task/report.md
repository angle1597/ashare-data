# 6648_task 评分榜次版新行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:47后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键date单行，双登记拒绝，trigger与次版状态一致才放行，不采集 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
次版在册登记|got=ALLOW|want=ALLOW|PASS
次版缺版登记|got=ALLOW|want=ALLOW|PASS
双登记拒绝|got=REJECT_DUP|want=REJECT_DUP|PASS
在册却trigger|got=REJECT_TRIGGER|want=REJECT_TRIGGER|PASS
缺版未trigger|got=REJECT_TRIGGER|want=REJECT_TRIGGER|PASS
状态未知|got=REJECT_STATUS|want=REJECT_STATUS|PASS
多日各一行|got=ALLOW|want=ALLOW|PASS
trigger缺失|got=REJECT_TRIGGER|want=REJECT_TRIGGER|PASS
cases=8/8 formal_pass=0
```
