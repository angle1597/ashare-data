# 2858 台账定版确认清单（2026-12-14，只清单不启用不写正式台账）

## 结论一句
**启用条件不齐备：15项 PASS 9 / BLOCKED 6，首要BLOCKED为建议路径`research/helper/paper_ledger.csv`与表头v2均未定版（C02/C04），合并writer可测项全PASS但不启用、不写正式台账，formal_pass=0、纸面0/30。**

## 确认清单（run.py实测，证据见output.txt）
| 项 | 内容 | 判定 | 证据/谁确认 |
|---|---|---|---|
| C01 | 建议路径本地无同名正式文件 | PASS | 本地workspace查`paper_ledger.csv` hits=[] |
| C02 | 建议路径仓库侧是否已存在+路径定版 | BLOCKED | 2853原文「建议未定版」；本轮只写本地、仓库侧未核实。谁确认：主线确认路径并核仓库侧无冲突文件 |
| C03 | 表头v2 26字段=2826前19同序+2838新7尾追加 | PASS | len19=19/len7=7/len26=26、prefix_ok=True、26无重名、新7全`strong_evidence_*`（2826/2838原目录本地未在，以2853代码+report为准） |
| C04 | 表头v2正式定版 | BLOCKED | 2853/2854均声明未定版，2841 G3未解。谁确认：主线确认v2为正式表头（或改v1） |
| C05 | 合并writer核心干跑 | PASS | 临时目录exit=0建26表头+双轨BLOCKED、新7全空、code空 |
| C06 | 去重守卫 | PASS | 同日重跑exit=3 `REJECT_DUPLICATE`、字节不变 |
| C07 | 表头守卫+旧19列兼容 | PASS | 表头不符exit=2不变；旧19补空升v2、前19逐字不变 |
| C08 | flag-only STRONG收紧校验（2841 G2） | PASS | exit=5拒绝、字节不变 |
| C09 | 验收门仅0/6才写BLOCKED | PASS | acc=6/6与3/6均断言停（exit=1）且不建文件，与2854串联门同口径 |
| C10 | criteria_version两轨 | PASS | COLD62=2821-v1 / W4_MID=2743-v1.1 |
| C11 | DRYRUN note→正式note启用步骤 | BLOCKED | 步骤2853已写明（note换`formal_blocked_<日期>_no_signal`+同步去DRYRUN断言+acceptance填当日实测）但未执行，干跑note仍含DRYRUN。谁确认：主线定版后首行执行者改并复跑干跑 |
| C12 | 备份/回滚 | BLOCKED | writer无备份/原子替换，legacy19升级为原地`w`整表重写无.bak，中断可损表。谁确认：主线定cp备份+git历史回滚规矩（或明示接受git回滚） |
| C13 | 首行日期+当日验收前置 | BLOCKED | writer仅校验日期格式，不校验=当日/交易日；2026-12-15当日验收未跑未核实（0/6才写、6/6停、部分停人工核，2854）。谁确认：12-15开盘前执行者当日实跑验收器 |
| C14 | 验收器版本定版 | BLOCKED | 2854：移植版定版前用2824原版+人工核重复/乱序/turnover。谁确认：主线确认验收器版本 |
| C15 | 本轮不启用/未写正式台账/未推仓库 | PASS | formal_ledger_hits=[]，干跑全在临时目录已删 |

## 启用顺序（BLOCKED清零后）
主线确认路径+表头v2（C02/C04）→定备份/回滚（C12）+验收器版本（C14）→改正式note去DRYRUN断言并复跑干跑（C11）→首行当日实跑验收、仅0/6写双轨BLOCKED（C13）→尾行核对26列/双轨/code与NAV全空。任一步FAIL即停、不出信号。

## 纪律/未核实
只写本地`~/workspace/helper2856_2860/2858_台账定版确认/`三件，未推仓库、未改HELPER_TODO、未建/未写正式台账；仓库侧路径存在性、2026-12-15当日验收状态未核实；纸面only、不动真钱不下单；累计试验精确数未核实。
复跑：`cd ~/workspace/helper2856_2860/2858_台账定版确认 && python3 run.py > output.txt 2>&1`（exit=0）
