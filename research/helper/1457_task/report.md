# 1457 12-14三账fetch字段实填干跑（按1452并入规则合成fetch_ts回填顺序与标注一致性演练；只干跑不实抓）

## P2 固定表（干跑项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓；全部时刻/到齐批次为合成SYNTH）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：三账25行（eps=1 maskA=4 W4=20）、每行fetch字段13、回填顺序规则8条、演练7步（S0–S6）；成交0笔、不计数 |
| 区间 | 不适用-干跑：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成时刻仅演练回填顺序与标注） |
| 宇宙与ST/退市口径 | 不适用-干跑：沿1452三账名单25行；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-干跑：不入场不离场；arrival口径只对W4竞价（名义09:25:00、截止09:29:00，沿1452/1447），eps/maskA收盘账arrival四字段全程恒未核实 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-干跑，未核实 |
| 终值中位p10p90（0.5%） | 不适用-干跑，未核实 |
| 最大回撤中位 | 不适用-干跑，未核实 |
| 两段2021–23/2024–26 | 不适用-干跑，未核实 |
| 逐年2021–2026 | 不适用-干跑，未核实 |
| 按周t | 不适用-干跑，未核实 |
| 对照组及差值t | 不适用-干跑（无收益序列），未核实；口径对照为每步快照 vs 1452并入规则M1–M8＋跨步顺序规则Q1–Q8 |
| 滚动样本外 | 不适用-干跑（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 合成回填7步全过（steps_ok=7/7、hist_ok=1）、W4分批到齐12+5+3=20（by_deadline=17、late=3）、标注25/25行全程恒定、18/18变异全抓；src_ts/src_lag_s/freshness三账恒「未核实」、arrival只许W4，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0857-1213/1457_task && python3 run.py > output.txt 2>&1`（纯本地合成干跑，无外部数据依赖、不实抓不联网）

前置：复用 `helper-0847-1213/1452_task/`（三账名单25行、各账原字段、13字段、并入规则M1–M8、校验器口径）。本项只新增跨步回填顺序演练，不改1452规则。

## 1. 回填顺序（output.txt RULE1457 Q1–Q8 原样口径）

- Q1/Q2：seq全局严格递增推进，每步新轮询seq=上一步+1，同轮同源多行共享同一seq与fetch_ts；seq越大fetch_ts不得越小，同seq不得对应两个fetch_ts。
- Q3：每行fetch_seq跨步非递减、fetch三件套每步同生同死，不得回退到未核实。
- Q4/Q5：W4 arrival四字段只许「未核实→实填」一次，first_arrival一经锁定，后续轮询只更新fetch三件套、不得覆盖改写；first_arrival_seq≤当前fetch_seq且其fetch_ts须等于该seq轮询的fetch_ts，approx=(first_arrival−09:25:00)秒、by_deadline=(first_arrival≤09:29:00)。
- Q6：eps/maskA收盘账arrival四字段全程恒未核实，收盘轮询seq排在W4竞价轮询之后，不得倒填竞价时刻。
- Q7：标注全程恒定——src_ts/src_lag_s/freshness_verdict恒「未核实」、lag_label恒`approx_arrival_not_src_lag_未核实`，不因到齐/收盘/复抓改写。
- Q8：sz001234两账同轮共享seq且原始收盘值一致；收盘复抓只更新fetch三件套，原始值与标注不变。

## 2. 合成演练实测（output.txt 原样；时刻与到齐批次均为合成，非真实fetch）

- `STEP1457 S0_empty ok=1 fails=[] w4_arrived=0/20 by_deadline=0 late=0 seqs=[] close_arrival_filled=0 annot_ok_rows=25/25`
- `STEP1457 S1_w4_polled_none_arrived ok=1 fails=[] w4_arrived=0/20 by_deadline=0 late=0 seqs=[1] close_arrival_filled=0 annot_ok_rows=25/25`（轮询已记fetch三件套、arrival仍未核实，不冒充first_arrival）
- `STEP1457 S2_w4_arrived12 ok=1 fails=[] w4_arrived=12/20 by_deadline=12 late=0 seqs=[2] close_arrival_filled=0 annot_ok_rows=25/25`
- `STEP1457 S3_w4_arrived17 ok=1 fails=[] w4_arrived=17/20 by_deadline=17 late=0 seqs=[3] close_arrival_filled=0 annot_ok_rows=25/25`
- `STEP1457 S4_w4_arrived20_late3 ok=1 fails=[] w4_arrived=20/20 by_deadline=17 late=3 seqs=[4] close_arrival_filled=0 annot_ok_rows=25/25`
- `STEP1457 S5_close_fetched ok=1 fails=[] w4_arrived=20/20 by_deadline=17 late=3 seqs=[4, 5] close_arrival_filled=0 annot_ok_rows=25/25`
- `STEP1457 S6_close_refetched ok=1 fails=[] w4_arrived=20/20 by_deadline=17 late=3 seqs=[4, 6] close_arrival_filled=0 annot_ok_rows=25/25`
- 到齐批次：`BATCH1457 first_seq=2 n=12 approx_s=31.0 by_deadline=True first_ts=2026-12-14T09:25:31.000+08:00`；`BATCH1457 first_seq=3 n=5 approx_s=239.5 by_deadline=True first_ts=2026-12-14T09:28:59.500+08:00`；`BATCH1457 first_seq=4 n=3 approx_s=271.0 by_deadline=False first_ts=2026-12-14T09:29:31.000+08:00`
- `HIST1457 steps=7 ok=1 fails=[] w4_fetch_seq_final=4 close_fetch_seq_final=6 sz001234_eps_seq=6 sz001234_maskA_seq=6`
- 变异18/18全抓（MUT1457）：first_arrival被后续轮询覆盖、arrival撤回未核实、seq复用异ts、seq/ts顺序倒置、fetch_seq回退、fetch撤回、first_seq>fetch_seq、first_ts≠该seq的fetch_ts、approx算错、late的deadline判定翻转、arrival中途半填、收盘步填src_ts、复抓改lag_label、到齐后freshness判pass、收盘账填arrival、sz001234原始不一致、过渡步fetch三件套半填、trade_date漂移——全部caught=1。
- 汇总：`SUMMARY1457 steps_ok=7/7 hist_ok=1 mutations_caught=18/18 rows=25 fetch_fields=13 seq_rules=8 w4_arrived_final=20 by_deadline=17 late=3 real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1`

## 未核实清单

12-14真实fetch_ts与真实到齐批次/分布、真实src_ts/源延迟、本机钟偏差、12-14 isST——均未核实（本项禁止实抓），合成时刻仅演练顺序与标注，已按恒「未核实」+approx标注处置，未编、未实填。试次0新策略参数。纸面only，无过线候选；未改HELPER_TODO。
