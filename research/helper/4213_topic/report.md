# 4213 premLT20 字段 12-10/11 缺口源探查

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4213 | premLT20字段12-10/11缺口源探查：4208无源两日amount/isST/turnover本地替代源与口径对齐核查，只核查不写面板不造数 | 2026-12-15 | 4208基线：daily_bs同口径至2026-12-09、12-10/11其范围内无源、12-14快照候选；本项扩大本地探查（*_task snapshot/18w-work/data与面板/data-3y含bak/helper-work/ashare-data/research/data parquet/.crawl-tmp/run parquet/helper942/helper2679/helper-02 auction），候选源核12-10/11覆盖与重叠日逐值口径，无重叠日标未核实；不写面板不联网不测收益；premLT20只排除非买入 | 扫8根目录+295个*_task→snapshot仅12-14/15→面板/cache止12-08、v3_ext延至12-11但amt/turn全NaN isST占位False→日线+bak两日三字段全空→zt渠道两日仅79/74只但重叠口径全等→auction 12-11全行但13:28盘中量、名称ST代理→margin/fflow/hot/ann子集 | 缺口未关闭：扩大探查仍无12-10/11全宇宙全日amount/isST/turnover源，仅zt渠道口径对齐的部分覆盖（79/3192、74/3191）与12-11名称ST代理（口径未核实）；bs/turn不得追加过2026-12-09，HOLD不变 | formal_pass=0 | `cd 4213_topic && ~/workspace/.venv-realtime/bin/python run.py > output.txt` |

## 方法

- 先读 4208 report/output/run.py；`run.py` 只读扩大探查，打印探查漏斗（扫了哪些路径/文件数/命中日期与字段）：`helper-work`（不含本项目录）、`18w-work`、`data-3y`、`ashare-data/research/data`、`.crawl-tmp/run`、`helper942`、`helper2679`、`helper-02-auction` 八根目录文件普查，295 个 `*_task` 的 snapshot 文件普查，parquet 逐文件 schema 字段命中（amount/isST/turn/成交额/换手），npz 面板 keys/日期轴。
- 对任何候选源核口径对齐证据：有重叠日则逐值比对（zt 池 12-09 vs daily_bs、zt 爬虫 12-10 vs zt_pool、zt 爬虫 12-14 vs 12-14 快照、fflow turnover vs daily_bs turn、auction 量 vs 日线全日量、margin/auction 名称 ST vs daily_bs isST）；无重叠日标未核实。未写面板、未联网、新测收益 0 次；parquet 需 pyarrow，故用 `.venv-realtime` 的 python。

## 关键计数（复制自 output.txt）

```
SCAN root=helper-work files=84 ext_top={'.py': 28, '.txt': 28, '.md': 28}
SCAN root=18w-work files=2676 ext_top={'.py': 635, '.json': 631, '.md': 599, '.log': 590, '.pyc': 181, '.csv': 15, '.npz': 12, '.npy': 3}
SCAN root=data-3y files=12 ext_top={'.txt': 4, '.csv': 2, '.py': 1, '.log': 1, '.gz': 1, '.json': 1, '.md': 1, '.bak-20261211': 1}
SCAN root=ashare-data/research/data files=29 ext_top={'.parquet': 10, '.pkl': 6, '.npz': 2, '.part00': 2, '.part01': 2, '.json': 2, '.md': 1, '.part02': 1}
SCAN root=.crawl-tmp/run files=67 ext_top={'.log': 39, '.parquet': 24, '.csv': 3, '.py': 1}
SCAN task_dirs=295 task_snapshot_files=10
SCAN task_snapshot_dates_in_name=['2026-12-15', '20261214']
REF daily_bs rows=6648798 range=2018-01-02..2026-12-09 rows_2026-12-10_11=0
REF daily_bs_2026-12-09 rows=3194 amount_nonnull=3192 isST_true=141 turn_nonnull=3192
SRC fin_bs.parquet rows=110761 has_amount_isST_turn=False
NPZ_EXT helper942/bs_aligned_v3_ext.npz days=2020-09-28..2026-12-11 2026-12-10[amt_finite=0,isST_true=0] 2026-12-11[amt_finite=0,isST_true=0]
NPZ_EXT helper942/turn_aligned_v3_ext.npz days=2020-09-28..2026-12-11 2026-12-10[turn_finite=0] 2026-12-11[turn_finite=0]
NPZ_EXT helper2679/cache_full5_v2_plus_20261209_20261214.npz days=2020-09-28..2026-12-14 2026-12-10[C_finite=3192] 2026-12-11[C_finite=3191] note=OHLCV_only
DAILY daily_csv_gz date=2026-12-10 rows=3192 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0
DAILY daily_csv_gz date=2026-12-11 rows=3191 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0
DAILY daily_bak_20261211 date=2026-12-10 rows=3192 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0
DAILY daily_bak_20261211 date=2026-12-11 rows=3191 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0
SCAN ashare-data/research/data parquet_files=10
OVERLAP zt_pool_20261209_vs_daily_bs_2026-12-09 merged=49/53 amount_match_rel1e-6=49/49 turn_match_abs1e-4=49/49 name_ST=0 bs_isST_true=0
OVERLAP zt_pool_dtgc_20261209_vs_daily_bs_2026-12-09 merged=7/7 amount_match_rel1e-6=7/7 turn_match_abs1e-4=7/7
CAND zt_pool_20261210 date=2026-12-10 rows=59 amount_nonnull=59 turn_nonnull=59 name_ST=0 coverage_vs_daily_rows=59/3192
CAND zt_pool_2026-12-11 file=absent_in_ashare-data/research/data
SCAN .crawl-tmp/run parquet_files=24
CAND zt_2026 date=2026-12-10 rows=79 pools={'dt': 1, 'zb': 23, 'zt': 55} unique_codes=79 amount_nonnull=79 turnover_nonnull=79 name_ST=0
CAND zt_2026 date=2026-12-11 rows=74 pools={'dt': 6, 'zb': 15, 'zt': 53} unique_codes=74 amount_nonnull=74 turnover_nonnull=74 name_ST=0
OVERLAP zt_2026_zt_2026-12-10_vs_zt_pool_20261210 both=55 crawl_only=0 pool_only=4 amount_match_rel1e-6=55/55 turn_match_abs1e-4=55/55
OVERLAP zt_2026_2026-12-14_vs_snapshot_20261214 merged=90 amount_match_rel1e-6=90/90 turn_match_abs1e-4=90/90
CAND margin_2026 date=2026-12-10 rows=1958 unique_codes=1958 name_ST=0 has_amount_turn_cols=False
CAND margin_2026 date=2026-12-11 rows=1958 unique_codes=1958 name_ST=0 has_amount_turn_cols=False
CAND hot_2026 rows_by_date={'2026-12-10': 316, '2026-12-11': 316, '2026-12-14': 316} has_amount_turn=False
CAND ann_202612 rows_by_notice_date_12-10_11={'2026-12-10': 2074, '2026-12-11': 1756} has_amount_turn=False
CAND fflow_sina_2026 date=2026-12-10 rows=2 codes=['000001', '600000'] turnover_nonnull=2 has_amount_col=False
CAND fflow_sina_2026 date=2026-12-11 rows=2 codes=['000001', '600000'] turnover_nonnull=2 has_amount_col=False
OVERLAP fflow_turnover_vs_daily_bs_turn merged=452 codes=['000001', '600000'] ratio_median=99.2653
CAND auction_2026-12-11 rows=3191 snapshot_time=13:28:00..13:29:27 amount_at_snapshot_nonnull=3191 name_ST=139 has_turnover_col=False
OVERLAP auction_vs_daily_2026-12-11 merged=3191 volume_at_snapshot_over_fullday_volume_median=0.6649 p10=0.5437 p90=0.7760
CAND auction_name_ST_2026-12-11=139 vs_daily_bs_isST_2026-12-09=141 symdiff=['000972', '002717'] name_proxy口径_vs_baostock_isST=unverified
VERDICT gap_closed=False expanded_local_probe_found_no_full_universe_fullday_amount_isST_turnover_source_for_2026-12-10_11 partial_candidates_only_zt_pool_channel(aligned_but_~2pct_coverage)_auction_name_proxy_12-11_margin_fflow_subsets bs_turn_append_beyond_2026-12-09_not_allowed_per_4203 HOLD_unchanged
CHECKS {'daily_bs_max_2026_12_09': True, 'task_snapshot_no_1210_1211': True, 'daily_and_bak_1210_11_three_fields_blank': True, 'zt_coverage_lt_100_each_day': True, 'auction_intraday_vol_ratio_lt_1': True} all_pass=True
```

## 判定读法（逐字段）

- **探查漏斗**：八根目录共扫 helper-work 84、18w-work 2676、data-3y 12、ashare-data/research/data 29、.crawl-tmp/run 67、helper942 7、helper2679 5、helper-02-auction 6 个文件；295 个 `*_task` 只有 10 个 snapshot 文件、日期仅 20261214 与 2026-12-15，无 12-10/11 snapshot。18w-work 全部 12 个 npz 面板/cache 日期轴止 2026-12-08；fin_bs 无三字段列。data-3y 日线与 `.bak-20261211` 备份两日三字段非空均为 0，gap 两文件无三字段列（同 4208）。
- **延段 npz 不是源**：helper942 的 bs/turn v3_ext 日期轴虽延至 2026-12-11，但 12-10/11 amt_finite=0、turn_finite=0、isST_true=0，942 报告明示 amt/turn 置 NaN、isST 占位 False 未核实——占位不得当源（4203 已禁缺源填 False）。helper2679 延至 12-14 的 cache 只有 OHLCV 键，无 amt/isST/turn。
- **amount**：全宇宙全日源两日均无。部分候选 zt 渠道（ashare-data zt_pool + .crawl-tmp zt_2026 爬虫）：口径对齐证据成立——12-09 zt_pool/dtgc 与 daily_bs 重叠 49/49、7/7 金额相对差 ≤1e-6 全等，12-10 爬虫 zt 55 只与 zt_pool 重叠金额全等（pool 另有 4 只爬虫缺），12-14 爬虫与 12-14 快照 90/90 金额全等（同时佐证 4208 快照 amount 与该渠道同口径，但快照 vs bs 仍无直接重叠日、未核实不变）。但覆盖仅 12-10 79/3192、12-11 74/3191（涨停/炸板/跌停池），且 12-11 无 zt_pool 文件。helper-02 auction 12-11 虽 3191 行 amount_at_snapshot 全非空，但 snapshot_time 13:28:00..13:29:27 为盘中时点、量仅为全日量中位 0.6649（p10 0.5437/p90 0.7760），非全日成交额，不得当 amount；其金额口径无重叠日、未核实。
- **isST**：12-10 全宇宙源无（仅 margin 1958 只子集名称 ST=0、zt 79 只名称 ST=0、hot 316/ann 子集名称，均非全宇宙且名称代理口径未核实；margin 12-09 重叠子集名称 ST=0 与 bs isST_true=0 一致，但子集内本无 ST、证明力弱）。12-11 有 auction 3191 行名称代理 name_ST=139，与 daily_bs 12-09 isST_true=141 差 000972、002717 两只；名称含 ST 与 baostock isST 等价性无同日重叠验证、未核实，不得直接填 bool 面板。12-10 无对应全行名称文件。
- **turnover**：全宇宙全日源两日均无。zt 渠道换手口径对齐（12-09 vs bs turn 49/49、7/7 差 <1e-4 全等；12-14 vs 快照 turnoverratio 90/90 全等），覆盖同 amount 仅 79/74 只。fflow_sina 两日各仅 2 只样本码（000001、600000）有 turnover，与 bs turn 重叠 452 行比值中位 99.2653（量级约 100 倍、口径未核实），非宇宙源。auction 无 turnover 列，margin/hot/ann 无 amount/turn 列。
- **结论**：扩大探查后 4208 缺口**仍未关闭**——12-10/11 无全宇宙全日 amount/isST/turnover 本地源；新找到的只是口径对齐但覆盖约 2% 的 zt 渠道两字段、12-11 盘中 auction 名称 ST 代理与盘中金额、及 margin/fflow/hot/ann 子集，均不足以追加面板。按 4203 规格 bs/turn 不得追加过 2026-12-09，HOLD 不变；解除仍需三字段新日同口径全宇宙源。本项不写面板、不造数。

## 未核实

- 名称含 ST 与 baostock isST 等价性（auction 12-11 差 000972、002717 原因）、auction 盘中金额与全日 amount 关系、fflow turnover 约 100 倍比值口径、12-14 快照 amount/turnoverratio vs bs 直接口径（仅经 zt 渠道间接对齐）：未核实。
- ashare-data/research/data 的 6 个 pkl 与 cache 分片、18w-work 的 json/log/csv 明细未逐文件打开核三字段（仅文件普查+parquet/npz schema 扫描）；探查范围外本地文件是否存在 12-10/11 三字段：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4213_topic && ~/workspace/.venv-realtime/bin/python run.py > output.txt`（只读本地源，确定性，已实跑 exit=0，约 16 秒）
