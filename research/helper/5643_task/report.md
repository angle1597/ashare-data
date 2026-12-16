# 5643 632 classified 管道缺口实证：一次性历史批处理无增量接线＋12月 raw 异地异名＋交易日历止 12-08，三重断点致 signal_date 停 2026-12-01

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 管道核查项，不新增回测样本。classified 45,598 行、signal_date>2026-12-01 共 0 行；12月 raw 16,643 行内存干跑分类命中 436 条，其中 signal_date 为空 358/436；632 口径中标 34 条（signal 空 28）、增持 plan 32 条（signal 空 24）；纸面仍 0/30，独立周 n/a |
| 区间 | classified 月文件 202101–202611（71 个），signal_date 2021-01-04～2026-12-01；12月 raw notice_date 2026-12-07～12-17，12-01～06 共 0 行；交易日历 2020-09-28～2026-12-08；核查日 2026-12-17 |
| 宇宙与 ST/退市口径 | 沿 632 冻结口径，本项不筛股、不改定义；classified 本身不剔 ST（下游 PIT isST 过滤），12月点时 isST 缺失状态沿 5640、fail-closed |
| 入场与离场时点 | 沿冻结协议（增持 plan signal_date 开盘入场）；classified 无 12-01 后 signal_date 即无新信号；干跑 436 条中 358 条 signal_date 为空、非空最大仅 2026-12-08，不得入场 |
| 成本 0.25%/0.5%/1% | n/a（核查项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面 0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真 OOS；632 纸面 HOLD 0/30 不变 |
| 结论一句 | classified 停 2026-12-01 不是分类规则失效，而是管道从未增量接线：classify.py 只读同目录 data_raw/ann_raw_YYYYMM.parquet（止 202611、2026-12-11 一次性批跑），12月 raw 在 .crawl-tmp 且命名 ann_202612.parquet 无人搬运，且分桶交易日历止 2026-12-08 使干跑 358/436 条 signal_date 为空；补齐搬运＋日历＋12-01～06 回填前 632 维持 HOLD 0/30，formal_pass=0 |

可复跑命令：`cd ~/workspace/5643_task && python3 run.py > output.txt`（exit=0，复跑逐字一致已验；只读源文件，干跑仅内存）。

formal_pass=0（管道核查项，不涉及过线候选，不跑五线/分半，不改冻结定义；未推仓库、未改 HELPER_TODO、未动真钱/未下单）。

## 三重断点（数字原样出自 output.txt）

1. **一次性批处理、无增量接线**：`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py`（7,329 B，mtime 2026-12-11 07:34）硬编码相对路径 `RAW="data_raw"`、`OUT="classified"`，glob `data_raw/ann_raw_*.parquet` 全量逐月重写 `ann_classified_{ym}.parquet`＋`coverage_by_month.csv`，无增量/append 模式、无参数。`classify.log`（mtime 2026-12-11 09:23）只跑过一轮：`71 raw month files`，末行 `202611 raw 15914 classified 661`。爬虫侧 `~/workspace/ashare-data/crawl/ann.py` 与 workflow `crawl-ann.yml`（cron `0 11 * * 1-5`）均不含 classify 字样，只 upsert `ann_{ym}.parquet` 到 Release——**日常爬取与分类之间没有任何自动衔接**（本地 cron 是否另有接线：未核实，本项只查了上述脚本/workflow）。
2. **12月 raw 异地异名、中间表无 12月**：`data_raw/` 71 个月文件止 `ann_raw_202611.parquet`（686,876 B，mtime 2026-12-11 09:19），`ann_raw_202612.parquet` 不存在；`classified/` 同样 71 个月止 `ann_classified_202611.parquet`（44,923 B，mtime 2026-12-11 09:23），coverage 71 行末行 202611（raw 15,914/classified 661）。12月 raw 实际在 `~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`（532,819 B，mtime 2026-12-16 08:34，16,643 行），命名缺 `_raw_` 且不在 `data_raw/`，classify 的 glob 永远扫不到。好消息：其 schema 与 11月 raw 逐列全等（10 列，`schema_equal=True`），搬运无需改字段。classified 全量 45,598 行 signal_date max=2026-12-01（11月 announce max 11-30 盘后披露→次交易日 12-01），其后 0 行——停点与批跑截止月完全吻合。
3. **交易日历止 2026-12-08**：classify 分桶依赖 `~/workspace/18w-work/data/cache_full5_v2.npz`（mtime 2026-12-10）的 days（1,500 天，2020-09-28～2026-12-08，12月仅 12-01/02/03/04/07/08）；`next_tday` 超出日历返回 None。用 classify 原样 `match/parse_ts/bucket` 对 12月 raw 内存干跑：命中 436 条（重组 156/回购 102/增持 70/合同 68/控变 40，与 5640 一致），但 **signal_date 空 358/436**，非空最大 2026-12-08；632 口径中标 34 条空 28、增持 plan 32 条空 24。即便今天把 raw 搬进 data_raw 直接重跑，12-09 后披露的信号大半会以 signal_date=None 落表，下游按 signal_date 取信号仍取不到——日历不续，搬运白搬。

## 12-01 后缺口清单（output.txt 逐日行数）

- **12-01～06：raw 0 行/日**（12月 raw notice_date 起 12-07）。成因未核实（5640 已标）；这 6 天含 4 个交易日（12-01/02/03/04 在日历内），其公告若不回填，12月初信号永久缺失，且前置中标序列会出现假断档。
- **12-07 仅 106 行、12-13 仅 1 行、12-14 仅 189 行、12-17 仅 250 行**，与 12-08～12、15、16 的 1,756～3,319 行/日量级不符，完整性未核实（12-13/14 为周末与否、12-17 为当日未完，均未核实，不下结论）。
- **classified 侧**：202612 月文件不存在、coverage 无 202612 行、signal_date 12-02 后 0 行。
- **日历侧**：2026-12-09 后交易日不在 cache 内，signal_date 不可生成（干跑空 358 条的 notice 分布 12-07～12-17，见 output）。
- **finalize.py 硬编码**缺口核查止 `dt.date(2026,11,30)`，即便重跑 merge→classify→finalize，年分片与缺口清单也不会覆盖 12月（该硬编码只影响年分片/缺口报告，不影响月 classified 本身）。

## raw→classified 可复跑路径（未执行，待批准；不改冻结定义）

1. 回填 12-01～06（及核 12-07/13/14 完整性）：`crawl/ann.py` 支持 `START/END` 环境变量回填（workflow 亦有 start/end inputs），产出仍为 `ann_202612.parquet` 口径；403/429 立停。
2. 搬运改名：把补齐后的 12月 raw 放到 `04-ann/data_raw/ann_raw_202612.parquet`（schema 已验全等；注意与已有 16,643 行按 [art_code,code] 去重合并，em 8,340/cninfo 8,303 双源并存，classify 内已按 [art_code,code] 去重）。
3. 续交易日历：cache_full5_v2 的 days 须延至至少覆盖披露日后一交易日（否则 signal_date=None 落表）；日历来源/续法本项未核实，不得用自然日冒充交易日。
4. 在 `04-ann/` 目录内跑 `python3 classify.py`（相对路径，cwd 错则扫不到 raw）；注意它全量重写 72 个月 classified＋coverage，重跑前应备份并核对历史月份行数不变（幂等性未核实）。
5. 验收：coverage 出现 202612 行、classified signal_date 出现 12-02 后日期且 null_signal=0、632 子集计数与干跑对账；再叠加 PIT isST/amount 补齐后，才谈 632 纸面 append。finalize 的 2026-11-30 硬编码如需年分片覆盖 12月，另行改（属脚本维护，不改分类/信号定义）。

## 未核实与边界

- 12-01～06 缺口成因、12-07/13/14/17 完整性、本地 cron 是否有 classify 接线、日历续法、classify 全量重跑幂等性、PIT isST/amount 是否已补：未核实。
- 本项只读＋内存干跑，未写任何源文件、未搬运 raw、未推仓库、未改 HELPER_TODO。

## 结论

5643 完成：classified 停 2026-12-01 的根因是三重断点——classify.py 为 2026-12-11 一次性批处理且与日常爬虫无接线、12月 raw（16,643 行）异地异名不在 data_raw/、分桶日历止 2026-12-08（干跑 358/436 条 signal_date 为空）；缺口清单为 12-01～06 raw 0 行、12-07/13/14/17 行数异常待核、classified 无 202612；可复跑路径已列（回填→搬运改名→续日历→目录内重跑→验收），执行前 632 维持 HOLD 0/30，formal_pass=0，不报过线。
