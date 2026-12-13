# 1487 12-14三账审计误报边界干跑

## P2 固定表（数字原样复制 output.txt）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：合成三账基线7条，合法场景14组+边界探针4组，无交易样本 |
| 区间 | 合成时点2026-12-14（干跑，未实抓） |
| 宇宙与ST/退市口径 | 不适用-干跑 |
| 入场与离场时点 | 不适用-干跑；合法迟到/空账/重放下审计误报 |
| 成本0.25%/0.5%/1% | 不适用-干跑 |
| 终值中位p10p90 | 不适用-干跑 |
| 最大回撤 | 不适用-干跑 |
| 两段2021–23/2024–26 | 不适用-干跑 |
| 逐年 | 不适用-干跑 |
| 按周等权t | 不适用-干跑 |
| 对照组及差值t | 对照为1482未变异合成基线：violations=[]、ok=1；差值t不适用 |
| 滚动样本外 | 不适用：无拟合 |
| 结论一句 | 合法场景14组误报0（legal_false_positive_scenarios=0）、边界探针4组全被标记（boundary_flagged=4，语义未核实）、real_fetch=0/pick_n=0/orders=0；只干跑不实抓、真实12-14三账日志未核实、无过线。 |

可复跑命令：`python3 run.py > output.txt 2>&1`（本目录，离线，合成数据）

试验计数：基线1组 + 合法场景14组 + 边界探针4组 = 19次审计判定；新参数0，审计规则未改。纸面only，不下单，不推仓库。

## 方法

复用 1482_run.py 的 `audit()/make()/baseline()` 逻辑原样（来源已在 run.py 注明，规则一字未改：seq自1连续/递增/无重复、ref合法存在非自指非同账前向、event_id与idem全局唯一、prev_hash链与hash可重算；1482变异检出13/13、基线误报0）。本项反向演练：构造合法场景逐个跑同一 `audit()`，violations非空即记误报，不改规则掩盖。

## 合法场景（output.txt 原样，14组全误报0）

| 场景 | 构造 | violations | 误报 |
|---|---|---|---|
| L01_late_append_new_seq_ref_old | pick4迟到追加、ref→pick1旧条目，paper3→pick4 | - | 0 |
| L02_empty_one_ledger | audit账0条 | - | 0 |
| L03_empty_all_ledgers | 三账全空 | - | 0 |
| L04_readonly_replay | 只读重放2次（7+7条）、状态不变 | - | 0 |
| L05_idempotent_retry_blocked | 同idem重试被拦截、不落账（paper仍2条） | - | 0 |
| L06_late_seq_continuous_cross_ref | audit3→pick1、paper3→audit1，seq连续跨账ref旧条目 | - | 0 |
| L07_late_marker_payload | pick4 payload带`late=1`标注、结构合法 | - | 0 |
| L08_first_entry_after_empty | audit空账后首条seq1、ref→paper2（迟到开账） | - | 0 |
| L09_dup_payload_distinct_event | 同payload、新event/idem（合法重复业务） | - | 0 |
| L10_correction_entry | 更正/冲销条目新event、ref→pick2 | - | 0 |
| L11_replay_marker_new_event | 重放以新event标记条目落audit、ref→paper2 | - | 0 |
| L12_standalone_ref_none | 迟到独立条目ref=None | - | 0 |
| L13_missing_ledger_key | audit账键缺失（等价空账） | - | 0 |
| L14_multi_retry_blocked | 3次幂等重试全拦截、不落账 | - | 0 |

## 误报边界登记（边界探针4组全被标记，未改规则）

以下场景仅在替代语义下合法，真实三账语义未核实；若真实系统采用该语义，现规则即误报，须先核实语义再决定是否加白名单/锚点，不在本项改规则：

| 探针 | 替代语义（未核实） | 被报violations |
|---|---|---|
| B01_reserved_seq_late_write | seq在事件时预留、迟到落盘，物理序1,3,2（hash链按物理序） | seq_out_of_order |
| B02_rotated_segment_seq101 | 账本轮转/归档段自seq101起、无外部锚点 | seq_gap,seq_start_not_1 |
| B03_retry_attempt_logged_same_idem | 重试尝试本身落账、同idem新event | duplicate_append_idem |
| B04_genesis_sentinel_seq0 | 空账带seq0 GENESIS哨兵条目 | seq_gap,seq_start_not_1 |

判读：按1482语义（seq追加时分配、重试不落账、无轮转/哨兵）核心合法场景误报0/14；B01–B04不是已证误报，而是语义未核实的边界——实抓前须确认真实三账的seq分配时点、轮转锚点、重试落账与哨兵约定，确认前对这4类报警只能标「未核实」不能直接判损坏。

## 局限

纯合成干跑，未实抓12-14真实三账日志，真实日志字段名/账名/seq与重试语义未核实；合法场景为构造枚举，不代表真实合法形态全覆盖（如跨账时钟字段、批量补录、时区标注行等未覆盖，标未核实）。
