# 142 — 00_index 增量核查（136–140）

| 样本数 | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段 | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 个目录 report.md + 00_index + HELPER_TODO | 2026-12-11 核查时点 | 不适用（非回测，仓库文件存在性核查） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 136–140 五目录 report.md 全部存在，00_index 未逐条列 helper 目录属其既定范围、但其 helper 总数行 131 已过期 |

可复跑命令：`python3 research/helper/142_index_increment/check.py`（需本地 PAT helper `~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py`；输出存同目录 output.txt，表内数字原样复制自该输出）

## 工单原文（核对时点）

`142. 00_index增量核查：136–140目录在仓库存在性与索引过期量核对，缺失标未核实不猜。`
（research/HELPER_TODO.md，status=200，sha=8a58f719cdd300ac86afde9a400a3f60727867b1，bytes_utf8=53047；并行任务打勾会继续改变该文件，此为核查快照）

## 136–140 存在性（get-file 各目录 report.md）

| 编号 | 路径 | status | 判定 | bytes_utf8 | sha | 目录名见于 00_index |
|---|---|---|---|---|---|---|
| 136 | research/helper/136_daily_update/report.md | 200 | 存在 | 2787 | c76d5637d20e7ebec3fae77d8f241bc511baf936 | False |
| 137 | research/helper/137_trigger_calendar/report.md | 200 | 存在 | 6316 | dc568d26152335289b4a725d68eaa2b289a7c68c | False |
| 138 | research/helper/138_downgrade_table/report.md | 200 | 存在 | 3750 | 72700309f4370a327f3f27c5ca7ba15ce8506e60 | False |
| 139 | research/helper/139_paper_day1_manual/report.md | 200 | 存在 | 6260 | 49c93b23b99028c3fb4ce720f685b937420ad452 | False |
| 140 | research/helper/140_summary3_draft/report.md | 200 | 存在 | 920 | f0710b74e10f458a28674cbad5e9de25925cc163 | False |

汇总（脚本原样）：`summary present=5/5 missing=0/5 unknown=0/5 dirname_mentioned_in_index=0/5`

## 索引过期量

- research/helper/00_index.md：status=200，sha=f6e8e97b349006859ce3e9e73b1588bb4958d741，bytes_utf8=3522。
- 其范围自述为 research/ 根目录文件，helper 编号目录「各编号目录即对应工单交付，不在此重复列」（脚本核对 index_scope_helper_not_listed=True）。故 136–140 目录名 0/5 出现在索引中是既定范围所致，不计为逐条缺失。
- 过期在总数行：索引写「research/helper/ 下共 131 个条目」（index_helper_count_line=131）。133 项打勾结论（HELPER_TODO 原文引用）已核 helper 总量现 142、索引 131 净增 11；此后 136–140 五目录又已存在（上表 5/5）而索引总数行仍为 131，未随之更新。
- 当前 helper 确切总量：未核实。本项只按工单查 5 个 report.md，未做 helper 全量列目录；并行任务亦在新增目录，不由 131+11+5 推算现值、不猜。
- 附带过期迹象（同为脚本实测）：索引 HELPER_TODO.md 字节行=45827，核查时点实际 bytes_utf8=53047。

## 边界

只新增 research/helper/142_index_increment/（report.md＋check.py＋output.txt）；未改 HELPER_TODO.md、未改 00_index.md 原文件、未跑新回测、无过线候选（非策略项）。
