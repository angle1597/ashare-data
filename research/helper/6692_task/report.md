# 6692_task 冲突统计INVALID次日新行与统计行衔接合成校验

机制：6687只留痕后次日新行须与统计去重键衔接防双计；新行键date+valid_n+invalid_n与INVALID日隔离、回填改判拒绝，副本只打印不跑收益。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 15:07轮 | 不适用（合成副本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，次日新行键date+valid_n+invalid_n与INVALID日隔离，回填改判拒绝，不跑收益 |

可复跑命令: `python3 run.py`（只打印合成校验，真账未碰，未跑收益）

- 结论：合成8/8通过，次日新行键date+valid_n+invalid_n与INVALID日隔离，回填改判拒绝，不跑收益。formal_pass=0，无新过线候选（非策略结论，未触发五线/分半门槛）。

## output.txt

```
INVALID日统计行留痕|got=OK|want=OK|PASS
INVALID日回填改判拒绝|got=REJECT_BACKFILL_INVALID_DAY|want=REJECT_BACKFILL_INVALID_DAY|PASS
次日新行登记|got=OK|want=OK|PASS
次日同键重放拒绝|got=REJECT_DUP|want=REJECT_DUP|PASS
次日不同计数新键|got=OK|want=OK|PASS
INVALID不计入valid合计|got=3|want=3|PASS
INVALID日键隔离保留|got=INVALID|want=INVALID|PASS
次日行状态VALID|got=VALID|want=VALID|PASS
synthetic=8/8
formal_pass=0
```
