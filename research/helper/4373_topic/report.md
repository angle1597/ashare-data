# 4373 62纸面信号增量落完合并后五门正式复核（续4368，gap尚未落完未合并，HOLD记账）

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4373 | 62纸面信号增量落完合并后五门正式复核（续4368）：gap_20261215落完（约3191行）并合并入面板后重跑五门，满足才入账否则HOLD如实记账不造数 | 2026-12-15 | 0 | 17:09 CST实测gap_20261215.csv尚未落完（INCR扫描2760行、GAP15_PROGRESS计2765行含表头、171234字节、mtime_utc=2026-12-15T09:09:40Z，done=2936行、failures=0行，仍在增长、无isST列、未合并入面板），脚本全量扫描重跑五门0/5继续HOLD 0行：面板max_date=2026-12-14、today_rows=0、sha16=c7dcdf6a61ce33ea与4368相同（DELTA unchanged=True），isST信号日0/3191、last_full_day=2026-12-08、缺4日12766行全sina_kline，npz止于2026-12-08，影子3只（未核实）爆发余量17未与3079对齐，booked=0、纸面0/30不下单，gap落完并合并入面板后须重跑同一脚本再判定，formal_pass=0 | `cd ~/workspace/helper-work/4373_topic && python3 run.py > output.txt` |

## 口径（机制）

- 沿用4368五门（G1今日收盘日线入面板、G2 isST PIT完整、G3带isST增量表、G4引擎npz延伸至信号日、G5影子与3079对齐）与4216影子口径；机制：62纸面信号须在数据五门全过时才可正式入账，任一门不过fail-closed继续HOLD、不造数、不回填已fail-closed日。本轮时点2026-12-15T17:09:12+0800，已收盘（15:00）且已过16:30增量时点（POST_1630_RECHECK），但gap_20261215.csv实测INCR扫描2760行（对照gap_20261214.csv为3191行）、done=2936行、failures=0行且mtime在脚本运行中仍更新（INCR mtime_utc=2026-12-15T09:09:38Z、GAP15_PROGRESS mtime_utc=2026-12-15T09:09:40Z、行数2760与2765含表头之差亦显示扫描期间仍在增长），属未落完/抓取进行中，不得以部分增量造信号；且增量表无isST列、面板尚未合并今日行（today_rows=0）。影子身份/候选数沿用4216/4248/4251/4256/4261/4271/4276/4281/4304/4323/4333/4338/4343/4348/4353/4358/4363/4368（未核实，不重导62信号）；其余本地实测data-3y全量扫描（2316429行）、增量表列结构与行数、npz。只记账，不启用不进槽不下单不动真钱。试验计数=1，无参数搜索。本项为记账类非策略过线判定，不涉及奇偶分半；五门未全过，不报过线。数字复制自output.txt。

## 漏斗

TIMING已过16:30（POST_1630_RECHECK）→ gap_20261215.csv未落完INCR扫描2760行无isST列（done=2936、failures=0；GAP15_PROGRESS计2765行含表头、171234字节，mtime_utc=2026-12-15T09:09:40Z在运行中更新）→ 未合并入面板today_rows=0 → 影子候选3（未核实，elig=2836）→ 爆发影子通过（burst_gt20=False，余量17，正式判定未核实）→ 五门0/5 → HOLD=True → 正式候选0 → 进槽0 → orders=0。data3y max_date=2026-12-14 rows=2316429 days=728 bytes=88059587 sha16=c7dcdf6a61ce33ea（sha16_eq_4368=True，脚本实测）；source_counts local_v2_cache=2303663、sina_kline=12766；isST last_full_day=2026-12-08，missing_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14，missing_isST_rows=12766全sina_kline；today_rows=0，DELTA_vs_4216_4237_4244_4248_4251_4256_4261_4271_4276_4281_4304_4323_4333_4338_4343_4348_4353_4358_4363_4368 unchanged=True。

## 结果表（数字复制自output.txt）

| 门 | 实测 | 判定 |
|---|---|---|
| 时点 | now=2026-12-15T17:09:12+0800，close_1500=True，incremental_1630=True | POST_1630_RECHECK |
| G1 面板 | max_date=2026-12-14，today_rows=0，today_isST=0/0 | pass=False，HOLD_panel_expired_no_today_close |
| G2 isST PIT | 12-14为0/3191，12-09为0/3192、12-10为0/3192、12-11为0/3191，last_full_day=2026-12-08（3192/3192），n_missing=4 | pass=False，FAIL_CLOSED_isST_missing |
| G3 增量表 | gap_20261215.csv exists=True rows=2760 date_range=2026-12-15..2026-12-15 cols=date,symbol,open,high,low,close,volume_shares,prev_close has_isST_col=False isST_nonnull=0/2760 mtime_utc=2026-12-15T09:09:38Z；lines=2765 bytes=171234 mtime_utc=2026-12-15T09:09:40Z，done lines=2936 bytes=26424 mtime_utc=2026-12-15T09:09:40Z，failures lines=0 bytes=0；gap_20261214.csv 3191行无isST列；gap_sina.csv 9575行无isST列 | pass=False，FAIL_CLOSED_no_isST_incremental_table |
| G4 引擎 | npz 2020-09-28..2026-12-08，n_days=1500，syms=3446，isST bool、true_last=140 | pass=False，FAIL_CLOSED_engine_not_extended |
| G5 影子对齐 | shadow_cand=3_UNVERIFIED，elig=2836_UNVERIFIED，burst_margin=17，formal_cand=未核实 | pass=False，FAIL_CLOSED_shadow_unverified_not_aligned_3079 |

影子3只：sh603380 12-08收24.35/isST=0、12-14收24.240/isST=MISSING；sz001234 19.96/0、20.500/MISSING；sz001368 23.34/0、23.790/MISSING（nhist均728）。

记账：RELEASE_CHECK gates_pass=0/5，release=False，HOLD=True，booked_entries=0，trigger_booked=0。LEDGER status=HOLD，fail_closed_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14，booked_exits=0，no_backfill=1。PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0。

## 未核实

- 影子3只身份、elig=2836、正式候选数/正式爆发判定未核实；12-15完整增量落地后是否触发未核实（增量INCR扫描2760行、抓取进行中，完整性未核实）。
- gap_20261215.csv未落完只证明本地已有2760行（GAP15_PROGRESS计2765行含表头）且无isST列，不证明上游最终行数/完整性；须增量落完（约3191行）并合并入面板后重跑同一脚本。
- 62爆发日变体in-sample、滑点杀线中位单边>0.15%但纸面0/30无成交、真实滑点未核实、无真OOS，paper-only。
- 解除条件：五门全过后次一信号日起入账，已fail-closed日不回填。

formal_pass=0
