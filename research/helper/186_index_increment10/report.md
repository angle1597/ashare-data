# 186 00_index增量核查十：181–185目录存在性核对

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 181–185五目录report全存在5/5（PAT API get-file均200），00_index总数行131仍过期、确切总量未核实，无过线候选 |

可复跑命令：`python3 research/helper/186_index_increment10/check.py`（输出存同目录 output.txt）

本轮用 PAT API 逐个 get-file 核对，非本地推断；00_index 设计不覆盖新目录，总量未全量枚举故标未核实。

## 结果（源于 output.txt）
```
dirs=181_index_increment9,182_daily_20261212_update4,183_summary5_increment2,184_trigger_calendar6,185_countdown_1213_1214 report_status=200,200,200,200,200 present=5/5 index_total_line=131 stale exact_total=未核实 formal_passing=none
```

## 结论
181–185五目录report全存在5/5（PAT API get-file均200），00_index总数行131仍过期、确切总量未核实，无过线候选。
