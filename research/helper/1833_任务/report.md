# 1833 R1九项来源取证清单（2026-12-13）

## P2固定表（取证清单无回测，格N/A）

| 样本 | 区间 | 宇宙ST | 入场离场 | 成本0.25%/0.5%/1%三列 | 终值中位p10 p90 | 最大回撤 | 两段2021–23/2024–26 | 逐年 | 周t | 对照 | 滚动OOS | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N/A（九项取证清单，真实探针0次、真实0腿） | 清单日2026-12-13；对象2026-12-14首日 | N/A（isST止12-08沿1828转引，未核实） | N/A（盘前落点沿1828/1823 R1草案） | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A（真OOS自12-14纸面起，未核实） | 九项来源逐项定位路径+判定标准已列，全☐待裁定，不替裁定、不报过线 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1907/1833 && python3 run.py > output.txt 2>&1`

**只列取证清单、不替裁定、不报过线。** 前置出处：`research/helper/1828_任务/report.md`（PAT get-file 200，sha 251f0805，九项全表+A/B填法+来源列）；1828转引的1798/1803/1728/1748/1823编号沿用其原文，本项未重新拉取、未新增源证据，凡1828标未核实者本项仍未核实。

## 九项来源取证清单（全☐待裁定）

| # | 字段名（逐字，沿1828） | 1828来源状态 | 定位路径（取证去哪找） | 判定标准（满足才算核实） | 裁定 |
|---|---|---|---|---|---|
| 1 | signal_price | 未核实（U3：官方preclose到源时点） | `research/helper/1823_任务/report.md` U3行+`research/helper/1798_任务/report.md`/`1803_任务/report.md` A/B原文；12-14盘前实测原始抓取落点（路径待裁定，未核实）中official_preclose字段与抓取时间戳 | 原始记录同时含字段名、值、抓取时点且时点≤决策时点，值与official_preclose逐字一致且非prev_close_raw替代；缺任一项仍未核实 | ☐ |
| 2 | price_source | 未核实 | `research/helper/1803_任务/report.md` 枚举原文+`research/helper/1823_任务/report.md` signal_field_source行；12-14实测记录中price_source实际取值集（落点待裁定，未核实） | 实际取值集与枚举逐字一致，每行signal_price可由price_source唯一追溯到源，空值填法已裁定；出现枚举外值或不可追溯判未核实 | ☐ |
| 3 | substitute_used | 派生标记，非外部源（沿1728） | `research/helper/1728_task/report.md` 派生标记行；生成代码/实测记录中该字段赋值处（具体路径待裁定，未核实） | 赋值处显示由替代判定派生而非外部抓取，true/false与signal_price实际来源逐行一致且可复算；找不到赋值处仍☐ | ☐ |
| 4 | substitute_kind | 派生标记，非外部源（沿1728） | `research/helper/1728_task/report.md` 派生标记行+`research/helper/1803_任务/report.md` kind填法原文；实测记录kind实际取值集（落点待裁定，未核实） | kind取值集与原文逐字一致，可筛出除权腿且与substitute_used=true逐行配对；取值集外出现新kind判未核实 | ☐ |
| 5 | dev_auction_signal_pct | 派生（signal+竞价），竞价源未核实 | 本表#1 signal_price取证路径+竞价价原始抓取落点（沿1823竞价源行，未核实）+公式定义处`research/helper/1798_任务/report.md`/`1803_任务/report.md` | 公式逐字可复算，signal与竞价两输入均已核实且继承substitute标记；任一输入未核实则本项未核实，不以可算代替已核实 | ☐ |
| 6 | prev_close（W4分列） | 未核实 | `research/helper/1798_任务/report.md` W4分列定义+`research/helper/1823_任务/report.md` prev_close_raw/official口径行；12-14实测记录prev_close值与来源标记（落点待裁定，未核实） | 已明示随A纳入prev_close_raw或B下同禁，值来源时点与除权口径可追溯且与signal_price区分；未明示或不可追溯判未核实 | ☐ |
| 7 | limit_price（W4分列） | 派生公式未核实（1823 S4已核实名） | `research/helper/1823_任务/report.md` S4 limit_price行（仅字段名）；公式定义原文/代码路径待定位（未核实） | 公式含涨幅比例、取整规则、除权处理且逐字可复算，复算样本与实测limit_price逐分一致；仅有已核实字段名不算公式核实，判未核实 | ☐ |
| 8 | recorder_signal_price | 未核实 | `research/helper/1798_任务/report.md`/`1803_任务/report.md` 待明示传导行；recorder原始记录落点（路径待裁定，未核实） | 原始记录可得且与signal_price同口径一致性校验可复跑，差异行有missing_reason承接；无原始记录或校验不可复跑判未核实 | ☐ |
| 9 | status/missing_reason/upstream_ref | 公共承接，非外部源（沿1728） | `research/helper/1728_task/report.md` 公共承接行+`research/helper/1823_任务/report.md` S3不新增missing码行；实测记录三字段实际取值集（落点待裁定，未核实） | 取值集不新增missing码，upstream_ref可回溯上游原始记录，缺失行status与missing_reason配对完整；回溯断裂或出现新码判未核实 | ☐ |

## 使用规则

- 每项取证时先按定位路径拿到原始记录/原文，再按判定标准逐条核；任一条件不满足保持未核实+☐，不静默用raw冒充官方（沿1828/1823原判定）。
- 派生项（#3/#4/#5/#7）核的是赋值处/公式可复算，不找外部源；公共承接项（#9）核的是取值集与回溯链。
- 本项不新增missing码、不换分半方式、不扫阈值；A/B裁定与12-14实测落点路径均待裁定，本项不替裁定。

## 未核实清单

九项来源全部未核实（#3/#4/#9为派生/公共承接、非外部源，但赋值处/取值集证据亦未核实）；官方preclose到源时点U3、竞价源、limit_price派生公式、6–8项B下是否同禁、实测原始记录落点路径——均待12-14实测/裁定后按上表取证。

## 结论

R1九项来源取证清单已逐项给出定位路径与判定标准（沿1828来源状态，九项齐全、全☐待裁定），不新增源证据、不替裁定、不报过线。
