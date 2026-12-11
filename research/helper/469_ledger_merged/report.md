# 469 合并模板定版：459正账＋455 COLD62事件层扩展（按464规则，判别以442为准）

## P2 固定表（历史背景沿用464/459/442，其源438；455为冷门单槽账；本项无新回测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周；纸面主判读EXACT满50笔成交（单仓计数）；455示例8行（2候选×2账×2信号日）、closed=0笔 |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08；纸面自预注册日后首个交易日起，两臂起点净值均=1.0000；455信号日2026-12-03与2026-12-08 |
| 宇宙与ST/退市口径 | 459/442：主板3446口径、PIT非ST（t-1判定）、前收≥3元、退市股保留面板；455沿424（经443/450转述）沪深主板含退市、逐日PIT isST剔除等，本项不重筛 |
| 入场与离场时点 | 459/442：t-1精确涨停（EXACT）/R≥9.5%（A95）、t-2无同定义涨停、rp60≤0.5，t开盘∈[0.96,0.97]×前收买入，en+1收盘卖；455：t+1开盘买、持10交易日、入场+10日收盘卖——持有期不同（464 H4） |
| 成本0.25%/0.5%/1%终值中位（历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423） |
| 最大回撤（中位，0.25%/0.5%/1%） | -0.2839/-0.3045/-0.3821 |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013 |
| 逐年 | 未核实（438/442未报逐年） |
| 按周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周） |
| 对照组（主板等权+同期随机）及差值t | 主板等权终值1.338、MDD -0.3055；同期随机对照终值/差值t未核实；455对照为B账10万八槽，A−B total/槽差泰慕士−0.0100pp、天禾+0.0096pp，t未核实 |
| 滚动样本外 | 无真滚动样本外；满50笔判读才是EXACT样本外判据；455收益证据未核实（0笔到期） |
| 判别标准（满50笔，442为准） | 维持：净均值（0.5%）≥+0.40%且周t≥1.00→扩至100笔复判；退役：净均值≤0.00%或周t≤0.00；其余延长至100笔，100笔仍未达维持线则退役；不沿用A95终值3.6591；455冷门行永不计入 |
| 结论一句 | 合并模板定版：逐笔67字段=459核心39（列序不变）+455扩展23+冲突保全5、周账13/判别20不变，455八行以COLD62事件层导入且count_for_judge恒0，442判别字段不由455填充，自测全过。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0737/469_ledger_merged && python3 run.py > output.txt 2>&1`（同时重写同目录三模板csv）

源文件（本地读）：`helper-0717/459_ledger_v2/`（三模板）、`helper-20261212-0707/455_cold_1slot_ledger/ledger_template.csv`（40字段8行）、`helper-0727/464_ledger_v2_align/`（report+alignment.csv）。下文数字由 run.py 输出原样复制，见同目录 output.txt。

## 合并模板（三表）

- `trades_merged_v3_template.csv`：67字段，含455八行导入示例。`FIELD_COUNT core459=39 weekly459=13 judge459=20 ledger455=40 ext23=23 ext_keep=5 merged_trades=67 schema=v3`；`TEST core_order PASS merged[:39]==trades_v2_39 weekly13_unchanged=1 judge20_unchanged=1`（464规则7：v2核心39列序不变、扩展升v3）。
- 扩展23列=464 alignment.csv中`relation=ext`的455字段原样保留（book/price_kind/槽结构/费用分项/闲置/拖累/fee_terms_verified等，run.py从alignment.csv现读、断言=23）。另5列为alignment冲突行merge_rule明示的保全列，非新造口径：`legacy_signal_date`（signal_date仅作legacy信号日扩展列，禁填lu_date）、`sell_notional_assumed`（假设卖出额标assumed，禁推导exit_price/gross_ret/closed，H9）、`nav_return_cash_pct/nav_return_econ_pct`（扩展列保留，禁填net_ret_*，H2）、`stock_return_pct`（交叉校验源，gross_ret只由真实双价重算）。`hands`按464 S4不合并（shares/100可推导）；455原`ledger_id/note`入`raw_source`，原`status`入`raw_status`。
- `weekly_merged_template.csv`（13字段）、`judge_snapshot_merged_template.csv`（20字段）：表头与459逐字相同、零冷门列——冷门行不进周账净值、不进判别表（464规则1/5）。

## 导入规则落地（464规则2-6）

`IMPORT455 rows=8 status={'candidate': 4, 'open': 4} proxy_to_signal_close=4 entry_date_blank=8 sell_assumed_kept=8 gross_blank=8`：`trade_id=COLD62_+455 ledger_id`、`arm`留空、`legacy_strategy=COLD62`、`ledger_layer=event`、`selected=0`、`schema_version=v3`；代理价4行迁`signal_close`且`entry_price`留空（H6）；`entry_date`8行全留空——455示例本为空，`price_kind`内嵌日期禁解析猜填（S6），`signal_id`随之留空、禁以signal_date冒充；B账`notional`最大12282.00>10000按COLD62整行豁免EXACT校验且豁免写入`raw_source`（`cold62_exempt_exact_checks=1`），EXACT行校验不放宽：`TEST exempt_marked PASS cold_notional_max=12282.00 gt_10000_exempt_with_mark=1 exact_checks_not_relaxed=1`。

## 自测（output.txt原样）

- **COLD62行count_for_judge恒0**：`TEST cold62_count0 PASS rows=8 count_for_judge_all_0=1 arm_blank=1 ledger_layer=event selected=0`。
- **双计防护**：`TEST double_count_guard PASS signal_groups=4x2books trade_id_unique=8 judge_n_with_8cold_plus_3exact=3 cold_contrib=0`——同信号A/B双行靠`book`扩展列区分、都保留，混入3笔合成EXACT单仓closed后判别计数仍=3，冷门贡献0（H5）。
- **442判别字段不由455填充**：`TEST judge_fields_not_from_455 PASS fields=net_ret_025,net_ret_05,net_ret_1,prev_close,open_ratio,rp60,is_st_tminus1,lu_def,seed,in_band,lu_date,signal_id all_blank_on_cold=1 synthetic_closed_gross_recomputed=0.087494 net_ret_05_still_blank=1`——合成455行即便nav/total/stock_return齐全且已closed，`gross_ret`只由真实双价重算、判别字段仍全空（H2/H8）。
- **状态映射**：`TEST status_map_455 PASS cases=6/6 filled_no_exit->open filled_exit->closed pending->candidate occupied->skipped_busy dedup->candidate+skip_reason unfilled->candidate+skip_reason raw_status_kept=1`——`filled`无exit_price禁默认closed，`dedup_skip`禁映射not_selected（464状态映射表）。
- **篡改拒绝**：`TEST tamper_reject PASS cases=5/5 count1/net_from_nav/arm_exact/fake_closed/unmarked_exempt all_rejected=1`。
- **判别对齐442**：`TEST judge_442 PASS branches=12/12 maintain=net>=+0.40%&t>=1.00 retire=net<=0|t<=0 count_basis=single_selected_closed_only cold62_count_for_judge=0`。
- `ALL_TESTS PASS merged_rows=8 paper_only=1 no_orders=1 no_repo_push=1`

## 未核实与边界

1. 455八行真实`entry_date`/实际离场日、费率条款（`fee_terms_verified=no`）、冲击参数k/ADV/f、12-08入场价均未核实（沿464规则8）；模板中相应字段留空，实账导入前逐项回源，禁猜填。
2. 本项只产合并模板与导入/校验函数，未改459/455两源账；合并视图为派生文件。
3. 试验计数：0新回测、0参数搜索；字段67（39+23+5）、导入8行、自测7组（判别12分支、状态6例、篡改5例）。
4. 未推仓库、未改HELPER_TODO、不动真钱、不下单；纸面研究，不构成投资建议。
