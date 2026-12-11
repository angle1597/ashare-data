# HELPER_TODO 第 448 项：竞价回填缺片路径

## P2 固定表

| 项目 | 数值 |
|---|---|
| 样本数 | 基础设施静态核查，无交易样本；对象：第119项信号 247 笔中未覆盖 33 笔（covered=214，coverage=0.8664）／独立周数不适用（非回测）；背景数字沿用 445（`445_sz_auction`），419 结论见正文注 |
| 区间 | 未覆盖入场 2026-08-10..2026-11-26（by_month={'202608': 13, '202609': 2, '202610': 3, '202611': 15}）；Release `auction` 回填月份 202101..202612；Actions 最近运行 2026-12-11T05:35:21Z |
| 宇宙与 ST/退市口径 | 主板段 000/001/002/003/600/601/603/605（445 已核）；auction.py 无 ST 过滤、代码表取当前 TDX 列表（codes_from_current_tdx_list=True），已退市代码回填不到，缺口未核实 |
| 入场与离场时点 | 不适用（采集核查）；数据时点 09:25 正式撮合＋竞价过程快照（2025-07-22 起） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无交易、无终值）；不编 |
| 终值中位 p10 p90 | 不适用（同上） |
| 最大回撤 | 不适用（同上） |
| 两段（2021–23／2024–26） | 不适用（同上）；覆盖事实：回填分片完整 11/20、缺/残 9 片 |
| 逐年 | 不适用（同上）；完整分片月份 202101..202612 共 72 个月、series 18 个月 |
| 按周等权 t 值 | 不适用（无收益序列） |
| 对照组及差值 t 值 | 不适用（无对照组） |
| 滚动样本外 | 不适用（无定参） |
| 结论一句 | 缺 801 个资产（auc=639＋series=162），可执行顺序为先 sz 补 9 片（残片 2 号试点→余 8 片）再 market=sh 短窗补 33 笔中沪市 21 笔（sz 12 笔随 sz 补齐后核验，缺则 market=all 兜底），但两轮同写 bf_s 文件必须串行、market≠sz 会使分片文件变并集，且竞价量仍替代不了分钟 VWAP 滑点。 |

可复跑命令：`python3 research/helper/448_auction_shards/run.py`（本地交付目录内为 `python3 run.py`；只读 PAT get-file/list-runs/get-release，不 dispatch、不推送；stdout 原样见 output.txt）

注：419 背景（源 HELPER_TODO 第419项结论行，非本脚本输出）：沪竞价额中位 765 万占全日 2.25%、1 万单参与率中位 0.131%；深竞价/排队/未覆盖 33 笔未核实。本项只给回填路径，不更新 419/119 结论。

## 1. 缺/残分片明细（本次实测，output.txt 原样）

- Release `auction` assets=1001，daily_assets=['auc_202612.parquet', 'aucseries_202612.parquet']，latest_updated=2026-12-10T21:07:17Z——与 445 一致，期间无新资产。
- shards_complete=[0, 1, 4, 6, 7, 8, 11, 14, 16, 17, 18]（每片 auc=72/72、series=18/18）。
- shard 2 残片：auc=9/72，已有 202101..202109，auc_missing=63 ['202110..202612']，series=0/18 全缺。
- shard 3/5/9/10/12/13/15/19 全缺：auc=0/72、series=0/18。
- missing_assets auc=639 series=162 total=801；assets_after_sz_complete=1802（=20*72+20*18+2 daily）。此为 sz 补齐后的资产数验收基线。
- Actions 仍未验收：list-runs total_count=17，auction_runs_in_latest5=1，最新仍是 2026-12-11T05:35:21Z crawl-auction #2 completed/failure；修复后无新运行（同 445）。

## 2. 回填机制关键事实（决定顺序与验收）

- 工作流 `backfill-auction-tdx.yml` sha=063f42d97d38200d89f9718c04df4517f8ba65cd，inputs_defaults={'start': '2021-01-04', 'end': '', 'shards': '[0..19]', 'limit': '', 'market': 'sz', 'series': '0'}，max_parallel=['4']，timeout_minutes=['340']，fail_fast_false=True，ncli=['16']。缺 9 片 waves=ceil(9/4)=3；33 笔全 20 片 waves=ceil(20/4)=5。
- **命名碰撞**：out_prefix_fixed_bf_s=True、out_prefix_input=False——OUT_PREFIX 固定 `bf_s${i}_`，无前缀输入。而分片划分随 market 变：market_all_is_both=True、codes_sorted_set_bare_code=True、shard_slice=True（codes[i::n]），sz/sh/all 三种代码表排序后切分完全不同，却写同名 `bf_s<i>_auc_YYYYMM.parquet`。后果：market=sh/all 短窗回填是往 sz 分片文件里 upsert 并集（文件变超集、后续 sz 重跑删不掉沪市行、202608..202611 各片行数不再可横向比），不是独立数据集。要分片纯净须先改工作流加 out_prefix 输入（如 bf33_s），现版不可执行——二选一由协调者定，默认按并集语义验收（消费方按裸 code 读取、沪深段不重叠，可用）。
- **去重语义**：upsert_keys_auc=['date','code']、upsert_keys_series=['date','code','time']、upsert_fetch_merge=True、dedup_keep_last=True、publish_clobber=True、upload_retry3=True。重跑同片幂等（新行覆盖旧行），失败只重跑失败片即可。
- **两个静默风险**：fetch_fail_silent_none=True——upsert 下载旧资产失败时当作不存在，只写新数据 clobber 覆盖，旧行静默丢失；err_rows_kept=True——单票单日异常写 err 行（auc 字段为空），keep-last 会覆盖旧好行。验收必须查行数不减＋err 行。
- 无指定代码清单（code_list_input=False，只有 limit_only=True），33 笔只能整市场短窗跑；limit 测试会把部分行 upsert 进正式文件，**不要用 limit 试点**。
- 代码表取当前 TDX 列表（codes_from_current_tdx_list=True）：已退市/已摘牌代码不在表内，2021 起历史回填天然缺退市票，缺口大小未核实；新上市票对上市前日期只会产生空/err 行。
- 字段齐全 auc_price/auc_vol_lots/auc_orders/auc_amt_est=True；minute_vwap_fields=False，竞价量替代不了 1/3/5 分钟 VWAP（同 445）。

## 3. 可执行回填顺序（本项未 dispatch，协调者执行）

前置：以 output.txt 为基线快照（assets=1001、各片月份）；确认无 backfill/crawl-auction 正在运行（list-runs）；**两轮 dispatch 必须串行**（同写 bf_s 文件，并发 upsert 互相 clobber 丢行），避开工作日 09:30/16:30 crawl-auction 定时窗。

| 步 | dispatch inputs（backfill-auction-tdx） | 依赖/理由 |
|---|---|---|
| 1 试点 | shards=[2], market=sz, start=2021-10-01, end='', series=1, limit='' | 残片缺口最短（auc 缺 63 月）且已有 9 月可对照行数；先验证 failure 修复后管道＋series 能跑通，再放大。start 跳过已有 202101..202109（该段行级完整性未核实，验收不过则以 start=2021-01-04 重跑本片） |
| 2 补余片 | shards=[3,5,9,10,12,13,15,19], market=sz, start=2021-01-04, end='', series=1, limit='' | 依赖步1验收过；max_parallel=4 分 2 波，fail-fast=false，失败片单独重跑同 inputs |
| 3 sz 验收 | 不 dispatch，查 Release＋抽文件行级核验（判据见 §4） | assets 应达 1802；同时核 33 笔中 sz 12 笔在 bf 文件中是否已有行 |
| 4 补 33 笔沪市 | shards=[0..19 全], market=sh, start=2026-08-10, end=2026-11-26, series=1, limit='' | 依赖步3；21 笔沪市（by_segment 600:7/603:13/605:1）只能靠 sh/all。窗口 79 个工作日（实际交易日未核实），短窗 5 波。若步3发现 sz 12 笔仍缺，改 market=all 同窗口一轮兜底（并集更大但一次覆盖 33/33） |
| 5 33 笔验收 | 按 output.txt 的 33 行清单逐笔 join 核验（判据见 §4） | 通过后才可回头更新 119 竞价量分子；分钟 VWAP 分母仍未核实 |

顺序理由：先 sz 后 sh——sz 是分片文件的原始语义，先恢复干净基线（1802 资产、每片 72/18）再叠加并集，行数增量才可归因；反序则缺片文件先被沪市行污染、sz 补齐验收失去对照。

## 4. 验收判据

资产层（每步后查 get-release）：
- 步1后：shard2 auc=72/72、series=18/18，assets=1001+63+18=1082。
- 步2后：shards_partial_or_missing=[]，assets=1802（精确值，不等即未过）。
- 步4后：assets 仍为 1802（同名 upsert 不新增资产；若改 out_prefix 方案则 +20片×4月×2类=160，另行基线）。

行级（下载抽查，job 日志每文件打印 rows）：
- 去重：auc 按 (date,code)、series 按 (date,code,time) 无重复键。
- 行数不减：预存文件（shard2 的 202101..202109、步4涉及的 202608..202611 各片）重跑后行数 ≥ 重跑前；减少即疑 fetch 静默失败覆盖，停并按 §5 处置。
- 字段：date/code/auc_price/auc_vol_lots/auc_orders/auc_amt_est 齐全；err 列为空或 err 行数=0（>0 须列明代码日期并重跑该片）；auc_price>0、auc_vol_lots≥0；code 段 ∈ 主板八段；date 落在文件月份内且为交易日。
- 横向：同月各片代码数应接近（codes[i::20] 切分差 ≤1，但各轮代码表时点不同，容差未核实——只作异常旗标，不作硬判据）；步4后 202608..202611 各片行数应普遍高于相邻月（并集效应），不作横向比较。

33 笔覆盖（步5）：
- 清单以 output.txt `uncovered <sym> entry=<date>` 33 行为准（sz001232@2026-08-10 起至 sz002275@2026-11-26，by_month 202608:13/202609:2/202610:3/202611:15）。
- 逐笔在 auc 文件中查 (date=entry, code=sym 去市场前缀) 行存在且 auc_price/auc_vol_lots 非空，须 33/33；series 同日有点位单独报告，不作硬门槛。
- 33/33 只证明竞价撮合量补齐；开盘 5 分钟量分母与分钟 VWAP 仍未核实，119 滑点结论不自动更新。

## 5. 失败处置

- 单片 job failure/timeout（340 分钟上限）：只重跑该片同 inputs（upsert 幂等）；反复超时则按年拆 start/end 分段跑（按月 upsert，安全），单片全程时长未核实（最近 5 条运行无 backfill 记录）。
- upload 失败（publish 内重试 3 次后 SystemExit）：重跑该片即可，勿手工传文件。
- 行数减少/err 行覆盖好行：停后续 dispatch，该片以更宽 start 全量重跑恢复；Release clobber 无版本回滚（未核实有无历史版本），故每步前留基线快照。
- 403/429：停并记录，不绕过、不重试风暴（同仓规）。
- crawl-auction 定时跑仍 failure：不阻塞 backfill（不同工作流、不同文件前缀），但 daily auc_YYYYMM 积累不可靠，33 笔历史缺口只能靠步4，不能等日更。

## 6. 缺口清单（未核实）

1. 现有 bf 文件行级内容（行数/err/代码数）未核实——本项只查资产层，未下载 parquet；sz 12 笔是否已在完整片文件中未核实（步3核）。
2. 已退市代码回填缺口大小未核实（代码表为当前 TDX 列表）；ST 口径采集层不做，消费层自理。
3. 单片全量回填时长、TDX 7709 在 Actions 的稳定性未核实；crawl-auction 修复后验收仍无新运行。
4. market=sh/all 并集污染是否可接受、或先改 out_prefix 输入——待协调者定；本项默认并集验收。
5. 33 笔分钟 VWAP/开盘 5 分钟量：竞价回填补不了，仍未核实。

无过线候选（基础设施路径核查，不报策略结论）。
