# 156 — 00_index 增量核查四（151–155）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 个目录 report.md + 00_index（非回测） | 2026-12-11 核查时点 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 151–155 五目录 report.md 全部存在（5/5），00_index 总数行 131 仍过期、当前确切总量未核实 |

可复跑命令：`python3 research/helper/156_index_increment4/run.py`（需本地 PAT helper `~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py`；输出存同目录 output.txt，表内数字原样复制自该输出）

## 方法

脚本用 PAT helper `get-file` 先拉仓库 `research/HELPER_TODO.md`（status=200，bytes_utf8=57975，sha=8f012ce6132a5f7e876191d4e45c3d61420a07e4），从第 151–155 项结论括号注记提取目录名：151_index_increment3、152_ledger_patch_preview、153_auction_day1_checklist、154_count_reconcile2、155_trigger_calendar2；再逐个拉 `research/helper/<目录>/report.md` 与 `research/helper/00_index.md`，只判存在性（status=200 且内容非空），缺失标未核实、不猜。403/429 停并记录（本轮未遇）。不跑新回测，不改 HELPER_TODO.md。

## 结果（脚本输出原样，见 output.txt）

| 编号 | 路径 | status | 判定 | bytes_utf8 | sha | 目录名见于 00_index |
|---|---|---|---|---|---|---|
| 151 | research/helper/151_index_increment3/report.md | 200 | 存在 | 3454 | 5edce0e8d3f0550d1acc0cfbfe05b9d0a7443656 | False |
| 152 | research/helper/152_ledger_patch_preview/report.md | 200 | 存在 | 9408 | ff5081723203af7e05d61ba1b360cf0b8a06ce27 | False |
| 153 | research/helper/153_auction_day1_checklist/report.md | 200 | 存在 | 10151 | 75d011d7e2e1bc25809eb92a7e0aa189fe0d1ace | False |
| 154 | research/helper/154_count_reconcile2/report.md | 200 | 存在 | 3261 | b2f59ca87ed4d087d3c658ac2f4605ef2e62ea93 | False |
| 155 | research/helper/155_trigger_calendar2/report.md | 200 | 存在 | 6630 | 545d44933de1bc87a894cdf43a6d4f4afeeea1e0 | False |

汇总：exist=5/5，missing_or_unverified=0/5，dirname_in_00_index_count=0/5。本项只判存在性，各 report 内容完整性未核实。

## 00_index 过期量

`research/helper/00_index.md` status=200，bytes_utf8=3522，sha=f6e8e97b349006859ce3e9e73b1588bb4958d741。总数行原文：「共 37 个根目录文件；research/helper/ 下共 131 个条目（目录+文件），各编号目录即对应工单交付，不在此重复列。」

151–155 五个目录名均不见于 00_index（0/5，与该索引「各编号目录不在此重复列」的自述口径一致，目录名缺席本身不算过期证据）；过期的是总数 131——142、147、151 三项已先后判定该行过期，本轮其仍为 131 未更新。当前确切总量未核实：get-file 只能读单文件、无目录列表口径，不推算、不编。过期量下界亦未核实（131 的计数时点与之后新增条目数无仓库列表证据）。

## 结论

151–155 五目录 report.md 全部存在（5/5），00_index 总数行 131 仍过期、当前确切总量未核实；无过线候选（非回测项）。
