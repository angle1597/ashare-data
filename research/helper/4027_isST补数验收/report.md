# 4027 isST补数验收实跑：2026-12-09..15 可得源与字段完整性

**结论一句：2026-12-09/10/11/14 四个交易日 isST 非空 0/12766（逐日 0/3192、0/3192、0/3191、0/3191，非空率 0.0000），12-15 尚无行（盘前，未核实），本地无补数、公开源小探针仅得当日名称快照而非 PIT 历史 isST，未补齐、不造数、不按 4021 口径重跑首行，4021 首行维持 isST 缺失 fail-closed（正式候选 0、净值 1.000000、paper 腿 0/30），formal_pass=0。**

- 日期：2026-12-15。任务：核 2026-12-09..15 isST 可得源与字段完整性；补齐才按 4021 口径重跑首行记账，未补齐写明卡点不造数。验收标准：逐日 isST 非空率、与 12-08 口径一致性抽查。
- 数据：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（脚本实测 `DATA total_rows=2316429 window_rows=22344 window_days=['2026-12-04', '2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']`，窗口内 `(date,symbol)` 重复 `window_date_symbol_dup=0`）+ `gap_sina.csv` / `gap_20261214.csv` + `bs_aligned_v2.npz` / `cache_full5_v2.npz` + 补数目录 `~/workspace/data-3y/supplement/`（不存在）。

## 固定表头（数字复制自 output.txt）

| 项 | 内容 |
|---|---|
| 样本数 | 验收交易日 4（2026-12-09/10/11/14）、延段行 12766、isST 非空 0/12766；锚点日 2026-12-08 行 3192；一致性抽查样本 10 只；新回测 trials=0 |
| 区间 | 核查 2026-12-09..15（12-12 Sat、12-13 Sun 周末无行；12-15 Tue 盘前无行、未核实）；锚点 2026-12-08；本地 isST 止 2026-12-08 |
| 宇宙与 ST 口径 | 主板面板有行股逐日计（12-09/10 各 3192、12-11/14 各 3191）；PIT 逐日 isST∈{0,1}，未知不填 False、不用现名/旧值冒充历史；锚点 isST0=3052、isST1=140、非空率 1.0000；延段非空率逐日 0.0000 |
| 入场离场时点 | 不适用：本项为数据验收、无交易；未补齐故不重跑 4021 首行（其 T 日信号/T+1 收盘买口径不变、仍 fail-closed） |
| 成本三列 | 不适用：无进槽无平仓；4021 账本净值维持 1.000000（成本三列同值，未实际扣除） |
| 终值中位 p10 p90 | 不适用：非回测、无种子分布 |
| 最大回撤 | 不适用：无净值序列样本（仅起始点 1.000000） |
| 两段 | 不适用：数据验收无分段收益样本 |
| 逐年 | 不适用：同上 |
| 按周 t | 不适用：无周收益样本 |
| 对照组 | 锚点对照：2026-12-08 isST 非空 3192/3192（rate=1.0000、isST1=140、source=local_v2_cache）vs 延段四日 0/12766（source=sina_kline）；名称快照探针与锚点抽查 10/10 一致（见下，仅当日快照口径） |
| 滚动样本外 | 不适用：本项不产生样本外信号；4021 真样本外记账维持首行 fail-closed，isST 补齐前正式候选 0、补齐后不得回填已 BLOCKED 日 |
| 结论一句 | isST 未补齐（0/12766）、卡点在延段 PIT 源缺失，fail-closed 维持、不重跑 4021 首行；formal_pass=0 |

## 逐日完整性（复制自 output.txt DAILY/ACCEPT）

| 日期 | 行数 | isST 非空 | 非空率 | isST1 | amount 非空 | turnover 非空 | source | 验收 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-08（锚点） | 3192 | 3192 | 1.0000 | 140 | 3191 | 3191 | local_v2_cache | — |
| 2026-12-09 | 3192 | 0 | 0.0000 | 0 | 0 | 0 | sina_kline | pass=0 |
| 2026-12-10 | 3192 | 0 | 0.0000 | 0 | 0 | 0 | sina_kline | pass=0 |
| 2026-12-11 | 3191 | 0 | 0.0000 | 0 | 0 | 0 | sina_kline | pass=0 |
| 2026-12-12 | 0 | — | — | — | — | — | weekend | 不适用（周六） |
| 2026-12-13 | 0 | — | — | — | — | — | weekend | 不适用（周日） |
| 2026-12-14 | 3191 | 0 | 0.0000 | 0 | 0 | 0 | sina_kline | pass=0 |
| 2026-12-15 | 0 | — | — | — | — | — | no_rows_yet_preopen_unverified | 未核实（盘前无行） |

- 延段 isST 取值集合为空：`WINDOW_ISST_VALUES values=[] nonnull_total=0`；汇总 `SUMMARY window=2026-12-09..15 trading_days_checked=4 isST_nonnull_window=0/12766 anchor=2026-12-08 anchor_isST1=140 filled=0 formal_pass=0`。

## 本地可得源盘点（复制自 output.txt）

- gap 原始文件无 isST 列：`GAP file=gap_sina.csv rows=9575 cols=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume_shares', 'prev_close'] dates=['2026-12-09', '2026-12-10', '2026-12-11'] has_isST_col=False`；`GAP file=gap_20261214.csv rows=3191 … dates=['2026-12-14'] has_isST_col=False`（新浪 K 线接口无 isST/amount/turnover，延段三字段同缺）。
- 补数目录不存在：`SUPPLEMENT dir=/home/hatch/workspace/data-3y/supplement exists=False files=[]`（2824 约定的 ext_fields.csv+provenance.json 未到位）。
- 本地缓存止于锚点日：`NPZ bs_aligned_v2 … days=2020-09-28..2026-12-08 T=1500 isST_shape=[1500, 3446] isST_lastrow_finite=3446 isST_lastrow_true=140`；`NPZ cache_full5_v2 … days=2020-09-28..2026-12-08 T=1500`。bs 末行 isST_true=140 与面板锚点 isST1=140 一致（口径同源互证）。
- 原源工具库缺失：`LIB baostock installed=False`、`LIB akshare installed=False`、`LIB pyarrow installed=False`、`LIB fastparquet installed=False`——baostock 实时查询通道未核实（未装库、未登录外部服务），本地 parquet 落盘本机不可读（2816 已记，本项未复核其内容）。

## 与 12-08 口径一致性抽查 + 公开源小探针

- 锚点分布：`ANCHOR date=2026-12-08 rows=3192 isST_values=[0.0, 1.0] isST0=3052 isST1=140`；确定性样本 `SAMPLE anchor_isST1_first5=['sh600053', 'sh600079', 'sh600080', 'sh600082', 'sh600084'] anchor_isST0_first5=['sh600000', 'sh600004', 'sh600006', 'sh600007', 'sh600008']`。
- 小探针（新浪 hq 名称快照，1 次请求 10 只，无 403/429）：`PROBE source=sina_hq_name_snapshot status=200 requested=10 parsed=10 match_anchor=10 mismatch=0 scope=snapshot_on_probe_day_only_not_PIT_2026-12-09..14`。逐只：sh600053 *ST九鼎、sh600079 ST人福、sh600080 ST金花、sh600082 ST海泰、sh600084 *ST尼雅（name_has_ST=1，与锚点 isST=1 一致）；sh600000 浦发银行、sh600004 白云机场、sh600006 东风股份、sh600007 中国国贸、sh600008 首创环保（name_has_ST=0，与锚点 isST=0 一致）。
- 判定边界：名称快照只证明探针当日（2026-12-15 盘前）这 10 只的名称 ST 标记与 12-08 锚点一致；它不是 12-09..14 的 PIT 历史 isST——期间戴帽/摘帽逐只事件未核实，用现名回填历史即现名删改历史（survivorship 口径错误），不采。全宇宙名称口径与 baostock isST 是否逐只等价（退市整理等边缘情形）未核实，10 只样本不足以背书。

## 卡点与解除条件

1. 卡点一（延段源）：延段四日 OHLCV 来自 sina_kline，接口无 isST/amount/turnover，三字段非空同为 0；本地 bs/cache 止 2026-12-08，supplement 补数未到位。
2. 卡点二（历史 PIT）：公开名称快照只能给当日截面，补不了 12-09..14 历史 PIT；沿用 12-08 值（4021 影子代理口径）同样非 PIT、仅影子清单。
3. 卡点三（原源通道未核实）：baostock 为历史 isST 原源，但本机未装库，其实时查询延段覆盖未核实；是否引入该通道需另行小闭环验证（样本股与 12-08 锚点逐值对照、限速、403/429 停手），本项未擅自装包/登录。
4. 解除条件（沿 2816/2824）：延段每交易日全部有行股 PIT isST + isST_source 入账、非空率 100%、与锚点 isST1=140 的逐只变更有据（戴帽/摘帽事件），或 supplement/ext_fields.csv+provenance.json 按 2824 约定到位并六项验收全过；解除后自次一信号日起记正式候选，已 BLOCKED 日不回填。
5. 前瞻通道（未核实、供后续项）：自 2026-12-15 起若每日盘前留存全宇宙名称快照+时点入账，可逐日积累当日 PIT 截面，但名称口径与 baostock isST 等价性须先全宇宙对照验证后才可作正式源。

## 结论与保留

- 判定行：`VERDICT isST_filled=0 rerun_4021_first_row=0 fail_closed_maintained=1 formal_candidates=0 nav=1.000000 paper_legs=0/30 formal_pass=0`。
- 未核实：12-15 当日行情/isST、12-09..14 期间戴帽/摘帽事件、baostock 实时通道延段覆盖、名称口径全宇宙等价性、255 只无行股逐只原因（沿 manifest）。
- 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0（只验收数据，不测新规则、不扫阈值）；paper only，不动真钱、不下单。
- 机制一句：逐日非空率+锚点抽查把「补没补齐」钉成可复跑的 0/12766 与 10/10 两个数，名称快照的一致性被明确限定在当日截面，防止用现名回填历史 PIT 把 fail-closed 悄悄绕开。
- 可复跑命令：`cd ~/workspace/4027_task && python3 run.py`（输出打印并写入同目录 output.txt；依赖本地 `~/workspace/data-3y/` 与 `~/workspace/18w-work/` 两 npz；含 1 次新浪 hq 小探针请求，403/429 即停并记录，探针结果随当日名称变化）。

formal_pass=0
