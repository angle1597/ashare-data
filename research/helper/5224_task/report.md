# 5224 632十二月原始增量分类可行性核查（续5220）

formal_pass=0（只记录、不爬取、不推仓库、不改HELPER_TODO、新增试验0；审计类，不重判632历史五线+分半，不升级）

口径：632=中标后31–365日内增持计划×低位冷票，2026-12-15冻结，纸面0/30。5220留下两未核实项：①本机无parquet引擎、12月增量parquet内容未核实；②classify.py交易日历止于2026-12-08、其后signal_date映射未核实（另ann.py产物字段与classify输入兼容性未核实）。本项逐一实查本地文件系统/Python环境/脚本源码，并用本地已有venv实读12月parquet（只读、内存模拟，不写classified、不分类落盘）。mtime为脚本系统时区时间。

## P2固定表

| 项目 | 数值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（审计类，0新成交）；632纸面0/30；12月原始增量实读16,643行（em 8,340+cninfo 8,303）；新增试验0 |
| 区间 | 核查截至2026-12-16；12月文件notice_date 2026-12-07..2026-12-17，12-01..12-06共0行（缺口未补）；632源contract/increase仍停2026-11-30（5220已核，本项未复核classified） |
| 宇宙与ST/退市口径 | 不适用（本项不选股）；沿5216/5220：isST缺口未补、632 fail-closed HOLD，本项未复核日线isST |
| 入场离场时点 | 不适用（无入场尝试，HOLD）；signal_date仅内存模拟：旧日历下14,565/16,643行为None，延至12-16后257/16,643行为None |
| 成本0.25%/0.5%/1%三列 | 不适用（审计类，0成交） |
| 终值中位p10p90 | 不适用/未核实（0笔纸面） |
| 最大回撤 | 不适用（空仓，0.0000） |
| 两段2021-23/2024-26 | 未核实（审计类不重跑历史；原报告632篮子中位1.5274x，本项未复算） |
| 逐年 | 未核实（不重跑） |
| 按周等权t | 未核实（0笔，无周收益序列） |
| 对照组（主板等权+同期随机）及差值t | 不适用（审计类未构造对照）；差值t未核实 |
| 滚动样本外 | 未核实（无新参数、无新纸面样本） |
| 结论一句 | 两未核实项已核清：parquet可用本地venv的pyarrow 26.0.1实读（12月16,643行、notice 12-07..12-17、12-01..06缺失），classify日历确止2026-12-08但本地已观测交易日可延至12-16；字段schema与历史raw完全一致，然而classify原样喂入必崩（cninfo ei_time=NaN）且双源重复不去重，修四处后才可分类，纸面0/30继续HOLD，formal_pass=0。 |

可复跑：`cd 本目录 && python3 run.py > output.txt`（系统python无pyarrow时自动改用本地已有04-ann/.venv的python重跑自身，不安装不联网；实际扫描本地parquet/npz/gap日线CSV/脚本源码，exit=0，输出原样见output.txt）

## 明细（脚本实测，见output.txt）

### 未核实①已核清：parquet引擎在本地venv，12月内容实读
- 系统`/usr/bin/python3`（3.12.3）：pyarrow/fastparquet/polars/duckdb均无（5220判断对系统python成立）；但`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/.venv/bin/python`自带pyarrow 26.0.1+pandas 3.1.2+numpy 2.5.5（5220漏查此venv），`~/workspace/expert-lane-B/venv`亦有pyarrow 26.0.1，bilibili-distill/.venv无。不安装、不联网即可读。
- 12月增量`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`（532,819字节，mtime 2026-12-16 08:34）实读16,643行，与5220日志自报16,643一致；notice_date计数与日志大体一致（12-15实读3,319 vs 日志3,318、12-17实读250 vs 日志251，日志为自报、实读为准）。source：em 8,340、cninfo 8,303；notice_date 2026-12-07..2026-12-17，**12-01..12-06共0行**——ann.py日常窗口为目标日前4天~后1天、本地增量自12-11起跑，月初6天从未抓入（原因系窗口推断，未核实爬虫运行史）；即便分类此文件，12-01..06公告仍缺，632序列在12月初仍断档。notice 12-17的250行是12-16盘后公告记次日（ann.py口径），非未来数据。
- 原始标题关键词（未分类、非632序列触发，禁止读作候选数）：中标38行、重大合同10行、增持+计划/预案70行，并集116行（em/cninfo各58，正是双源各一份的镜像，见下）。

### 字段兼容：schema一致，但原样喂入有四处必修
- schema完全兼容：12月文件10列（art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source）与历史`data_raw/ann_raw_202611.parquet`（15,914行）逐列相同；ann.py双源emit字段覆盖classify.py读取的全部10字段，missing=[]；cninfo的type_name为空无害（classify match()实际只用title关键词，tname未参与判定）；em的display_time/ei_time带冒号毫秒（`17:12:30:839`）可被parse_ts正则截取秒级，实测em行解析正常。
- 必修1（必崩）：历史raw全为em单源（2026年1–11月逐月实测em-only、ei_time空值0），12月cninfo 8,303行ei_time全为NaN；classify parse_ts原句`(row.get(col) or "").strip()`对NaN（float真值）抛`AttributeError: 'float' object has no attribute 'strip'`，实测复现——classify.py原样跑12月文件必在首个cninfo行崩溃，须先做NaN守卫（回退display_time，cninfo该列齐全、空值0）。
- 必修2（双源重复）：classify只按(art_code,code)去重，12月该键重复0行；但em/cninfo同一公告art_code不同、标题格式不同（cninfo带代码/名称前缀），归一化标题后code+normtitle重复7,214行、双源同组6,964组——不先按源过滤（只留em与历史口径一致）或跨源去重，classified将近乎翻倍、632触发重复计数。标题关键词并集116行em/cninfo各58即此镜像的直接证据。
- 必修3（路径/命名）：classify读相对路径`data_raw/ann_raw_*.parquet`且以`basename[8:14]`取年月；ann.py产物名`ann_202612.parquet`切片得`12.par`，须改名/拷贝为`data_raw/ann_raw_202612.parquet`（在04-ann目录下运行）才进得了glob且年月正确。
- 必修4（下游链）：classify写`classified/ann_classified_YYYYMM.parquet`（zstd，需pyarrow，venv可）+coverage_by_month.csv；年分片CSV靠finalize.py，但其glob`ann_classified_*.parquet`会把已有年分片与月分片一起concat（重复计数），且missing天数硬编码止于2026-11-30——原样重跑finalize必错，须先改glob只取月分片并更新止日。本项只记录，未改任何脚本。

### 未核实②已核清：日历止12-08属实，本地可延至12-16，12-17后仍未核实
- classify日历来源实测：`~/workspace/18w-work/data/cache_full5_v2.npz`的`days`，1,500日、2020-09-28..2026-12-08，与源码注释一致；`04-ann/pkg/trading_days.txt`同为1,500行止12-08（同源导出）；cache_full5_9y.npz亦止12-08。
- 本地已观测交易日可延：helper942/cache_full5_v3_ext.npz止2026-12-11（1,503日）、helper2679/cache_full5_v2_plus_20261209_20261214.npz止2026-12-14（1,504日，含12-09/10/11/14），data-3y/gap_20261214/15/16.csv各3,191/3,191/3,189行单日日线证12-14/15/16为交易日；12-12/13为周六/周日。即本地证据可把日历延至2026-12-16，无需联网。12-17及以后是否交易日本地无证据，未核实（不得按星期推断节假日）。
- signal_date内存模拟（复刻classify bucket逻辑、NaN守卫版parse，未落盘）：旧日历（止12-08）下16,643行中14,565行signal_date=None（关键词116行中92行None），即原样分类12月绝大多数触发日为空；延至12-16后仅257行None（关键词4行），残余为12-16盘后/notice 12-17公告、其signal_date须等12-17是否为交易日核实后才能定。bucket分布亦随日历修正（post 15,595→9,925、pre 1,030→6,681），旧日历下非交易日误判会系统性错位。

### 解除条件（记录，不执行）
632纸面解除HOLD需齐：①补12-01..06原始公告（本项不爬取，来源未核实）；②classify四处必修（NaN守卫、双源去重/只留em、改名入data_raw、finalize glob+止日）后用04-ann/.venv分类并入632源；③日历延至12-16并核实12-17后交易日，再定残余257行signal_date；④触发日PIT isST可核实（5216缺口，本项未复核）；⑤分类后重算序列触发、本地新候选实数。在此之前12月真实632触发数未核实，原始标题116行禁止读作候选。只记录、不调参、不动真钱、不下单；未推仓库、未改HELPER_TODO、未改classify/ann脚本。
