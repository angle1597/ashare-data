# 6693_task 评分榜次版对账INVALID处置合成演练

机制：6688对账INVALID须只留痕不补判；登记单边/账本单边/补登记回填三情形守卫，副本只打印不采集。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成8例（非交易样本） | 2026-12-18 15:07轮 | 不适用（合成副本） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成8/8通过，INVALID只留痕不补判，登记/账本单边与补登记回填拒绝，次版新行合法，不采集 |

可复跑命令: `python3 run.py`（只打印合成校验，真账未碰，未跑收益）

- 结论：合成8/8通过，INVALID只留痕不补判，登记/账本单边与补登记回填拒绝，次版新行合法，不采集。formal_pass=0，无新过线候选（非策略结论，未触发五线/分半门槛）。

## output.txt

```
登记账本一致VALID|got=VALID|want=VALID|PASS
登记单边多出INVALID只留痕|got=INVALID_ONLY_TRACE|want=INVALID_ONLY_TRACE|PASS
账本单边多出INVALID只留痕|got=INVALID_ONLY_TRACE|want=INVALID_ONLY_TRACE|PASS
INVALID日补登记回填拒绝|got=REJECT_BACKFILL|want=REJECT_BACKFILL|PASS
次版新日新行合法|got=OK_NEW|want=OK_NEW|PASS
空对空VALID|got=VALID|want=VALID|PASS
单边差集可定位|got=['2026-12-21']|want=['2026-12-21']|PASS
INVALID不自动改账本|got=INVALID_ONLY_TRACE|want=INVALID_ONLY_TRACE|PASS
synthetic=8/8
formal_pass=0
```
