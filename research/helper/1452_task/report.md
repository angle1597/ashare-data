# 1452 12-14三账fetch_ts字段并入预检（按1447冻结口径核三账空表fetch字段齐全性与标注一致性；只预检不实抓）

## P2 固定表（预检项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-预检：三账空表25行（eps=1 maskA=4 W4=20）、每行fetch字段13、并入规则8条；成交0笔、不计数 |
| 区间 | 不适用-预检：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成时刻仅校验格式与标注） |
| 宇宙与ST/退市口径 | 不适用-预检：沿1432三账名单25行；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-预检：不入场不离场；arrival口径只对W4竞价（名义09:25:00、截止09:29:00，沿1447），eps/maskA收盘账arrival四字段恒未核实 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-预检，未核实 |
| 终值中位p10p90（0.5%） | 不适用-预检，未核实 |
| 最大回撤中位 | 不适用-预检，未核实 |
| 两段2021–23/2024–26 | 不适用-预检，未核实 |
| 逐年2021–2026 | 不适用-预检，未核实 |
| 按周t | 不适用-预检，未核实 |
| 对照组及差值t | 不适用-预检（无收益序列），未核实；口径对照为三账并入后标注一致性 vs 1447冻结13字段 |
| 滚动样本外 | 不适用-预检（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 三账25行并入1447的13字段齐全（eps总字段23/maskA 20/W4 22）、空表与两合成场景校验ok、20/20变异全抓；src_ts/src_lag_s/freshness三账恒「未核实」、arrival只许W4，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0847-1213/1452_task && python3 run.py > output.txt 2>&1`（纯本地合成校验，无外部数据依赖、不实抓不联网）

前置：已读 `helper-0837-1213/1447_task/`（13字段+8规则）、`helper-0807-1213/1432_task/`（三账名单与各账原字段、S1 src_ts、S8 snapshot_ts）、`helper-0827-1213/1442_task/`（src_ts无源字段）。注：1427_task本地目录未找到（helper-0807/0817/0827-1213下无），三账空表规模与名单沿1432转述（25行：eps 1只sz001234、maskA 4只、W4 20只），1427原文件未直接核实，标未核实。

## 1. 并入规格（output.txt BOOK1452/RULE1452 原样口径）

- 每行字段总数：eps原10+13=23、maskA原7+13=20、W4原9+13=22。13字段中trade_date/code为映射核对（trade_date固定2026-12-14；三账身份为symbol如sh600127，code必须等于symbol后6位，不得另编），其余11为并入字段：fetch_start_ts、fetch_ts、fetch_seq、src_ts、src_lag_s、arrival_lag_approx_s、lag_label、first_arrival_fetch_ts、first_arrival_seq、arrival_by_deadline、freshness_verdict。
- M2空表初态：fetch三件套与arrival四字段=未核实；src_ts/src_lag_s/freshness_verdict恒字面量「未核实」；lag_label恒`approx_arrival_not_src_lag_未核实`——三账标注一致，不因账别改写。
- M3 fetch三件套同生同死：全未核实（未抓）或全实填（ISO8601毫秒+08:00、fetch_seq int≥1），半填即违规。
- M4 arrival四字段（approx/first_arrival_fetch_ts/first_arrival_seq/by_deadline）只对W4竞价有定义；eps/maskA是收盘账，恒未核实，填数值/bool即违规——不得把09:25/09:29竞价口径套到收盘抓取上。
- M5同一轮询同源多行共享同一fetch_seq与fetch_ts（1447每轮每源一次）；同seq对应两个fetch_ts即冲突。
- M6 snapshot_ts（1432 S8快照时刻）与fetch_ts是两个时刻，不得互填/多加字段冒充；1432 S1的src_ts并入后恒未核实。
- M7 sz001234同在eps/maskA：原始收盘值须一致（1432 S7）；fetch出处可同轮共享或分轮各记，seq不得冲突复用。
- M8 W4 pending时可记本轮fetch三件套，arrival四字段仍未核实，不得用fetch_ts冒充first_arrival。

## 2. 合成校验实测（output.txt 原样）

- `EMPTY1452 rows=25 eps=1 maskA=4 W4=20 ok=1 fails=[]`
- `SYNTH1452 case=w4_arrived_plus_close_fetched ok=1 fails=[] w4_approx=6.2 w4_by_deadline=True close_arrival=未核实 freshness=未核实`（W4一轮共享seq=1到齐、eps/maskA收盘一轮共享seq=2，arrival恒未核实、isST仍未核实）
- `SYNTH1452 case=w4_pending_polled_not_arrived ok=1 fails=[] fetch_recorded=1 arrival=未核实`
- 变异20/20全抓（MUT1452）：W4删fetch_ts、maskA删lag_label、多加snapshot_ts、code与symbol不一致、eps trade_date错、伪造src_ts、src_lag数值化、freshness判pass、lag_label改写、eps填approx、maskA填by_deadline、eps填first_arrival、fetch三件套半填、fetch_ts无时区、fetch_seq=0、同seq异ts、approx算错、arrival半填、maskA/eps原始不一致、W4少一行——全部caught=1。
- 汇总：`SUMMARY1452 empty_ok=1 synth_ok=1 pending_ok=1 mutations_caught=20/20 rows=25 fetch_fields=13 merge_rules=8 real_fetch=0 orders=0 counted=0 precheck_only=1`

## 未核实清单

1427原文件（本地未找到，规模/名单沿1432转述）、12-14真实fetch_ts与到齐分布、真实src_ts/源延迟、本机钟偏差、12-14 isST——均未核实（本项禁止实抓），已按恒「未核实」+approx标注预置处置，未编、未实填。试次0新策略参数。纸面only，无过线候选，未推仓库、未改HELPER_TODO。
