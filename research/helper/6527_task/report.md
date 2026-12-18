# HELPER 6527 62账本守卫接线集成dry-run

机制：纸面逐日留痕防回填。把6522守卫嵌入6511落行脚本dry-run全流程，三场景全在内存副本跑，只打印不写真账本。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本7行/3场景（非交易样本） | 2026-12-08~16账本，模拟2026-12-18落行 | 62纸面账本，isST/amount缺口HOLD counted=0 | 16:40当日append-if-absent（6511口径） | 未跑（不构造交易） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 集成dry-run三场景全过且真账本哈希未变，formal_pass=0 |

## 集成要点
- 6511落行口径：每日16:40当日append-if-absent，isST缺口落HOLD空白行counted=0，过去缺行不回填（12-17/18不补）。
- 6522守卫：重放/同日改价（日期已存在）、早于末行回填、未来日、决策时点前落行五种拒绝，append前缀性质。
- 集成新发现的洞：6522守卫单独用时，末行12-16之后回填空白日12-17（在12-18操作）会ACCEPT——它只拒「早于末行」，不拒「过去但晚于末行」。集成守卫补6511当日-only规则（new<today即拒backfill_past_day_not_today）后该洞关闭，output.txt有对照行。
- 三场景：①正常HOLD行2026-12-18当日ACCEPT（仅内存副本append，前缀性质True）；②重放2026-12-18及已有2026-12-16均REJECT duplicate_date；③空白日回填2026-12-17 REJECT backfill_past_day_not_today。
- 真账本验证未动：只读打开取哈希，跑前跑后sha256前16位均为119bcbc0d4b71a36，unchanged=True，行数仍7（副本8行）。脚本从不以写模式打开真账本。
- 接线建议：16:40正式落行脚本须用集成守卫（6522五拒绝+当日-only），单写者；本项只dry-run，未接线、未写账。

可复跑：`python3 run.py`（exit=0），输出存同目录output.txt。

```text
ledger_source real_readonly hash_before 119bcbc0d4b71a36
ledger_last 2026-12-16 rows 7
scenario1_normal_HOLD new= 2026-12-18 today= 2026-12-18 ACCEPT append
  would_append(in-memory copy only) 2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,dry-run集成测试行 counted=0 prefix_property= True
scenario2_replay new= 2026-12-18 today= 2026-12-18 REJECT duplicate_date(replay/same-day-edit)
scenario2b_replay_existing new= 2026-12-16 today= 2026-12-18 REJECT duplicate_date(replay/same-day-edit)
  note: guard_6522_alone_on_12-17 = ACCEPT append <- hole closed by integrated 当日-only rule
scenario3_backfill_blank_1217 new= 2026-12-17 today= 2026-12-18 REJECT backfill_past_day_not_today(6511当日append-only)
real_ledger_hash_after 119bcbc0d4b71a36 unchanged= True
copy_rows 8 real_rows 7
integration_dry_run PASS 三场景:正常HOLD通过/重放拒绝/空白日回填拒绝;只打印+内存副本,真账本未写
formal_pass=0
```
formal_pass=0。
