# 151 — 00_index 增量核查三（146–150）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 个目录 report.md + 00_index（非回测） | 2026-12-11 核查时点 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 146–150 五目录 report.md 全部存在（5/5），00_index 总数行 131 仍过期、当前确切总量未核实 |

可复跑命令：`python3 research/helper/151_index_increment3/run.py`（需本地 PAT helper `~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py`；输出存同目录 output.txt，表内数字原样复制自该输出）

## 方法

目录名抄自本地 `~/workspace/goals/goal-4/hidden_files/helper-2347/HELPER_TODO.md` 第 146–150 项原文括号注记：146_auction_failure、147_index_increment2、148_summary_weekly_check、149_ledger_manual_align、150_daily_update2。用 PAT helper `get-file` 逐个拉 `research/helper/<目录>/report.md` 与 `research/helper/00_index.md`，只判存在性（status=200 且内容非空），缺失标未核实、不猜。不跑新回测，不改 HELPER_TODO.md。

## 结果（脚本输出原样，见 output.txt）

| 编号 | 路径 | status | 判定 | bytes_utf8 | sha | 目录名见于 00_index |
|---|---|---|---|---|---|---|
| 146 | research/helper/146_auction_failure/report.md | 200 | 存在 | 5306 | 0eb839226c681f4133d8ebce7a94da94f39b1896 | False |
| 147 | research/helper/147_index_increment2/report.md | 200 | 存在 | 3769 | a2d099bef9055d059b9ef2500c4ad372fd558b44 | False |
| 148 | research/helper/148_summary_weekly_check/report.md | 200 | 存在 | 5389 | 5a8ea3e960b36c89dd8d524a415837e8cc1c783f | False |
| 149 | research/helper/149_ledger_manual_align/report.md | 200 | 存在 | 3768 | e6fb09d371ad0748cb45b8b77d4de0c0f833f5ff | False |
| 150 | research/helper/150_daily_update2/report.md | 200 | 存在 | 457 | 81943419b23b41ddba77900cbdb24491d9430409 | False |

汇总：exist=5/5，missing_or_unverified=0/5，dirname_in_00_index_count=0/5。150 的 report.md 仅 457 字节，本项只判存在性，其内容完整性未核实。

## 00_index 过期量

`research/helper/00_index.md` status=200，bytes_utf8=3522，sha=f6e8e97b349006859ce3e9e73b1588bb4958d741。总数行原文：「共 37 个根目录文件；research/helper/ 下共 131 个条目（目录+文件），各编号目录即对应工单交付，不在此重复列。」

146–150 五个目录名均不见于 00_index（0/5，与该索引「各编号目录不在此重复列」的自述口径一致，目录名缺席本身不算过期证据）；过期的是总数 131——142、147 两项已先后判定该行过期，本轮其仍为 131 未更新。当前确切总量未核实：get-file 只能读单文件、无目录列表口径，不推算、不编。过期量下界亦未核实（131 的计数时点与之后新增条目数无仓库列表证据）。

## 结论

146–150 五目录 report.md 全部存在（5/5），00_index 总数行 131 仍过期、当前确切总量未核实；无过线候选（非回测项）。
