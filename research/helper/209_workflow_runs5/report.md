# 209 工作流运行状态复核五

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | crawl-auction失败run 48721798911仍为最新运行（total_count=17，与204版一致），12-14前启用确认仍悬，无过线候选 |

可复跑命令：`python3 research/helper/209_workflow_runs5/check.py`

## 结果（源于 output.txt）
```
total_count=17 latest_run=48721798911 name=crawl-auction conclusion=failure event=workflow_dispatch new_runs_after_failure=0 formal_passing=none
```

## 结论
crawl-auction失败run 48721798911仍为最新运行（total_count=17，与204版一致），12-14前启用确认仍悬，无过线候选。

不重跑、不改工作流；12-14 09:25前须确认crawl-auction启用（启用状态未核实）。
