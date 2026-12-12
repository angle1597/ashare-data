# 1345 真纸面台账自动化规格（自2026-12-14起；eps两腿＋W4观察线；纸面only，不下单、不动真钱）

## P2 固定表（本项为规格/模板交付，无新回测；历史数字引1339/1340，不重跑）

| 项 | 值 |
|---|---|
| 样本数 | 真纸面样本自2026-12-14起逐日累积，当前0日/0笔；历史参照：1339 eps两腿2026台账228日，1340 W4事件93笔/组合49笔每seed（均为伪OOS回放，不计入真纸面） |
| 区间 | 真纸面2026-12-14起，无预设终点；净值基日建议2026-12-11收盘=1.0（待父级确认，未核实） |
| 宇宙与 ST/退市口径 | 主板3446只含退市、PIT isST剔除、信号日价≥3（1339/1340冻结口径）；逐日isST来源与占位状态必须入账，退市最后崩跌段完整性未核实 |
| 入场与离场时点 | eps冷门：门above[t-1]开、候选t-1、t收盘买、持10日收盘卖；恐慌：nDN[t-1]≥50时t收盘买、持10日收盘卖；W4：次日开盘比[0.960,0.970]开盘买、次日收盘卖；跌停/停牌顺延、封死涨停买不进 |
| 成本 0.25%/0.5%/1% 终值中位 | 本项无新终值，未核实；台账三档并行记账、0.5%为主档（历史：eps两腿2026新鲜1.0217/0.9941/0.9410，W4 2026 fresh 0.9956/0.8920/0.7154） |
| 终值中位 p10 p90（0.5%） | 真纸面为单路径、无种子分布，p10/p90不适用，未核实；历史中位见上行 |
| 最大回撤中位（0.5%） | 真纸面未开始，未核实；由daily净值日频MTM逐日滚动计算 |
| 两段 2021–23/2024–26（0.5%） | 不适用（真纸面2026-12-14起），未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实；真纸面按自然月/年切分净值因子 |
| 按周 t 中位（0.5%） | 未核实（样本0周）；规格：周收益t与vs主板等权周差t每周收盘后计算，W4判别用周t>2 |
| 对照组及差值 t | 主板等权逐日并行记账（ew_nav_close/ew_ret_day），差值t未核实（样本0） |
| 判别线 | W4（92项）：2026-12-14起新信号满50笔，净均值<0.005退役、≥0.01且周t>2维持观察；eps两腿判别/退役线1339未给出，未核实（见§6，须在看到真纸面数据前预注册） |
| 结论一句 | 三张空模板（daily 45字段/trades 37字段/signals 30字段）＋逐日触发/记账/判别规格已冻结成文，run.py校验字段完整性，2026-12-14起照此逐日追加即构成真OOS纸面台账，无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0557-1213/1345_paper-ledger-spec && python3 run.py > output.txt 2>&1`（只读校验三张模板表头/空行数/15条规则字段覆盖/report关键口径，不联网、不改模板；输出原样见同目录output.txt）

交付文件：`report.md`（本规格）、`run.py`、`output.txt`、`template_daily.csv`、`template_trades.csv`、`template_signals.csv`（均为空台账：仅表头、0数据行）。未推送仓库、未改HELPER_TODO。

## 1. 冻结规则（只继承1339/1340，不新增参数）

### 1.1 eps两腿（1216唯一继续纸面线）
- eps冷门腿：候选 = maskA & PIT epsTTM>0（财报pubDate≤信号日t-1的最新一期）；门above[t-1]开时，t收盘买入，8槽、持10个交易日收盘卖；封死涨停买不进，跌停/停牌顺延离场。
- 恐慌腿：nDN[t-1]≥50（t-1跌停家数）时t收盘买入，3槽、持10日收盘卖。
- 组合：两袖套各1/2起步，月度再平衡（先收盘调仓、月内漂移），再平衡成本tau*c（combine_k口径）；三档成本0.25%/0.5%/1%并行，0.5%主档。
- 定义缺口（1339未写明、未核实，执行时照引擎原样、不得自行重定义）：maskA构成、above门定义、恐慌腿选股池、月度再平衡的具体日历日、eps袖套名义本金与整手口径。开跑前须从helper981引擎代码抄录冻结并回填本节，抄录前相关字段照记、结论标未核实。

### 1.2 W4观察线
- 候选：前日涨停且涨停前一日无涨停（引擎`LU[en-1] & ~LU[en-2]`；任务文「前2日无涨停」字面口径未跑、未核实，不得混引）、rp60≤0.5、主板含退市、PIT非ST、信号日价≥3。
- 入场：次日开盘比（开盘/前收）落[0.960,0.970]时开盘买；单票、名义本金1万元、整手占比f（股价>100元时f=0）；次日收盘卖，跌停/停牌顺延。
- 收益记账：gross=离场价/入场价-1；net=gross-cost；组合贡献=f×net，净值乘(1+f×net)（引擎口径）。f=0笔占槽不成交是引擎行为，实盘应否跳过未核实——真纸面照引擎记、单独标注，不改规则。
- rp60精确定义1339/1340未写明，未核实，照引擎原样。

### 1.3 起算日口径
1339称真纸面自2026-12-12冻结日起算，1340/92项称只记2026-12-14起新信号。本规格按任务文统一自2026-12-14起逐日记账；2026-12-14之前任何信号/交易一律不入真纸面台账、不计判别计数。两线同日起算、同一套模板（trades.line区分eps_cold/panic/w4）。

## 2. 逐日作业流程（每个交易日必做，无信号也记一行）

| 时点 | 动作 | 落账 |
|---|---|---|
| t-1收盘后 | 算eps候选（maskA/epsTTM/pubDate）、门above[t-1]、nDN[t-1]、W4候选清单（前日涨停/前一日无涨停/rp60） | signals逐候选一行（漏斗每阶段pass/reject_reason）；daily预填触发字段 |
| t 09:25–09:30竞价后 | W4候选开盘比判定，落带[0.960,0.970]者为事件；单票选笔（见§4） | signals补open_price/open_ratio/pass_open_band/selected；trades建W4行（status=open） |
| t收盘 | eps冷门（门开且有空槽）/恐慌（nDN[t-1]≥50且有空槽）收盘买入建仓；到期持仓收盘卖出；W4昨日仓位收盘卖出 | trades补入场/离场价与收益；daily补占用/进出笔数 |
| t收盘后 | 三档净值MTM、等权净值、袖套权重、月度再平衡（如当日）、W4累计计数 | daily整行定稿；缺数据按§5处理，不得跳日 |
| 每周末 | 周收益、自身周t、vs等权周差t、回撤、占用均值 | 汇总写入周报（由daily/trades派生，不另设模板） |
| 每月末 | 月因子、触发天数、候选/事件/填充率、逐笔净均值/胜率 | 同上派生；再平衡tau与成本核对 |

非交易日不记行；交易日历以数据源为准并记data_source。漏记一日即台账断裂，须补记并在notes标明补记日期与原因（原始缺失事实保留）。

## 3. 模板字段字典

### 3.1 template_daily.csv（45字段，一行/交易日）
- 标识与数据质量：`date,is_trading_day,data_status,data_source,data_asof,isst_pit_status`。data_status枚举ok/missing/placeholder_st/stale；isst_pit_status枚举pit/placeholder/unknown。
- eps冷门：`eps_gate_above_tminus1`（0/1）、`eps_candidates_tminus1`（只数）、`eps_slots_occupied_eod`（0–8，日终占用，持有区间[入场日,离场日)）、`eps_entries_today,eps_exits_today`、`eps_sleeve_weight_open,eps_sleeve_nav_close,eps_sleeve_ret_day`。
- 恐慌：`panic_ndn_tminus1,panic_ndn_t,panic_entry_signal`（nDN[t-1]≥50记1）、`panic_trigger_t`（nDN[t]≥50记1，仅记录）、`panic_slots_occupied_eod`（0–3）、`panic_entries_today,panic_exits_today,panic_sleeve_weight_open,panic_sleeve_nav_close,panic_sleeve_ret_day`。
- 组合与对照：`combo_nav_close_cost025/050/100,combo_ret_day_cost050,ew_nav_close,ew_ret_day,rebalance_flag,rebalance_tau,rebalance_cost_cost050`。净值基日=1.0（见P2表）；ew为同基日主板等权。
- W4：`w4_candidates_today,w4_band_events_today,w4_signal_day`（带内事件≥1记1）、`w4_position_code_eod`（日终持仓代码，无仓留空）、`w4_nav_close_cost025/050/100,w4_ret_day_cost050,w4_cum_events_since_20261214,w4_cum_combo_trades_since_20261214`（两层累计计数，见§6）。
- 审计：`notes,correction_of`（更正行指向被更正date，见§5）。

### 3.2 template_trades.csv（37字段，一行/笔，含未选中事件的chosen_flag=0行）
- 标识：`trade_id`（建议`YYYYMMDD-line-code-序号`，全局唯一）、`line`（eps_cold/panic/w4）、`code,name,signal_date`。
- 入场：`entry_date,entry_timepoint`（close/open）、`entry_price,entry_ref_price`（W4为前收、eps/恐慌为信号日收盘，未核实口径照引擎）、`entry_ratio`（W4开盘比，其余留空）。
- 离场：`exit_due_date`（eps/恐慌=入场+10交易日，W4=入场次日）、`exit_date,exit_timepoint,exit_price,exit_reason`（hold_due/deferred_limit_down/deferred_suspension/f_zero_occupancy/open_at_period_end）、`deferred_days`。
- 仓位：`slot_id`（eps 1–8/恐慌1–3/W4恒1）、`sleeve_weight_at_entry,notional_capital,lots,shares,fill_fraction_f`。
- 收益：`gross_ret,cost_rate_primary`（0.005）、`net_ret_primary,net_ret_cost025,net_ret_cost100,contribution_primary`（W4=f×net_primary；eps/恐慌=袖套内槽位权重×net，权重口径未核实照引擎）。
- 状态与判别：`status`（open/closed/deferred）、`rng_seed,selection_rank,candidates_that_day,chosen_flag,counts_toward_discrimination`（0/1）、`discrimination_layer`（event/combo/both/none）、`source_snapshot,notes`。

### 3.3 template_signals.csv（30字段，一行/候选/日/线，漏斗全量）
- 通用：`signal_id,date,line,code,name,stage_reached`（最后通过阶段名）、`pass_universe,pass_pit_nonst,price_signal_day,pass_price_ge3,selected,reject_reason,source_snapshot,notes`。
- eps专用：`mask_a,eps_ttm,eps_pub_date,pass_eps_positive,gate_above_tminus1`。
- 恐慌专用：`ndn_tminus1,pass_panic_ndn_ge50`（恐慌选股池未核实，池内每只一行；池定义冻结前至少记被选行并标notes）。
- W4专用：`prev_limit_up,limit_up_two_days_ago,pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band`。
- 不适用字段留空（不填0冒充）；pass_*取0/1；reject_reason枚举not_universe/st_pit/price_lt3/no_mask_a/eps_nonpositive/gate_closed/ndn_lt50/lu_before/rp60_gt05/open_out_of_band/no_open_price/slot_full/not_selected/sealed_limit_up。

## 4. 选笔与可复现（开跑前冻结，事后不得改）
- eps冷门候选多于空槽、W4同日多事件时，历史回放靠30种子抽签；真纸面是单路径，必须在2026-12-14首个信号前预注册单一rng_seed（建议0，待父级确认，未核实）并写入每笔trades.rng_seed；selection_rank/candidates_that_day/chosen_flag全记，未选中事件同样入trades（chosen_flag=0）以便事件层判别与事后审计。
- 禁止事后换种子/换选笔规则挑好看路径；若规则确需变更，新规则自变更日起另起一段台账并标明，旧段保留。
- 恐慌腿历史为确定性单值，其选股/选笔细节未核实，冻结前照引擎、notes标明。

## 5. 数据缺失、更正与红线
- 缺数据日：daily行照记，data_status=missing/stale/placeholder_st，净值字段留空（不前填冒充），当日不产生新交易行；数据补齐后以correction_of指向原date追加更正行，原行不删不改。trades/signals更正同理（correction_of语义在notes写明被更正trade_id/signal_id）。
- isST占位（如2026-12-09..11占位False）期间的信号照记但isst_pit_status=placeholder，判读时单独标注，不得与PIT干净样本混引。
- 403/429：停止抓取并记录，不绕过、不重试风暴；无新数据不编造行内数字（留空+data_status标注）。
- 红线：纸面only，不下单、不动真钱；台账不记令牌/密码/邮件/真实持仓；数字不确定写未核实；只新增文件，不改历史台账行。

## 6. 判别线与汇报口径
### 6.1 W4（92项，已定）
- 计数：只数2026-12-14起新信号；事件层（全部带内事件）与组合层（单票选中笔）双记（daily两累计字段＋trades.discrimination_layer），因92项原文未写明按哪层计数，未核实——父级定口径前两层都报、不提前判。
- 判定：满50笔时看净均值（0.5%主档；同时报f加权均值与胜率，1340两口径并报）：<0.005退役；≥0.01且周t>2维持观察。灰区（0.005≤净均值<0.01，或≥0.01但周t≤2）原文未规定，未核实，默认继续观察、不宣称维持或退役，报父级定夺。
- 周t：W4组合净值周收益的t统计（47周历史参照t=-0.13）；样本周数随台账增长，判定只在满50笔时执行，中途只报进度（n/50、当前净均值），不因短期好看/难看提前下结论。
- 历史背景（不计入计数）：2026事件净均值-0.0049、组合每seed净均值中位-0.0043，均在退役线下；填充率0.0247，满50笔所需时长未核实，不外推。

### 6.2 eps两腿（判别线未定，未核实）
- 1339只定「真纸面自冻结日起算」，未给退役/过线数值线。本规格不发明判别线；逐周/逐月只报描述量：三档净值、回撤、自身周t、vs等权周差t、门开天数、候选日均、槽位占用、恐慌触发天数、两袖套各自净值。
- 建议（待父级在看到真纸面数据前预注册，未核实）：以固定观察窗（如满60个交易日或恐慌触发满N次）＋预设净值/周t门槛判定继续/退役；门槛一旦看到数据后再定即失去判别意义，须明示为事后口径。
- 历史背景：2026新鲜0.9941/切片1.0506、周t不显著、1%成本转负；真纸面跑赢等权或打平都不构成过线证据，过线标准以预注册判别线为准。

### 6.3 汇报纪律
只报过线候选给用户；未过线只写文件。每日台账追加后不逐日打扰；周报汇总进度与判别计数；W4满50笔或eps预注册观察窗到期时，出一份判别报告（两层计数、净均值、周t、回撤、三档成本）报父级。

## 7. 开跑前待冻结清单（2026-12-14首个信号前，全部未核实）
1. rng_seed单值（建议0）与选笔算法细节（照引擎抽签实现）。
2. maskA、above门、rp60、恐慌选股池的引擎定义抄录。
3. eps袖套名义本金、整手/槽位权重、再平衡日历日与tau计算。
4. 净值基日（建议2026-12-11收盘=1.0）与等权对照的成分/权重口径。
5. W4判别计数层（事件/组合）与灰区处置；eps两腿预注册判别线。
6. 每日数据源与快照命名（source_snapshot格式）、抓取时点与失败处置人。

## 未核实清单
maskA/above/rp60/恐慌选股池定义、eps本金与整手、再平衡日历、rng_seed、净值基日、W4计数层与灰区、eps判别线、竞价窄带可成交性、固定成本外滑点、财报pubDate盘前/盘后与重述、退市崩跌段完整性——均未核实，已在正文逐项标注，未编。试次：本项0新参数、0搜索、0回测，仅规格化1339/1340冻结规则。纸面only；未推送仓库、未改HELPER_TODO。
