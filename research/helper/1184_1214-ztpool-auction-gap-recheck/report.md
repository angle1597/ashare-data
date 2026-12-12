# 第1184项：12-14缺口 zt_pool 与竞价责任路径复核（1179两项）

| P2 固定表 | 值 |
|---|---|
| 类型 | 缺口只读复核（非回测，不抓新数据、不dispatch、不填旧值、不改规则、不下单、不改HELPER_TODO/SUMMARY） |
| 样本数（笔数／独立周数） | 不适用（核对项）；本地zt_2026.parquet 153行（12-10共79、12-11共74），Release资产ztpool 1个/auction 1001个 |
| 区间 | 复核时点2026-12-13（周日）；信号日2026-12-11（周五）；目标开盘2026-12-14（周一） |
| 宇宙与 ST/退市口径 | 未核实（沿用crawl/zt.py主板过滤与crawl/auction.py主板口径，未改；本项不重算信号） |
| 入场与离场时点 | 不适用（核对项）；真实9:25竞价2026-12-14未到，未核实 |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（核对项）；对照探针cold_2026-12-09.json仓库200（1676字符）证明404为真缺失 |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | 0组（未调参、未改规则、未凑数） |
| 结论一句 | 两项均未补齐到可核实状态：zt 12-11本地已抓（zt53/zb15/dt6）但只在本地skip publish、仓库逐日文件404且Release zt_2026.parquet停2026-12-10T19:06:36Z；真竞价Release auc_202612.parquet停2026-12-10T19:08:30Z、本地只有test_mode样本与cold_auction_2026-12-09，12-14真实9:25仍未核实，W4保持record-only。 |

可复跑命令：`~/workspace/venv-paper/bin/python run.py > output.txt`（本目录；PAT只读get-file/get-release/list-runs＋本地文件，stdout原样存output.txt；403/429即停不重试）

## 两项复核（状态／证据／责任路径）

| # | 1179缺口 | 状态 | 证据（output.txt原样） | 责任路径（谁/何时/落哪，未核实明写） |
|---|---|---|---|---|
| 1 | zt_pool止12-10（清单6） | ❌未补齐（本地有、未发布） | 仓库`research/data/zt_pool_20261211.parquet`与对照20261210均404（对照cold_2026-12-09=200）；克隆research/data仅zt_pool_20261209/20261210（+dtgc同两日）；本地`~/.crawl-tmp/run/zt/data/zt_2026.parquet` rows=153、max_date=2026-12-11、12-11计数zt53/zb15/dt6，日志`local run, skip publish`；Release `ztpool`仅1资产zt_2026.parquet size=131348、updated_at=2026-12-10T19:06:36Z（北京时间12-11 03:06，早于12-11收盘，内容不可能含12-11）；akshare逐日路径12-11 07:10两跑均STALE identical to 20261210不落盘 | 正规责任路径是Actions `crawl-zt`（cron `0 8 * * 1-5`=北京16:00周一至周五）跑`crawl/zt.py`（东方财富push2ex三池）upsert到Release `ztpool/zt_YYYY.parquet`，不是research/data逐日文件（1179仓库路径口径未核实至此澄清：逐日文件本就不入仓）；但最近一次crawl-zt #2为2026-12-12T00:59:08Z（北京周六08:59）schedule success、资产未更新，为何12-11 16:00档未见运行/未发布未核实（list-runs只回最近5条、未拉日志）；12-14开盘前补齐须dispatch crawl-zt date=20261211（backfill=1可回抓40天，源保留约1个月）或发布本地153行文件，二者均须人/调度执行，本项未dispatch；补齐判据=Release zt_2026.parquet updated_at晚于12-11收盘且下载核max_date≥2026-12-11（本项未下载资产内容，内容max_date未核实） |
| 2 | 真竞价未核实（清单5） | ⚠️未核实（未补齐） | 本地样本仍`date=2026-12-11 test_mode=True snapshot_time=13:29:15 unverified=[auction_unmatched_volume, turnover_at_0930]`；cold_auction本地仅2026-12-09 csv/json两目录皆然；Release `auction`共1001资产，auc_202612.parquet size=56710、aucseries_202612.parquet size=1195438，updated_at均2026-12-10T19:08:30Z（北京12-11 03:08，早于12-11开盘，不可能含12-11竞价，更无12-14）；crawl-auction #3为2026-12-12T01:50:13Z（北京周六09:50）schedule success、资产未更新，#2为12-11 05:35Z dispatch failure | 责任路径是Actions `crawl-auction`双档（`30 1 * * 1-5`=北京09:30主跑、`30 8 * * 1-5`=北京16:30补跑）跑`crawl/auction.py`（TDX opening_match_history正式撮合+series过程快照含未匹配量）upsert到Release `auction/auc_YYYYMM.parquet`+`aucseries_YYYYMM.parquet`；代码自注09:30主跑时当日正式撮合可能尚未入库（12-11午间实测recs=0）、正式撮合靠16:30补跑，故12-14 09:26的W4低开带判定能否用上当日真竞价未核实（series虚拟价可用性亦未核实），不得拿proxy_open/test样本冒充；12-14验收按1160清单：auction parquet落地且n_real_0925==n_rows>0才算过；触发责任人未核实 |

## 判定

`summary zt_repo_20261211=see_probe zt_release_asset_updated=2026-12-10T19:06:36Z zt_local_20261211=see_counts auction_release_auc202612_updated=2026-12-10T19:08:30Z real_0925_1214=UNVERIFIED(not_yet_2026-12-14)`
`verdict item1184 zt_pool_1211=LOCAL_ONLY_NOT_PUBLISHED auction_real_0925=UNVERIFIED responsibility=crawl-zt_16:00BJ+crawl-auction_09:30/16:30BJ no_dispatch=True no_fill=True no_rule_change=True`

无过线候选（核对项不产生候选）；未联网抓新数据、未dispatch工作流、未用旧值冒充、未改HELPER_TODO/SUMMARY，不下单不动真钱。修正1179一处口径：zt正规落点是Release ztpool而非research/data逐日文件，但Release同样停12-10前，缺口结论不变；竞价09:30主跑正式撮合可能缺位是12-14新增风险点，未核实。
