# 5220 632公告源停更核查（续5216）

formal_pass=0（只记录未核实项、不调参、新增试验0；审计类，不重判632历史五线+分半，不升级）

口径：632=中标后31–365日内增持计划×低位冷票，2026-12-15冻结，纸面0/30。632实际取数源=本地公告classified（`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_20??.csv`，5216同源）。本项实际扫描文件系统核该源两类公告停更日/缺口，并只核本地已有增量爬虫/脚本是否存在——不联网爬取、不绕403/429、不注册。mtime为脚本系统时区时间。

## P2固定表

| 项目 | 数值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（审计类，0新成交）；632纸面0/30；classified总45,598行，其中contract 7,703行、increase 4,212行；新增试验0 |
| 区间 | 核查截至2026-12-16；contract/increase signal_date均停2026-11-30，缺口16天；classified全表最大2026-12-01（仅restructure 1行在11-30后） |
| 宇宙与ST/退市口径 | 不适用（本项不选股）；沿5216：isST缺口未补、632 fail-closed HOLD，本项未复核日线 |
| 入场离场时点 | 不适用（无入场尝试，HOLD）；沿632冻结纸面规格未改 |
| 成本0.25%/0.5%/1%三列 | 不适用（审计类，0成交） |
| 终值中位p10p90 | 不适用/未核实（0笔纸面） |
| 最大回撤 | 不适用（空仓，0.0000） |
| 两段2021-23/2024-26 | 未核实（审计类不重跑历史；原报告632篮子中位1.5274x，本项未复算） |
| 逐年 | 未核实（不重跑） |
| 按周等权t | 未核实（0笔，无周收益序列） |
| 对照组（主板等权+同期随机）及差值t | 不适用（审计类未构造对照）；差值t未核实 |
| 滚动样本外 | 未核实（无新参数、无新纸面样本） |
| 结论一句 | 632两类公告源（contract/increase）已核实均停更2026-11-30、缺口16天，12月原始公告本地增量文件存在但未分类进632源且内容未核实，纸面0/30继续HOLD，formal_pass=0。 |

可复跑：`cd 本目录 && python3 run.py > output.txt`（实际扫描本地classified CSV+raw parquet清单+增量日志+脚本存在性；exit=0，输出原样见output.txt）

## 明细（脚本实测，见output.txt）

### 已核实：632源两类公告停更
- classified 6个年文件（2021–2026）共45,598行，mtime全为2026-12-11 09:23（一次性快照，此后未再写入）；2026文件6,127行、signal_date 2026-01-05..2026-12-01。coverage_by_month.csv末月202611（raw 15,914行→classified 661行，其中increase 116、contract 62），无202612行；classified目录无ann_classified_202612*文件——12月从未分类进632源。
- contract 7,703行、signal_date最大2026-11-30、11-30后0行；increase 4,212行、最大2026-11-30、11-30后0行。632冻结子集同停：中标contract（剔终止/取消/候选人/预中标/拟中标）4,136行最大2026-11-30；增持plan（剔终止/取消）1,723行最大2026-11-30。距核查日2026-12-16缺口均16天（与5216一致，本项实数复核无变化）。其余类：buyback/ctrl_change同停11-30，earn_up停2026-10-21（缺口56天），restructure至12-01。
- 原始层同停：04-ann/data_raw*/ann_raw_2026*.parquet最新只到202611（多份副本，mtime均2026-12-11），无ann_raw_202612*——即5216所指停更不是分类漏跑，而是该快照链原始层也只到11月。

### 已核实存在、内容未核实：12月增量原始文件
- 本地增量爬虫产物存在：`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`（532,819字节，mtime 2026-12-16 08:34系统时区）。其日志`ann.2026-12-16.log`自报16,643行、notice_date计数覆盖2026-12-12..2026-12-17（12-15:3,318、12-16:1,955、12-17:251），且明写`local run, skip publish`——只落本地、未发布、未并入classified。12-11/14/15日志同模式逐日增长（8,503→11,362→14,682→16,643行，日志自报数）；12-12/13日志无产出行（原因未核实）。
- 未核实：本机无pyarrow/fastparquet，parquet内容（实际行数、日期列最大值、标题里中标/增持条数）无法在本项读出，日志数字只是爬虫自报、未独立核实；raw parquet各文件行数/日期最大值同理未核实（脚本只列路径/大小/mtime）。禁止把日志自报当已核实增量，更禁止据此说12月有/无632触发。

### 增量源可得性（只核本地脚本存在性，未运行、未联网）
- 爬虫在：`~/workspace/ashare-data/crawl/ann.py`（及research/crawl_draft副本）+`.github/workflows/crawl-ann.yml`（周一至五北京19:00）/`backfill-ann.yml`均存在；ann.py按notice_date月累积ann_YYYYMM.parquet（东财+巨潮双源，脚本内自述，本项未验证其当前可用性/是否被403/429，未核实）。
- 分类器在：04-ann/classify.py存在，含contract（重大合同/中标关键词）/increase（增持+计划/预案）规则，读data_raw/ann_raw_*.parquet写classified；backfill.py/fill_missing.py亦在。两处衔接未核实：①ann.py产物字段（art_code/code/title/notice_date/display_time）与classify.py输入预期（ei_time/type_name等）是否兼容未核实；②classify.py交易日历取自cache_full5_v2.npz、注释止于2026-12-08，其后signal_date（盘后→次交易日）映射未核实——即便补跑分类，12-09后触发的signal_date正确性也需先补日历再核。
- `~/workspace/custom-skills/ashare_announcement_search/SKILL.md`存在（447字节），本项未调用、未联网，其增量能力未核实。

### 解除条件（记录，不执行）
632纸面解除HOLD需三件齐：①12月增量原始公告经分类并入632源（先解字段兼容+交易日历止于12-08两处未核实）；②触发日PIT isST可核实（5216缺口，本项未复核）；③分类后重算序列触发、本地新候选实数。在此之前12月真实632触发数未核实，禁止读作「12月无候选」。只记录、不调参、不动真钱、不下单；未推仓库、未改HELPER_TODO。
