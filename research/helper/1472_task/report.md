# 1472 12-14三账空账后迟到到齐处置干跑（deadline空账已判定后迟到唯一候选到齐的标注与不回填演练；只干跑不实抓）

## P2 固定表（干跑项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓；全部时刻/批次/候选为合成SYNTH）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：三账25行、唯一候选1笔（合成sz002432，迟到笔）、空账后规则8条、演练5阶段（P0–P4）＋台账3条（判定/标注/确认）＋对照3组；成交0笔、不计数 |
| 区间 | 不适用-干跑：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成判定/迟到时刻仅演练判定后标注与不回填） |
| 宇宙与ST/退市口径 | 不适用-干跑：沿1467唯一候选sz002432（W4 idx17迟到笔）；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-干跑：不入场不离场不选股（pick_n=0）；截止判定09:29:00锁定空账，迟到到齐09:29:31只append标注、不回填deadline批/截止快照，原行disposition恒未核实，eps/maskA收盘账arrival恒未核实 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-干跑，未核实 |
| 终值中位p10p90（0.5%） | 不适用-干跑，未核实 |
| 最大回撤中位 | 不适用-干跑，未核实 |
| 两段2021–23/2024–26 | 不适用-干跑，未核实 |
| 逐年2021–2026 | 不适用-干跑，未核实 |
| 按周t | 不适用-干跑，未核实 |
| 对照组及差值t | 不适用-干跑（无收益序列），未核实；口径对照为1467空账规则U1–U8＋本项判定后规则V1–V8，及三组对照（准时候选无空账判定/无候选无迟到标注/候选永未到齐无标注） |
| 滚动样本外 | 不适用-干跑（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 合成空账后迟到到齐5阶段全过（phases_ok=5/5、hist_ok=1、base1467_ok=1）、判定记录冻结不变（unchanged_after_late=1）且迟到只append标注（backfilled=0、deadline_batch_n=0、pick_n=0）、20/20变异全抓；判定后标注≠回填≠补选，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0927-1213/1472_task && python3 run.py > output.txt 2>&1`（纯本地合成干跑，复用1467空账校验器，无外部数据依赖、不实抓不联网）

前置：复用 `helper-0917-1213/1467_task/`（唯一候选空账判定U1–U8，内含1462迟到处置与1457三账场景）。与1467分工：1467判定截止时空账，本项只管判定之后——判定冻结、迟到只标注、不回填；不改1467规则、不改写原行disposition。

## 1. 空账后标注与不回填规则（output.txt RULE1472 V1–V8 原样口径）

- V1 判定冻结：S3（09:29:00）空账判定记录（seq=1，batch=[]，label=not_arrived_by_deadline）一经写入不可改写/删除/倒填，迟到到齐后逐字段不变。
- V2 只append标注：迟到到齐（S4 09:29:31，approx=271.0）只新增一条late_annotation（seq=2，ref=1），标注字段与原行arrival四字段逐字一致，by_deadline=False。
- V3 不回填批：标注后deadline_batch仍=[]、batch_n=0、empty=1；不把迟到候选补进批内，不拿准时非候选/其余迟到笔替补。
- V4 不回填快照：S3截止快照中候选arrival四字段恒未核实，不用迟到时刻回写快照冒充截止前到齐，不晋升by_deadline=True。
- V5 标签只细化不反转：pending→not_arrived_by_deadline→late_excluded单向；不改判nonempty/no_candidate/数据缺失，不退回pending。
- V6 标注不产生交易：迟到标注不产生pick/order（pick_n=0，orders=0），不改写disposition（恒未核实），不因唯一候选迟到到齐而补选。
- V7 收盘/复抓不重开：S5收盘与S6复抓只append确认（seq=3，label不变），不重开deadline批，重复迟到轮询不新增第二条标注（first_seq恒4）。
- V8 原因不编＋隔离：src_ts/src_lag_s/freshness恒未核实，lag_label恒approx_arrival_not_src_lag_未核实，eps/maskA arrival恒未核实，标注不复制到收盘账。

## 2. 合成演练实测（output.txt 原样；时刻、批次与候选均为合成，非真实fetch/真实信号）

- `STEP1472 P1_deadline_judged_empty ok=1 timeline_n=1 candidate_n=1 cand_arrived=0 cand_late=0 cand_unfilled=1 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_not_arrived_by_deadline pick_n=0`
- `STEP1472 P2_late_arrived_annotated ok=1 timeline_n=2 candidate_n=1 cand_arrived=1 cand_late=1 cand_unfilled=0 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_late_excluded pick_n=0`
- `STEP1472 P4_refetch_confirmed ok=1 timeline_n=3 candidate_n=1 cand_arrived=1 cand_late=1 cand_unfilled=0 deadline_batch_n=0 empty=1 label=deadline_batch_empty__sole_candidate_late_excluded pick_n=0`（收盘/复抓不重开）
- `JUDGE1472 seq=1 at=2026-12-14T09:29:00.000+08:00 locked=1 deadline_batch=[] label=deadline_batch_empty__sole_candidate_not_arrived_by_deadline unchanged_after_late=1`
- `ANNOT1472 seq=2 ref=1 symbol=sz002432 first_seq=4 first_ts=2026-12-14T09:29:31.000+08:00 approx_s=271.0 by_deadline=False label_after=deadline_batch_empty__sole_candidate_late_excluded backfilled=0 pick_n=0`
- `NOBACKFILL1472 snapshot_first_seq=未核实 snapshot_by_deadline=未核实 deadline_batch=[] deadline_batch_n=0 empty=1 pick_n=0 close_reopened=0 timeline_n=3`
- 对照：`CTRL1472 sole_ontime_batch_n=1 label=deadline_batch_nonempty empty_judgment=0`；`CTRL1472 no_candidate_batch_n=0 label=deadline_batch_empty__no_candidate late_annotation=0`；`CTRL1472 sole_never_arrived_batch_n=0 cand_unfilled=1 label=deadline_batch_empty__sole_candidate_not_arrived_未核实 late_annotation=0`
- `HIST1472 steps=7 phases=5 ok=1 fails=[] base1467_ok=1`
- 变异20/20全抓（MUT1472）：迟到回填deadline批、判定标签事后改写、删判定记录、判定解锁、标注排在判定前、标注seq重复追加、标注ref错误、backfilled置1、标注产生pick、标注时刻不一致、抹除标注、标签退回pending、收盘重开批、快照用迟到时刻回填、晋升by_deadline=True、disposition改写forced_pick、approx清零、填src_lag_s冒充原因、freshness判pass、标注复制收盘账——全部caught=1。
- 汇总：`SUMMARY1472 phases_ok=5/5 hist_ok=1 mutations_caught=20/20 rows=25 post_rules=8 timeline_n=3 judgment_locked=1 backfilled=0 candidate_n=1 cand_late=1 deadline_batch_n=0 empty=1 pick_n=0 real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1`

## 未核实清单

12-14真实候选集与真实信号、真实fetch_ts与真实迟到笔数/时刻、真实迟到原因与src_ts/源延迟、本机钟偏差、12-14 isST——均未核实（本项禁止实抓），合成判定/标注仅演练判定后处置，已按恒「未核实」＋approx标注处置，未编、未实填。试次0新策略参数。纸面only，无过线候选；未推GitHub、未改HELPER_TODO。
