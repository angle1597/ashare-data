# 6632_task 冲突统计INVALID次日新行与统计行衔接合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:17后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，次日新行键与INVALID日隔离，回填改判拒绝，不跑收益 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰。

## output.txt

```
次日新行合法|got=VALID|want=VALID|PASS
次日键不同计数|got=VALID|want=VALID|PASS
同日原行留痕|got=VALID|want=VALID|PASS
同日改判|got=REJECT_REJUDGE|want=REJECT_REJUDGE|PASS
回填标记|got=REJECT_BACKFILL|want=REJECT_BACKFILL|PASS
重复键|got=REJECT_DUP|want=REJECT_DUP|PASS
过去日期新行|got=REJECT_PAST|want=REJECT_PAST|PASS
次日加再下一日|got=VALID|want=VALID|PASS
cases=8/8 formal_pass=0
```
