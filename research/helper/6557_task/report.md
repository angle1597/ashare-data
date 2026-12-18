# 6557_task 评分榜判定点合成验证

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成五情形（非交易样本） | 版次日2026-12-21 | 评分榜排除清单，主板口径同6533；只排除 | 09:00首采/10:30,13:30重试/15:00判定 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 五情形合成验证5/5过：6548十五字段齐全、重试上限2、403停不重试、15:00前pending不落行 |

可复跑命令: `python3 run.py`（合成只打印，不采集不落行）

机制：低分首板排除逐日积累须区分未采与采失败；按6552冻结钟点跑未采/采失败/403停/在册/过点五情形，与6548留痕十五字段对账（6538 S1/S5/S6/S7/S8）。

结果：①未采 scheduler_not_run 过15:00判write_missing_row；②采失败 09:00+10:30+13:30重试2次耗尽、15:00判缺版；③403首采立即停retry_exhausted、不重试、15:00判缺版；④在册 10:30重试成功no_missing_row_onfile；⑤过点15:30采到且缺版行已落 reject_backfill（S6）。每情形decision_basis含cutoff=15:00/尝试/重试/原因码。边缘未核实：未落缺版行时late_collect处置（6552留接线时定）。

formal_pass=0。

## output.txt

```
case 1_未采_scheduler_not_run attempts=2 final_state=NOT_ATTEMPTED reason=scheduler_not_run retry=0/2 exhausted=False decision=write_missing_row ledger=append_missing fields15=OK validate=OK
case 2_采失败_重试耗尽 attempts=4 final_state=MISSING_EDITION reason=network_error retry=2/2 exhausted=True decision=write_missing_row ledger=append_missing fields15=OK validate=OK
case 3_403停_不重试 attempts=2 final_state=MISSING_EDITION reason=http_403_429_stop retry=0/2 exhausted=True decision=write_missing_row ledger=append_missing fields15=OK validate=OK
case 4_在册_重试成功 attempts=2 final_state=ON_FILE reason=none retry=1/2 exhausted=False decision=no_missing_row_onfile ledger=append_onfile fields15=OK validate=OK
case 5_过点_缺版后回填拒绝 attempts=2 final_state=ON_FILE reason=none retry=0/2 exhausted=False decision=write_missing_row ledger=reject_backfill fields15=OK validate=OK
clock=09:00首采/10:30,13:30重试(max_retries=2)/15:00判定 Asia/Shanghai (6552冻结)
fields15=edition_date,attempt_no,attempt_time,state,reason_code,reason_detail,retry_count,max_retries,next_retry_at,retry_exhausted,missing_decision,decision_time,decision_basis,ledger_action,exclusion_line
summary cases=5 pass=5/5 retry_cap=2 403_stop_no_retry=True pending_before_1500_no_row=True
late_collect_unfiled=未核实(6552边缘:未落行时处置接线时定) synthetic_only=True collection_not_run=True
formal_pass=0
```
