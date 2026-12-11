# 191 00_index增量核查十一

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 186–190五目录report全存在5/5，00_index总数行131仍过期、确切总量未核实，无过线候选 |

可复跑命令：`python3 research/helper/191_index_increment11/check.py`（输出存同目录 output.txt；脚本读同目录快照/参数，仓库版需自备 HELPER_TODO 快照时见脚本注释）

## 结果（源于 output.txt）
```
range_186_190_report_exists=5/5 (PAT get-file status 200 each) index_total_line=131 index_covers_helper_dirs=0/5_by_design exact_helper_total=未核实 formal_passing=none
```

186–190 report.md 经 PAT API get-file 逐一核验均为 status 200（字节 925/755/779/837/806）。00_index.md 设计只列 research/ 根目录文件、helper 编号目录不重复列，故覆盖 0/5 与设计一致；其尾行「research/helper/ 下共 131 个条目」仍为旧数，确切总量未核实，不猜。

## 结论
186–190五目录report全存在5/5，00_index总数行131仍过期、确切总量未核实，无过线候选
