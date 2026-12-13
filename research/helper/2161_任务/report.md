# 2161 FILLED_CLEAN占位码定版材料：2157 F3c空码与2151分支表/2144终类对照干跑（只材料不定版）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑26例（2151/2157分布复现，F3c=1例）+G0探针不计入，trials=0 |
| 区间 | NA+原因：只定版材料不真抓取，无回测区间；真实F3c频次未核实 |
| 宇宙与ST/退市口径 | NA+原因：不选股；资格口径不动 |
| 入场离场时点 | NA+原因：不改变任何腿规则，只比notes原因码两种处置 |
| 成本0.25/0.5/1%三列 | NA/NA/NA+原因：不算收益 |
| 终值中位p10p90 | NA+原因：干跑无收益样本 |
| 最大回撤 | NA+原因：同上 |
| 两段 | NA+原因：无新回测；292分半门槛不变，执行口径≠策略过线 |
| 逐年 | NA+原因：同上 |
| 按周等权t | NA+原因：不判收益显著性 |
| 对照组及差值t | NA+原因：对照为定版vs保留空码的计数/分母差，非收益对照，不算t |
| 滚动样本外 | NA+原因：构造干跑非样本外；真OOS为纸面采集，未核实 |
| 结论一句 | 定版FILLED_CLEAN与保留空码在按branch计数时26例账本/判停分母完全相同（issued22/attempts12/filled6），差异只在校验与原因码完整性：空码在2157现行严格校验下1例无效，若该例被剔除则分母各−1、两率−0.0217/−0.0455但里程碑30仍未达、判停结论不变；本项只交材料不定版，checks 21/21，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2161/2161_任务 && python3 run.py > output.txt 2>&1`（纯标准库构造干跑，不联网、不抓取、不下单）

机检结果（output.txt原样）：`SUMMARY checks=21 pass=21 fail=0`；`LEDGER_BASE {'issued': 22, 'precheck': 10, 'attempts': 12, 'filled': 6, 'missing_days': 3, 'zero_days': 1, 'slip_missing': 4}`。

## 前置原文（PAT拉取核实，均200）
- 2157 `research/helper/2157_任务/report.md`（checks 20/20）：11条分支原因码并入2153模板notes三键枚举+校验；F3c在2151原因码为「—」，2157新设`FILLED_CLEAN`占位使11码唯一可校验，该标签未经定版、未核实，后续可改名但不得与他码混用；26例无双计无漏计，账本issued22=precheck10+attempts12、filled6、missing_days3/zero_days1/slip_missing4。
- 2151 `research/helper/2151_任务/report.md`（checks 48/48）：11条有序分支G0/F0a/F0b/F1/F2/F3a/F3b/F3c/F4/F5/F6；F3c=R5「填充已证（signal/close缺失不失效）」VALID→FILLED，原因码「—」、rate_hit=none；26例2147侧A1/B5/C1 3/C2a5/C2b5/C2b_slip_only4/GENUINE_UNFILLED1/VALID1/VALID_WARN1，2144侧A(day)1/C1(day)3/PRECHECK_FAIL10/ATTEMPT_UNFILLED6/FILLED6。
- 2144 `research/helper/2144_任务/report.md`（checks 29/29）：生成器终类NOT_ISSUED/PRECHECK_FAIL/ATTEMPT_UNFILLED/FILLED+日级A/C1/B；分区不变量filled≤attempts=executable≤issued、issued=precheck_fail+attempts；判停里程碑30/43/97/385各率自身分母（可执行率分母=issued、填充率分母=attempts），0/0记NA永不记0%。

## 对照：差异只在F3c一格
- 机检`F3c_only_reason_differs_2151_vs_2157`：11分支中仅F3c原因码2151「—」≠2157「FILLED_CLEAN」，其余10码逐字相同；F3c的2147终类VALID、2144终类FILLED、rate_hit=none三源一致（`F3c_terminal_FILLED_both_sources`）。
- FILLED6=F3a4（SLIP_SAMPLE_MISSING）+F3b1（WARN_ONLY）+F3c1，F3c占26例1例、占FILLED的1/6；标签改名不触碰终类归属与rate_hit，本身不改变任何计数——改变计数的只有下游如何处置无效/空码（见下）。
- 语义材料（不定版）：`FILLED_CLEAN`字面暗示「干净填充」，但2151的F3c条件允许signal/close缺失不失效，故CLEAN可能高估证据完整度、与F3b的WARN_ONLY/F3a的SLIP_SAMPLE_MISSING的「缺口显式命名」风格不一致；保留「—」忠于2151原文、不新造码，但「—」与NA/不适用/缺失三义同形，审计时无法区分「已证无缺口」与「忘了填」。改名候选（如强调已证而非干净）属定版项决策，本项不提名不定版。

## 干跑：定版vs保留空码对26例计数与判停分母
| 模式 | 原因码完整 | 2157现行严格校验 | cases/FILLED | issued/attempts/filled | 可执行率(分母issued) | 填充率(分母attempts) | 距里程碑30(可执行/填充) |
|---|---|---|---|---|---|---|---|
| A 定版FILLED_CLEAN | 26/26 | 0无效 | 26/6 | 22/12/6 | 12/22=0.5455 | 6/12=0.5000 | 8/18 |
| B 保留「—」+校验放行F3c横线、按branch计数 | 25/26 | 1无效（须改校验才合法） | 26/6 | 22/12/6 | 0.5455 | 0.5000 | 8/18 |
| C2 保留空串、账本照计 | 25/26 | 1无效 | 26/6 | 22/12/6 | 0.5455 | 0.5000 | 8/18 |
| C1 空码无效例被隔离剔除 | 25/25 | — | 25/5 | 21/11/5 | 11/21=0.5238（−0.0217） | 5/11=0.4545（−0.0455） | 9/19 |
| B2 「—」被下游当NA丢行（建模风险，未观测） | 25/25 | — | 25/5 | 21/11/5 | 0.5238 | 0.4545 | 9/19 |

- 判停分母：A/B/C2三模式分母同为issued22/attempts12，成功数12/6，里程碑30均未达（`milestone30_not_reached_either_way`），判停结论（未达里程碑不判停）不变；只有剔除模式（C1/B2）使两分母各−1、距里程碑30各+1，在26例尺度仍不跨里程碑，故本干跑内判停判定不变、仅推进速度−1。
- 一般式（output.txt FORMULA行）：若真实采集中有k例F3c被空码处置剔除，则issued/attempts/filled及两判停分母各−k；k的真实大小（F3c真实频次）未核实，26例中k=1只是构造分布，不得外推为真实率。临界情形下（分母恰在30/43/97/385附近）−k可能推迟里程碑达成时点，此为算术事实、非观测。
- 校验面：定版后2157校验零改动、11码唯一、groupby reason无空组；保留空码须二选一改校验（放行横线/空串）或接受1例起的无效行，且原因码完整性指标恒为(N−k)/N，事后补码属追加更正、不得回改原文（沿2153 notes事后信息不回改）。

## 未核实
- FILLED_CLEAN是否定版/改名、校验是否放行空码：本项只材料不定版，待后续编号裁决，未核实。
- 12-14真实F3c落点与频次、下游是否真会把「—」当NA丢行：未核实（B2为建模风险非观测）；本项未真抓取、未回写2151/2157/2144原文。
- 不报过线候选；执行归属≠策略过线。
