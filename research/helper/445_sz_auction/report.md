# HELPER_TODO 第 445 项：深市竞价量补齐核查

## P2 固定表

| 项目 | 数值 |
|---|---|
| 样本数 | 基础设施静态核查，无交易样本；对象：第119项信号 247 笔中未覆盖 33 笔（covered=214，coverage=0.8664）／独立周数不适用（非回测） |
| 区间 | 未覆盖入场 2026-08-10..2026-11-26；Release `auction` 回填资产月份 202101..202612（完整分片）；Actions 最近运行 2026-12-11T05:35:21Z |
| 宇宙与 ST/退市口径 | 主板前缀 ['600','601','603','605','000','001','002','003']（common.py MAIN，is_main 过滤＋category=a_share）；auction.py 内 st_filter=False，无 ST/退市过滤，ST 口径未核实（采集层不做，消费层须自理） |
| 入场与离场时点 | 不适用（采集核查）；数据时点为 09:25 正式撮合（opening_match_history）＋竞价过程快照（2025-07-22 起） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无交易、无终值）；不编 |
| 终值中位 p10 p90 | 不适用（同上） |
| 最大回撤 | 不适用（同上） |
| 两段（2021–23／2024–26） | 不适用（同上）；覆盖事实分段见正文（回填分片 11/20 完整） |
| 逐年 | 不适用（同上）；回填月份覆盖 202101..202612 共 72 个月（完整分片） |
| 按周等权 t 值 | 不适用（无收益序列） |
| 对照组及差值 t 值 | 不适用（无对照组）；对照为远程 vs 本地文件（remote_eq_local=False，见正文） |
| 滚动样本外 | 不适用（无定参） |
| 结论一句 | 深市段与竞价量字段代码齐全，但 Actions 验收未过（最近 crawl-auction #2 failure 且修复后无新运行）、深市回填只完成 11/20 分片、33 笔未覆盖中深市仅 12 笔且竞价量替代不了分钟 VWAP 滑点——补齐路径存在但三处缺口未核实/未完成。 |

可复跑命令：`python3 research/helper/445_sz_auction/run.py`（本地交付目录内为 `python3 run.py`；只读 PAT get-file/list-runs/run-jobs/get-release，不 dispatch、不推送；stdout 原样见 output.txt）

## 1. 代码覆盖（远程为准，本地已过期）

- 远程 `crawl/auction.py` status=200，sha=bae85087ccc7dccc6057d9e3e1595472f4720fd1，remote_len=4195；本地 local_len=3965，remote_eq_local=False。差分：远程多了「正式撮合为空时只存竞价过程快照」的 series_only_fallback=True（注释称 2026-12-11 午间实测 recs=0，正式撮合由 16:30 补跑补齐），本地没有。**父级勿用本地版覆盖远程。**
- 深市段：000/001/002/003 全部 covered（common.py MAIN 含深市四段＋沪市 600/601/603/605，remote common sha=567d2bd600fde9917efecb575691056c38f1cdb4）；market_env_sz_sh=True，默认双市场 ("sh","sz")，MARKET=sz 可只跑深市。
- 竞价量字段齐全：auc_price、auc_vol_lots（手）、auc_orders、auc_amt_est 全部 present；过程快照 matched_vol/unmatched_vol/unmatched_dir present，series_from_2025_07_22=True。minute_vwap_fields=False——**没有分钟 VWAP 字段**。
- 回填参数：start_end_env=True（START/END）、shard_env=True（CODES_SHARD=i/n）、SERIES 开关；但**无指定代码清单参数**（只有 LIMIT 前 N 只），无法只补 33 只指定票，要补只能整市场/整分片跑。

## 2. Actions 验收状态：未过（不编通过）

- 工作流远程存在：crawl-auction.yml sha=79f58e6e6cdad8a2d73d44ee1f47d0f2ae35c80f，crons=['30 1 * * 1-5','30 8 * * 1-5']（北京 09:30 主跑＋16:30 补跑）；backfill-auction-tdx.yml sha=063f42d97d38200d89f9718c04df4517f8ba65cd，无 cron、手动 dispatch、market_default_sz=True、max_parallel=['4']（本地版为 20 且 crawl 本地只有 16:30 一条 cron，本地均已过期，remote_eq_local=False）。
- list-runs status=200，total_count=17，returned=5（helper 只回最近 5 条）；其中 auction_runs_in_latest5=1，且它就是全仓最新一条运行：2026-12-11T05:35:21Z（北京 13:35）crawl-auction #2 workflow_dispatch completed/failure id=48721798911 head=b8e436d6；run-jobs 显示失败步为 `Run cd crawl && python auction.py`，其余步 success/skipped。
- 即：远程 series-only 兜底修复之后，**尚无任何新运行**（最新运行即失败那条），验收状态=未核实通过；下一次定时跑为周一 09:30/16:30（cron 推算），结果出来前不得称已验收。第 2 项旧结论「管道测试跑通」与本次 failure 并存，以最新运行为准。

## 3. 回填完成度：11/20 分片（深市未补齐）

- Release `auction` status=200，assets=1001，daily_assets=['auc_202612.parquet','aucseries_202612.parquet']，latest_updated=2026-12-10T21:07:17Z。
- shards_complete_72m=[0,1,4,6,7,8,11,14,16,17,18]（每片 auc_months=72，202101..202612，series_months=18）；shards_partial_or_missing=[2,3,5,9,10,12,13,15,19]，其中 shard 2 只有 auc_months=9（202101..202109）、series_months=0，其余 8 片为 0。
- 分片方式为排序后 codes[i::20]，缺 9/20 片≈深市主板约四成半代码的回填资产缺失（精确代码数未核实，资产层口径）。补法：dispatch backfill-auction-tdx，shards=[2,3,5,9,10,12,13,15,19]、market=sz、start=2021-01-04、series 按需（1 会连带 2025-07-22 后过程快照）；本项只核查、未 dispatch。

## 4. 未覆盖 33 笔：来源与回填路径

- 来源是第119项 W4 分钟滑点（signals_event.csv）：signals_total=247，covered=214，uncovered=33，coverage=0.8664；uncovered_entry_range=2026-08-10..2026-11-26（HF 分钟数据止点 2026-08-07 之后，含 sz001232 HF 404 一笔，见 119 报告）。
- **不是纯深市问题**：uncovered_by_market={'sz':12,'sh':21}，by_segment={'000':2,'001':4,'002':6,'600':7,'603':13,'605':1}。backfill 默认 market=sz 只能覆盖 backfill_default_market_sz_covers=12/33，另 21 笔沪市须 market=all 或单独 market=sh。
- 可行回填路径（未执行）：dispatch backfill-auction-tdx，market=all（或 sz/sh 各一轮）、start=2026-08-10、end=2026-11-26、series=1（该区间在 2025-07-22 之后，过程快照可取）、shards 全 20 片；或等 crawl-auction 每日积累覆盖未来信号（历史 33 笔不会自动补）。
- **关键缺口**：补回的是 09:25 撮合价/量/笔数＋竞价过程匹配量，能回答 119 的「竞价量占开盘 5 分钟量比例」的一半（分子），但 33 笔开盘 5 分钟量（分母）同样缺失，且 minute_vwap_fields=False，**1/3/5 分钟 VWAP 滑点仍未核实、不能用竞价量替代**。119 晚段混合口径结论不因本回填自动更新。

## 5. 缺口清单（未核实）

1. crawl-auction 修复后验收：无新运行，未核实（等周一 09:30/16:30 定时跑或手动 dispatch 后查 list-runs）。
2. 深市回填缺 9/20 分片（含 shard2 残片），精确缺失代码数未核实；补跑未执行。
3. 33 笔中 21 笔为沪市，sz 默认回填覆盖不了；且无指定代码清单参数，只能整市场跑。
4. 33 笔分钟 VWAP 滑点、开盘 5 分钟量分母：竞价数据补不了，仍未核实。
5. auction.py 无 ST/退市过滤（st_filter=False），消费方口径未核实；list-runs 只回最近 5 条，更早 backfill 运行成败未核实（以 Release 资产为据）。

无过线候选（基础设施核查，不报策略结论）。
