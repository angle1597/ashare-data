# 6611_task 62核对登记表与核对行对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:38 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 核对登记表与核对行逐键对账合成8/8任一单边多出INVALID未到16:40不预判 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 核对登记表与核对行逐键对账合成8/8任一单边多出INVALID未到16:40不预判，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK|got=OK
case2|expect=OK|got=OK
case3|expect=INVALID_REGISTRY_EXTRA|got=INVALID_REGISTRY_EXTRA
case4|expect=INVALID_ROW_EXTRA|got=INVALID_ROW_EXTRA
case5|expect=INVALID_DUP|got=INVALID_DUP
case6|expect=INVALID_DUP|got=INVALID_DUP
case7|expect=OK|got=OK
case8|expect=INVALID_REGISTRY_EXTRA|got=INVALID_REGISTRY_EXTRA
synthetic=8/8 key=date+hash_prefix single_side_extra_invalid=1 not_yet_1640_no_prejudge=1
formal_pass=0
```
