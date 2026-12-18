# 6606_task 62账本核对结果行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:28 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 核对登记键date+哈希前缀合成8/8重放补登记回填拒绝登记缺失无效未到16:40不预判 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 核对登记键date+哈希前缀合成8/8重放补登记回填拒绝登记缺失无效未到16:40不预判，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=VALID|got=VALID
case2|expect=VALID|got=VALID
case3|expect=REJECT_REPLAY|got=REJECT_REPLAY
case4|expect=INVALID_NO_REGISTRY|got=INVALID_NO_REGISTRY
case5|expect=REJECT_BACKFILL|got=REJECT_BACKFILL
case6|expect=INVALID_HASH_PREFIX|got=INVALID_HASH_PREFIX
case7|expect=INVALID_RESULT|got=INVALID_RESULT
case8|expect=VALID|got=VALID
synthetic=8/8 registry_key=date+hash_prefix replay_backfill_rejected=1 not_yet_1640_no_prejudge=1
formal_pass=0
```
