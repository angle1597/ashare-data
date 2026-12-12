# 797 冷门影子记录器就绪核查：792冻结哈希与三账模板12-14前dry-run

核查日 2026-12-12，影子起算 2026-12-14（周一，脚本核 weekday=Monday，dry_run_before_start=True，days_before_start=2）。只核查不改规则、不回测、不调参；合成行全部 EXAMPLE_NOT_DATA，不是行情、不是信号。

## 核查结果（数字原样引 output.txt）

- 冻结哈希：expected 与 recomputed 同为 `741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337`，hash_match=True。RULES 与 TEMPLATE_COLUMNS 由脚本逐字复制自 792 run.py 重算规范 JSON sha256；792 远端 report.md/run.py/output.txt 与本地 helper-792 副本逐字一致（PAT get-file status 200 三件，本项核查时比对）。
- 模板：template_cols=20、unique=20，无重名。列：entry_date、signal_date、signal_gate_open、entry_gate_open、and_gate_open、signal_index_level、signal_ma20、entry_index_level、entry_ma20、formal_candidates、formal_buys、shadow_and_buys、shadow_entry_buys_descriptive、blocked_by_and、exits_due_today、formal_nav_0.5pct、shadow_and_nav_0.5pct、shadow_and_nav_1pct、data_source_and_timestamp、notes。
- 三账字段齐全性（共享13列＋专属列，missing 均为空）：正式信号门账 fields=15（formal_buys、formal_nav_0.5pct）；AND影子主判别账 fields=17（shadow_and_buys、blocked_by_and、shadow_and_nav_0.5pct、shadow_and_nav_1pct）；入场门影子描述账 fields=14（shadow_entry_buys_descriptive，无 NAV 列，系 792 描述账设计、不参与晋级）。
- dry-run 5 种门状态合成行不变量全 PASS：both_open（formal=2、and=2、entry_desc=2、blocked=0）；signal_only_blocked（formal=2、and=0、entry_desc=0、blocked=2）；entry_only（formal=0、and=0、entry_desc=2、blocked=0）；both_closed（四账买入与 blocked 均 0，仍记行）；both_open_no_candidate（候选空、三账买入均 0，仍记行）。即 AND=信号∧入场、blocked=正式买入而被 AND 挡下、无候选/双关日记行，三条记账不变量在模板上可表达且自洽。
- checks_pass=9/9，verdict=HASH_AND_THREE_LEDGERS_READY_WITH_GAPS。

## 缺口（只报不改，12-14 前须由记录执行方定夺补列与否）

判别标准字段覆盖 5 条中 4 条账内直读齐全（c1 NAV比0.5%、c3 blocked队列、c4 回撤、c5 交易笔数比），1 条有缺口：criterion_field_gaps=[('c2_nav_ratio_1pct>=1.05', ['formal_nav_1pct'])]——模板有 shadow_and_nav_1pct 而无 formal_nav_1pct，1% 成本 NAV 比值无法从逐日行直读，只能靠 formal_buys/exits_due_today 加外部行情价格事后重构。审计字段在模板内均缺（in_template=False）：formal_nav_1pct、shadow_entry_nav_0.5pct、buy_prices、exit_prices、blocked_exit_date、blocked_net_return_10d——即三账 NAV 与 blocked 10 日净收益的审计都依赖外部行情按代码＋日期回填，逐日行本身不自带价格证据。补列属记录器字段补充、不触 RULES 冻结字段（模板列不在哈希内），但本项只核查不改：是否在 12-14 首记前补 formal_nav_1pct（及价格/收益审计列）由后续执行项决定；若不补，须在首记备注中写明 1% 比值与 blocked 收益的事后重构口径，防读出时临时定口径。真实行情下记录器能否按时取到门状态与候选清单，本项未核实（dry-run 只验模板与逻辑，未接行情）。

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 本项真实样本 0；dry-run 合成行 5（双开/仅信号开/仅入场开/双关/双开无候选，EXAMPLE_NOT_DATA）；历史引792：双开AND 611笔、信号门686笔、入场门675笔（事后浮现/选择层前视）；影子期样本 待纸面期（读出门槛≥120交易日、正式完成≥30笔、blocked完成≥10笔） |
| 区间 | 核查日2026-12-12、影子期2026-12-14起；历史入场2021-01-04..2026-11-30（引792） |
| 宇宙口径 | 主板3446、point-in-time isST剔除、价≥3、nhist≥120、bad60==0（引792，本项未改）；退市最后崩跌段完整性未核实 |
| 入场离场 | 信号日收盘出候选、次日收盘买（lag1）、跳过封涨停/停牌、持有10交易日收盘卖（跌停封死/停牌顺延）；正式=信号门，AND影子=信号门∧入场门（入场门收盘才确知、假设账非可执行），入场门影子仅描述（引792，本项只核字段可表达性） |
| 成本三列 | 模板NAV列：正式仅0.5%列、AND影子0.5%/1%两列，formal_nav_1pct 缺列（本项查出，见缺口）；历史0.5%终值信号门1.9272、双开AND 2.8739（事后浮现/选择层前视，引792）；影子期三列 待纸面期 |
| 终值中位p10p90 | 本项无新终值（零回测）；历史0.5%双开AND 2.8739/2.3627/3.7395、信号门1.9272/1.6709/2.2990（引792，非预期收益）；影子期NAV比值判别格 待纸面期（通过线0.5%≥1.10、1%≥1.05，后者账内缺 formal 1% 列） |
| 回撤 | 本项无新回撤；历史中位双开AND -0.1762、信号门 -0.2455（引792）；影子期判别格 待纸面期（AND回撤不比正式差>5pp，模板NAV列可直读） |
| 两段 | 本项不分段；历史2021–23/2024–26信号门1.0942/1.7810（引792），双开AND两段未核实；影子期 待纸面期 |
| 逐年 | 本项无逐年；历史逐年见787/792，双开AND逐年未核实；影子期逐年 待纸面期 |
| 按周t | 本项无t（合成行不做统计）；历史信号门t=0.52、入场门t=1.11均不显著（引792），双开AND按周t未核实；影子期主判别不用t |
| 对照组 | 本项对照=dry-run不变量（AND=信号∧入场、blocked定义、无候选记行）5/5场景PASS；影子期对照=正式信号门同日同候选配对账，差值 待纸面期 |
| 滚动样本外 | 本项无样本外结果；双开AND首个真样本外=2026-12-14起影子期，待纸面期 |
| 结论一句 | 792冻结哈希重算一致、三账主体字段齐全、5场景dry-run全过，记录器可于12-14开记；唯一判别字段缺口是缺 formal_nav_1pct 列（1%比值须事后重构），补列与否须在首记前定夺，本项只核查不改规则。 |

可复跑命令：`python3 research/helper/797_cold_shadow_ready/run.py`（重算冻结哈希、三账字段映射、判别字段覆盖与5场景合成行不变量，不读行情、不跑回测；输出原样见同目录 output.txt，checks_pass=9/9）

## 边界

本项零新回测、零参数搜索、零规则修改；历史数字全部引 792 并标注事后浮现/选择层前视，未核实处已标注。无过线候选新增，定级不变（观察/纸面），不下单、不动真钱。
