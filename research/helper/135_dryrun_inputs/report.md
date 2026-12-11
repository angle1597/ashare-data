# 第135项：12-13 执行124 dry-run 前输入盘点（本地产出，不推GitHub、不改规则、不跑回测）

核对日 2026-12-11。方法：PAT API 拉 `research/HELPER_TODO.md`（sha fdc32d0c2012）定位 63/64/120/124/129 条目，再 `get-file` 列 `research/helper/`（142 条目）确认目录名、逐目录列文件、抽查 report.md 与 paper JSON；本地数据依赖按三脚本源码默认路径核对。实跑见 `check.py`/`output.txt`：仓库 23 项查 22 OK、1 MISS（预期缺失）；本地依赖 5/5 OK。

## 条目定位（TODO原文要点）

- 63 冷门每日纸面：写 `research/helper/paper/cold_日期.json`，✅16:34 首跑信号日2026-12-09候选0、持仓2只至12-23。
- 64 竞价接入：✅19:35 接入完成，真实9:25竞价未核实待12-14快照。
- 120 W4纸面：写 `research/helper/paper/w4_日期.json`，✅17:07 首跑信号日12-08候选55、竞价价未核实。
- 124（12-13执行）：63/64/120记录器与9:25竞价工作流dry-run，三链路（候选生成/竞价快照/到期回填）各验一次。
- 129 预注册：`129_dryrun_prereg/` report+checklist.csv（17项）已冻结，12-13周日真实竞价不可验、上限「回放通过」。

## 齐（仓库 research/helper/ 下实测存在）

| 输入 | 路径 | 内容核实 |
|---|---|---|
| 63记录器 | `63_paper_track/` report.md+paper_track.py+output.txt | report首跑0候选/持仓2只，与TODO一致 |
| 64记录器 | `64_auction_paper/` report.md+auction_paper.py+output.txt+cold_auction_2026-12-09.json/.csv | 真实竞价0行、开盘代理2行 |
| 120记录器 | `120_w4_paper/` report.md+run.py+output.txt | 55候选漏斗3446→55，竞价未核实 |
| paper正式记录 | `paper/` 5文件：2026-12-09.json(60)、cold_2026-12-09.json、cold_auction_2026-12-09.json/.csv、w4_2026-12-09.json | cold/w4/auction JSON字段抽查齐（候选/持仓/缺口标注） |
| 种子候选 | `62_cold_final/candidates.csv`（+report/run.py等8文件） | 63重建账本的种子批次 |
| 统一入口 | `60_paper_system/` report.md+run.py+output.txt | 到期回填/累计统计复用入口 |
| 124预注册 | `129_dryrun_prereg/` report.md+checklist.csv+run.py+output.txt | 17项验收清单，执行日照单验 |
| 竞价采集 | `02_auction-0930/collect_auction_0930.py`、`.github/workflows/auction-0930.yml`、`.github/workflows/crawl-auction.yml`、`crawl/auction.py` | 两条9:30工作流并存（见下歧义） |
| 本地数据依赖 | `~/workspace/18w-work/data/cache_full5_v2.npz`、`~/workspace/18w-work/bs_aligned_v2.npz`、`data/daily_bs.parquet`、`data/fin_bs.parquet`、`data/meta.csv` | 5/5在脚本默认路径（bs_aligned_v2在18w-work根目录、非data/下，勿误报缺失） |

## 缺 / 未核实（12-13执行前须知，不猜路径）

1. **真实9:25竞价快照：缺（预期）**。`research/data/auction` get-file 404——auction-0930工作流的输出目录尚不存在，首个真实快照2026-12-14起（TODO第2项）；64的 `--auction-parquet` 真实 auc_YYYYMM.parquet 本地/仓库路径未核实。12-13为周日，竞价链路只能回放演练，真实层固定未核实（129已预注册）。
2. **12-10/12-11日线：缺**。paper三JSON均标 data_gaps：本地 daily_bs 上限2026-12-09、cache上限2026-12-08；12-13回放只能用12-09（63）/12-08（120）信号日，最新候选生成未核实，待爬取落地。
3. **两条竞价工作流口径歧义：未核实**。`auction-0930.yml`（Sina/akshare→research/data/auction/auction_YYYYMMDD.parquet）与 `crawl-auction.yml`+`crawl/auction.py`（通达信eltdx→Release auc_YYYYMM.parquet）同为北京9:30；64 report以crawl/auction.py为准。12-13须先确认12-14以哪条为准、64的 `--auction-parquet` 接哪份，本盘点不替定。
4. **到期回填演练样本：未核实**。63持仓2只到期2026-12-23未到期；129清单C01要求历史已到期/合成样本，仓库内未见已命名样本文件（未逐文件搜全仓，标未核实），12-13执行时须现备并标注来源。
5. **P01/P02准备项未做**：正式记录备份+哈希清单、dry-run独立输出目录均未建（129清单result全为未核实），属12-13执行第一步，非输入缺失但须先做、防覆盖正式记录。
6. **12-14触发方式/责任人：未核实**（129原文），12-13汇总时须定或继续标未核实。

## 结论一句

12-13 dry-run 输入基本齐：63/64/120记录器脚本+report、paper正式记录、62种子、129预注册清单、本地v2数据5件全在；硬缺口只有真实9:25竞价（12-14才有、12-13只能回放）与12-10/11日线，另两条竞价工作流口径须执行日先确认——无过线候选（本项为盘点，不产生候选）。
