# 第144项：124 dry-run 两条9:30竞价工作流口径核实（只读，不dispatch）

核对日 2026-12-11。方法：PAT `get-file` 拉 `research/HELPER_TODO.md`（sha 8a58f719cdd3）核对第144项与第135项结论，拉 `research/helper/135_dryrun_inputs/report.md`（sha 137764983a7c）取两条工作流文件名，再 `get-file` 拉两条 yml 及各自脚本头、`list-runs` 看最近运行。实跑见 `check.py`/`output.txt`，全程 status 200，无403/429。未 dispatch 任何工作流，未改 HELPER_TODO。

TODO原文：第144项「124 dry-run工作流口径核实：135遗留两条9:30竞价工作流名称/定时/输入核实，查不到标未核实，12-13执行前确认」；第135项✅2026-12-11 23:12「输入基本齐（仓库22/23 OK），硬缺口真实9:25竞价与12-10/11日线，两条9:30竞价工作流口径未核实须12-13先确认」。

## 两条工作流实测（yml原文）

| 项 | auction-0930 | crawl-auction |
|---|---|---|
| 文件 | `.github/workflows/auction-0930.yml`（sha d49530453a93） | `.github/workflows/crawl-auction.yml`（sha 79f58e6e6cda） |
| name | `auction-0930` | `crawl-auction` |
| 定时 cron（UTC） | `30 1 * * 1-5` ＝北京周一至周五09:30 | `30 1 * * 1-5`（北京09:30主跑）＋`30 8 * * 1-5`（北京16:30补跑/校验，upsert去重） |
| 手动触发 | `workflow_dispatch`，无输入 | `workflow_dispatch`，输入 `date`（交易日YYYYMMDD，空=今天北京时间，默认""）、`force`（1=非交易日也跑，默认"0"）、`limit`（只跑前N只测试，默认""）；经 env DATE/FORCE/LIMIT 传入 |
| 脚本 | `python research/helper/02_auction-0930/collect_auction_0930.py --out research/data/auction`（Python3.12，timeout 15min，pip akshare==1.20.76/pandas/pyarrow） | `cd crawl && python auction.py`（Python3.11，timeout 120min，pip pandas/pyarrow/eltdx/baostock；concurrency组 crawl-auction 不取消进行中） |
| 数据源/字段 | Sina全市场spot经akshare；open（=9:25竞价价）/preclose/竞价缺口%/快照时成交量额；未匹配量无源不填、竞价量为近似（脚本头自述） | 通达信7709行情服务器经eltdx；09:25正式撮合 price/vol（手）/order_count＋竞价过程快照（虚拟匹配价/匹配量/未匹配量及方向，2025-07-22起） |
| 输出 | 提交回main：`research/data/auction/auction_YYYYMMDD.parquet`＋`.json`（yml注释）；非交易日脚本exit 0不写文件 | Release `auction`：`auc_YYYYMM.parquet`＋`aucseries_YYYYMM.parquet`（crawl/auction.py头自述；其头注「收盘后跑」，与yml 9:30主跑＋16:30补跑并存，以yml触发为准） |
| 权限 | contents: write | contents: write |

## 最近运行（list-runs，total 17，返回最近5条）

- `crawl-auction`：最近一条为 workflow_dispatch，2026-12-11T05:35:21Z（北京13:35）创建，completed/**failure**，run id 48721798911。失败原因本项未查（只核口径、未拉日志），标未核实——12-14首跑前须先看这条失败，否则「以crawl-auction为准」只是纸面口径。
- `auction-0930`：不在最近5条内，近期是否跑过未核实（不等于没跑）。

## 12-13 dry-run 口径确认（结论）

1. **以 `crawl-auction` 为准，`auction-0930` 只作交叉备查，两份产物不可互换。** 理由：第64项记录器 `--auction-parquet` 要的正是 `auc_YYYYMM.parquet` 的 `auc_price/auc_vol_lots/auc_orders`（64 report明写以 crawl/auction.py 为准、真实快照2026-12-14起）；`auction-0930` 产物是另一套字段（open/preclose/缺口，无未匹配量、竞价量近似）与另一落点（research/data/auction/按日文件），喂给64字段对不上。135的歧义至此可关：不是二选一未定，而是主源已定、备源并存。
2. **12-13（周日）两条定时都不会触发**（均周一至周五）；dry-run只能回放演练，与129预注册「真实竞价不可验、上限回放通过」一致。本项未、也不应在12-13 dispatch 任一条冒充真实快照（crawl-auction虽有 force 输入，非交易日强跑产物不得标真实9:25）。
3. **12-14（周一）预期**：两条同在北京09:30定时触发，crawl-auction 16:30再补跑一次。验收看 crawl-auction 的 Release `auc_202612.parquet` 是否出现12-14行且 auc_price 非空，再喂64 `--auction-parquet`；auction-0930 的 research/data/auction/ 当日文件只作 open价交叉核对。
4. **未核实清单**：crawl-auction 12-11 dispatch 失败原因；auction-0930 近期运行史；两条工作流在Actions设置里是否被禁用（yml存在≠已启用）；GitHub cron实际延迟；12-14首份真实文件字段与脚本头自述是否一致。以上均须12-13/14实查，不编。

## 结论一句

两条9:30工作流口径已核实：同为周一至周五北京09:30定时＋可手动dispatch，但主源是 crawl-auction（eltdx→Release auc_YYYYMM.parquet、另有16:30补跑、输入date/force/limit），auction-0930（Sina→research/data/auction按日文件、无输入）仅作备查不可互换；12-13周日两者均不触发、dry-run只能回放，唯一红旗是 crawl-auction 12-11手动跑failure原因未核实、12-14前须查——无过线候选（本项为口径核实，不产生候选）。
