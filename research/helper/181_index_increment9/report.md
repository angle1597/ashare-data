# 181 00_index增量核查九：176–180目录存在性与索引过期量核对

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 176–180五目录report全存在5/5，00_index总数行131仍过期、确切总量未核实，无过线候选 |

可复跑命令：`python3 research/helper/181_index_increment9/check.py`（输出存同目录 output.txt）

用 PAT get-file 核176–180 report与00_index，只核存在性，不跑回测。00_index设计为根目录索引，helper目录不重复列。

## 结果（源于 output.txt）
```
research/helper/176_workflow_runs/report.md status=200 chars=1745 sha12=21aad258d1f7
research/helper/177_index_increment8/report.md status=200 chars=1846 sha12=0a0a98311763
research/helper/178_daily_20261212_update3/report.md status=200 chars=1146 sha12=bcfeb80c698d
research/helper/179_summary5_increment/report.md status=200 chars=1919 sha12=32a99ceb72a2
research/helper/180_trigger_calendar5/report.md status=200 chars=2813 sha12=cf46c927d2eb
00_index status=200 chars=2188 sha12=f6e8e97b3490 total_line_131=True
present_176_180=5/5 exact_helper_total=未核实 formal_passing=none backtest_run=no
```

## 结论
176–180五目录report全存在5/5，00_index总数行131仍过期、确切总量未核实，无过线候选。
