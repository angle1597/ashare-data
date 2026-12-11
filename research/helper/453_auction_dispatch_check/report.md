# HELPER_TODO 第 453 项：竞价 shard2 试点 dispatch 前检查

## P2 固定表

| 项目 | 数值 |
|---|---|
| 样本数 | 基础设施静态核查，无交易样本、无新回测；背景数字沿用 448/445：第119项信号 247 笔中未覆盖 33 笔（covered=214，coverage=0.8664），本项对象为 shard2 残片 1 片／独立周数不适用（非回测） |
| 区间 | shard2 已有 auc 202101..202109（9/72）、缺 202110..202612（63 月）、series 0/18；Release `auction` assets=1001，latest_updated=2026-12-10T21:07:17Z；Actions 最近运行 2026-12-11T05:35:21Z |
| 宇宙与 ST/退市口径 | market=sz 深市主板段（445 已核 000/001/002/003）；auction.py 无 ST 过滤、代码表取当前 TDX 列表（codes_from_current_tdx_list=True），已退市代码回填不到，缺口未核实 |
| 入场与离场时点 | 不适用（dispatch 前检查）；数据时点 09:25 正式撮合＋竞价过程快照（2025-07-22 起，series_gate_2025_07_22=True） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无交易、无终值）；不编 |
| 终值中位 p10 p90 | 不适用（同上） |
| 最大回撤 | 不适用（同上） |
| 两段（2021–23／2024–26） | 不适用（同上）；覆盖事实：shards_partial_or_missing=[2, 3, 5, 9, 10, 12, 13, 15, 19]，试点只动 shard2 |
| 逐年 | 不适用（同上）；试点预期新增资产 auc=63＋series=18，total=81，assets_after_pilot=1082 |
| 按周等权 t 值 | 不适用（无收益序列） |
| 对照组及差值 t 值 | 不适用（无对照组）；对照为 dispatch 前基线 assets=1001 vs 试点后预期 1082 |
| 滚动样本外 | 不适用（无定参） |
| 结论一句 | shard2 试点参数已可执行（shards=[2]、market=sz、start=2021-10-01、end=''、series=1、limit=''，预期 assets 1001→1082），但工作流无 concurrency 串行锁、OUT_PREFIX 固定 bf_s${i}_ 必须人工串行，且最近 crawl-auction 仍 failure、修复后无新运行——未经确认不 dispatch。 |

可复跑命令：`python3 run.py`（本地交付目录内；只读 PAT get-release/list-runs/get-file/get-repo，不 dispatch、不推送；stdout 原样见 output.txt）

## 1. 本次实测基线（output.txt 原样，与 448 一致、无新资产）

- release auction status=200 assets=1001 daily_assets=['auc_202612.parquet', 'aucseries_202612.parquet'] latest_updated=2026-12-10T21:07:17Z。
- shard2 auc=9/72 months=202101..202109 auc_missing=63 202110..202612 series=0/18 series_missing=18；已有 9 个资产 size 29855..44181、updated_at 2026-12-10T21:07:16Z..2026-12-10T21:07:17Z（逐个见 output.txt shard2_asset 行，验收时比对 size/updated_at 应不变——start=2021-10-01 不应触碰这 9 个文件，若变了说明窗口语义与预期不符，停查）。
- pilot_expected_new_assets auc=63 series=18 total=81 assets_after_pilot=1082（前提：start=2021-10-01 恰补缺月且无其它并发写入；行级完整性未核实）。
- list-runs status=200 total_count=17 returned=5；active_in_latest5=0（最近5条外有无在跑未核实，dispatch 前须再查）；最新仍是 2026-12-11T05:35:21Z crawl-auction #2 completed/failure id=48721798911，修复后无新运行（同 445/448），试点同时承担管道验收，失败不意外、按 §4 处置。
- repo default_branch=main pushed_at=2026-12-11T23:06:24Z。

## 2. workflow inputs 与 OUT_PREFIX 串行约束（本次实测）

- backfill_workflow sha=063f42d97d38200d89f9718c04df4517f8ba65cd（与 448 相同，未变更），inputs_defaults={'start': '2021-01-04', 'end': '', 'shards': '[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19]', 'limit': '', 'market': 'sz', 'series': '0'}；workflow_dispatch=True crons=[] max_parallel=['4'] timeout_minutes=['340'] fail_fast_false=True ncli=['16']。
- matrix_fromjson_shards=True：shards 是 JSON 数组字符串，试点传 "[2]"（字符串，不是数字 2）。
- wf_env_map START=True END=True SERIES=True MARKET=True LIMIT=True CODES_SHARD=True OUT_PREFIX=True；env 行原样：`START: "${{ inputs.start }}", END: "${{ inputs.end }}", SERIES: "${{ inputs.series }}", OUT_PREFIX: "bf_s${{ matrix.i }}_", NCLI: "16", MARKET: "${{ inputs.market }}"`。
- **串行约束**：concurrency_group=False（工作流层无串行锁，须人工串行），out_prefix_fixed_bf_s=True、out_prefix_input=False——OUT_PREFIX 固定 `bf_s${i}_` 无前缀输入。后果同 448：① 两轮 dispatch 同写 bf_s 文件必须串行，并发 upsert 互相 clobber 丢行；② market≠sz 时分片划分不同却同名写，文件变并集。试点单片（matrix 只有 i=2）内部无并发，风险只来自外部另一轮 backfill 同时跑——dispatch 前查 list-runs 无 active、且试点未验收前不发第二轮。
- crawl_auction_workflow sha=79f58e6e6cdad8a2d73d44ee1f47d0f2ae35c80f crons=['30 1 * * 1-5', '30 8 * * 1-5']（北京周一至周五 09:30/16:30）concurrency_group=True。它写 daily 前缀（auc_YYYYMM）与 bf_s 不同名，不直接碰撞；避开其定时窗是同 Release/TDX 负载的保守建议，未核实为硬约束。
- auction.py sha=bae85087ccc7dccc6057d9e3e1595472f4720fd1 common.py sha=567d2bd600fde9917efecb575691056c38f1cdb4（均与 445/448 相同）；env_start/end/market/series/limit/shard/out_prefix 全 True，code_list_input=False（无指定代码清单，limit 必须为空，勿用 limit 试点污染正式文件）；market_sz_only=True shard_slice=True（codes[i::n]）；upsert_keys_auc/series、upsert_fetch_merge、dedup_keep_last、publish_clobber、upload_retry3、fetch_fail_silent_none、err_rows_kept 全 True（语义同 448 §2：重跑幂等，但 fetch 旧资产失败会静默 clobber、err 行 keep-last 覆盖好行，验收必须查行数与 err）。
- minute_vwap_fields=False：试点补的是竞价撮合量，替代不了分钟 VWAP（同 445/448）。

## 3. 可执行参数表（待协调者确认，本项未 dispatch）

| 参数 | 值 | 理由/注意 |
|---|---|---|
| workflow | backfill-auction-tdx.yml | 无 cron，手动 dispatch |
| ref | main | repo default_branch=main（本次实测） |
| inputs.shards | "[2]" | JSON 数组字符串（fromJSON）；残片试点，缺口最短且已有 9 月可对照 |
| inputs.market | "sz" | 分片文件原始语义，先恢复干净基线（448 顺序理由） |
| inputs.start | "2021-10-01" | 跳过已有 202101..202109；该段行级完整性未核实，验收不过则以 start=2021-01-04 重跑本片 |
| inputs.end | "" | 与默认一致；空值语义（推定至最新交易日）未核实，202612 文件可能为当月部分月，验收按月份存在＋行数合理，不要求整月 |
| inputs.series | "1" | 连带补 series 18 月（202507..202612）；默认 '0' 不补，勿漏 |
| inputs.limit | "" | 必须为空；limit 会把部分行 upsert 进正式文件 |

待确认命令（**未执行**，协调者确认后才可跑）：
`python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py dispatch angle1597 ashare-data backfill-auction-tdx.yml --ref main --inputs '{"shards":"[2]","market":"sz","start":"2021-10-01","end":"","series":"1","limit":""}'`

dispatch 前最后一查：list-runs 无 active 运行；不在工作日 09:30/16:30 crawl-auction 窗口内（保守建议）；确认无其它 backfill 轮次在跑（人工串行，无锁）。

## 4. 验收判据（试点跑完后）

资产层（get-release 对比本报告基线）：
- assets=1082 精确值（1001+81），不等即未过；shard2 auc=72/72、series=18/18。
- 原有 9 个 bf_s2_auc_202101..202109 资产 size/updated_at 与 output.txt 基线一致（start 窗口不应触碰）；变了须查行数不减再放行。
- 其它分片与 daily 资产不变（shards_partial_or_missing 应变为 [3, 5, 9, 10, 12, 13, 15, 19]）。

行级（下载抽查，job 日志每文件打印 rows）：
- 去重：auc 按 (date,code)、series 按 (date,code,time) 无重复键。
- 字段 date/code/auc_price/auc_vol_lots/auc_orders/auc_amt_est 齐全；err 行数=0（>0 列明代码日期并重跑该片）；auc_price>0、auc_vol_lots≥0；code 段 ∈ 深市主板 000/001/002/003；date 落在文件月份内。
- 代码集一致性：新补月份代码集与已有 202101..202109 代码集应大体重合；代码表取当前 TDX 列表、两次运行代码表时点不同，重合度容差未核实——只作异常旗标；若明显错位，说明分片划分已漂移，余 8 片须改 start=2021-01-04 全量或先定口径再放大。
- series 文件 202507..202612 每月有点位行；2025-07 为半月（2025-07-22 起），行数少于整月属正常。

失败处置：单片 failure/timeout（340 分钟上限）只重跑同 inputs（upsert 幂等）；反复超时按年拆 start/end 分段；行数减少/err 覆盖好行则停后续 dispatch、该片以更宽 start 全量重跑；403/429 停并记录，不绕过。试点验收过后才按 448 §3 步2 补余 8 片。

## 5. 缺口清单（未核实）

1. 现有 bf 文件行级内容（行数/err/代码集）未核实——本项只查资产层，未下载 parquet；202101..202109 段完整性与代码集漂移待验收时核。
2. end='' 空值语义、单片全量时长、TDX 7709 在 Actions 的稳定性未核实；crawl-auction 修复后验收仍无新运行，试点兼管道验收。
3. list-runs 只回最近 5 条，更早/在跑运行未核实，dispatch 前须再查；工作流无 concurrency 锁，串行靠人工。
4. 已退市代码回填缺口大小未核实（代码表为当前 TDX 列表）；ST 口径采集层不做，消费层自理。
5. 33 笔未覆盖（背景沿用 448/445）与分钟 VWAP：试点不解决，仍未核实；market=sh/all 并集问题待 448 步4 前定。

无过线候选（基础设施 dispatch 前检查，未 dispatch，不报策略结论）。
