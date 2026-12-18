# 6650_task 双时点对账INVALID处置合成演练

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 13:57后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，INVALID只留痕不补登记，次日新行合法，重放回填改判拒绝，未到16:40不预判 |

可复跑命令: `python3 run.py`

机制见 HELPER_TODO 第6650项；只合成校验，未碰真账、未采集、未跑收益。formal_pass=0，无过线候选。

## output.txt

```
INVALID只留痕|got=ALLOW|want=ALLOW|PASS
单边多出次日新行|got=ALLOW|want=ALLOW|PASS
同日冒充次日新行|got=REJECT|want=REJECT|PASS
非次日新行|got=REJECT|want=REJECT|PASS
重放对账|got=REJECT|want=REJECT|PASS
回填改判|got=REJECT|want=REJECT|PASS
手工改账|got=REJECT|want=REJECT|PASS
补登记|got=REJECT|want=REJECT|PASS
cases=8/8 formal_pass=0
```
