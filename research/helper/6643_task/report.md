# 6643_task 评分榜次版INVALID次版新行与复核行衔接合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:37后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，INVALID日复核trigger与顺延时点须与次版在册/缺版一致，缺复核行拒绝，不采集 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰，不采集、不跑收益。

## output.txt

```
次版在册衔接|got=ALLOW|want=ALLOW|PASS
次版缺版衔接|got=ALLOW|want=ALLOW|PASS
缺复核行|got=REJECT_NO_REVIEW|want=REJECT_NO_REVIEW|PASS
trigger未触发顺延|got=REJECT_TRIGGER|want=REJECT_TRIGGER|PASS
顺延时点错位|got=REJECT_DEFER|want=REJECT_DEFER|PASS
次版状态未知|got=REJECT_STATUS|want=REJECT_STATUS|PASS
顺延早于次版|got=REJECT_DEFER|want=REJECT_DEFER|PASS
复核行空字段|got=REJECT_TRIGGER|want=REJECT_TRIGGER|PASS
cases=8/8 formal_pass=0
```
