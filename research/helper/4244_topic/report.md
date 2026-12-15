# 4244 62纸面HOLD解除条件实测

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4244 | 62纸面HOLD解除条件实测：isST PIT增量候选表与面板新鲜度复核，满足才入账否则继续HOLD不造数 | 2026-12-15 | 0 | HOLD解除五门0/5全不过、继续HOLD不入账：面板max_date=2026-12-14、today_rows=0、sha16=c7dcdf6a61ce33ea与4237相同（DELTA_vs_4216_4237 unchanged=True），信号日isST=0/3191、last_full_day=2026-12-08、missing 4日共12766行全为sina_kline，gap_20261215.csv缺失且gap_20261214.csv（3191行）与gap_sina.csv（9575行）均无isST列、增量表补不了PIT isST，引擎npz止于2026-12-08、影子3只（未核实）爆发余量17但未与3079对齐，booked_entries=0、纸面0/30不进槽不下单，formal_pass=0 | `cd ~/workspace/helper-work/4244_topic && python3 run.py > output.txt` |

## 口径

- 沿用4216解除条件并拆为五门全过才入账、任一不过fail-closed继续HOLD：G1今日收盘日线入面板、G2 isST PIT完整（回填2026-12-09起、无缺失日）、G3带isST的增量候选表、G4引擎延伸至信号日、G5影子与3079对齐复核。影子身份/候选数沿用4216（未核实，不重导62信号条件）；其余全部本地实测：data-3y全量扫描面板最大日/today_rows/isST完整性与缺失来源、增量表（gap_20261215/gap_20261214/gap_sina）存在性与列结构、npz引擎面板最大日与isST编码（参4237 I1/I2）、影子3只存在性，并与4216/4237基准逐项比对（DELTA行）。
- 2026-12-15盘中未收盘，不得用未收盘数据造信号。只记账，不启用、不进槽、不下单、不动真钱，已fail-closed日不回填。试验计数=1，无参数搜索。数字复制自output.txt。

## 漏斗

影子候选3（未核实，shadow_elig=2836）→ 爆发门影子通过（burst_gt20=False，余量17，正式爆发判定未核实）→ 解除五门0/5 → HOLD=True → 正式候选0 → 正式进槽0 → orders=0。data3y max_date=2026-12-14 rows=2316429 days=728 bytes=88059587 sha16=c7dcdf6a61ce33ea（sha16_eq_4237=True）；source_counts local_v2_cache=2303663、sina_kline=12766；isST last_full_day=2026-12-08，missing_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14 n_missing=4 missing_isST_rows=12766 missing_by_source={'sina_kline': 12766}；today_rows=0，DELTA_vs_4216_4237 unchanged=True，无新数据解除HOLD。

## 结果表（数字复制自output.txt）

| 解除门 | 实测 | 判定 |
|---|---|---|
| G1 面板新鲜度 | max_date=2026-12-14，today=2026-12-15，today_rows=0，today_isST_nonnull=0/0 | pass=False，HOLD_panel_expired_no_today_close |
| G2 isST PIT完整 | 信号日2026-12-14 isST_nonnull=0/3191；2026-12-09为0/3192、12-10为0/3192、12-11为0/3191、12-14为0/3191，amount/turnover同期亦全0；last_full_day=2026-12-08（3192/3192），n_missing=4 | pass=False，FAIL_CLOSED_isST_missing |
| G3 isST PIT增量候选表 | gap_20261215.csv exists=False（MISSING_UNVERIFIED）；gap_20261214.csv rows=3191、2026-12-14..2026-12-14、cols=date,symbol,open,high,low,close,volume_shares,prev_close、has_isST_col=False、isST_nonnull=0/3191；gap_sina.csv rows=9575、2026-12-09..2026-12-11、has_isST_col=False、isST_nonnull=0/9575；data-3y目录内candidate/isST/20261215文件=NONE | pass=False，FAIL_CLOSED_no_isST_incremental_table |
| G4 引擎延伸 | npz days=2020-09-28..2026-12-08 n_days=1500 syms=3446，bs_days_eq=True，isST_dtype=bool isST_true_last=140 | pass=False，FAIL_CLOSED_engine_not_extended（npz_max=2026-12-08 < 信号日2026-12-14） |
| G5 影子候选表对齐 | shadow_cand=3_UNVERIFIED，shadow_elig=2836_UNVERIFIED，burst_gt20=False，burst_margin=17，formal_cand=未核实 | pass=False，FAIL_CLOSED_shadow_unverified_not_aligned_3079 |

影子3只本地核对：sh603380 nhist=728，12-08收24.35/isST=0，12-14收24.240/isST=MISSING；sz001234 nhist=728，12-08收19.96/isST=0，12-14收20.500/isST=MISSING；sz001368 nhist=728，12-08收23.34/isST=0，12-14收23.790/isST=MISSING。

npz的isST为bool无缺失编码，False不能区分真非ST与缺失填False（4237 I2），增量段PIT剔ST不可由此补；现有增量表又无isST列，两条补数通道当前都堵死，只能等带PIT isST的回填数据入面板。

记账：RELEASE_CHECK gates_pass=0/5，release=False，HOLD=True，booked_entries=0，trigger_booked=0。LEDGER status=HOLD，fail_closed_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14，booked_exits=0，no_backfill=1。PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000。

## 未核实

- 影子3只身份、elig=2836、入选原因、正式候选数/正式爆发判定未核实（沿用4216，isST为2026-12-08代理）；影子与3079对齐复核未做。
- gap_20261215.csv缺失标MISSING_UNVERIFIED：只证明本地data-3y目录无此文件，不证明上游无今日数据；今日收盘行情未到未核实。
- 62爆发日变体为in-sample候选、杀线滑点中位单边>0.15%降级但纸面0/30无成交、真实滑点未核实、无真OOS，paper-only。
- 解除条件：五门全过（今日收盘日线入面板+isST回填2026-12-09起PIT完整+带isST的增量表+引擎npz延伸至信号日+影子与3079对齐复核）后，次一信号日起正式入账，已fail-closed日不回填。

formal_pass=0
