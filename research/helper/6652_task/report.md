# 6652_task 冲突统计INVALID次日新行与统计行衔接合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 13:57后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，次日新行键date+valid_n+invalid_n与INVALID日隔离，回填改判拒绝，不跑收益 |

可复跑命令: `python3 run.py`

机制见 HELPER_TODO 第6652项；只合成校验，未碰真账、未采集、未跑收益。formal_pass=0，无过线候选。

## output.txt

```
次日新行隔离|got=ALLOW|want=ALLOW|PASS
INVALID日同日新行|got=REJECT|want=REJECT|PASS
回填改判|got=REJECT|want=REJECT|PASS
过去日期|got=REJECT|want=REJECT|PASS
valid_n为0次日|got=ALLOW|want=ALLOW|PASS
invalid_n为0次日|got=ALLOW|want=ALLOW|PASS
负计数|got=REJECT|want=REJECT|PASS
键字段缺失|got=REJECT|want=REJECT|PASS
cases=8/8 formal_pass=0
```
