# 1462 12-14三账fetch迟到笔处置干跑（按1457迟到3笔合成场景演练迟到标注与并入顺序；只干跑不实抓）

## P2 固定表（干跑项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓；全部时刻/到齐批次为合成SYNTH）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：三账25行（eps=1 maskA=4 W4=20）、迟到处置规则8条、演练7步（S0–S6）、迟到3笔；成交0笔、不计数 |
| 区间 | 不适用-干跑：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成迟到时刻仅演练标注与并入顺序） |
| 宇宙与ST/退市口径 | 不适用-干跑：沿1457三账名单25行、迟到3笔为W4 idx17-19（sz002432,sz002623,sz003039）；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-干跑：不入场不离场；arrival口径只对W4竞价（名义09:25:00、截止09:29:00，沿1457/1452），迟到笔不进deadline批、原行disposition恒未核实，eps/maskA收盘账arrival四字段全程恒未核实 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-干跑，未核实 |
| 终值中位p10p90（0.5%） | 不适用-干跑，未核实 |
| 最大回撤中位 | 不适用-干跑，未核实 |
| 两段2021–23/2024–26 | 不适用-干跑，未核实 |
| 逐年2021–2026 | 不适用-干跑，未核实 |
| 按周t | 不适用-干跑，未核实 |
| 对照组及差值t | 不适用-干跑（无收益序列），未核实；口径对照为每步快照 vs 1457跨步规则Q1–Q8＋本项迟到处置规则L1–L8 |
| 滚动样本外 | 不适用-干跑（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 合成迟到处置7步全过（steps_ok=7/7、hist_ok=1）、截止快照by_deadline=17/late3_unfilled=3、迟到3笔09:29:31到齐后by_deadline=False/approx_s=271.0并入序第18-20位、标注25/25行全程恒定、14/14变异全抓；迟到原因src_lag_s/freshness恒「未核实」、不晋升不删行，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0907-1213/1462_task && python3 run.py > output.txt 2>&1`（纯本地合成干跑，复用1457 run.py场景/校验器，无外部数据依赖、不实抓不联网）

前置：复用 `helper-0857-1213/1457_task/`（三账合成场景S0–S6、迟到3笔first_seq=4、校验器口径）。本项只新增迟到处置层（L1–L8），不改1457规则、不改写原行disposition。

## 1. 迟到处置规则（output.txt RULE1462 L1–L8 原样口径）

- L1 截止快照：只认first_arrival≤09:29:00的17笔进deadline批；未到齐3笔arrival四字段保持未核实，不预填False。
- L2 迟到标注：到齐时一次性实填arrival四字段，arrival_by_deadline=False、approx如实记（合成271.0），不倒填截止前时刻。
- L3 不得晋升：后续轮询/收盘/复抓只更新fetch三件套，by_deadline=False一经锁定不得改True/覆盖/撤回。
- L4 并入顺序：按first_arrival_seq升序（seq2批12 → seq3批5 → seq4迟到批3），迟到恒排第18-20位。
- L5 计数：by_deadline=17、late=3、arrived=20恒定，迟到不进deadline批计数、不删行凑数。
- L6 派生标签只在台账层（late_arrived_excluded_from_deadline_batch），原行disposition恒未核实。
- L7 迟到原因不编：src_ts/src_lag_s/freshness_verdict恒未核实，lag_label恒`approx_arrival_not_src_lag_未核实`。
- L8 收盘账隔离：eps/maskA arrival恒未核实，迟到标注不复制到收盘账。

## 2. 合成演练实测（output.txt 原样；时刻与批次均为合成，非真实fetch）

- `STEP1462 S3_deadline_snapshot_arrived17 ok=1 fails=[] w4_arrived=17/20 by_deadline=17 late=0 late3_unfilled=3 annot_ok_rows=25/25`
- `STEP1462 S4_late3_arrived20 ok=1 fails=[] w4_arrived=20/20 by_deadline=17 late=3 late3_unfilled=0 annot_ok_rows=25/25`
- `STEP1462 S6_close_refetched ok=1 fails=[] w4_arrived=20/20 by_deadline=17 late=3 late3_unfilled=0 annot_ok_rows=25/25`（收盘/复抓不晋升迟到笔）
- 迟到3笔：`LATE1462 merge_pos=18 symbol=sz002432 first_seq=4 first_ts=2026-12-14T09:29:31.000+08:00 approx_s=271.0 by_deadline=False disposition=未核实 derived=late_arrived_excluded_from_deadline_batch src_lag_s=未核实 freshness=未核实`；merge_pos=19 symbol=sz002623、merge_pos=20 symbol=sz003039，余字段同上。
- `MERGE1462 order_n=20 batches=seq2:12,seq3:5,seq4_late:3 late_positions=18,19,20 deadline_batch_n=17 late_n=3 arrived_n=20`
- `HIST1462 steps=7 ok=1 fails=[] late_syms=sz002432,sz002623,sz003039`
- 变异14/14全抓（MUT1462）：迟到晋升True、倒填截止前、删迟到行、迟到插队并入、迟到计入deadline批、收盘抹除迟到arrival、到齐前预填False、approx清零、first_seq改3插队、填src_lag_s冒充迟到原因、freshness判pass、改写disposition、迟到标注复制收盘账、准时笔降级腾位——全部caught=1。
- 汇总：`SUMMARY1462 steps_ok=7/7 hist_ok=1 mutations_caught=14/14 rows=25 late_rules=8 by_deadline=17 late=3 arrived=20 late_first_seq=4 late_approx_s=271.0 real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1`

## 未核实清单

12-14真实fetch_ts与真实迟到笔数/时刻、真实迟到原因与src_ts/源延迟、本机钟偏差、12-14 isST——均未核实（本项禁止实抓），合成场景仅演练标注与并入顺序，已按恒「未核实」+approx标注处置，未编、未实填。试次0新策略参数。纸面only，无过线候选；未推GitHub、未改HELPER_TODO。
