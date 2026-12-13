# 2151 2147归属规则并入2144生成器：R1–R6证据阶段归属写成失败分支规格并干跑26例复现

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑26例（2147原例原样复现）+G0探针1（不计入26），trials=0 |
| 区间 | 未核实/不适用（干跑）：无回测区间；前置2144/2147均为2026-12-14开盘前定版，真实落点未核实 |
| 宇宙与ST/退市口径 | 未核实/不适用（干跑）：不选股；仅引用资格源缺口（isST等）归B的边界例 |
| 入场离场时点 | 未核实/不适用（干跑）：不改变任何腿规则，只把失败归属并入生成器分支 |
| 成本0.25/0.5/1%三列 | 未核实/不适用（干跑）：不算收益，三列均不适用 |
| 终值中位p10p90 | 未核实/不适用（干跑）：无收益判定 |
| 最大回撤 | 未核实/不适用（干跑）：同上 |
| 两段 | 未核实/不适用（干跑）：无新回测；执行口径≠策略过线，292分半门槛不变 |
| 逐年 | 未核实/不适用（干跑）：同上 |
| 按周等权t | 未核实/不适用（干跑）：不判收益显著性 |
| 对照组及差值t | 未核实/不适用（干跑）：对照为2147终类↔2144终类分区守恒（26例双侧恰一终类），非收益对照，不算t |
| 滚动样本外 | 未核实/不适用（干跑）：构造干跑非样本外；真OOS为纸面采集，真实结果未核实 |
| 结论一句 | R1–R6已并入2144生成器为11条有序失败分支（G0+F0a/F0b+F1–F6），26例双侧复现无双计无漏计（2147侧A1/B5/C1 3/C2a5/C2b5/C2b_slip_only4/GENUINE_UNFILLED1/VALID1/VALID_WARN1；2144侧A(day)1/C1(day)3/PRECHECK_FAIL10/ATTEMPT_UNFILLED6/FILLED6），checks 48/48，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261214-0247/2151_任务 && python3 run.py > output.txt 2>&1`（纯标准库构造干跑，不联网、不抓取、不下单）

机检结果（output.txt原样）：`SUMMARY checks=48 pass=48 fail=0`；`VERDICT R1_R6_merged_into_2144_generator_failure_branches 26cases_reproduced no_double_no_漏 dry_run_only no_fetch no_pass_claim`；`LEDGER_AGG {'attempts': 12, 'filled': 6, 'issued': 22, 'missing_days': 3, 'precheck': 10, 'slip_missing': 4, 'zero_days': 1}`（构造混合仅描述，非真实率）。

## 前置原文（PAT拉取核实）
- 2147 `research/helper/2147_任务/report.md`+`run.py`+`output.txt`（checks 37/37）：R1证据阶段优先于失败表象（事前未证C2a/已证可执行填充未证C2b/已证填充C2b_slip_only只缺滑点两率不打）；R2市场/事前终态已证优先（尝试前B、已证可执行后市场证据GENUINE_UNFILLED、并发单计）；R3 HF `start`硬拒清单在按R1+配置错误审计、清单亦失C1；R4资格源缺口B、价格源C族、同故障取最早未证门单计；R5无原因not_executed/异常价按R1，signal/close缺失与未知源end警告为VALID/VALID_WARN，capture_ts坏且已证填充为C2b_slip_only；R6逐腿计、missing_days只随C1、A须心跳+评估证据否则C1。26例终类分布见上表结论。
- 2144 `research/helper/2144_任务/report.md`+`run.py`+`output.txt`（checks 29/29）：生成器终类NOT_ISSUED/PRECHECK_FAIL/ATTEMPT_UNFILLED/FILLED+日级A/C1/B（B为issued>0且attempts=0派生）；旧`classify()`中recorder=C2b判定在fill判定之前，已证填充+记录器坏会被误记ATTEMPT_UNFILLED——本项F3分支置于F5之前正是修此顺序（不改2144原文，新规格在`run.py:classify_v2`）。

## 失败分支规格（顺序即优先级，先命中先终类；output.txt SPEC行原样）
| 分支 | 规则 | 条件 | 2147终类→2144终类 | 原因码/rate_hit |
|---|---|---|---|---|
| G0 | 2144保留 | gate_closed已知未发出（≠issued未知） | —→NOT_ISSUED | GATE_CLOSED/none，不计分母不记missing |
| F0a | R6 | claim_no_signal+心跳评估证据 | A→A(day) | ZERO_DAY_EVIDENCED/none，zero_days+1 |
| F0b | R6 | claim_no_signal无证据 | C1→C1(day) | NO_SIGNAL_NO_EVIDENCE/none，missing_days+1 |
| F1 | R1/R3 | issued未知（含HF硬拒清单亦失） | C1→C1(day) | ISSUED_UNKNOWN/none，不编分母 |
| F2 | R2/R4 | 事前失败已证（资格缺口/尝试前封板停牌），压过并发记录器缺失 | B→PRECHECK_FAIL | PRECHECK_PROVEN/executable，资格缺口audit=pipeline |
| F3a | R1/R5 | 填充已证+价格/口径/capture_ts坏 | C2b_slip_only→FILLED | SLIP_SAMPLE_MISSING/slip_only，filled计、slip_missing+1、两率不打 |
| F3b | R5 | 填充已证+仅未知源end警告 | VALID_WARN→FILLED | WARN_ONLY/none |
| F3c | R5 | 填充已证（signal/close缺失不失效） | VALID→FILLED | —/none |
| F4 | R2 | 已证可执行+市场证据真未填 | GENUINE_UNFILLED→ATTEMPT_UNFILLED | MARKET_UNFILLED/fill，audit=none非记录器 |
| F5 | R1/R3/R5 | 已证可执行+填充未证（任一F/无原因not_executed/HF硬拒清单在） | C2b→ATTEMPT_UNFILLED | RECORDER_C2B/fill，HF标recorder+config_error |
| F6 | R1/R3/R5 | issued已知+事前核查未证 | C2a→PRECHECK_FAIL | RECORDER_C2A/executable，HF同上 |

要点：B与C2a同落PRECHECK_FAIL、C2b与GENUINE_UNFILLED同落ATTEMPT_UNFILLED，但原因码/audit可分不混账（机检`B_vs_C2a_same_terminal_distinct_reason`、`C2b_vs_genuine_same_terminal_distinct_reason_audit`）；C2b_slip_only落FILLED是并入的关键修正（旧顺序误打填充率，机检`order_F3_before_F5_slip_only_filled`）。

## 干跑验收（26例复现）
- 26例逐例2147终类+rate_hit+2144终类与期望一致；双侧分区守恒total=26（无双计无漏计），case名唯一。
- 账本增量守恒：issued22=precheck10+attempts12，filled6≤attempts12，zero_days1/missing_days3/slip_missing4；逐例`issued=precheck+attempts`且missing与issued不重叠；`LEDGER missing_day_legs=3 C2_legs=14 disjoint_total=17`（R6）。
- 规格完整性：11分支id唯一、R1–R6全被引用、9个2147终类全有落点、2144四终类+日级全覆盖；除G0外每分支均被26例实际命中，G0以探针单独验收（不计入26）。
- 失败表象不决定归属复现：`MAP F1 -> ['B','C1','C2a','C2b','C2b_slip_only']`、`MAP F2 -> ['C1','C2a','C2b','C2b_slip_only','VALID_WARN']`、`MAP F3 -> ['B','C2a','C2b','C2b_slip_only','GENUINE_UNFILLED']`。

## 未核实
- 12-14真实失败落点、记录器心跳/评估日志/独立填充证据/capture_ts落法：沿2144/2147未核实，本项只干跑、未真抓取。
- `C2b_slip_only`/`GENUINE_UNFILLED`子终类及本规格是否正式入账定版：未回写2144/2147原文，待后续编号定版，未核实。
- 不报过线候选；执行归属≠策略过线。
