# 6618_task 冲突合并统计行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:47 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合并统计登记键date+valid_n+invalid_n合成8/8重复登记拒绝统计缺登记无效不跑收益 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 合并统计登记键date+valid_n+invalid_n合成8/8重复登记拒绝统计缺登记无效不跑收益，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK|got=OK
case2|expect=REJECT_DUP|got=REJECT_DUP
case3|expect=OK|got=OK
case4|expect=OK|got=OK
case5|expect=VALID|got=VALID
case6|expect=INVALID_NO_REGISTRY|got=INVALID_NO_REGISTRY
case7|expect=INVALID_NO_REGISTRY|got=INVALID_NO_REGISTRY
case8|expect=REJECT_DUP|got=REJECT_DUP
synthetic=8/8 registry_key=date+valid_n+invalid_n dup=REJECT missing_registry=INVALID no_return_run=1
formal_pass=0
```
