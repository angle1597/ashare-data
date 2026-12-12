# 812 冷门记录器补列执行件：21 列模板（加 formal_nav_1pct）＋6 项口径写死，哈希不变，供 12-14 首记采用

交付日 2026-12-12（周六），影子首记 2026-12-14（周一，days_before_start=2）。承接 807「802 补列未落地、无承接」：本项在新目录 `research/helper/812_cold_template21/` 交付执行件——模板文件 `cold_shadow_template21.csv`（21 列）＋`run.py`＋`output.txt`＋本报告。不改 792 原文件、不改规则、不改 HELPER_TODO、不回测、不调参；合成行全部 EXAMPLE_NOT_DATA。证据：PAT get-file 拉远端 807/802/797/792 报告（status 全 200）核对，冻结哈希四方一致。

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 本项真实样本 0（模板交付件，零回测）；dry-run 合成行 5（双开/仅信号开/仅入场开/双关/双开无候选，EXAMPLE_NOT_DATA）；历史引792：双开AND 611笔、信号门686笔、入场门675笔（事后浮现/选择层前视）；影子期样本 待纸面期（读出门槛≥120交易日、正式完成≥30笔、blocked完成≥10笔） |
| 区间 | 交付日2026-12-12、影子期2026-12-14起（days_before_start=2）；历史入场2021-01-04..2026-11-30（引792） |
| 宇宙口径 | 主板3446、point-in-time isST剔除、价≥3、nhist≥120、bad60==0（引792，本项未改）；退市最后崩跌段完整性未核实 |
| 入场离场 | 信号日收盘出候选、次日收盘买（lag1）、跳过封涨停/停牌、持有10交易日收盘卖（跌停封死/停牌顺延）；正式=信号门，AND影子=信号门∧入场门（假设账非可执行），入场门影子仅描述（引792，本项只补记账列与口径） |
| 成本三列 | 冻结 cost_sensitivity=[0.0025, 0.01]、主口径0.5%（引792/802）；模板NAV列本项补齐：正式0.5%/1%（formal_nav_0.5pct＋新增formal_nav_1pct）＋AND影子0.5%/1%，共4列，20→21列；历史0.5%终值信号门1.9272、双开AND 2.8739（事后浮现/选择层前视，引792）；影子期三列 待纸面期 |
| 终值中位p10p90 | 本项无新终值（零回测，不适用）；历史0.5%双开AND 2.8739/2.3627/3.7395、信号门1.9272/1.6709/2.2990（引792，非预期收益）；影子期NAV比值判别格 待纸面期（通过线0.5%≥1.10、1%≥1.05，补列后五条判别全账内直读，criterion_field_gaps=[]） |
| 回撤 | 本项无新回撤（不适用）；历史中位双开AND -0.1762、信号门 -0.2455（引792）；影子期判别格 待纸面期（AND回撤不比正式差>5pp） |
| 两段 | 本项不分段（不适用）；历史2021–23/2024–26信号门1.0942/1.7810（引792），双开AND两段未核实；影子期 待纸面期 |
| 逐年 | 本项无逐年（不适用）；历史逐年见787/792，双开AND逐年未核实；影子期逐年 待纸面期 |
| 按周t | 本项无t（合成行不做统计，不适用）；历史信号门t=0.52、入场门t=1.11均不显著（引792），双开AND按周t未核实；对照差值t 本项无（不适用，零回测）；影子期主判别不用t |
| 对照组 | 本项对照=792原20列模板（formal_nav_1pct不在列、c2缺列）vs 本项21列（only_added=['formal_nav_1pct']、原20列顺序不变、criterion_field_gaps=[]）；哈希对照=补列后重算仍741eae…、对照变异slots 8→9哈希必变（证明哈希盖规则不盖模板，引802） |
| 滚动样本外 | 本项无样本外结果（不适用）；双开AND首个真样本外=2026-12-14起影子期，待纸面期 |
| 结论一句 | 812补列落地：21列模板在formal_nav_0.5pct后加formal_nav_1pct（index=16）、802的6项重构口径写死模板首行notes、冻结哈希741eae…重算不变、dry-run 5场景全过（checks_pass=11/11），12-14首记直接采用本模板，792原文件与规则未动。 |

可复跑命令：`python3 research/helper/812_cold_template21/run.py`（重算冻结哈希、核21列与唯一新增列、五条判别字段覆盖、6项口径与模板文件首行、5场景dry-run不变量，不读行情、不跑回测；输出原样见同目录 output.txt，checks_pass=11/11）

## 交付件与采用方式

- `cold_shadow_template21.csv`：第1行表头21列＝entry_date、signal_date、signal_gate_open、entry_gate_open、and_gate_open、signal_index_level、signal_ma20、entry_index_level、entry_ma20、formal_candidates、formal_buys、shadow_and_buys、shadow_entry_buys_descriptive、blocked_by_and、exits_due_today、formal_nav_0.5pct、**formal_nav_1pct（新增，index=16）**、shadow_and_nav_0.5pct、shadow_and_nav_1pct、data_source_and_timestamp、notes；第2行 `CONVENTION_FROZEN_NOT_DATA` 为口径冻结行（notes 含6项口径紧凑版），**保留不删**，正式记录自第3行起逐交易日一行，读出时跳过 entry_date 以 CONVENTION 开头的行。
- 12-14 首记采用本模板即完成 802 建议的补列路径；792 目录原三件保持20列原样作预注册存档，两者关系以本报告与哈希为准。仓库外记录器实现（cron/本地脚本）是否同步改用21列，本项未核实，须由记录执行方在首记前确认；若仍用20列记账，c2 回到事后重构（802 已述有偏风险）。

## 6 项重构口径（写死，首记前冻结；正式账与 AND 影子账同法，0.5%/1% 两列同法仅 cost 不同）

1. **成本扣法**：往返总成本，每笔净因子=(卖出价/买入价)×(1−cost)；cost 取 0.005 记 0.5% 列、0.01 记 1% 列；未平仓标记时即预扣全额往返成本，卖出日不重复扣。
2. **槽权重与空槽现金**：8 槽等权，每笔入场分配额=入场前当日 NAV/8；空槽为现金、收益 0、不计息；NAV=现金+全部持仓标记值；复利经后续入场分配额体现；首记前起始 NAV=1.0。
3. **槽满处置**：8 槽全满时新候选跳过不买、不替换、不排队；同日候选多于空槽数时按 formal_candidates 原顺序取前空槽数；被跳过代码记当日 notes 的 `slot_full_skip=代码清单`；正式账与 AND 影子账各自独立 8 槽同法；blocked 队列只跟踪、不占影子槽。
4. **实际卖出日**：exits_due_today 记到期代码；到期日可卖则当日收盘卖，跌停封死/停牌顺延至首个可卖交易日收盘；卖出当日行 notes 记 `actual_exit=代码@实际卖出日(到期日)`，blocked 同法记 `blocked_actual_exit=代码@实际卖出日(到期日)`。
5. **价格源与复权**：买入/卖出/标记收益用后复权收盘价；封涨停/跌停封死判定用不复权价；价格源与时间戳逐日记 data_source_and_timestamp，全程同一源、不得中途换源；停牌标记用最近可得后复权收盘价；退市用最后可得收盘价并在 notes 标注 delisted_last_close。
6. **未平仓标记**：逐日收盘标记，NAV 含未平仓；单笔标记值=分配额×(标记价/买入价)×(1−cost)；正式与影子同法；无候选/双关日照常记行；缺数据日 notes 标注缺失原因，不得事后补记门状态。

以上为记账口径冻结，非规则变更：RULES 一字未动，冻结哈希 expected 与 recomputed 同为 `741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337`（与 792/797/802 一致，hash_match=True）；对照变异 slots 8→9 哈希改变，证明哈希仍盖规则。口径若需再改，须在首记前另行冻结并留痕；首记后改口径＝读出时定口径，c2 等判别作废重记（同 802 原则）。

## 验证结果（数字原样引 output.txt）

template_cols=21、unique=21、formal_nav_1pct_in_template=True、only_added_vs_792=['formal_nav_1pct']、original_20_order_preserved=True；五条判别字段 missing 全空、criterion_field_gaps=[]（797 的 c2 缺口关闭）；conventions_count=6，模板文件 header 与21列定义逐字相等、首行口径行 notes 与脚本 CONVENTION_NOTES 逐字相等；dry-run 5 场景门不变量全 PASS（AND=信号∧入场、blocked=正式买入而被 AND 挡下、无候选/双关日记行，21列行宽）；checks_pass=11/11。

## 边界

本项零新回测、零参数搜索、零规则修改，未改 792 原文件、未改 HELPER_TODO；历史数字全部引 792 并标注事后浮现/选择层前视，未核实处已标注（仓库外记录器是否同步21列、退市崩跌段、双开AND两段/逐年/t）。无过线候选新增，定级不变（观察/纸面），不下单、不动真钱。
