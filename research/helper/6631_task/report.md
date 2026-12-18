# 6631_task STOP次查复核行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8情形（非交易样本） | 2026-12-18 13:17后合成 | 不适用（合成守卫，非交易样本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键line+review_date唯一，重复登记拒绝，复核缺登记无效，未到16:45不实查 |

可复跑命令: `python3 run.py`

无新过线候选，formal_pass=0。未到相关时点不预判/不实查，真账真源未碰。

## output.txt

```
单行已登记|got=VALID|want=VALID|PASS
两日各一行|got=VALID|want=VALID|PASS
重复登记|got=REJECT_DUP_REG|want=REJECT_DUP_REG|PASS
双复核行|got=REJECT_DUP_ROW|want=REJECT_DUP_ROW|PASS
复核缺登记|got=INVALID_NO_REG|want=INVALID_NO_REG|PASS
登记孤行|got=INVALID_ORPHAN_REG|want=INVALID_ORPHAN_REG|PASS
日期错位|got=INVALID_NO_REG|want=INVALID_NO_REG|PASS
双空|got=VALID|want=VALID|PASS
cases=8/8 formal_pass=0
```
