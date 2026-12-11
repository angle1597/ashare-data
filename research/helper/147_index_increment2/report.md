# 147 — 00_index 增量核查二（141–145）

| 样本数 | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段 | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 个目录 report.md + 00_index + HELPER_TODO | 2026-12-11 核查时点 | 不适用（非回测，仓库文件存在性核查；固定表不适用） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 141–145 五目录 report.md 全部存在，00_index 总数行 131 仍过期、当前确切总量未核实 |

可复跑命令：`python3 research/helper/147_index_increment2/check.py`（需本地 PAT helper `~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py`；输出存同目录 output.txt，表内数字原样复制自该输出）

## 工单原文（核对时点）

`147. 00_index增量核查二：141–145目录在仓库存在性与索引过期量核对，缺失标未核实不猜。`
（research/HELPER_TODO.md，status=200，sha=58dceb014f51d157f7d68e3eae24807d5a36a2f2，bytes_utf8=54756；并行任务打勾会继续改变该文件，此为核查快照）

142 项参照（脚本原样引用）：`142. 00_index增量核查：136–140目录在仓库存在性与索引过期量核对，缺失标未核实不猜。 ✅ 2026-12-11 23:31 136–140五目录report全存在5/5，00_index总数行131已过期、当前确切总量未核实（142_index_increment）。`

## 141–145 存在性（get-file 各目录 report.md）

| 编号 | 路径 | status | 判定 | bytes_utf8 | sha | 目录名见于 00_index |
|---|---|---|---|---|---|---|
| 141 | research/helper/141_summary3_final/report.md | 200 | 存在 | 1937 | a367bc84946ce7bddecdc6034a3d69fb2098de48 | False |
| 142 | research/helper/142_index_increment/report.md | 200 | 存在 | 3461 | 65786f784254cb3b3c5b691f26423de8bf90a294 | False |
| 143 | research/helper/143_dead_ends_appendix_fix/report.md | 200 | 存在 | 2153 | 70265b9997b9745f4042ca0639ed8a7669fe55ad | False |
| 144 | research/helper/144_workflow_check/report.md | 200 | 存在 | 5271 | 3ad7d4273dcac84946ff561a9cc6ad833ddfe25f | False |
| 145 | research/helper/145_weekly1_update/report.md | 200 | 存在 | 2462 | abec180cdf17ea9138939140ce7f4903af57b989 | False |

汇总（脚本原样）：`summary present=5/5 missing=0/5 unknown=0/5 dirname_mentioned_in_index=0/5`

## 索引过期量

- research/helper/00_index.md：status=200，sha=f6e8e97b349006859ce3e9e73b1588bb4958d741，bytes_utf8=3522（与 142 项核查时同一 sha，未更新）。
- 其范围自述为 research/ 根目录文件，helper 编号目录「各编号目录即对应工单交付，不在此重复列」（脚本核对 index_scope_helper_not_listed=True）。故 141–145 目录名 0/5 出现在索引中是既定范围所致，不计为逐条缺失。
- 过期在总数行：索引写「research/helper/ 下共 131 个条目」（index_helper_count_line=131）。142 项已核该行过期；此后 141–145 五目录又已存在（上表 5/5）而索引总数行仍为 131，未随之更新，过期量进一步扩大。
- 当前 helper 确切总量：未核实。本项只按工单查 5 个 report.md，未做 helper 全量列目录；并行任务亦在新增目录，不由旧数推算现值、不猜。
- 附带过期迹象（同为脚本实测）：索引 HELPER_TODO.md 字节行=45827，核查时点实际 bytes_utf8=54756。

## 边界

只新增 research/helper/147_index_increment2/（report.md＋check.py＋output.txt）；未改 HELPER_TODO.md、未改 00_index.md 原文件、未跑新回测、无过线候选（非策略项）。
