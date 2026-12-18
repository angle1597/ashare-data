# 6578 W4竞价判别账本行格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成18行（非交易样本）；真判别0/50、可判0天 | 冻结日2026-12-18后合成行 | 主板6位码；isST point-in-time必填来源、缺失计0（fail-closed） | 09:25竞价判别、开盘带[0.96,0.97]、持1日（封存口径） | 未跑（0.5%仅封存注记） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 行格式w4-judge-v1冻结、合成校验18/18过、收益封存至50笔 |

可复跑命令: `python3 run.py`（只打印合成校验，不接真源、不推仓库、不改 HELPER_TODO；参考 ~/workspace/6572_task/report.md 本地不存在，按题面口径冻结，未核实其原文）

## 机制与冻结口径

- 机制：W4判别0/50依赖09:25竞价逐日积累，行格式须先于数据定死，否则事后改字段/带宽即选择性计数；本项只冻结格式与计数规则，不产生判别证据。
- 触发字段：`prev_limit_up`（前日涨停封板）∧ `no_limit_up_prior2`（前2日无涨停）∧ `rp60<=0.5`，三者缺一或不满足只入账不计数。
- 低开区间：`open_ratio`=开盘/前收 ∈ [0.96, 0.97]（固定中心格，含两端）；带外（0.9599/0.9701合成例）拒绝计数。
- 计数起点：冻结日2026-12-18之后首个可判（isST有来源且非ST）+触发+带内行记 count_seq=1，此后仅同类行递增至50；带外/未触发/isST缺失/isST行不递增。
- 行字段（顺序即落盘顺序，多/少字段拒绝）：format_version,date,code,prev_limit_up,no_limit_up_prior2,rp60,auction_time,open_ratio,isST,isST_source,recorded_at。
- 收益封存：行内禁止 ret/return/pnl/profit/exit/sell/terminal/gain/yield/收益/盈亏 等收益字段出现；持1日、扣0.5%仅为封存注记，未满50笔禁止收益汇总。
- 重放/回填拒绝：(date,code)重复、date<=冻结日、date<账本末日、recorded_at日期≠date，一律 REJECT 不入账；isST非空无来源、auction_time≠09:25、非主板码、字段不齐亦 REJECT。
- 现状不变：isST缺口下真可判0天、真判别0/50，合成行不入真账；接真源与单写者建账须另行授权，本项未接、未跑收益。

## 合成校验结果

漏斗：submitted=18，COUNT=3（带内中点+两端边），RECORD不计数=7（带外2、isST缺失1、isST真1、触发不满足3），REJECT=8（收益字段2、重放1、回填3、缺触发字段1、isST无来源1）；checks 18/18 PASS。

## output.txt

```
format=w4-judge-v1 freeze_date=2026-12-18 band=[0.96,0.97] rp60<=0.5 hold=1d cost=0.005 target=50 synthetic_only=1 real_source=none
fields=format_version,date,code,prev_limit_up,no_limit_up_prior2,rp60,auction_time,open_ratio,isST,isST_source,recorded_at
case=band_in_mid_counts verdict=COUNT reason=in_band_trigger_judgeable count_seq=1 ledger_count=1/50 expect=COUNT PASS
case=band_lo_edge_counts verdict=COUNT reason=in_band_trigger_judgeable count_seq=2 ledger_count=2/50 expect=COUNT PASS
case=band_hi_edge_counts verdict=COUNT reason=in_band_trigger_judgeable count_seq=3 ledger_count=3/50 expect=COUNT PASS
case=band_below_reject_count verdict=RECORD reason=out_of_band_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=band_above_reject_count verdict=RECORD reason=out_of_band_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=isST_missing_count0 verdict=RECORD reason=isST_missing_judgeable0_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=isST_true_count0 verdict=RECORD reason=isST_true_excluded_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=rp60_over_count0 verdict=RECORD reason=trigger_not_met_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=prev_not_limit_count0 verdict=RECORD reason=trigger_not_met_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=prior2_has_limit_count0 verdict=RECORD reason=trigger_not_met_count0 count_seq=None ledger_count=3/50 expect=RECORD PASS
case=return_field_forbidden verdict=REJECT reason=forbidden_return_field:ret_1d count_seq=None ledger_count=3/50 expect=REJECT PASS
case=exit_price_forbidden verdict=REJECT reason=forbidden_return_field:exit_price count_seq=None ledger_count=3/50 expect=REJECT PASS
case=replay_duplicate verdict=REJECT reason=replay_duplicate_date_code count_seq=None ledger_count=3/50 expect=REJECT PASS
case=backfill_le_freeze verdict=REJECT reason=backfill_date_le_freeze count_seq=None ledger_count=3/50 expect=REJECT PASS
case=backfill_before_last verdict=REJECT reason=backfill_date_before_last count_seq=None ledger_count=3/50 expect=REJECT PASS
case=backfill_recorded_late verdict=REJECT reason=backfill_recorded_at_ne_date count_seq=None ledger_count=3/50 expect=REJECT PASS
case=missing_trigger_field verdict=REJECT reason=field_mismatch:missing=['rp60'] extra=[] count_seq=None ledger_count=3/50 expect=REJECT PASS
case=isST_no_source_reject verdict=REJECT reason=isST_without_source count_seq=None ledger_count=3/50 expect=REJECT PASS
funnel submitted=18 COUNT=3 RECORD_no_count=7 REJECT=8
discrimination_count=3/50 returns_sealed=1 return_summary=FORBIDDEN_until_50
checks 18/18 PASS
real_judgeable_days=0 (isST缺口, 未接真源, 合成行不入真账)
formal_pass=0
```

formal_pass=0
