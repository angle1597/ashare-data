# 6699_task 本批汇总

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6695-6698四项实查（非交易样本） | 2026-12-18 | 见各task | 16:30/16:40/16:45真实判定点 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，62账本缺行FAIL留痕，竞价积累2/20，日线缺口不变 |

可复跑命令: `python3 run.py`（汇总常量经6695/6696/6698 output.txt与6697报告核对）

- 6695 FAIL：62账本无12-18行（7行、末行12-16、哈希未变），C2/C3/C5/C8 FAIL，只留痕不回填，纸面HOLD 0/30。
- 6696 变厚：crawl-auction今日延迟运行success，aucseries 1/20→2/20（12-17+12-18），历史未抹，96项差18日不可排期。
- 6697 已于15:25完成：评分榜排除对账8/8，强制纸面002467在<60清单冲突标注、真钱不碰。
- 6698 不变：日线最新12-17、无12-18行，isST缺口22,336行不变，62/548/632不解封。
- 无新过线候选，formal_pass全0；DAILY_2026-12-18已更新（22:00前）；续写6700-6704入HELPER_TODO。

## output.txt

```
batch=6695-6699 date=2026-12-18
6695=FAIL C2/C3/C5/C8 ledger_rows=7 last=2026-12-16 no_1218_row trace_only_no_backfill paper_hold=0/30
6696=thickened_1_to_2 accumulated=2/20 short=18 history_present=True crawl_auction_today=1 success
6697=done_earlier exclusion_reconcile_8/8 forced_paper_002467_in_lt60_conflict_labelled
6698=gap_unchanged_22336 date_max=2026-12-17 no_1218_rows unlock=False
formal_pass_all=0 new_passing_candidate=none paper_62_548_632=HOLD_0/30
daily_updated=DAILY_2026-12-18.md next_batch=6700-6704
formal_pass=0
```
