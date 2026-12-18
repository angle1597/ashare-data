# 6546_task W4首个可判日漏斗脚本合成dry-run

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成10行/3信号日，计入1笔 | 合成2027-01-04~06 | 合成行；信号日isST须100%齐全，缺失整日fail-closed，ST不计入 | W4冻结：先一日涨停、前2日无涨停、60日相对位置≤0.5、次日低开带[0.96,0.97]买、次日收盘卖（不算收益） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合成dry-run全流程通过：漏斗7/4/1、n 0→1/50、五拒绝+重计拒绝全生效，真账本未碰、收益封存 |

可复跑命令: `python research/helper/6546_task/run.py`

## 判定（按6541触发清单，纯合成，只打印）

机制：首板低开反包判别防窥视。6541清单冻结、首个可判日未触发、真n=0/50、收益封存；本项只用合成数据验证脚本流程，不推进真计数。

- 场景A（2027-01-04，isST齐全6行）：漏斗4/2/1——带下界0.96+rel=0.5的S01计入，带上界0.97的ST行S02停第二段，带外高/低各1行停第一段，前2日有板/rel>0.5各1行非候选；n 0→1。
- 场景B（2027-01-05，isST缺失2行）：漏斗2/2/0——整日fail-closed，连本行非ST的S08也不计入，n不变。
- 场景C（2027-01-06，isST齐全无带内）：漏斗1/0/0，n不变。累计漏斗7/4/1、isST齐全2/3天、n=1/50；未满10笔且非月末，检查点不触发。
- 守卫（6522五拒绝+不重复计，内存合成账本副本）：重放/空白HOLD回填/未来日/16:40前/重复计入id全REJECT，合法下一行ACCEPT且旧字节为新文件精确前缀；真账本未读未写。
- 无收益字段：合成行与账本表头均断言不含return/pnl/胜率/t/均值等字段，脚本不读收益数据。
- formal_pass=0（合成验证，非策略判定；真首个可判日仍待isST缺口补齐）。

## output.txt

```
synthetic_only=True real_ledger_touched=False return_fields=none
check band_bounds_inclusive[0.96,0.97] PASS rel_pos<=0.5_inclusive PASS
day 2027-01-04 rows=6 isST_complete=True funnel cand/band/counted=4/2/1 counted_ids=['2027-01-04:S01'] n 0->1/50
day 2027-01-05 rows=2 isST_complete=False funnel cand/band/counted=2/2/0 counted_ids=[] n 1->1/50 fail_closed=whole_day_unjudgeable
day 2027-01-06 rows=2 isST_complete=True funnel cand/band/counted=1/0/0 counted_ids=[] n 1->1/50
cumulative funnel=7/4/1 isST_complete_days=2/3 n=1/50
check funnel_monotonic+missing_day_counted0+ST_excluded PASS
checkpoint_trigger=False (n=1<10 and not month_end; count_only)
replay_existing REJECT duplicate_date(replay/same-day-edit)
backfill_blank_gap REJECT backfill_before_last_date(blank-HOLD-gap)
future_date REJECT future_date
before_decision_time REJECT before_decision_time
duplicate_counted_id REJECT duplicate_counted_id(no-double-count)
valid_next ACCEPT append
prefix_property=True old_bytes=219 new_bytes=293
real_ledger_untouched=True (in-memory synthetic copy only)
return_fields=none (sealed until 50 per 6521); script reads no return data
formal_pass=0
```
