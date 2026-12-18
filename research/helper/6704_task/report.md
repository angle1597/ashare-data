# 6704_task 本批汇总

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6700-6703四项核查（非交易样本） | 2026-12-18 | 见各task | 16:47后实查 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，开盘段完整计2/20，账本缺行入队，增量爬取进行中 |

可复跑命令: `python3 run.py`

- 6700：12-18行数偏少全因收盘段0行（14:56发布早于14:57收盘竞价），开盘段143175行反多10812行，96项口径非残缺日可计2/20，收盘段待补跑未核实。
- 6701：62账本12-17/12-18缺行登记入修正队列，C2/C3/C5/C8 FAIL只留痕不回填，次交易日落行被P1/P2/P5阻断，纸面HOLD 0/30。
- 6702：日线增量16:39启动、16:57时1535/3446 fail=0无403/429，非失败是未跑完；isST留空设计使然缺口22336不变。
- 6703：积累2/20差18日，纯工作日历最早满20日2027-01-13，节假日未核实为下界。
- 无新过线候选，formal_pass全0；DAILY_2026-12-18已更新；续写6705-6709入HELPER_TODO。

## output.txt

```
batch=6700-6704 date=2026-12-18
6700=opening_complete_143175_rows_close_segment_0_published_1456_before_1457 counts_as_2/20 close_pending_unverified
6701=missing_1217_1218_registered_C2C3C5C8_FAIL_trace_only append_blocked_P1P2P5 paper_HOLD_0/30
6702=increment_in_progress_1535/3446_at_1657_fail0_no403429_not_failure isST_blank_by_design_gap_22336
6703=accumulated_2/20_short_18 earliest_full_2027-01-13_weekday_only_holidays_unverified
formal_pass_all=0 new_passing_candidate=none paper_62_548_632=HOLD_0/30
daily_updated=DAILY_2026-12-18.md next_batch=6705-6709
formal_pass=0
```
