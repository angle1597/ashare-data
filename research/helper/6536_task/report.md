# 6536_task W4计数账本补记行

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本2行（首行+补记行） | 判别期2026-12-14~17，补记日2026-12-18 | W4计数账本，isST齐全724/731日（6531） | 不适用（只报计数） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 补记行已append（724/731、判别期可判0天、n=0/50），旧行未改五拒绝守卫全生效 |

可复跑命令: `python research/helper/6536_task/run.py`

## 补记结论

机制：首板低开反包判别防窥视，计数分母须可审计。6526首行isST_complete_days=未核实，6531已销账为724/731，本项append补记行（checkpoint_ledger.csv，首行原文保留、旧字节为新文件精确前缀257→388B）：

- 补记行：`2026-12-18,0,50,2026-12-14,2026-12-17,724/731,55,1,0,supplement_6531;judgeable_days_in_period=0;count_only;returns_sealed_until_50`。checkpoint_date=销账日2026-12-18，判别期仍12-14~17，漏斗55/1/0不变，n=0/50。
- 含义不变：判别期4个交易日全落isST缺口（12-09~17共7天22,336行），可判0天，n=0是分母为0的fail-closed，不是无信号；缺口补齐前W4计数无法推进。
- 无收益字段（表头经禁用词断言），收益封存至50笔（6521）；守卫同6522，副本五拒绝（重放/同日改/回填/未来日/决策时点前）全生效、合法下一行可append且前缀性质成立，真账本未被自测触碰。账本已存在且不同则拒绝覆盖。
- formal_pass=0。

## output.txt

```
supplement_append ACCEPT append
prefix_property=True old_bytes=257 new_bytes=388
ledger_written=checkpoint_ledger.csv rows=2 (first+supplement)
first_row=2026-12-17,0,50,2026-12-14,2026-12-17,未核实,55,1,0,initial_row;count_only;returns_sealed_until_50
supplement_row=2026-12-18,0,50,2026-12-14,2026-12-17,724/731,55,1,0,supplement_6531;judgeable_days_in_period=0;count_only;returns_sealed_until_50
n_counted=0/50 isST_complete_days=724/731 judgeable_days_in_period=0 funnel=55/1/0
return_fields=none (sealed until 50 per 6521)
replay_existing REJECT duplicate_date(replay/same-day-edit)
same_day_edit REJECT duplicate_date(replay/same-day-edit)
backfill_blank_gap REJECT backfill_before_last_date(blank-HOLD-gap)
future_date REJECT future_date
before_decision_time REJECT before_decision_time
valid_next ACCEPT append
prefix_property=True old_bytes=388 new_bytes=446
real_ledger_untouched_by_guard_tests=True
formal_pass=0
```
