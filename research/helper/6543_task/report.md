# 6543_task 评分榜12-21版落行dry-run

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本3行副本/二情形（非交易样本） | 版次日2026-12-21（12-19/20周末跳过） | 评分榜排除清单，主板口径同6533；只排除不作买入信号 | 版次日约09:00榜更新后（S1） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 12-21在册/缺版二情形副本dry-run均守卫ACCEPT且前缀成立、重放与回填全拒绝，真账本哈希不变 |

可复跑命令: `python research/helper/6543_task/run.py`（副本只打印，不采集、不真落行、不改定时任务）

## dry-run（按6538 S1-S8，账本=6533 scoreboard_ledger.csv 3行：12-16在册/12-17缺版/12-18在册，重叠1只）
- 情形A在册：12-21 09:00后采集（S1/S2）→现算行数/<60/<60主板/对12-18版重叠（S3，dry-run占位未核实、不编数）→单写者守卫append（S4）；副本4行、旧字节364为精确前缀；落后再重放12-21拒绝。
- 情形B缺版：落缺版行计数留空（S5），记时刻+原因、排除线当日HOLD（S7）；副本4行前缀成立；次日回填12-21拒绝。
- 拒绝电池（S6）：重放12-18、回填缺版日12-17、周末12-19/12-20、未来日12-22（以12-21为今日）、09:00更新前落行，全REJECT。
- 真账本未触碰：sha256 前后同为 5812cf497e5db35dda069906e8544602f8e87dca8dd81ef1b615b5e682f167a6（与仓库拉取的6533账本一致，364字节）。
- 用途边界S8：只排除不作买入信号，版数少不估留存/迁移率。formal_pass=0。

## output.txt

```
ledger_base=research/helper/6533_task/scoreboard_ledger.csv rows=3 sha256=5812cf497e5db35dda069906e8544602f8e87dca8dd81ef1b615b5e682f167a6
calendar=2026-12-19周六/2026-12-20周日非交易日不落行 首个适用版次日=2026-12-21周一(榜是否更新当日实查,未核实)
scenarioA_onfile_1221 guard=ACCEPT append(S4)
scenarioA_would_append=2026-12-21,<S2实查T日未核实>,<S3现算>,<S3现算>,<S3现算>,<S3对12-18版现算>,在册,"dry-run占位;真落行须09:00后采集现算,不手填"
scenarioA_copy_rows=4 prefix_property=True old_bytes=364 copy_bytes=520
scenarioA_replay_1221 REJECT duplicate_date(replay/same-day-edit,S4/S6)
scenarioB_missing_1221 guard=ACCEPT append(S4)
scenarioB_would_append=2026-12-21,,,,,,缺版,当日无版/采不到记时刻+原因(S7);不补采不回填不跨日沿用;排除线当日HOLD
scenarioB_copy_rows=4 prefix_property=True
scenarioB_backfill_1221_after_missing REJECT missing_day_backfill(no-backfill,S5/S6)
replay_1218 REJECT duplicate_date(replay/same-day-edit,S4/S6)
backfill_missing_1217 REJECT missing_day_backfill(no-backfill,S5/S6)
weekend_1219 REJECT non_trading_day_weekend(S1)
weekend_1220 REJECT non_trading_day_weekend(S1)
future_1222 REJECT future_date(S6)
before_0900_1221 REJECT before_decision_time(edition-day ~09:00 board update,S1/S6)
true_ledger_sha256_before=5812cf497e5db35dda069906e8544602f8e87dca8dd81ef1b615b5e682f167a6
true_ledger_sha256_after=5812cf497e5db35dda069906e8544602f8e87dca8dd81ef1b615b5e682f167a6 unchanged=True
dry_run_only=True collection_not_run=True real_ledger_not_written=True cron_not_changed=True
use=exclusion_only_never_buy_signal(S8) returns_not_run
formal_pass=0
```
