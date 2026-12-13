# 1825 w取证字段存在性核查：1820的20字段在1805/1810交付目录中0项落盘逐笔、仓库上游1800引擎中11项内存可定位未落盘+6项仅可派生+2项部分缺失+1项缺失须新增，sched_exit=entry+10定义已核实，只核查不实测、不报过线（2026-12-13）

## P2固定表（继承1820/1810；本项字段核查、无回测，相关格未核实/不适用并注明）

| 格 | 样本数（笔数/独立周数）与漏斗 | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（flat终值中位） | 终值中位p10p90 | 最大回撤中位（最差种子） | 两段2021-23/2024-26 | 逐年 | 周t | 对照组差t及对照组 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 00基线δ=0（继承1820） | 成交中位98笔；302周；seeds0–29；漏斗1431日→候选日736（池中位5）→gate817/1430→成交中位98笔 | 2021-01-04~2026-11-30，1431日 | 主板3446全宇宙；逐日真实isST剔除、原始价≥3、hist≥120、61日内无\|r\|>25%；退市覆盖未核实 | 信号t-1、t收盘买（T+1）；持10日收盘卖、顺延/替补、占用期不新开 | 2.9899/2.3442/1.4380 | **2.4260（1.1156/4.3814）**真实费+整手+滑点0.1%·1万 | -39.22%（-57.32%） | 1.4068/1.8167 | 0.9801/1.0427/1.2578/1.2364/1.3351/0.9780 | 1.983 | 1.157（p10 -0.309）；等权1.3631（回撤-30.80%） | N/A未跑（真OOS自2026-12-14纸面采集起，未核实） | 基线锚点，只描述不报过线 |
| δ=10（继承1820） | 30种子；成交中位96笔（留存0.9796）；独立周数N/A | 同上 | 同00；退市覆盖未核实 | 基线attempt整体后移10日、落空池顺延至下一候选日、去重；flat无整手 | N/A未跑/2.1508/N/A未跑 | **2.1508（p10/p90 N/A未核实，flat0.5%）** | N/A未跑 | N/A未跑 | N/A未跑 | N/A未跑 | N/A未跑；等权1.3631仅参照 | N/A未跑 | Jaccard0.9797，顺延均值=w均值4.00日 |
| 1825本项（字段核查） | N/A无回测、无新路径；核查对象20字段（A11+B4+C5） | 同上（若实测） | 同00（若实测） | N/A不改持仓期；sched_exit=entry+10已由1800代码核实 | N/A/N/A/N/A（无回测，不适用） | **N/A未跑/未核实** | N/A不适用 | N/A不适用 | N/A不适用 | N/A不适用 | N/A不适用 | N/A未跑 | 落盘逐笔0/20，缺失清单见下 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1857/1825 && python3 run.py > output.txt 2>&1`（checks 4 fails 0；输入为下方已核实定位证据转录于run.py，无引擎复跑）

来源（2026-12-13经PAT get-file拉取、status均200）：`research/HELPER_TODO.md`（1825/1820/1810/1805行）、`research/helper/1820_任务/`、`1805_任务/`、`1810_任务/`、`1800_任务/` 各目录清单与report.md/output.txt/run.py。1805/1810/1820目录各仅三文件（output.txt+report.md+run.py），1800目录同为三文件（run.py 39256B引擎、output.txt 20330B全聚合行）。全仓库其他路径未逐一核查，逐笔文件在其他路径是否存在**未核实**；1800引擎输入npz在本地`~/workspace/18w-work/`，仓库内是否存在未核实。

口径：只核查、不实测（不复跑引擎、不算P(w=0)/w分位）、不改持仓期、不扫阈值、不立规则、不报过线（292门槛：未跑横截面代码末位奇偶分半验证，本项无候选、不得称过线候选）。试次：本项无新引擎路径、无参数搜索，仅目录清单与代码定位；此前累计试次未核实。

## 定位结果（20字段逐项，明细见output.txt）

分类汇总：**落盘逐笔存在0/20**；1800代码内存可定位未落盘11项（seed、attempt_idx/date、entry_idx/date、sched_exit_idx、actual_exit_idx/date、code、trade_idx/date、is_candidate_day、pool_size+gate_pass、shifted_idx、snapped_idx）；仅可派生6项（tooth_idx、next_attempt_idx、is_last_tooth/censored、is_occupied、seed+delta+src_tooth_idx、matched_base_tooth_idx）；部分缺失2项（entry_defer_days+reason、exit_defer_days+reason：天数可派生、reason无逐笔记录）；缺失须新增记录1项（dedup/skipped_flag+reason）。

1805/1810交付目录内：只有逐δ聚合（PERDELTA行：终值中位/log均值/成交中位/Jaccard/roll_fwd_mean），20字段无一以逐笔形式存在；其run.py输入为1800 SHIFT聚合行转录，无逐笔结构。仓库逐笔文件：上游1800的output.txt同为聚合行（CELL/SHIFT/ANOVA等，无逐笔行，grep核实att_days/closed_detail无print落盘）；逐笔结构只存在于1800 run.py运行时内存——`att_days`（attempt绝对序号，L131/L526）、`closed_detail=(ent,t,hold,r)`（L120，仅已平仓）、`cands_fresh`（候选日/池，L73/L234）、平移段`rt/seen/roll_dist`（L614-616）。

## 缺失清单与关键核实点

1. **落盘逐笔文件整体缺失**：实测P(w=0)前须复跑1800引擎并新增dump（att_days/closed_detail/cands_fresh/平移逐齿），不能从现有交付文件提取；复跑依赖本地npz，仓库内数据文件未核实。
2. **须改代码新增记录**：dedup/skipped_flag+reason全项（seen去重静默、forced_one的busy跳过计数在平移段被丢弃、空池continue未计数）；entry/exit顺延reason逐笔（现仅blk/sub/nosub计数）。
3. **sched_exit定义已核实**：`exd=ent+10=entry+10`（1800 L103），非attempt+10。1820主口径w_sched=next-(attempt+10)与next-sched_exit在entry_defer>0时分叉，G2对账（均值4.00）须计入此差，不得换定义凑数。
4. **roll_fwd_mean=4.00分母口径**：全部attempt跨30种子pooled，含去重重复齿与rt=e0越界齿（roll_dist在`rt<e0`过滤前追加，L614-616），非逐seed中位；G3逐齿对账须按此分母。
5. **att_days与closed_detail对齐未核实**：att_days含nosub无entry的attempt，closed_detail仅已平仓（期末未平仓ent/hold未入表）；att_med=entries_med=98仅中位相等，逐seed对齐方式实测第一步须核。
6. **候选日736未在1800 output打印**，仅report漏斗转录；is_candidate_day含gate条件above[t-1]（L67/L73），pool_size口径（len(cands_fresh[t]) vs mask日计数中位4）待定。

## 结论与下一步

结论一句：1820的20字段在1805/1810交付目录与仓库上游1800文件中落盘逐笔为0/20，11项在1800引擎内存可定位（复跑加dump可得）、6项仅可派生、2项reason部分缺失、1项（dedup/skipped+reason）须新增记录，且sched_exit=entry+10已核实，只核查不实测、不报过线。

下一步：实测项复跑1800引擎时按1820的A/B/C清单加dump并补dedup/skipped与顺延reason记录，先核att_days↔closed_detail对齐与候选日736复现，过1820的G1–G5后再报P(w=0)/分位；不据此改持仓期、不扫δ挑档。
