# 4576 62纸面信号isST五门正式复核（续4571）

机制一句：62纸面信号须五门全过（今日收盘日线入面板、isST补齐2026-12-09至12-15 PIT完整、带isST增量表、引擎npz延至信号日、影子与3079对齐）才可正式入账，任一门不过fail-closed继续HOLD、不造数、不回填已fail-closed日；本项只记账复核、不扫阈值、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 面板2319620行/729日，今日3191行，影子3只（未核实），正式入账0笔（0成交）；trial_count=1 | 面板至2026-12-15；npz 2020-09-28..2026-12-08（n_days=1500） | 主板3446只（npz syms=3446，bs isST_shape=(1500, 3446)）；isST PIT last_full_day=2026-12-08（3192/3192），缺2026-12-09,2026-12-10,2026-12-11,2026-12-14,2026-12-15共5日15957行全sina_kline，退市口径本轮未核实 | 未入场未离场，booked_entries=0、booked_exits=0、orders=0（T+1/涨跌停成交限制本轮无成交未触发，未核实） | 0.25%/0.5%/1%均未成交、未核实；paper_net_ret_cost0.5pct=0.000000 | nav=1.000000；中位/p10/p90未核实（0成交） | 未核实（0成交，nav=1.000000） | 未核实（记账类非策略判定） | 未核实 | 未核实（按周等权t无成交不可算） | 影子3只未核实、shadow_elig=2836未核实、burst_margin=17、formal_cand=未核实，差值t未核实 | 未核实（无真OOS，paper-only） | isST缺口未关闭（仍缺5日15957行）且npz仍止于2026-12-08，五门仅1/5，与4566/4571 unchanged=True，继续HOLD 0行不造数，纸面0/30，formal_pass=0 | `cd ~/workspace/4576_task && python3 run.py > output.txt`（已实跑exit=0；只读本地data-3y+18w-work面板） |

## 口径与时点（防前视）

- 沿用4571五门：G1今日收盘日线入面板、G2 isST PIT完整（补齐2026-12-09至12-15）、G3带isST增量表、G4引擎npz延伸至信号日、G5影子与3079对齐。时点now_local=2026-12-15T22:30:16+0800，POST_1630_RECHECK。
- 影子身份/候选数沿用4216至4571（未核实，不重导62信号）；其余为本地实测全量扫描：data-3y面板、cache_full5_v2.npz、bs_aligned_v2.npz（~/workspace/18w-work/bs_aligned_v2.npz）、gap文件，另扫18w-work及18w-work/data下全部npz的bytes/mtime（NPZ_SCAN 12个，最新mtime_utc=2026-12-11T05:29:51Z turn_aligned.npz，无12-15新npz）。只记账，不启用不进槽不下单不动真钱。trial_count=1，无参数搜索。
- 本项为记账类非策略过线判定，不涉及奇偶分半；五门未全过，不报过线。数字复制自output.txt。

## 漏斗

gap_20261215.csv 3191数据行（lines=3192含表头，bytes=197651，mtime_utc=2026-12-15T09:26:43Z）、done lines=3446、failures lines=5（续跑已补回与否本轮未核实，仅记行数），无isST列 → 面板data3y max_date=2026-12-15 rows=2319620 days=729 bytes=88038092 sha16=64e1b1694c28490b（sha16_eq_4566=True，DELTA_vs_4566 unchanged=True），today_rows=3191，gap_rows_eq_panel_today=True，unique_syms=3191 → 影子候选3（未核实，elig=2836未核实）→ 爆发影子通过（burst_gt20=False，余量17，正式判定未核实）→ 五门1/5 → HOLD=True → 正式候选0 → 进槽0 → orders=0。source_counts local_v2_cache=2303663、sina_kline=15957。

## 结果表（数字复制自output.txt）

| 门 | 实测 | 判定 |
|---|---|---|
| 时点 | now_local=2026-12-15T22:30:16+0800，market_close_1500_reached=True，incremental_1630_reached=True | POST_1630_RECHECK |
| G1 面板 | max_date=2026-12-15，today_rows=3191，today_isST_nonnull=0/3191，gap_rows_eq_panel_today=True | pass=True，PASS |
| G2 isST PIT | 2026-12-15为0/3191，last_full_day=2026-12-08（3192/3192），missing_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14,2026-12-15，n_missing=5，missing_isST_rows=15957全sina_kline | pass=False，FAIL_CLOSED_isST_missing，缺口未关闭 |
| G3 增量表 | gap_20261215.csv rows=3191 date_range=2026-12-15..2026-12-15 cols=date,symbol,open,high,low,close,volume_shares,prev_close has_isST_col=False isST_nonnull=0/3191；gap_20261214.csv 3191行无isST列；gap_sina.csv 9575行无isST列 | pass=False，FAIL_CLOSED_no_isST_incremental_table |
| G4 引擎 | cache_full5_v2 days=2020-09-28..2026-12-08 syms=3446；bs_aligned_v2 days=2020-09-28..2026-12-08 isST_shape=(1500, 3446) isST_dtype=bool isST_true_last=140；bs_days_eq=True；NPZ_SCAN共12个npz无新于2026-12-11T05:29:51Z者 | pass=False，FAIL_CLOSED_engine_not_extended，未延至信号日2026-12-15 |
| G5 影子对齐 | shadow_cand=3_UNVERIFIED，shadow_elig=2836_UNVERIFIED，burst_margin=17，formal_cand=未核实 | pass=False，FAIL_CLOSED_shadow_unverified_not_aligned_3079 |

影子3只（nhist均729）：sh603380 2026-12-08收24.35/isST=0、2026-12-15收24.350/isST=MISSING；sz001234 19.96/0、20.160/MISSING；sz001368 23.34/0、23.670/MISSING。gap表影子收盘与面板一致（shadow_gap_close=sh603380:24.350,sz001234:20.160,sz001368:23.670）。

记账：RELEASE_CHECK gates_pass=1/5，release=False，HOLD=True，booked_entries=0，trigger_booked=0。LEDGER status=HOLD，fail_closed_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14,2026-12-15，booked_exits=0，no_backfill=1。PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0。

## 未核实

- 影子3只身份、elig=2836、正式候选数/正式爆发判定未核实；failures 5条是否全部续跑补回本轮未逐条核实（done=3446、gap唯一3191只与面板今日3191行一致）。
- 62爆发日变体in-sample、滑点杀线中位单边>0.15%但纸面0/30无成交、真实滑点未核实、无真OOS，paper-only。
- 解除条件：G2 isST回填2026-12-09至12-15 PIT完整+G3带isST增量表+G4 npz延伸至信号日+G5影子与3079对齐复核，五门全过后次一信号日起入账，已fail-closed日不回填。

Delta vs 4566：新鲜复跑（data-3y全量扫描+18w-work npz扫描，exit=0），DELTA_vs_4566 unchanged=True，全部关键值同4566，无新数据解除HOLD。

formal_pass=0
