# 875 866的62参数哈希填入核查（只核查不改规则）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25%/0.5%/1%三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 核查项：源文件3（frozen_rules.json＋62 report/run.py），一致性核查6项、不一致2项；正式纸面行0 | 核查日2026-12-12；99窗口[2026-12-14,2027-03-14)未开始 | 不适用（核查项）；62宇宙口径随定稿冻结，本项不改 | 不适用（核查项）；入场时点正是两处不一致之一，见下 | 不适用（无收益计算） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用（纸面期未开始） | 62参数哈希已定位算得（frozen_rules.json sha256前16位33bd037bffda0600），但冻结件与62定稿门时点/eps过滤两处不一致，12-14首记前须定版权威件，规则未改，无过线候选 |

可复跑命令：`python research/helper/875_item/run.py`（本地等价 `python3 run.py`，输出原样存同目录 output.txt，表内哈希/数字从 output.txt 复制）

## 定位（PAT实拉，2026-12-12）

- 命中：`research/helper/P1_frozen_rules/frozen_rules.json`（1680字节，git blob aa1d1df7…，其中 cold_A.source="62/522"）；`research/helper/62_cold_final/report.md`（10648字节）、`run.py`（16085字节，62定稿 D+门lag1）。
- 404试过：`62_item/report.md`、`62_cold/report.md`、`62_cold_final/{params,frozen,rules}.json`——62无独立参数JSON，参数在 frozen_rules.json 的 cold_A 与 62 run.py 常量两处。

## 哈希（填入866 G4留痕）

- 主填值（文件级，任一字节变更可检）：frozen_rules.json sha256_raw=`33bd037bffda0600d3331beb42b642c68d3ed25e3fdc74c3de4362643d41da31`
- 参数级：cold_A 规范JSON sha256=`301ed582f05d7157a70d01583ce079d3ea26e6336a7d726d0a8c5293bb15b2e6`
- 62定稿描述符 sha256=`26694303e4182312543ac38f8d6ff2b299144454e891053770537bfecd926529`；62 report.md raw=`ef92bbefc56f8b1c6e4ab083d4b3eb3821bff8a2b49002cb933d9db2df1a1895`；62 run.py raw=`40a75b78e8e6cfc9155f52c951c464fa071084f1f9156c2e1c84979a1cf1343a`

## 一致性核查（6项，2处不一致）

- 一致：mask阈值0.6/0.2/0.2、8槽/持10日/成本0.5%、资格（nhist≥120、价≥3、~isST、bad60==0）、候选随机抽。
- **不一致1 门时点**：frozen cold_A 写 gate="main EW level>MA20 on signal day"（信号日）；62定稿 report/run.py 写门在入场日（T+1，run.py:106 okday=above 按入场日核）。两者会产生不同开仓日集合。
- **不一致2 eps过滤**：62定稿执行层有 epsTTM<0 剔除（未进终值回测）；frozen cold_A 无此项。

## 866留痕口径可执行性

866 G4「变更＝新版本、旧段aborted、时钟重计、禁事后补哈希」在机械上可执行（哈希比对＋分段关闭＋重计），**前提是先指定单一权威参数件**。当前两件不一致时，日后改门时点/eps无法判别是「变更」还是「纠正到定稿」，重计规则会卡在分类上。故首记（2026-12-14）前须书面定版：建议以 frozen_rules.json 为权威件（P1冻结件，含no_change_rule），并裁定门时点与eps过滤归属；定版后把上列主填值写入逐行记录的版本+哈希前缀。本项未改866原文件、未改任何规则。

## 结论

哈希已填（33bd037bffda0600…），866留痕口径有条件可执行，唯一前置动作是12-14首记前定版权威件并裁定两处不一致；无过线候选。
