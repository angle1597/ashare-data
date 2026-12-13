# 2157 2151分支规格入模板：11条失败分支原因码并入2153模板notes枚举+校验

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑26例（2151分布复现）+G0探针1（不计入26），trials=0 |
| 区间 | NA+原因：只模板不真抓取，无回测区间；真实落点未核实 |
| 宇宙与ST/退市口径 | NA+原因：不选股；资格口径沿2153模板不动 |
| 入场离场时点 | NA+原因：不改变任何腿规则，只给notes加枚举校验 |
| 成本0.25/0.5/1%三列 | NA/NA/NA+原因：不算收益 |
| 终值中位p10p90 | NA+原因：干跑无收益样本 |
| 最大回撤 | NA+原因：同上 |
| 两段 | NA+原因：无新回测；292分半门槛不变，执行口径≠策略过线 |
| 逐年 | NA+原因：同上 |
| 按周等权t | NA+原因：不判收益显著性 |
| 对照组及差值t | NA+原因：对照为2151双侧分区/账本守恒复现，非收益对照，不算t |
| 滚动样本外 | NA+原因：构造干跑非样本外；真OOS为纸面采集，未核实 |
| 结论一句 | 2151的11条分支（G0+F0a/F0b+F1–F6）原因码已并入2153模板notes枚举并加校验，26例填模板双侧分区无双计无漏计、账本与2151一致，checks 20/20，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2157/2157_任务 && python3 run.py > output.txt 2>&1`（纯标准库构造干跑，不联网、不抓取、不下单）

机检结果（output.txt原样）：`SUMMARY checks=20 pass=20 fail=0`；`LEDGER_AGG {'issued': 22, 'precheck': 10, 'attempts': 12, 'filled': 6, 'missing_days': 3, 'zero_days': 1, 'slip_missing': 4}`。

## 前置原文（PAT拉取核实）
- 2151 `research/helper/2151_任务/report.md`（checks 48/48）：11条有序失败分支G0/F0a/F0b/F1/F2/F3a/F3b/F3c/F4/F5/F6，原因码GATE_CLOSED/ZERO_DAY_EVIDENCED/NO_SIGNAL_NO_EVIDENCE/ISSUED_UNKNOWN/PRECHECK_PROVEN/SLIP_SAMPLE_MISSING/WARN_ONLY/—(F3c)/MARKET_UNFILLED/RECORDER_C2B/RECORDER_C2A，rate_hit none/executable/slip_only/fill；26例分布2147侧A1/B5/C1 3/C2a5/C2b5/C2b_slip_only4/GENUINE_UNFILLED1/VALID1/VALID_WARN1，2144侧A(day)1/C1(day)3/PRECHECK_FAIL10/ATTEMPT_UNFILLED6/FILLED6。
- 2153 `research/helper/2153_任务/report.md`（checks 18/18）：21字段入账模板，末字段notes原为自由文本（事后信息不回改）；issued仅C1可null、0/0记NA永不记0%、判停里程碑位自动派生。本项不改21字段，只把notes收紧为枚举格式。

## notes枚举与校验（run.py:ENUM/validate）
- 格式固定三键：`branch=<G0|F0a|F0b|F1|F2|F3a|F3b|F3c|F4|F5|F6>;reason=<原因码>;rate_hit=<none|executable|slip_only|fill>`；重复键（双branch）直接拒，防双计。
- F3c在2151原因码为「—」，本项新设枚举标签`FILLED_CLEAN`占位使11码唯一可校验；该标签未经定版，未核实，后续编号可改名但不得与他码混用。
- 校验：branch∈枚举、reason/rate_hit与branch逐一对应、day_kind与分支对应（B与C2a同落PRECHECK_FAIL但day_kind不同不混账）、issued=precheck+attempts（C1 issued须null不编分母、A须心跳证据、G0只记not_issued）、filled≤attempts、终类形状（FILLED须filled=1、ATTEMPT_UNFILLED须attempts=1/filled=0、PRECHECK_FAIL须precheck=1/attempts=0）、F3a slip_only的slippage_p95须NA、两率0/0记NA。

## 26例干跑验收
- 26例按2151分布填21字段模板逐例校验全过；除G0外每分支均被实际命中，G0以探针单独验收不计入26（沿2151）。
- 双侧分区守恒：2147侧与2144侧各合计26，无双计无漏计；账本issued22=precheck10+attempts12、filled6、missing_days3/zero_days1/slip_missing4，与2151 LEDGER_AGG逐项一致。
- 负测试8项全捕获：未知branch、reason错配、rate_hit错配、双branch、notes缺键、day_kind错配、slip_only带p95、C1编分母。

## 未核实
- 12-14真实失败落点、记录器/心跳证据落法、FILLED_CLEAN标签定版：未核实；本项只模板干跑、未真抓取，未回写2151/2153原文。
- 不报过线候选；执行归属≠策略过线。
