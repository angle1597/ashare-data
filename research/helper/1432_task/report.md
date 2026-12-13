# 1432 三账首日实填顺序冻结（信号日2026-12-11，实填日2026-12-14；纸面only，只冻结不计数）

## P2 固定表（冻结项，数字原样复制 output.txt；0新参数、0搜索、0新回测、0实填）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 冻结25行（eps 1只sz001234、maskA 4只、W4 20只）；成交0笔、不计数，不适用周数（冻结非回测） |
| 区间 | 信号日2026-12-11，实填日2026-12-14（未到，真实值0填，real_1214_filled=0） |
| 宇宙与ST/退市口径 | 沿1422三账名单（maskA 4只中仅sz001234 PIT epsTTM=0.4494>0入eps账）；12-14 isST未核实，占位不得断言非ST |
| 对照组及差值t | 不适用（顺序冻结，无收益序列），未核实 |
| 滚动样本外 | 不适用（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 入场与离场时点 | 只冻结回填顺序：W4竞价字段09:25后先填、eps收盘字段收盘后填；本项不入场、不离场 |
| 成本0.25%/0.5%/1%终值中位 | 不适用（冻结项无终值），未核实 |
| 终值中位p10p90（0.5%） | 不适用，未核实 |
| 最大回撤中位 | 不适用，未核实 |
| 两段2021–23/2024–26 | 不适用，未核实 |
| 逐年2021–2026 | 不适用，未核实 |
| 按周t | 不适用，未核实 |
| 结论一句 | S0–S8九步实填顺序与11条缺失/竞价源未就绪处置已冻结，合成校验两场景ok、15/15变异全抓，只冻结不计数、无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0807-1213/1432_task && python3 run.py > output.txt 2>&1`（纯合成符号值校验，无外部数据依赖）

## 1. 冻结顺序 S0–S8（output.txt STEP1432 行）

| 步 | 名称 | 账 | 字段 | 前置 |
|---|---|---|---|---|
| S0 | identity_freeze | eps+maskA+W4 | book,symbol,row_id | - |
| S1 | source_readiness | all | auction_ready,daily_ready,isST_ready,src_ts | S0 |
| S2 | w4_auction_raw | W4 | prev_close_1211,auction_price,open_price | S1 |
| S3 | w4_derived | W4 | open_ratio,in_band,disposition | S2 |
| S4 | maskA_close_raw | maskA | traded_1214,close_1214,isST_1214,sealed_LU_1214 | S1 |
| S5 | eps_entry_raw | eps | traded_1214,close_1214,isST_1214,sealed_LU_1214 | S1,S4 |
| S6 | eps_derived | eps | entry_eligible,entry_price_close,disposition | S5 |
| S7 | cross_book_validate | eps+maskA+W4 | counts,overlaps,leak_check | S3,S6 |
| S8 | snapshot_missing_list | all | snapshot_ts,missing_list,pending_list | S7 |

顺序理由：身份先于一切（防混记）；源就绪先于填值（未就绪标未核实而非填假值）；W4竞价时效最先（09:25后、开盘前决策窗），原始先于派生；maskA收盘原始先于eps同名字段以便S5/S7对账（sz001234两账原始值须一致）；eps入场价最后派生（traded且非封涨停且close齐才填）；三账校验后才快照，快照不计数、不算收益。

## 2. 缺失与竞价源未就绪处置（output.txt DISPOSE1432 共11条）

- 竞价源未就绪：W4的auction_price/open_ratio/in_band/disposition全填「未核实」、status=pending_source；禁止用close/盘中价/昨收替代，禁止记未落带/无交易——未就绪≠未落带，事后补源再按S2→S3重走，不回填假值。
- 竞价单只缺失：该行未核实、status=missing_symbol，不得记out_of_band；prev_close缺失则ratio/in_band未核实，原始竞价价可留。
- 日线源未就绪/traded或封涨停缺失/close缺失：eps的entry_eligible=未核实、entry_price留空，不得默认可入场、不得用open替代close。
- isST占位或未就绪：isST=未核实并带占位风险标记（12-09..11占位False先例），不得断言非ST。
- 身份增删：全账halt先校验；重复/覆盖：拒绝覆盖、保留首填登记conflict；错序回填：拒绝并回到前置步；maskA/eps同名原始不一致：S7 fail回查源，不得两账各填一值。

## 3. 合成校验实测（符号值SYNTH_*，非真实价格；output.txt 原样）

- 三账名单校验：`VALIDATE1432 case=books_real_1211 ok=1 fails=[]`；冻结顺序：`case=frozen_order ok=1 fails=[] seq=S0,S1,S2,S3,S4,S5,S6,S7,S8`。
- 全源就绪合成流：`SIM1432 case=synth_all_ready ok=1 fails=[] filled=81 w4_unverified_fields=0 counted=0`。
- 竞价源未就绪合成流：`SIM1432 case=synth_auction_not_ready ok=1 fails=[] filled=81 w4_unverified_fields=60 counted=0`（W4 20只×3字段标未核实，eps/maskA收盘段不受竞价源影响照常走S4–S6，快照带pending清单）。
- 变异15/15全抓（MUT1432）：错序4（S3先于S2、S6先于S5、跳S1、S8先于S7）、竞价未就绪假填、用close替代竞价、缺失记out_of_band、maskA名漏入eps、W4名漏入eps、maskA填入场价、覆盖close、入场价先于原始字段、校验前计数、三账名单漏入/重叠2。
- 汇总：`SUMMARY1432 steps=9 dispositions=11 rows=25 eps=1 maskA=4 W4=20 books_ok=1 order_ok=1 mutations_caught=15/15 freeze_only=1 counted=0`。

## 未核实清单

2026-12-14真实竞价/日线/isST源就绪状态、W4落带口径执行源、eps入场日traded/封涨停——均未核实（实填日未到），已按处置清单预置未核实分支，未编、未实填。试次0新参数。纸面only，无过线候选，未推GitHub、未改HELPER_TODO。
