# 6552_task 评分榜缺版判定点钟点冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 判定转移6例（非交易样本） | 版次日2026-12-21 | 评分榜排除清单，主板口径同6533；只排除 | 09:00首采/10:30,13:30重试/15:00判定 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 判定点冻结15:00、重试上限2次，与6538 S1-S8及6548留痕对齐，只列格式不采集 |

可复跑命令: `python3 run.py`（合成判定只打印，不采集不落行）

机制：低分首板排除逐日积累须区分未采与采失败，6548留痕格式已冻结但判定点钟点未核实。

冻结：版次日2026-12-21（6538首个适用日）09:00榜更新后首采，未更新记board_not_updated/stale_edition不采旧版（S1）；失败同日重试至多2次（10:30/13:30），403/429立即停；**缺版判定点=当日15:00 Asia/Shanghai**——此前一律pending不落行，过点未在册且重试耗尽或未采判write_missing_row落缺版行（S5），decision_basis写明cutoff/尝试次数/原因码（6548十五字段）。理由：09:00后留6小时重试窗，15:00收盘后判定避免盘中误判，次日不回填。边缘：15:00后才采到且缺版行已落则回填REJECT（S6）；未落行时的late_collect处置未核实，接线时定。

formal_pass=0。

## output.txt

```
edition_date=2026-12-21 first_applicable=6538_S1
collect_window=09:00榜更新后首采;未更新记board_not_updated/stale_edition不采旧版(S1/6548)
retry_schedule=首采失败后同日重试至多2次(max_retries=2,6548合成例冻结值),建议时点10:30/13:30;403/429立即停retry_exhausted=true不重试
decision_cutoff=2026-12-21 15:00 Asia/Shanghai冻结:过此点未在册且(重试耗尽或未采)判write_missing_row落缺版行;15:00前一律pending不落行
rationale=09:00更新后留6小时重试窗覆盖上午延迟;15:00为收盘后判定,避免盘中误判缺版;次日不回填(S5)
decision_basis_fields=decision_time+cutoff=15:00+attempts/retry_count+reason_code写入6548留痕15字段
edge_cases=[15:00前在册=append_onfile;15:00后才采到=已落缺版行则回填REJECT(S6),未落行则记late_collect留痕不冒充当日版次判定未核实须接线时定;调度未跑过cutoff=scheduler_not_run判缺版]
align=6538 S1时点/S5缺版/S6守卫/S7留痕;6548四态枚举不变,本项仅冻结钟点
action=freeze_clock_only_no_collection
formal_pass=0
```
