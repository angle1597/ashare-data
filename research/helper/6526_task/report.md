# 6526_task W4判别计数检查点账本首行

机制=首板低开反包判别防窥视。按6521规则建计数检查点账本（checkpoint_ledger.csv）并落首行，守卫同6522。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 判别0/50笔 | 2026-12-14~2026-12-17（6500入场窗） | W4带内计入笔；信号日isST缺失fail-closed不计入 | 检查点落行16:40后 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 账本首行已落n=0/50无收益字段五拒绝守卫全生效 |

可复跑命令: python research/helper/6526_task/run.py

## 判定
- 首行（checkpoint_date=2026-12-17，6500数据截至日）：n_counted=0/50，date_range=2026-12-14~2026-12-17，漏斗计数 cand_priceonly=55 / band_priceonly=1 / band_counted=0（带内1笔2026-12-16因isST缺口不可计入，6500）。
- isST齐全天数：6500/6521/6522源文件均未给出该数字，写「未核实」，不编。
- 账本无任何收益字段（无return/pnl/胜率/t/均值列，run.py断言校验）；按6521每10笔或月末只报计数，收益封存至50笔一次性判定。
- 守卫同6522，在账本副本上自测：重放/同日改价/空白HOLD回填/未来日/决策时点（16:40）前五种全REJECT，合法下一行ACCEPT且旧字节为新文件精确前缀（append-only）；真账本未被自测触碰（sha校验）。
- formal_pass=0。

## output.txt
```
ledger_created=checkpoint_ledger.csv
header=checkpoint_date,n_counted,target_n,date_range_start,date_range_end,isST_complete_days,funnel_cand_priceonly,funnel_band_priceonly,funnel_band_counted,note
first_row=2026-12-17,0,50,2026-12-14,2026-12-17,未核实,55,1,0,initial_row;count_only;returns_sealed_until_50
n_counted=0/50 isST_complete_days=未核实 funnel_cand_priceonly=55 funnel_band_priceonly=1 funnel_band_counted=0
return_fields=none (sealed until 50 per 6521)
replay_existing REJECT duplicate_date(replay/same-day-edit)
same_day_reprice REJECT duplicate_date(replay/same-day-edit)
backfill_blank_gap REJECT backfill_before_last_date(blank-HOLD-gap)
future_date REJECT future_date
before_decision_time REJECT before_decision_time
valid_next ACCEPT append
prefix_property=True old_bytes=257 new_bytes=317
real_ledger_untouched_by_guard_tests=True
checkpoint_rule=every_10_counted_or_month_end_count_only (6521)
formal_pass=0
```
