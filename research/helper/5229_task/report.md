# 5229 classify四处必修修复方案核查（续5224）

formal_pass=0（只记录、不改源、不运行分类写入、不爬取、不推仓库、不改HELPER_TODO、新增试验0；审计类，不重判632历史五线+分半，不升级）

口径：632=中标后31–365日内增持计划×低位冷票，2026-12-15冻结，纸面0/30。5224确认12月原始增量16,643行（em 8,340+cninfo 8,303，notice 2026-12-07..12-17、12-01..06缺失）原样喂classify.py有四处必修。本项逐项实查源码/数据现状，给出修复路径、风险与验收数（内存模拟，未落盘分类）；修复本身未执行。源文件：`04-ann/classify.py`、`04-ann/finalize.py`（均在`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/`）、`~/workspace/ashare-data/crawl/ann.py`、12月parquet`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`。

## P2固定表

| 项目 | 数值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（审计类，0新成交）；632纸面0/30；12月内存模拟分类436行（双源）/220行（只留em）/250行（跨源去重），均未落盘、非632序列触发；新增试验0 |
| 区间 | 核查截至2026-12-16；12月文件notice_date 2026-12-07..2026-12-17，12-01..12-06共0行（5224已核，本项复测一致） |
| 宇宙与ST/退市口径 | 不适用（本项不选股）；isST缺口未补、632 fail-closed HOLD，本项未复核日线isST |
| 入场离场时点 | 不适用（无入场尝试，HOLD）；signal_date日历问题见5224（旧日历14,565/16,643行None），本项未复跑 |
| 成本0.25%/0.5%/1%三列 | 不适用（审计类，0成交） |
| 终值中位p10p90 | 不适用/未核实（0笔纸面） |
| 最大回撤 | 不适用（空仓，0.0000） |
| 两段2021-23/2024-26 | 未核实（审计类不重跑历史；原报告632篮子中位1.5274x，本项未复算） |
| 逐年 | 未核实（不重跑）；finalize年分片行数逐年核对见明细④ |
| 按周等权t | 未核实（0笔，无周收益序列） |
| 对照组（主板等权+同期随机）及差值t | 不适用（审计类未构造对照）；差值t未核实 |
| 滚动样本外 | 未核实（无新参数、无新纸面样本） |
| 结论一句 | 四处必修现状全部复测属实且已量化：①cninfo 8,303行ei_time全NaN、原parse_ts必崩（首崩在文件第60行），NaN守卫后16,643行全可解析、missing=0；②双源不去重分类436行≈只留em 220行的1.982倍（contract恰2.000倍），跨源去重250行但引入30行历史口径外cninfo独有分类，632续跑应只留em保口径；③ann_202612.parquet年月切片得'12.par'、data_raw现71个月无202612，且classify无单月参数、重跑覆盖全部月分片；④finalize glob现抓77文件（月71+年6）、concat 91,196行=月分片45,598的恰2.000倍且每次重跑再叠一层，missing止日硬编码2026-11-30、12月checkpoint为0天；四处按明细顺序修+验收后才可分类，纸面0/30继续HOLD，formal_pass=0。 |

可复跑：`cd 本目录 && python3 run.py > output.txt`（系统python无pyarrow时自动改用本地已有04-ann/.venv的python重跑自身，不安装不联网；只读扫描parquet/源码/checkpoint，classify的match()以AST抽取内存模拟、不import不写文件，exit=0，输出原样见output.txt）

## 明细（脚本实测，见output.txt）

### ① ei_time NaN：必崩属实，守卫回退display_time即可，风险低
- 现状：cninfo 8,303行ei_time空值8,303（ann.py写死`ei_time=None`），em 8,340行空值0；display_time/notice_date/title/type_name/name双源空值均为0。逐字复刻classify parse_ts `(row.get(col) or "").strip()`：ok 8,340行、崩8,303行，首崩在文件序第60行（index 59）；classify的to_parquet在行循环之后，故崩溃时整月无产物、不会写半成品（但若已按③把12月放入data_raw重跑全量，前71个月已被逐个覆盖重写后才崩到12月，见③风险）。
- 历史为何没爆：2026年1–11月raw逐月实测全em单源、ei_time空值逐月0；classify从未吃过cninfo行。
- 修复路径（最小改动，parse_ts内）：取值先判空——`raw=row.get(col); v='' if raw is None or (isinstance(raw,float) and math.isnan(raw)) else str(raw).strip()`，或`pd.isna(raw)`守卫；其余逻辑不动。模拟结果：time_quality ei_time 8,340 + display_time 8,303，missing=0，em行结果与原逻辑逐行同路（ei_time优先不变）。
- 风险：(a) cninfo display_time（announcementTime毫秒转）与em ei_time语义是否同一披露时刻未核实，临近09:15/15:00边界的bucket可能与em口径差一档——若按②只留em，此风险对632不生效，守卫只是防崩保险；(b) 同类NaN面：announce_date `(r.get("notice_date") or "")[:10]`遇NaN同样崩，12月文件notice_date空值0、当前不触发，修时宜一并守卫；title为NaN时`str(... or "")`得字面'nan'不崩但静默不分类，12月title空值0。验收：守卫版对16,643行missing=0、em行time_quality全ei_time。

### ② 双源去重：三选一，只留em保632历史口径（推荐），跨源去重改口径
- 现状：classify仅`drop_duplicates(["art_code","code"])`，12月分类模拟436行（em 220+cninfo 216；contract 68=34+34、increase 70=35+35）中该键重复0行，去重形同虚设；双源同公告art_code不同、标题格式不同（cninfo带前缀），归一化键code+normtitle+notice_date共享7,065组。
- 方案A 只留em（推荐给632）：保留8,340行、分类220行（contract 34、increase 35），与2021–2026-11历史raw全em口径一致，632冻结序列可比。代价：cninfo独有归一化键1,229组被弃，其中分类行30组是em未收录的公告（归一化键近似、非精确公告身份，未核实逐条真伪）——即em单源本身有漏收，但历史同样漏，口径一致优先于完整。落点建议：在classify读入后、match前按`source=="em"`过滤（或去重阶段），不要在拷贝时删cninfo行——data_raw保留16,643行全量、coverage raw_rows=16,643可审计，classified=220。
- 方案B 跨源去重（code+normtitle+notice_date，em优先）：保留9,561行（em 8,332+cninfo 1,229，删7,082），分类250行（contract 38、increase 35），比A多30行cninfo独有分类。风险：口径与历史断裂（历史无cninfo可回补、无法同口径重-baseline），632纸面若用B等于中途换宇宙；归一化标题键误并风险实测存在（em内部同键重复16行、cninfo内部18行，同日同题重复公告会被并掉）；cninfo行time_quality=display_time，bucket边界风险见①。B适合新建全源序列，不适合续632。
- 方案C 双源全留（只修①）：分类436行= A的1.982倍、contract恰2.000倍，632触发重复计数，禁用。
- 验收（方案A）：coverage 202612行raw_rows=16,643、classified_rows=220、contract=34、increase=35（注：此为12-07..17不完整月、且未做signal_date/isST/序列判定，禁止读作632候选数）。

### ③ 年月切片/路径：改名拷贝入data_raw，且须防全量重跑覆盖
- 现状：classify相对路径glob `data_raw/ann_raw_*.parquet`、年月=`basename[8:14]`；`ann_202612.parquet`[8:14]='12.par'，直喂产出`ann_classified_12.par.parquet`、coverage year_month='12.par'。data_raw现71个月文件（202101..202611），无202612；coverage_by_month.csv现71行止202611。
- 修复路径：拷贝（不移动、保留爬虫原文件）为`04-ann/data_raw/ann_raw_202612.parquet`，在04-ann目录下用.venv python运行；或改classify以正则`(\d{6})`取年月并接受路径参数——前者零代码改动、与历史命名一致，优先。拷贝前后校验行数16,643/字节数一致。
- 风险：(a) classify无单月参数（源码无sys.argv），一次运行重跑全部72个月、逐个覆盖月分片并重写coverage——运行前须备份classified/与coverage，运行后diff历史71个月行数应与现coverage逐月一致（守卫+em过滤对历史em-only文件应零影响，若有差异即修复引入回归、停用新产物）；(b) 若①未先修就全量重跑，崩在12月时前71个月已被覆盖（内容应等价但失去回滚点）；(c) 改名不补数据：12-01..06仍0行、notice 12-17有250行（盘后记次日），coverage raw_rows=16,643会掩盖月初缺口，632在12月初仍断档，解除条件见5224。验收：coverage新增202612一行且历史71行不变、产出文件名为ann_classified_202612.parquet。

### ④ finalize重复：glob须只取月分片，止日不能只改日期
- 现状：finalize `glob("classified/ann_classified_*.parquet")`现抓77文件=月分片71（6位年月）+年分片6（4位年，2021–2026）；parquet元数据行数：月合计45,598、年合计45,598（逐年相等：2021年8,591/2022年8,355/2023年7,652/2024年7,437/2025年7,436/2026年6,127），原样concat=91,196行恰2.000倍，随后按年重写年分片parquet+csv即全部翻倍；且年分片被写成翻倍后，下一次finalize concat=月45,598+年91,196=136,794，每跑一次再叠一层月合计，不自愈。
- 修复路径：glob后以正则`ann_classified_\d{6}\.parquet$`只留月分片（或glob模式改`ann_classified_??????.parquet`）；年分片写入前备份。验收：concat行数=月合计（12月分类后应为45,598+220=45,818，方案A口径）、逐年年分片行数=该年月分片和、连跑两次finalize行数不变（幂等）。
- missing止日：硬编码`dt.date(2026,11,30)`，checkpoint done共2,160天、2021-01-01..2026-11-30、12月0天；ann.py日常upsert不写这批checkpoint（源码无checkpoint）。故只把止日改到12月会把12月每一天误报missing——修复须二选一：missing核查维持止2026-11-30并单独标注12月未纳入，或为12月建立done来源（如以ann增量notice_date覆盖天数记账，12-01..06确实缺、应报缺）后再延止日；来源口径未核实前不延。finalize与classify的coverage_by_month.csv互不写对方文件，修④不影响③验收。

### 修复顺序与总验收（记录，不执行）
顺序：①守卫（防崩）→②em过滤（定口径）→备份classified/coverage→③拷贝改名+全量classify→diff历史71月→④改glob后finalize→幂等复跑。总验收数：coverage 202612 raw=16,643/classified=220（contract 34、increase 35）、历史71月行数不变、年分片合计45,818且连跑不变。仍不解除632 HOLD：12-01..06原始公告缺、日历延至12-16与12-17后交易日未核实（5224）、触发日PIT isST缺口未补（5216）。只记录、不调参、不动真钱、不下单；未改classify/finalize/ann脚本、未写classified、未推仓库、未改HELPER_TODO。
