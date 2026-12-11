# 第152项：149台账-手册字段缺口补丁预览

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测，字段补丁预览） | 不适用 | 不适用 | 不适用（仅引用139时点09:20/09:25/09:26/15:30） | 不适用／不适用／不适用（冻结成本0.5%未改） | 未核实（不适用） | 未核实（不适用） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 13项缺口建议19列承接（+附带3列+auction_ratio 1列），open_ratio拆列消歧，全部待批准才生效、冻结阈值未改，无过线候选。 |

可复跑命令：`python3 research/helper/152_ledger_patch_preview/run.py`（输出原样存同目录 `output.txt`，下表数字与列定义均从该输出复制）

- 日期：2026-12-11。来源：PAT `get-file`（均 status 200）`research/helper/149_ledger_manual_align/report.md`、`research/helper/127_paper_ledger/report.md`、`research/helper/139_paper_day1_manual/report.md`；目录名经本地 `HELPER_TODO.md` 原文确认（127_paper_ledger / 139_paper_day1_manual / 149_ledger_manual_align）。
- 性质：**补丁预览，非回测，不跑新回测。** 不改冻结阈值、不改127/139/149原文件、不改台账模板与校验脚本；本预览**待批准才生效**，未批准前首日仍按149建议在 notes 固定格式补记。
- 脚本输出要点（原样）：`manual_gap_groups=13 proposed_new_columns_for_13=19 extra_partial_columns=3 open_ratio_split_new_columns=1`；`ledger_columns_before=20 ledger_columns_after_if_approved=43`；`original_files_changed=0; frozen_thresholds_changed=0; effective_only_if_approved=1`。

## 1. 手册13项无台账列字段：建议新增列定义

复合缺口（覆盖率/运行日志/exit/累计胜率）拆子列，故13组→19列；`closed_trade_count` 为累计胜率分母的必要子列。

| 149缺口 | 建议新增列 | 类型 | 必填 | 来源时点 | 口径/校验 |
|---|---|---|---|---|---|
| 1 signal_date（主键一半） | signal_date | date (YYYY-MM-DD) | 信号行必填；纯日汇总行留空 | 09:20前候选冻结（W4）/前一交易日15:30后生成（冷门） | 与 signal_code+discrimination_id 组成主键；不得用记录日 date 冒充 |
| 2 入选依据 | selection_basis | string（枚举前缀+自由文本） | 信号行必填 | 候选冻结时（09:20前/15:30后） | 记实际触发条件原文要点；枚举词表未核实，待批准时定版，不事后改写 |
| 3 昨收 prev_close | prev_close | decimal >0 | 竞价判定行必填 | 09:25快照随附（T-1收盘） | 竞价比率分母；缺失则比率留空标未核实，不用开盘价反推 |
| 4 竞价涨幅 | auction_change_pct | decimal（小数，如-0.035） | 有竞价价时必填 | 09:26判定前派生 | =auction_snapshot_0925/prev_close-1，脚本派生不手填；与 auction_ratio 互校 |
| 5 快照时点 | snapshot_time | timestamp (Asia/Shanghai) | 竞价行必填 | 09:25采集实际时刻 | 记实际抓取时刻非名义09:25；错过窗口据实记，不回填伪造 |
| 6 数据来源/工作流口径 | data_source | string（枚举） | 竞价行必填 | 09:25采集时 | 记工作流/文件口径原文；两条9:30工作流以哪条为准未核实，批准/确认前据实记实际来源，不择优改数 |
| 7 开盘代理标注 | is_open_proxy | bool 0/1 | 竞价/判定行必填，默认0 | 09:26判定及开盘后回填 | 1=开盘价代理、非真实9:25竞价；代理行不得计入96真实快照天数 |
| 8 覆盖率（应覆盖/实覆盖/缺失清单） | coverage_expected_count | int >=0 | 每日快照汇总行必填 | 09:25采集后 | 应覆盖候选数 |
| 8 覆盖率（应覆盖/实覆盖/缺失清单） | coverage_covered_count | int >=0 | 每日快照汇总行必填 | 09:25采集后 | 实覆盖数；校验 <=coverage_expected_count |
| 8 覆盖率（应覆盖/实覆盖/缺失清单） | coverage_missing_codes | string（代码清单，分号分隔） | 缺失>0时必填 | 09:25采集后 | 逐只列明；清单个数应=应覆盖-实覆盖 |
| 9 运行日志（输入路径/行数/报错数） | run_input_path | string | 每条记录器产出行必填 | 各记录器运行时 | 输入文件路径+信号日/快照时点；区分候选0只与没跑 |
| 9 运行日志（输入路径/行数/报错数） | run_input_rows | int >=0 | 每条记录器产出行必填 | 各记录器运行时 | 输入行数 |
| 9 运行日志（输入路径/行数/报错数） | run_error_count | int >=0 | 每条记录器产出行必填 | 各记录器运行时 | 报错数；>0 时失败详情入 notes/失败记录，不覆盖原记录 |
| 10 记录器 id（63/64/120） | recorder_id | enum {63,64,120} | 全部行必填 | 行生成时 | 标明产出记录器；94首日不接入，不填94 |
| 11 exit_date/exit_price | exit_date | date (YYYY-MM-DD) | 到期回填行必填；未到期留空 | 15:30后到期回填/次日收盘回填 | 实际离场日；未到期留空不填0 |
| 11 exit_date/exit_price | exit_price | decimal >0 | 到期回填行必填；未到期留空 | 同 exit_date | 实际离场价；与 fill_price+cost_assumption 复算 net_return_after_0p5pct |
| 12 在持到期日 | holding_due_date | date (YYYY-MM-DD) | 在持行必填 | 信号/入场登记时 | 计划到期日，与实际 exit_date 分列；提前/延迟离场差由此可见 |
| 13 累计胜率 | cumulative_win_rate | decimal [0,1] | 15:30汇总行必填（已平仓>0时）；否则留空 | 15:30后回填汇总 | 派生值不手填；无已平仓留空不填0 |
| 13 累计胜率 | closed_trade_count | int >=0 | 15:30汇总行必填 | 15:30后回填汇总 | 累计胜率分母（13项的必要子列，无此列胜率不可审计） |

## 2. 附带（149「部分承接」2项+fill_price口径，不在13项内，单独批准）

- `band_decision_0926`：enum {in_band,out_band,no_auction,proxy_only}，92判定行必填，09:26填；proxy_only 不得冒充真实竞价判定。
- `fill_price_basis`：enum {auction,open,close,other}，fill_price 非空时必填，成交登记时填；other 须在 notes 说明。
- `failure_link`：enum {candidate,auction_snapshot,expiry_backfill,none}，失败行必填、无失败填 none，失败发生时填；详情仍按139模板入 notes。

## 3. open_ratio 口径错位修正建议

- 127原文：`open_ratio`=开盘价/前收，92须落在 [0.96,0.97]。
- 139原文：09:26判定=竞价价/昨收落入96–97%带，开盘价只能作代理并标注、不得冒充9:25竞价价。
- 冲突：同列异义——分子（开盘价 vs 竞价价）与判定时点（开盘后 vs 09:26）均不一致，凭台账不可复算带判定（149结论）。
- 预览修正（拆列，不改带宽）：新增 `auction_ratio=auction_snapshot_0925/prev_close`（decimal，09:26脚本派生，竞价判定行必填）；`open_ratio` 保留127原义=开盘价/前收（开盘后回填，审计列）。竞价涨幅 `auction_change_pct=auction_ratio-1` 与之互校。
- **批准时必须二选一写明92判定分子**（此为口径决策、不是阈值改动，但会影响92计数，不得默认）：(i) 竞价价（139口径，推荐，09:26即可执行判定）；或 (ii) 开盘价（127字面，09:26仅预判、开盘后终判，且139措辞须另行修订）。未批准/未定前：双记两比率的原始分子，判定口径未定行标「未核实」，禁止事后择优取对自己有利的分子。

## 4. 冻结阈值未改（逐项对照127）

- 92：开盘带[0.96,0.97]、rp60≤0.5、持1日、扣0.5%、满50笔净均值<0.005退役/≥0.01且周t>2维持观察；两线之间动作原判别未规定，本预览不扩写。
- 94：仅剔总质押>30%一格、扣0.5%、双样本外回撤不劣且终值差≥0才列排雷候选；首日不接入。
- 96：真实9:25快照满20交易日一次性判定、5万/20万两档、不满足成本上调至实测95分位、平衡成本<1%降级；代理行不计真实快照天数。
- 99：62规则冻结纸面3个月、累计净收益≤0或候选枯竭日占比≥50%降级。

## 5. 生效与迁移（批准后才执行，本项不执行）

1. 只在原20列后追加新列，不改名、不删列、不重排；旧行新列留空，不回填伪造。
2. 台账模板、校验脚本（127 validate.py 表头保护会 FAIL 属预期）与139手册字段表须在批准后同步更新，并注明 schema 版本与生效日期；生效前记录不追溯改判。
3. 待批准时一并定版的未核实项：selection_basis 枚举词表、data_source 以哪条工作流为准、92判定分子二选一、附带3列是否一并批准。
4. 未批准前过渡办法沿用149：notes 固定格式补 `signal_date=; prev_close=; snapshot_time=; source=; proxy=0/1; exit_date=; exit_price=`，并写明比率分子。

## 结论一句

13项缺口建议19列承接（+附带3列+auction_ratio 1列，台账20→43列），open_ratio拆列消歧且92判定分子须批准时二选一，全部待批准才生效、冻结阈值与原文件未改，无过线候选。
