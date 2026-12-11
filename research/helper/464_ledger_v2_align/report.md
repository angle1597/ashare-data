# 464 记录器v2（459）与455单槽账字段对齐复核：冲突清单与合并规则（判别以442为准）

## P2 固定表（历史背景沿用459/442，其源438；455为冷门单槽账；本项无新回测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周；纸面主判读EXACT满50笔成交（单仓计数）；455示例8行（2候选×2账×2信号日）、closed=0笔 |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08；纸面自预注册日后首个交易日起，两臂起点净值均=1.0000；455信号日2026-12-03与2026-12-08 |
| 宇宙与ST/退市口径 | 459/442：主板3446口径、PIT非ST（t-1判定）、前收≥3元、退市股保留面板；455沿424（经443/450转述）沪深主板含退市、逐日PIT isST剔除等，本项不重筛 |
| 入场与离场时点 | 459/442：t-1精确涨停（EXACT）/R≥9.5%（A95）、t-2无同定义涨停、rp60≤0.5，t开盘∈[0.96,0.97]×前收买入，en+1收盘卖；455：t+1开盘买、持10交易日、入场+10日收盘卖——持有期不同（H4） |
| 成本0.25%/0.5%/1%终值中位（历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423） |
| 最大回撤（中位，0.25%/0.5%/1%） | -0.2839/-0.3045/-0.3821 |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013 |
| 逐年 | 未核实（438/442未报逐年） |
| 按周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周） |
| 对照组（主板等权+同期随机）及差值t | 主板等权终值1.338、MDD -0.3055；同期随机对照终值/差值t未核实；455对照为B账10万八槽，A−B total/槽差泰慕士−0.0100pp、天禾+0.0096pp，t未核实 |
| 滚动样本外 | 无真滚动样本外；满50笔判读才是EXACT样本外判据；455收益证据未核实（0笔到期） |
| 判别标准（满50笔，442为准） | 维持：净均值（0.5%）≥+0.40%且周t≥1.00→扩至100笔复判；退役：净均值≤0.00%或周t≤0.00；其余延长至100笔，100笔仍未达维持线则退役；不沿用A95终值3.6591；455冷门行永不计入 |
| 结论一句 | 两账不可直接合并：同名字段仅7个且其中3个口径冲突，硬冲突9、软冲突7；合并只能以459 v2为判别正账、455作COLD62事件层扩展导入，442判别字段（net_ret_05/周t/满50计数）一律不由455字段填充。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0727/464_ledger_v2_align && python3 run.py > output.txt 2>&1`（同时重写同目录`alignment.csv`）

源文件（本地读）：`helper-0717/459_ledger_v2/`（report/output/三模板）、`helper-20261212-0707/455_cold_1slot_ledger/`（report/output/ledger_template.csv）、`helper-0647/442_exact_prereg/`（判据）。下文对齐数字由 run.py 输出原样复制，见同目录 output.txt。

## 字段对齐总账（output.txt原样）

- `FIELD_COUNT trades_v2_459=39 weekly_v2_459=13 judge_v2_459=20 ledger_455=40`
- `EXACT_NAME_MATCH n=7 fields=code,entry_date,entry_price,exit_price,name,shares,status`——同名7个中仅`code/name/exit_price/shares`为同名同义（exact=4），`status/entry_date/entry_price`同名但口径冲突。
- `RELATION_455 exact=4 semantic=5 conflict=8 ext_only_in_455=23 total=40`：455的40字段中，4个可直合并、5个异名近义（`exit_date_plan→planned_exit_date、hands→shares、buy_notional→notional、stock_return_pct→gross_ret、note→skip_reason`）、8个冲突、23个459无对应须走扩展列。
- `ONLY_459 n=26`：459逐笔39字段中26个在455无对应，含判别关键的`arm/prev_close/open_ratio/rp60/is_st_tminus1/lu_def/seed/selected/net_ret_025/net_ret_05/net_ret_1/ledger_layer/count_for_judge`；455亦无周账（13）与判别表（20）对应物。
- 逐字段映射、关系与合并规则全表见`alignment.csv`（66行=455的40字段+459独有26字段，run.py生成并断言全覆盖、无遗漏无重复）。

## 冲突清单（硬9＋软7，output.txt原样）

硬冲突（不解决则合并会污染判别或虚构数据）：

- H1 status枚举不交叠，filled的open/closed歧义直接决定count_for_judge
- H2 成本/收益口径:459平档0.25/0.5/1%(442主判0.5%) vs 455显性费用(最低5元)+冲击预留+闲置稀释的槽净值,不可互换填充
- H3 资本结构:459固定1万单仓notional<=10000校验 vs 455 B账10万八槽单槽12500,导入B行触发459校验失败
- H4 时点语义:459涨停t-1->入场t->en+1卖 vs 455信号t->入场t+1->+10日卖,同名字段持有期不同
- H5 身份/计数:455同信号A/B双行+无arm/ledger_layer/count_for_judge,直接并入会双计且可能污染442满50计数
- H6 代理价:455 entry_price可为信号收盘代理且entry_date示例留空,459 entry_price须真实开盘、entry_date为合并键
- H7 选择语义:459 selected/seed随机抽选+not_selected vs 455 occupied/dedup占用去重(优先级dedup>occupied),无对应枚举
- H8 判别关键字段缺失:455无prev_close/open_ratio/rp60/is_st_tminus1/lu_def/seed/net_ret_05及周账/判别表,442判读无法由455账单独完成
- H9 假设卖出额:sell_notional=buy_notional假设与exit_price留空并存,误用会虚构gross_ret/closed

软冲突（可经映射/换算/补字段解决）：

- S1 单位:455 *_pct为百分数值(80.92),459收益为小数(0.0085量级),合并须换算并标注
- S2 命名:exit_date_plan/planned_exit_date、buy_notional/notional、ledger_id/trade_id异名近义,改名须留映射表
- S3 实际离场日缺失:455只有计划日,459 exit_date与planned_exit_date并存,顺延天数无法结构化对齐
- S4 hands可由shares/100推导,冗余列不合并
- S5 出处字段:455无schema_version/raw_status/raw_source,导入时补齐
- S6 price_kind字符串内嵌日期(entry_open_2026-12-04)与entry_date留空并存,解析须回源核实禁猜
- S7 note自由文本承载sell_assumed/顺延/去重原因,结构化程度低于459 skip_reason+raw_status

`CONFLICTS hard=9 soft=7 total=16`

## 状态映射（455→459，output.txt原样）

`STATUS_MAP n=5`：`filled→open或closed（须看exit_price/实际离场日，455示例exit_price全空→open，禁默认closed）`；`pending_entry→candidate`；`occupied_skip→skipped_busy`；`dedup_skip→candidate+skip_reason=dedup_skip`（禁映射not_selected，not_selected专指随机抽选未中）；`unfilled_lot→candidate+skip_reason=unfilled_lot`。原状态一律保留`raw_status`。

## 合并规则（定版建议，本项不实际合并、不改两源账）

1. **正账唯一**：判别正账=459 trades_v2（39）+weekly_v2（13）+judge_v2（20），判别以442为准：`JUDGE_442 maintain=net_mean_05>=+0.40%&weekly_t>=1.00 retire=net<=0|t<=0 count_basis=single_selected_closed_only cold62_count_for_judge=0`。
2. **455导入身份**：`MERGE canonical=459_trades_v2_judge_ledger 455_import=legacy_strategy=COLD62,arm=blank,ledger_layer=event,count_for_judge=0 ext_cols_require_schema_v3 no_net_ret_fill_from_nav_or_total`——即冷门行`arm`留空、`legacy_strategy=COLD62`、`ledger_layer=event`（459 map_legacy既定）、`count_for_judge`恒0；A/B双行都保留但靠`book`扩展列区分，永不双计、永不进满50。
3. **键**：`trade_id=COLD62_+455 ledger_id`，原id入`raw_source`；`signal_id`在真实`entry_date`核实前留空，禁以`signal_date`冒充；`code`带sh/sz前缀直合并，`name`永不作键。
4. **价格**：代理价（`price_kind=signal_close_proxy_pending_entry`）迁入`signal_close`，`entry_price/prev_close`留空；`sell_notional`假设额导入时置空或标`sell_assumed`，禁推导`exit_price/gross_ret/status=closed`；真实入场/离场价到手后`gross_ret`由价格全精度重算，`stock_return_pct`除以100仅作交叉校验。
5. **成本双口径并列**：455费用分项/闲置/拖累23个扩展字段原样保留为扩展列，`net_ret_025/05/1`对冷门行留空，禁由`nav_return_cash/econ_pct、total_per_slot/notional_pct`换算填充（H2）；442净均值只取EXACT单仓selected closed行的平档0.5%口径。
6. **校验豁免须标注**：B账行`notional`可达12282.00（455示例）>459上限10000、冷门行无开盘带/rp60——导入校验按`legacy_strategy=COLD62`整行豁免459的EXACT校验（开盘带/rp60/前收/ST/整手上限），但豁免本身写入`raw_source`，禁静默放宽EXACT行校验。
7. **升版**：23个扩展列并入须升`schema_version=v3`并保留v2核心39列序不变（沿459 C01先例：新增一律走扩展+升版）；455原账文件不改，合并视图为派生文件。
8. **未核实项**：455示例行真实`entry_date`/实际离场日、费率条款（`fee_terms_verified=no`）、冲击参数k/ADV/f、12-08入场价均未核实，合并前逐项回源，禁猜填。

## 交付与边界

- `alignment.csv`：66行逐字段对齐表（455字段→459字段、关系、合并规则；459独有26字段单列）。
- `run.py`：只读两源模板表头、断言字段数39/13/20/40与映射全覆盖、生成alignment.csv；`output.txt`：校验输出，`ALL_TESTS PASS alignment_csv_rows=40+26=66 paper_only=1 no_orders=1 no_repo_push=1`。
- 试验计数：本项0新回测、0参数搜索；字段对齐40+26、冲突16（硬9软7）、状态映射5。
- 未推仓库、未改HELPER_TODO、不动真钱、不下单；纸面研究，不构成投资建议。
