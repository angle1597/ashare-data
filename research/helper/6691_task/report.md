# 6691_task STOP次查新行登记去重守卫合成校验

机制：6686合法新行须登记防重放双复核；登记键line+review_date、重复登记拒绝、复核缺登记无效，只打印，未到16:45不实查。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 15:07轮 | 不适用（合成副本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，登记键line+review_date唯一，重复登记拒绝，复核缺登记无效，未到16:45不实查 |

可复跑命令: `python3 run.py`（只打印合成校验，真账未碰，未跑收益）

- 结论：合成8/8通过，登记键line+review_date唯一，重复登记拒绝，复核缺登记无效，未到16:45不实查。formal_pass=0，无新过线候选（非策略结论，未触发五线/分半门槛）。

## output.txt

```
次查新行登记62|got=OK|want=OK|PASS
同日另一line登记548|got=OK|want=OK|PASS
重复登记同键拒绝|got=REJECT_DUP|want=REJECT_DUP|PASS
已登记复核放行|got=OK|want=OK|PASS
未登记复核无效|got=INVALID_NO_REG|want=INVALID_NO_REG|PASS
非法line拒绝|got=REJECT_BAD_LINE|want=REJECT_BAD_LINE|PASS
INVALID日旧键不串次查|got=INVALID_NO_REG|want=INVALID_NO_REG|PASS
次查新键独立登记|got=OK|want=OK|PASS
synthetic=8/8
formal_pass=0
```
