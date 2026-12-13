# 2142 熔断影子与半仓影子同表合并干跑：2135十六字段并入2129三十一字段，合并48字段，字段冲突机检全过，只干跑不改规则

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0（月检影子计数0、62逐笔0）；构造干跑13行（月检6+逐笔7），非市场数据；trials=0（不扫阈值、不换分半、不改判别线） |
| 区间 | 历史锚2021-01-04~2026-11-30（沿2129/2131）；构造行2026-12落点+2027-01模板+构造逐笔日期（非交易日历，未核实） |
| 宇宙/ST/退市 | 主板3446，逐日真实isST剔除、价≥3（沿2129/2135）；本项不取数，退市覆盖未核实 |
| 入场离场 | 不改变任何规则：月检定档/三影子权重沿2124/2129，熔断逐笔出场收盘后判定、action恒RECORD_ONLY沿2131/2135 |
| 成本0.25/0.5/1% | 不算新收益；构造逐笔net_ret为已扣0.5%口径的构造净值（沿2135） |
| 终值中位p10p90 | 不适用+原因：本项只验字段合并与冲突，不跑回测、不判收益 |
| 最大回撤 | 不适用+原因：同上（构造nav终值0.8061仅为恒等式验算） |
| 两段2021-23/2024-26 | 不适用+原因：无新回测分段；292分半门槛不变 |
| 逐年 | 不适用+原因：同上 |
| 按周t | 不适用+原因：不判收益显著性 |
| 对照组差值t | 对照为合并前两表字段口径互比，非收益对照组 |
| 滚动样本外 | 不适用；真OOS=2027-01月检起影子计数+2026-12-14起62纸面逐笔，均未核实、样本0 |
| 结论一句 | 合并表48字段（2129三十一+2135十六+新增判别row_kind一）构造干跑13行校验违规0、8类冲突负测试全捕获，checks 19/19，规则不改、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261214-0227/2142_任务 && python3 run.py > output.txt 2>&1`（自包含构造干跑，不联网、不下单）

## 前置字段表（2026-12-14 PAT拉取原文核实）

- 2135十六字段原文：`trade_seq,exit_date,net_ret,nav,peak_nav,consec_loss,dd_from_peak,trigger_k3,trigger_k4,trigger_k5,trigger_k6,trigger_dd10,trigger_dd15,trigger_dd20,first_trigger_any,action`；七线连亏k=3/4/5/6、累亏-10/-15/-20%（2131），触发只标注、永不自动改仓。
- 2129三十一字段原文：`check_month,check_date,ind_through,leg,sel126,sel252,f_act126,prev_state,state,w_full,w_half,w_nostop,counted,shadow_month_factor,nav_leg_full/half/nostop,nav_combo_full/half/nostop,episode_id,episode_shadow_factor,verdict,forgone_full,forgone_half,exec_executable,exec_filled,exec_slippage,half_lot_feasible,data_status,notes`（斜杠缩写展开3+3，共31）。
- 原文未列全、标未核实：`leg`枚举值（62/W4见原文，恐慌腿英文码未列，干跑占位`PANIC`，入账前须与2129生成器实际取值对齐）；2026-12落点三腿`f_act126`（2124只列sel126/sel252，干跑留None）；2027-01月检日期/指标（2129明示未核实，PENDING不预填）。

## 合并规格（run.py：month_row / trade_rows / validate）

- **48字段**：`row_kind`（新增判别，`MONTH_CHECK`/`TRADE_EXIT`）+2129三十一+2135十六，原文名逐字保留不改名。两表精确同名字段交集为空（机检），无需改名消歧。
- **共享4字段**：`row_kind,leg,data_status,notes`。逐笔行`leg`恒`62`（熔断只挂62腿，沿2135），`data_status/notes`为合并扩展（2135原文无此二字段，逐笔行复用记溯源）。
- **互斥填充**：月检行2135十六字段全None；逐笔行2129月检专属28字段全None——尤其`counted`逐笔行必须None（不填0/1，防污染影子计数）、`exec_*`/`episode_*`/`forgone_*`逐笔行None（防与2117执行层/停腿段结账双计）。
- **主键**：月检行`(check_month,leg)`、逐笔行`trade_seq`，靠`row_kind`分域，重复键校验器报错。
- **语义近名消歧**：`nav`（62逐笔熔断净值）vs `nav_leg_*/nav_combo_*`（月检三影子净值）前缀相近但互斥填充+row_kind判别，查询须先按row_kind过滤，禁止跨行型聚合nav列。
- **时点**：月检行月检时填指标/档位/三权重/counted、月末填影子因子/净值/段判读（沿2129，干跑月末字段全None）；逐笔行出场收盘后整行填（沿2135）。`first_trigger_any`首触发前None、触发后恒记首触发笔序（构造例第3笔起恒3）。

## 字段冲突清单与处置（验收核心）

| # | 冲突 | 处置 |
|---|---|---|
| 1 | 粒度/主键不同：月×腿 vs 逐笔序号，无共同键 | row_kind分域+各自复合键，校验器查重复 |
| 2 | 腿域不同：2129三腿 vs 2135仅62 | 逐笔行leg恒62，填W4/PANIC负测试捕获 |
| 3 | nav近名语义冲突 | 互斥填充+row_kind过滤，明示禁跨行型聚合 |
| 4 | counted计数语义只属月检影子 | 逐笔行强制None，填1负测试捕获 |
| 5 | exec_*/episode_*/forgone_*只属月检结账 | 逐笔行强制None，防双计 |
| 6 | PENDING月检行禁带数值 vs 逐笔触发字段 | PENDING行权重/指标None且熔断字段None，双重校验 |
| 7 | action恒RECORD_ONLY vs verdict/forgone判读 | 分属两行型互斥，action改STOP_LEG负测试捕获 |
| 8 | 2026-12落点不计数（counted=0） | 校验器强制，改1负测试捕获（沿2129） |

## 干跑验收（output.txt，构造例非市场数据）

- 月检6行：2026-12三腿STOP（62 RECOVER→STOP、W4/恐慌 STOP→STOP，sel沿2124原文0.9678/0.8752、0.7738/0.9483、0.8818/0.8780，权重0/0.5/1，counted=0）+2027-01三行PENDING模板（prev_state=STOP、counted=1、权重/指标None）。
- 逐笔7行：2135构造序列-5/-4/-6/-3/+8/-12/+2%，首触发第3笔（k3与dd10同触发，nav0.8573、dd-14.27%），k4第4笔，dd20第6笔，终nav0.8061恒等式复算一致，action全RECORD_ONLY——与2135干跑结论一致。
- 负测试8类全捕获：月检行填熔断字段、逐笔行填权重、逐笔行填counted、2026-12误计数、PENDING带权重、action非RECORD_ONLY、月检主键重复、熔断填错腿。
- checks 19/19 PASS。

## 结论

同表可合并、规则不生效：48字段一张表靠row_kind+互斥None+分域主键消冲突，月检与逐笔两条入账节奏互不污染。缺口：leg恐慌腿枚举码、落点f_act126、2027-01月检日期/指标、真实62逐笔记录均未核实，入账时实填对齐；本项不构成任何策略证据，不报过线。
