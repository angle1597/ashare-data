# 1828 R1九字段全表拉取与1823草案对齐（2026-12-13）

## P2固定表（字段转录无回测，格N/A）

| 样本 | 区间 | 宇宙ST | 入场离场 | 成本0.25%/0.5%/1%三列 | 终值中位p10 p90 | 最大回撤 | 两段2021–23/2024–26 | 逐年 | 周t | 对照 | 滚动OOS | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N/A（九项转录，真实探针0次、真实0腿） | 转录日2026-12-13；对象2026-12-14首日 | N/A（isST止12-08沿1823转引，未核实） | N/A（盘前落点沿1823 R1草案） | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A（真OOS自12-14纸面起，未核实） | 九项全表已拉齐并映射1823草案，全☐待裁定，不替裁定、不报过线 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1857/1828 && python3 run.py > output.txt 2>&1`

**只转录对齐、不替裁定、不报过线。** 出处（PAT get-file均200）：1798_任务/report.md（sha e46766d7，冻结九项A/B逐项表）、1803_任务/report.md（sha 3ef3eca3，9/9字段差异清单，编号与1798同）、1728_task/report.md（sha 5bc2964c，九项名集交叉核，顺序不同集合相同）、1748_task/report.md（sha 01355c0d，九项勾选表）、1823_任务/report.md（sha 28275f63，R1草案三行）。1818/1808只称「signal系9字段」未逐列，本项补齐的即此九项。

## 一、口径澄清：九项≠九个字段名

「9字段」实为冻结九项（直接5/待明示传导3/公共承接1）：第9项`status/missing_reason/upstream_ref`是三名复合，第6/7项带「（W4分列）」限定。distinct字段名共11个：signal_price, price_source, substitute_used, substitute_kind, dev_auction_signal_pct, prev_close, limit_price, recorder_signal_price, status, missing_reason, upstream_ref（run.py机械计数，checks9/9）。1823草案「枚举表行数须=9」按九项计成立；若按字段名计须=11，口径☐待裁定，本项不替改草案。

## 二、九项全表逐字转录×1823草案映射（全☐待裁定）

1823 R1草案三行：`signal_field_name（逐行枚举）`（未核实）/ `signal_ab_fill_rule（逐字段）`（提案☐）/ `signal_field_source（逐字段）`（提案☐）。下表第2列补齐枚举行，第4/5列为逐字段A/B填法（1803原文），来源列逐字段未核实（官方preclose到源时点U3未核实，沿1823）。

| # | 字段名（逐字） | 类别 | A填法（1803） | B填法（1803） | 来源 | 裁定 |
|---|---|---|---|---|---|---|
| 1 | signal_price | 直接 | prev_close_raw填值（三界限定） | 空/缺失（只认official_preclose） | 未核实（U3） | ☐ |
| 2 | price_source | 直接 | 标记替代源，可审计 | 枚举单一，留空填法未定 | 未核实 | ☐ |
| 3 | substitute_used | 直接 | true | 恒false | 派生标记，非外部源（沿1728） | ☐ |
| 4 | substitute_kind | 直接 | 填kind，可筛除权腿 | 删字段/空（schema变更） | 派生标记，非外部源（沿1728） | ☐ |
| 5 | dev_auction_signal_pct | 直接传导 | 可算+继承substitute标记 | 缺失（到源前整段无值） | 派生（signal+竞价），竞价源未核实 | ☐ |
| 6 | prev_close（W4分列） | 待明示传导 | 随A纳入prev_close_raw | 同禁则空（待明示） | 未核实 | ☐ |
| 7 | limit_price（W4分列） | 待明示传导 | 随prev_close派生（公式未核实） | 同禁则空（公式未核实） | 派生公式未核实（同1823 S4已核实名limit_price） | ☐ |
| 8 | recorder_signal_price | 待明示传导 | 随signal同口径+一致性校验 | 同禁则空 | 未核实 | ☐ |
| 9 | status/missing_reason/upstream_ref | 公共承接 | 缺失码语义干净，替代行靠标记识别 | not_captured语义拉伸 | 公共承接，非外部源（沿1728） | ☐ |

映射结论：1823 R1三行中，枚举行由上表补齐（未核实→已转录，行数口径9项/11名☐）；A/B填法行逐字段已有1803原文可填，不再是组级口径套用；来源行仍逐字段未核实，不静默用raw冒充官方（1823原判定不变）。不新增missing码（1823/1813 S3）；A/B九项☐待裁定（1798），本项不替裁定。limit_price在1823 S4已列已核实名，与R1#7同名同字段，草案两处引用不重复计数☐待确认。

## 未核实清单

逐字段来源与官方preclose到源时点（U3）、limit_price派生公式、6–8项B下是否同禁、缺失率分子是否含signal缺失、枚举行数口径（9项 vs 11名）——本项只补字段名全表，不新增源证据，12-14实测/裁定后才可核实。

## 结论

R1九项全表已从1798/1803冻结文件逐字转录（直接5/传导3/公共1，distinct名11，1728名集交叉一致），1823草案枚举行补齐、A/B填法逐字段落位、来源仍未核实，全☐待裁定，checks9/9；不替裁定、不报过线。
