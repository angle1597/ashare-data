# 1467 12-14三账迟到唯一信号处置干跑（迟到笔为当日唯一候选时deadline批为空账的标注与判定演练；只干跑不实抓）

## P2 固定表（干跑项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓；全部时刻/批次/候选为合成SYNTH）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：三账25行（eps=1 maskA=4 W4=20）、唯一候选1笔（合成sz002432，迟到笔）、空账规则8条、演练7步（S0–S6）＋对照3组；成交0笔、不计数 |
| 区间 | 不适用-干跑：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成迟到时刻仅演练空账标注与判定） |
| 宇宙与ST/退市口径 | 不适用-干跑：沿1457三账名单25行，唯一候选为W4 idx17迟到笔sz002432；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-干跑：不入场不离场不选股（pick_n=0）；arrival口径只对W4竞价（名义09:25:00、截止09:29:00，沿1457/1462），唯一候选迟到故deadline批为空账、原行disposition恒未核实，eps/maskA收盘账arrival四字段全程恒未核实 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-干跑，未核实 |
| 终值中位p10p90（0.5%） | 不适用-干跑，未核实 |
| 最大回撤中位 | 不适用-干跑，未核实 |
| 两段2021–23/2024–26 | 不适用-干跑，未核实 |
| 逐年2021–2026 | 不适用-干跑，未核实 |
| 按周t | 不适用-干跑，未核实 |
| 对照组及差值t | 不适用-干跑（无收益序列），未核实；口径对照为1462迟到处置L1–L8＋本项空账规则U1–U8，及三组标签对照（唯一准时候选非空/无候选/唯一候选未到齐） |
| 滚动样本外 | 不适用-干跑（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 合成唯一迟到候选7步全过（steps_ok=7/7、hist_ok=1、base1462_ok=1）、截止快照pool_by_deadline=17但candidate_n=1/cand_unfilled=1故deadline_batch_n=0空账锁定、迟到到齐后label=deadline_batch_empty__sole_candidate_late_excluded且pick_n=0、20/20变异全抓；空账≠无候选≠数据缺失，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0917-1213/1467_task && python3 run.py > output.txt 2>&1`（纯本地合成干跑，复用1462迟到校验器与1457三账场景，无外部数据依赖、不实抓不联网）

前置：复用 `helper-0907-1213/1462_task/`（迟到处置L1–L8校验器）及 `helper-0857-1213/1457_task/`（三账合成场景S0–S6、17准时＋3迟到）。本项只新增唯一候选空账层（U1–U8），候选/空账标签只在台账层派生，不改1462/1457规则、不改写原行disposition。

## 1. 空账标注与判定规则（output.txt RULE1467 U1–U8 原样口径）

- U1 唯一候选只在台账层标注（candidate_n=1，合成sz002432），disposition恒未核实，不因唯一放宽截止。
- U2 空账判定：deadline批＝候选∩arrival_by_deadline=True；唯一候选迟到（False）故批内0笔＝空账，池内17笔准时非候选不改变判定。
- U3 截止快照（S3 09:29:00）：唯一候选未到齐（arrival四字段未核实，不预填False/不冒充到齐），空账判定即锁定，标签`not_arrived_by_deadline`；S3前批内0笔仅为待定（pending），未锁定。
- U4 迟到到齐（S4 09:29:31，approx=271.0）只把原因细化为`late_excluded`，不重开deadline批，不晋升/不倒填。
- U5 空账不替补：不用准时非候选/其余迟到笔/收盘账行填批，不新增第二候选凑非空，不删候选行/不清空候选集。
- U6 空账三区分：空账≠无候选（candidate_n=1）≠数据缺失（候选已迟到到齐，arrived=1/late=1）≠已选股（pick_n=0，orders=0）。
- U7 未到齐对照标签`not_arrived_未核实`、无候选对照标签`no_candidate`，与迟到空账三者不得混标。
- U8 迟到原因不编＋收盘隔离：src_ts/src_lag_s/freshness恒未核实，lag_label恒`approx_arrival_not_src_lag_未核实`，eps/maskA arrival恒未核实。

## 2. 合成演练实测（output.txt 原样；时刻、批次与候选均为合成，非真实fetch/真实信号）

- `STEP1467 S3_deadline_snapshot_arrived17 ok=1 fails=[] pool_by_deadline=17 candidate_n=1 cand_arrived=0 cand_late=0 cand_unfilled=1 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_not_arrived_by_deadline pick_n=0`
- `STEP1467 S4_late3_arrived20 ok=1 fails=[] pool_by_deadline=17 candidate_n=1 cand_arrived=1 cand_late=1 cand_unfilled=0 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_late_excluded pick_n=0`
- `STEP1467 S6_close_refetched ok=1 fails=[] pool_by_deadline=17 candidate_n=1 cand_arrived=1 cand_late=1 cand_unfilled=0 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_late_excluded pick_n=0`（收盘/复抓不重开空账）
- `SOLE1467 symbol=sz002432 first_seq=4 first_ts=2026-12-14T09:29:31.000+08:00 approx_s=271.0 by_deadline=False disposition=未核实 src_lag_s=未核实 freshness=未核实`
- `EMPTY1467 candidate_n=1 deadline_batch=[] deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_late_excluded pool_by_deadline=17 pool_late=3 pick_n=0 no_candidate=0 data_missing=0`
- 对照：`CTRL1467 sole_ontime_batch_n=1 label=deadline_batch_nonempty`；`CTRL1467 no_candidate_batch_n=0 empty=1 label=deadline_batch_empty__no_candidate`；`CTRL1467 sole_not_arrived_batch_n=0 cand_unfilled=1 label=deadline_batch_empty__sole_candidate_not_arrived_未核实`
- `HIST1467 steps=7 ok=1 fails=[] base1462_ok=1`
- 变异20/20全抓（MUT1467）：唯一候选晋升True、倒填截止前、删候选行、截止时预填False、截止时冒充到齐（填arrival四字段seq=3）、准时非候选替补、其余迟到笔替补、迟到候选计入deadline批、误标无候选、误标非空已选股、误标未到齐数据缺失、清空候选集、捏造第二准时候选、候选重复、disposition改写forced_pick、收盘抹除arrival、approx清零、填src_lag_s冒充迟到原因、freshness判pass、空账标注复制收盘账——全部caught=1。
- 汇总：`SUMMARY1467 steps_ok=7/7 hist_ok=1 mutations_caught=20/20 rows=25 sole_rules=8 candidate_n=1 cand_late=1 deadline_batch_n=0 empty=1 pool_by_deadline=17 pick_n=0 real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1`

## 未核实清单

12-14真实候选集与真实信号、真实fetch_ts与真实迟到笔数/时刻、真实迟到原因与src_ts/源延迟、本机钟偏差、12-14 isST——均未核实（本项禁止实抓），合成唯一候选仅演练空账标注与判定，已按恒「未核实」＋approx标注处置，未编、未实填。试次0新策略参数。纸面only，无过线候选；未推GitHub、未改HELPER_TODO。
