# 4208 premLT20 追加器前置字段缺口核查

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4208 | premLT20追加器前置字段缺口核查：4203的gap缺amount/isST/turnover三字段本地可得源与口径核查，只核查不写面板不造数 | 2026-12-15 | 4203冻结：gap缺amount/isST/turnover、三字段新日来源未核实前bs/turn面板不得追加；本项只读本地源核覆盖与重叠日口径一致性，不写面板不联网不测收益；premLT20只排除非买入 | 面板最大日2026-12-08→daily_bs实测至2026-12-09三字段齐→日线/gap新日三字段全空/无列→12-14快照amount/turnoverratio候选、12-14/15名称ST代理→12-10/11无本地源 | 缺口未关闭：同口径三字段只可得2026-12-09一日，12-10/11本地无源，12-14快照与名称ST仅候选且口径未核实；bs/turn不得追加过2026-12-09，HOLD不变 | formal_pass=0 | `cd 4208_topic && ~/workspace/.venv-realtime/bin/python run.py > output.txt` |

## 方法

- 先读 4203、4198、4188 report/output；`run.py` 只读核查本地源：`18w-work/data/daily_bs.parquet`（amt/isST/turn 原始源，03/27 号脚本实证）、`data-3y` 日线 csv.gz 与 gap_sina/gap_20261214、`bs_aligned_v2`/`turn_aligned_v2` 面板、`2697_task/snapshot/snapshot_20261214.csv.gz`、`*_task/snapshot_2026-12-15*.csv` 名称快照、`18w-work/data/meta.csv`。
- 打印漏斗/覆盖计数：各源逐日 amount/isST/turnover 非空数、与面板宇宙（N=3446）的交集、2026-12-08 重叠日与面板逐值一致性（同口径证据）。未写面板、未联网、新测收益 0 次；parquet 需 pyarrow，故用 `.venv-realtime` 的 python（系统 python3 无 pyarrow，实测）。

## 关键计数（复制自 output.txt）

```
PANEL bs_aligned_v2 days=2020-09-28..2026-12-08 N=3446 last_isST_true=140 last_amt_finite=3191
PANEL turn_aligned_v2 days=2020-09-28..2026-12-08 last_turn_finite=3191 last_turn_median=1.5526
FUNNEL daily_bs rows=6648798 codes=3397 range=2018-01-02..2026-12-09 rows_after_panel_max=3194
DAILY_BS date=2026-12-08 rows=3194 amount_finite=3191 isST_nonnull=3194 isST_true=140 turn_finite=3191
DAILY_BS date=2026-12-09 rows=3194 amount_finite=3192 isST_nonnull=3194 isST_true=141 turn_finite=3192
OVERLAP date=2026-12-08 common=3194 isST_match=3194/3194 amt_match_rel1e-6=3191/3191 turn_match_abs1e-6=3191/3191
FUNNEL daily_csv_gz rows=2316429 range=2023-12-12..2026-12-14
DAILY date=2026-12-08 rows=3192 amount_nonnull=3191 isST_nonnull=3192 turnover_nonnull=3191 source=['local_v2_cache']
DAILY date=2026-12-09 rows=3192 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0 source=['sina_kline']
DAILY date=2026-12-10 rows=3192 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0 source=['sina_kline']
DAILY date=2026-12-11 rows=3191 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0 source=['sina_kline']
DAILY date=2026-12-14 rows=3191 amount_nonnull=0 isST_nonnull=0 turnover_nonnull=0 source=['sina_kline']
SRC gap_sina.csv header=['date','symbol','open','high','low','close','volume_shares','prev_close'] rows_by_date={'2026-12-09': 3192, '2026-12-10': 3192, '2026-12-11': 3191} has_amount_isST_turnover=False
SRC gap_20261214.csv header=['date','symbol','open','high','low','close','volume_shares','prev_close'] rows_by_date={'2026-12-14': 3191} has_amount_isST_turnover=False
SNAPSHOT date=2026-12-14 rows=5222 in_panel_universe=3193 panel_not_in_snapshot=253 dup_symbol=0
SNAPSHOT amount_nonnull_panel=3193 amount_gt0_panel=3191 turnoverratio_nonnull_panel=3193 turnoverratio_gt0_panel=3191 turnoverratio_median_panel=1.5358 amt_over_vol_trade_median=1.0014
SNAPSHOT name_ST_panel=140 vs_daily_bs_isST_2026-12-09=141 symdiff=['sz002717']
SRC name_snapshots_2026-12-15 files=8
NAME_SNAP latest=4138_task/snapshot_2026-12-15_4138.csv rows=3191 in_panel_universe=3191 name_has_ST=139 dup_symbol=0 vs_daily_bs_isST_2026-12-09_symdiff=['sz002305', 'sz002717'] in_bs09_not_name15=['sz002305', 'sz002717'] in_name15_not_bs09=[]
SRC meta.csv header=['code','name','ipoDate','outDate','type','status'] rows=3397 name_contains_ST=213 has_isST_col=False
VERDICT gap_closed=False same口径_three_fields_available_only_for_2026-12-09 beyond_that_partial_snapshot_candidates_only_2026-12-14_amount_turnoverratio_and_name_ST 2026-12-10_11_no_local_source_found bs_turn_append_beyond_2026-12-09_not_allowed_per_4203 HOLD_unchanged
CHECKS {'daily_bs_max_2026_12_09': True, 'overlap_isST_full_match': True, 'daily_new_days_three_fields_blank': True, 'snapshot_panel_rows_3193': True} all_pass=True
```

## 判定读法（逐字段）

- **新发现（相对 4203 未核实项）**：`daily_bs.parquet` 内部最大日实测为 **2026-12-09**（此前沿 29 号 docstring 转述、未核实），比面板最大日多 1 日、面板后行数 3194。2026-12-08 重叠日与面板逐值全等（isST 3194/3194、amt 3191/3191、turn 3191/3191），证明它就是面板三字段的同口径原始源；其 2026-12-09 三字段齐全（amount 有限 3192、isST 非空 3194 且 True=141、turn 有限 3192）。即追加器至多可把 bs/turn 同口径推进到 2026-12-09。
- **amount**：同口径源至 2026-12-09；日线 csv.gz 12-09/10/11/14 四日 amount 非空全 0（sina_kline 段留空，与 data-3y manifest 一致），gap 两文件无此列。12-14 全市场快照有 amount（面板宇宙内 3193 行、>0 共 3191，amt/(volume×trade) 中位 1.0014，量级像元），但无与 bs amt 的重叠日可逐值验证，单位/口径**未核实**，只能列候选。12-10/11 本地无任何 amount 源（核查范围内）。
- **isST**：同口径源至 2026-12-09（True=141）；日线新日全空、gap 无列。名称代理：12-14 快照面板内名称含 ST 140 只，与 bs 12-09 的 141 只仅差 sz002717；12-15 名称快照（8 份，最新 4138）3191 行全在面板宇宙内、name_has_ST=139，与 bs 12-09 差 sz002305、sz002717（两只在 bs 为 ST、名称快照无 ST，原因未核实）。名称含 ST 与 baostock isST 的口径等价性**未核实**（摘帽/戴帽时点、退市整理等差异无重叠日验证），不得直接当 isST 填 bool 面板（4203 已禁缺源填 False）。meta.csv 无 isST 列、名称含 ST 213 只为当前名非点时，不可用。12-10/11 无本地源。
- **turnover**：同口径源为 daily_bs 的 `turn`，至 2026-12-09（有限 3192）；日线 turnover 新日全空、gap 无列。12-14 快照 `turnoverratio` 面板内 >0 共 3191、中位 1.5358，与面板 turn 末日中位 1.5526 量级相近（似 %），但分母（流通股本/总股本）与 bs turn 口径是否一致**未核实**、无重叠日验证，只能列候选。12-10/11 无本地源。
- **结论**：4203 的字段缺口**未关闭**——同口径三字段只多出 2026-12-09 一日；要追加到 12-14/15 仍缺 12-10、12-11 两日三字段的任何本地源，12-14 快照 amount/turnoverratio 与名称 ST 代理口径未核实。按 4203 规格，bs/turn 面板不得追加过 2026-12-09，HOLD 不变；解除仍需三字段新日同口径源（更新 daily_bs 或验证快照口径并补齐缺日）后按 R1–R7 对账。本项不写面板、不造数。

## 未核实

- daily_bs.parquet 的本地更新入口（baostock 拉取脚本/时点）：未核实（本项只读到其内部最大日 2026-12-09）。
- 12-14 快照 amount 单位与 bs amt 口径、turnoverratio 分母与 bs turn 口径、名称含 ST 与 baostock isST 等价性、sz002305/sz002717 名称与 isST 不一致原因、快照 253 只面板宇宙不在快照内原因：未核实。
- 核查范围限于上列本地源；范围外本地文件是否存在 12-10/11 三字段：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4208_topic && ~/workspace/.venv-realtime/bin/python run.py > output.txt`（只读 `~/workspace/18w-work/` 面板与 daily_bs.parquet、`~/workspace/data-3y/` 日线/gap、快照文件；确定性，已实跑 exit=0，约 9 秒）
