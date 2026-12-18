# 6522_task

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 副本7行/6用例 | 2026-12-08~16副本 | 62纸面账本 | 16:40落行 | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 五种拒绝全生效且append前缀性质成立,真账本未动 |
可复跑命令: python research/helper/6522_task/run.py

## 判定
- 在账本副本上五种拒绝全部生效：重放已有日期、同日改价（日期已存在即拒、无原地编辑路径）、空白 HOLD 缺口日回填（早于末行日期）、未来日、决策时点前落行。
- 合法下一 HOLD 行可 append，且旧字节为新文件精确前缀（append-only 前缀性质成立）。
- 真账本未触碰；守卫逻辑须原样进入 16:40 落行脚本（6517 清单），单写者+日期守卫。


## output.txt
```
replay_existing REJECT duplicate_date(replay/same-day-edit)
same_day_reprice REJECT duplicate_date(replay/same-day-edit)
backfill_blank_gap_1210 REJECT backfill_before_last_date(blank-HOLD-gap)
future_date REJECT future_date
before_decision_time REJECT before_decision_time
valid_next_hold ACCEPT append
prefix_property= True old_bytes= 289 new_bytes= 343
note=guard tested on copy only; real ledger untouched; same-day reprice rejected because date already present (append-only, no in-place edit path)
formal_pass=0
```
