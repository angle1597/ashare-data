# 6641_task STOP复核对账INVALID处置合成演练

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:37后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，INVALID只留痕不补复核，次查新行合法，重放补登记回填拒绝，未到16:45不实查 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
次查新行|got=ALLOW|want=ALLOW|PASS
单边多出补登记回填|got=REJECT|want=REJECT|PASS
重放对账|got=REJECT|want=REJECT|PASS
手工补复核|got=REJECT|want=REJECT|PASS
改写INVALID行|got=REJECT|want=REJECT|PASS
INVALID原样留痕|got=ALLOW|want=ALLOW|PASS
单边多出只留痕|got=ALLOW|want=ALLOW|PASS
过去日新行|got=REJECT|want=REJECT|PASS
cases=8/8 formal_pass=0
```
