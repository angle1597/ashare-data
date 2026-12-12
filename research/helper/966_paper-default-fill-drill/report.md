# 966 961的12项首记前未决默认处置演练（逐项未定版时12-14首记双记/标未核实填法示例，只整理不代定版，纸面研究不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 961首记前未决12项（output.txt SRC966 pre_1214_ids=1,2,3,4,5,6,7,14,15,16,19,20 n=12；ITEMS966 total=12 fields_total=38）；trials=0（整理项，零回测零调参） |
| 区间 | 不适用（整理项）；锚：961首记目标2026-12-14，演练只给该日填法示例 |
| 宇宙/ST/退市口径 | 不适用（整理项）；锚：961第7项12-09~11 isST占位False、elig由2822跳至2898未核实 |
| 入场与离场时点 | 不适用（整理项）；锚：961第1/2/19项门A/B、成交假设、09:32与9:20/9:25/9:26/15:30时序冲突未定版 |
| 成本0.25%/0.5%/1%三列 | 不适用（整理项，未重算961锚数） |
| 最大回撤 | 不适用（整理项） |
| 两段（2021–23/2024–26） | 不适用（整理项） |
| 逐年 | 不适用（整理项） |
| 按周等权t | 不适用（整理项） |
| 对照组及差值t | 不适用（整理项） |
| 滚动样本外 | 不适用（整理项） |
| 结论一句 | 12项逐项未定版时12-14首记默认填法已演练齐全（38字段，标记集DRAFT/假设/双记/未核实/核对/留空/记录/隔离，output.txt CHECKS966六项全OK），核心动作只有双记、标未核实、RECON-隔离、ret留空、维持DRAFT，不代定版、不合并累计。 |

可复跑命令：`cd ~/workspace/helper966 && python3 run.py > output.txt 2>&1`（读../helper961/report.md提取12-14首记前条目与演练表交叉校验计数/字段覆盖/检查顺序覆盖，数字原样自output.txt）

## 逐项默认填法示例（示例值只示格式，非真实数据；未核实不填0）

| 961# | 未决项 | 字段名 | 示例值格式 | 标记 |
|---|---|---|---|---|
| 1 | 门A above[D] vs B above[D-1] | gate_A_above_D | provisional/true/false（收盘回填） | 双记 |
| 1 | 同上 | gate_B_above_Dminus1 | true/false（D-1已知） | 双记 |
| 1 | 同上 | gate_official | 未定版 | 未核实 |
| 1 | 同上 | count_merge | no（两口径不合并累计） | 双记 |
| 2 | 成交假设D+1开盘 vs D收盘 | entry_price_assumed_Dplus1_open | 价格或空 | 未核实 |
| 2 | 同上 | entry_price_engine_D_close | 价格 | 双记 |
| 2 | 同上 | entry_price_official | 未定版 | 未核实 |
| 2 | 同上 | ret_gross/ret_net | 空（未到期不填） | 留空 |
| 3 | 17行转正式/作废、B的12-04补记 | row_prefix | RECON-（对账行）/无前缀（首记新行） | 隔离 |
| 3 | 同上 | in_official_cum | no（17行不入正式累计） | 隔离 |
| 3 | 同上 | backfill_1204_B | 未定版（不补记） | 未核实 |
| 4 | eps_ttm过滤（875） | eps_ttm | 数值或未核实 | 未核实 |
| 4 | 同上 | eps_filter_applied | no（不作剔除依据） | 未核实 |
| 4 | 同上 | eps_source | 来源名或未核实 | 未核实 |
| 5 | free_slots_before/真实空槽 | free_slots_before | 整数或未核实 | 未核实 |
| 5 | 同上 | holdings_real_paper | 清单或未核实 | 未核实 |
| 5 | 同上 | engine_sim_slots | 30seeds模拟（单列不混记） | 隔离 |
| 6 | slot_id/pick_method/seed | slot_id | 对账编号（注明非正式槽位） | 未核实 |
| 6 | 同上 | pick_method | pool≤8全取（假设） | 假设 |
| 6 | 同上 | pick_seed | 整数或未记录 | 未核实 |
| 7 | isST占位False/elig虚增 | isST | False（占位）/true/false（实源） | 未核实 |
| 7 | 同上 | isST_source_date | 日期或占位 | 未核实 |
| 7 | 同上 | elig_note | 2822->2898虚增未核实 | 未核实 |
| 14 | 竞价工作流（956 B1） | auction_workflow_trigger | 时刻或未核实 | 未核实 |
| 14 | 同上 | auction_last_run | 结论或未读 | 未核实 |
| 14 | 同上 | auction_http_status | 200/403/429（403/429停记不重试） | 记录 |
| 15 | seed candidates.csv路径（956 A1） | seed_candidates_path | 实际路径或未确认 | 未核实 |
| 15 | 同上 | seed_path_confirmed_at | 确认时刻或空 | 未核实 |
| 15 | 同上 | candidate_source | 62目录为准（未确认前标注） | 未核实 |
| 16 | 120缓存止日/T-1（956 A2） | cache_end_date | 日期（须≥12-11） | 核对 |
| 16 | 同上 | Tminus1_date | 2026-12-11或实际值 | 核对 |
| 16 | 同上 | funnel_anomaly | 无/异常描述+原因（不改规则） | 未核实 |
| 19 | 时序冲突09:32 vs 9:20链路 | record_time | 实际记录时刻 | 双记 |
| 19 | 同上 | signal_known_at | 09:32provisional/收盘回填 | 双记 |
| 19 | 同上 | timeline_conflict_note | 冲突描述原文 | 记录 |
| 20 | rules_version DRAFT | rules_version | 913引擎口径_DRAFT未定版 | DRAFT |
| 20 | 同上 | rules_frozen | no | 未核实 |
| 20 | 同上 | version_change_note | 空（未定版期间不回改，另记新行） | 记录 |

## 首记日（12-14）检查顺序表（覆盖12项，output.txt order_covers12=OK）

| 顺序 | 时刻/阶段 | 覆盖961# | 动作 |
|---|---|---|---|
| 1 | 12-13晚/12-14开盘前 | 15,16,14 | 确认seed路径、缓存止日/T-1、竞价工作流触发与最近run；403/429停并记录不重试 |
| 2 | 09:20前 | 7,4,5,6 | 候选资格：isST占位标注、eps标未核实不剔除、空槽/槽位/seed标注 |
| 3 | 09:25-09:32 | 1,19,2 | 门A/B双记（A为provisional）、记录时刻与可知时刻双记、成交假设价双记 |
| 4 | 首记落表时 | 3,20 | RECON-隔离核对（17行不入正式累计）、rules_version维持DRAFT |
| 5 | 15:30后/收盘回填 | 1,19,2 | gate_A收盘回填、时序冲突注记、ret仍留空不编数 |

## 未核实与边界

- 本项只把961的12项首记前未决（编号1,2,3,4,5,6,7,14,15,16,19,20）演练为默认填法，不代定版、不改规则、不改HELPER_TODO.md；示例值全为格式示意，无真实首记数据，真实值12-14执行时填、未核实标未核实不填0。
- 任一项在首记前已定版/核实的，执行时以定版口径替换对应默认填法并另记版本注记，不回改本演练表；未定版项维持双记/隔离/留空，两口径计数不合并累计。
- 无过线候选；纸面研究，不下单、不动真钱；无令牌/密码/邮件/持仓。
