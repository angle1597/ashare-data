# 177 00_index增量核查八：171–175目录report.md存在性与00_index过期量核对，缺失标未核实不猜。

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 171–175五目录report全存在5/5，00_index覆盖0/5与其设计一致，总数行131仍过期、确切总量未核实，无过线候选 |

可复跑命令：`python3 research/helper/177_index_increment8/check.py`（输出存同目录 output.txt）

## 方法
用 PAT helper `get-file angle1597 ashare-data <path>` 拉取 171–175 各目录 report.md 与 research/helper/00_index.md，只核存在性/字符数/sha/索引提及计数，不跑回测，缺失标未核实，403/429 停并记录（本轮未遇）。

## 结果（源于 output.txt，数字原样复制）
```
research/helper/171_index_increment7/report.md status=200 chars=1340 sha12=9048bc15c7cd
research/helper/172_summary_daily_check/report.md status=200 chars=1086 sha12=f90ddf1c7179
research/helper/173_trigger_calendar4/report.md status=200 chars=1263 sha12=4c78200a26fa
research/helper/174_daily_20261212_update2/report.md status=200 chars=963 sha12=eca9e3f4117f
research/helper/175_summary5_draft/report.md status=200 chars=992 sha12=bbdc63091866
00_index status=200 chars=2188 sha12=f6e8e97b3490
00_index mentions=171_index_increment7:0,172_summary_daily_check:0,173_trigger_calendar4:0,174_daily_20261212_update2:0,175_summary5_draft:0
00_index coverage_171_175=0/5 total_line_131=True root_files_line_37=True
present_171_175=5/5 exact_helper_total=未核实 formal_passing=none backtest_run=no
```

## 过期量核对
- 00_index 设计范围为 research/ 根目录文件，helper 编号目录不重复列，故覆盖 0/5 与设计一致，非缺失。
- 索引末行「research/helper/ 下共 131 个条目」仍在（total_line_131=True），而 171–175 五目录已存在，该总数行过期；确切 helper 条目总量未核实（本轮未做目录全量列举，不猜）。
- 00_index chars=2188、sha12=f6e8e97b3490，本轮只读未改。

## 结论
171–175五目录report全存在5/5，00_index覆盖0/5与其设计一致，总数行131仍过期、确切总量未核实，无过线候选。
