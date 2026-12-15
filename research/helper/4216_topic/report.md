# 4216 62纸面信号12-15收盘后实际入账

- 编号：4216
- 题目：62纸面信号12-15收盘后实际入账：按当日收盘数据跑信号门，如实记录候选数/是否触发，面板过期则标HOLD，不造数
- 日期：2026-12-15
- formal_pass=0
- 结论一句：2026-12-15 13:17盘中未收盘，本地面板过期标HOLD（max_date=2026-12-14、today_rows=0、gap_20261215.csv MISSING_UNVERIFIED、DELTA_vs_4212 unchanged=True），12-15是否触发未核实、trigger_booked=0不入账，影子候选3只（未核实）爆发门影子余量17未触发爆发，但信号日isST为0/3191、正式候选数未核实，isST门fail-closed，正式候选记0、纸面0/30不进槽不下单，formal_pass=0。

## 口径

沿用4212/4207口径：影子身份与候选数沿用4212 output（未核实，不重导62冷门信号条件）；本地 data-3y 全量扫描实测面板最大日/isST完整性/today_rows及影子3只存在性、2026-12-08与信号日收盘与isST字段，信号日以数据最大日为准实测（max_date=2026-12-14），并与4212基准逐项比对（DELTA行）。12-15 13:17为盘中未收盘，收盘后入账时点未到，不得用未收盘数据造信号，面板过期标HOLD。信号门逐道记账：候选数、爆发日（候选>20不进槽）、信号日PIT isST完整、今日收盘行情，任一正式门不过即HOLD/fail-closed；附引擎门。只记账，不启用、不进槽、不下单、不动真钱，已fail-closed日不回填。试验计数=1，无参数搜索。数字复制自 output.txt。

## 漏斗

影子候选3（未核实，shadow_elig=2836）→ 候选数门：影子3、正式候选数未核实、记账0 → 爆发门影子通过（burst_gt20=False，余量17=20−3，正式爆发判定未核实）→ isST门不通过（FAIL_CLOSED_isST_missing，2026-12-14 isST_nonnull=0/3191）→ 面板过期（stale=True，HOLD_panel_expired_no_1215_close）→ HOLD=True → 正式候选0 → 正式进槽0 → orders=0。data3y max_date=2026-12-14 rows=2316429 days=728；isST last_full_day=2026-12-08，missing_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14 n_missing=4；today_rows=0，today_isST_nonnull=0/0，gap_20261215.csv MISSING_UNVERIFIED；DELTA_vs_4212 unchanged=True，无新数据解除HOLD。

## 结果表

| 门 | 影子口径（未核实） | 正式判定/记账 |
|---|---|---|
| 候选数 | shadow_cand=3，elig=2836，sh603380,sz001234,sz001368 | formal_cand=未核实，formal_cand_booked=0（HOLD且isST门不过前不可核） |
| 爆发日>20 | burst_gt20=False，margin=17 | PASS_shadow_only_UNVERIFIED，formal_burst=未核实 |
| isST(PIT) | proxy_2026-12-08，3只12-08 isST=0、12-14 isST=MISSING | FAIL_CLOSED_isST_missing，12-14为0/3191，pass=False |
| 引擎 | engine_end=2026-12-08（未核实） | FAIL_CLOSED，未延伸至信号日2026-12-14 |
| 今日收盘 | 无（12-15盘中未收盘） | HOLD，today_rows=0，未核实 |
| 12-15触发/入账 | triggered=未核实 | HOLD_no_booking，trigger_booked=0 |

影子3只本地核对：sh603380 nhist=728，12-08收24.35/isST=0，12-14收24.240/isST=MISSING；sz001234 nhist=728，12-08收19.96/isST=0，12-14收20.500/isST=MISSING；sz001368 nhist=728，12-08收23.34/isST=0，12-14收23.790/isST=MISSING。

记账：LEDGER_1215 status=HOLD，fail_closed_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14，booked_entries=0，booked_exits=0，no_backfill=1。PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000。

## 未核实

影子3只身份、elig=2836、信号日、入选原因与正式候选数/正式爆发判定未核实（沿用4212，isST为2026-12-08代理）；12-15是否触发未核实（收盘数据未到）；62爆发日变体为in-sample候选、杀线滑点中位单边>0.15%降级但纸面0/30无成交、真实滑点未核实、无真OOS，paper-only；今日（2026-12-15）收盘行情未到未核实。解除条件：12-15收盘日线入面板、isST回填2026-12-09起PIT状态、引擎延伸至信号日、影子与3079对齐复核后，次一信号日起恢复正式判定，已fail-closed日不回填。

## 可复跑命令

`cd ~/workspace/helper-work/4216_topic && python3 run.py > output.txt`

formal_pass=0
