# 1482 12-14三账审计日志完整性干跑

## P2 固定表（数字原样复制 output.txt）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-干跑：合成三账（pick/paper/audit）共7条，基线1组+变异13组，无交易样本 |
| 区间 | 合成时点2026-12-14（干跑，未实抓） |
| 宇宙与ST/退市口径 | 不适用-干跑 |
| 入场与离场时点 | 不适用-干跑；审计seq/ref链与重复append |
| 成本0.25%/0.5%/1% | 不适用-干跑 |
| 终值中位p10p90 | 不适用-干跑 |
| 最大回撤 | 不适用-干跑 |
| 两段2021–23/2024–26 | 不适用-干跑 |
| 逐年 | 不适用-干跑 |
| 按周等权t | 不适用-干跑 |
| 对照组及差值t | 对照为未变异合成基线：violations=[]、false_positive=0；差值t不适用 |
| 滚动样本外 | 不适用：无拟合 |
| 结论一句 | 基线ok=1、变异检出13/13（detection_rate=1.000）、real_fetch=0/pick_n=0/orders=0；只干跑不实抓、真实12-14三账完整性未核实、无过线。 |

可复跑命令：`python3 run.py > output.txt 2>&1`（本目录，离线，合成数据）

试验计数：基线1组 + 变异13组 = 14次审计判定；新参数0。纸面only，不下单，不推仓库。

## 方法

合成三账 append-only 日志（pick 3条、paper 2条、audit 2条），每条含 `ledger/seq/event_id/idem/ref=[账,seq]/payload/prev_hash/hash`，hash 为核心字段 sha256 前16位。审计规则：seq 自1连续、严格递增、无重复；ref 账名合法、指向已存在条目、非自指、非同账前向；event_id 与 idem 全局唯一（查重复 append）；prev_hash 链与条目 hash 可重算。

## 变异检出（output.txt 原样）

| 变异 | 期望码 | 检出 |
|---|---|---|
| seq_gap（删 pick seq2） | seq_gap | 1（兼报 hash_chain_break,ref_dangling） |
| seq_dup | seq_dup | 1 |
| seq_out_of_order（倒序） | seq_out_of_order | 1（兼报 hash_chain_break） |
| seq_start_not_1 | seq_start_not_1 | 1（兼报 seq_gap） |
| ref_dangling（ref→pick99） | ref_dangling | 1 |
| ref_forward | ref_forward | 1 |
| ref_self | ref_self | 1 |
| ref_unknown_ledger | ref_unknown_ledger | 1 |
| duplicate_append_exact（尾部原样重append） | duplicate_append_event | 1（兼报 idem/hash/seq_dup） |
| duplicate_append_new_seq（同event/idem新seq） | duplicate_append_idem | 1 |
| duplicate_append_cross_ledger（同event跨账） | duplicate_append_event | 1 |
| hash_tamper（改payload不改hash） | hash_mismatch | 1 |
| hash_chain_break（prev_hash断裂） | hash_chain_break | 1 |

检出率 13/13=1.000，基线误报0。注意：部分变异兼报多码属预期（删条/倒序/原样重append必然连带断链），判读以期望码命中为准；同账前向/自指以 seq 比较检出，跨账 ref 只查存在性、不查时序（跨账时序口径未核实，真实三账若有时钟字段需另加规则）。

## 局限

纯合成干跑，未实抓12-14真实三账日志，真实日志字段名/账名/时序口径未核实；检出率仅对上述13类构造变异成立，不代表真实损坏形态全覆盖（如整账截断尾部、两账同时回滚需外部锚点 seq/hash 对账，本干跑未覆盖，标未核实）。
