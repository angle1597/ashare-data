# 199 工作流运行状态复核三

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | crawl-auction失败run 48721798911仍为最新运行（total_count=17，与189版一致），12-14前启用确认仍悬，无过线候选 |

可复跑命令：`python3 research/helper/199_workflow_runs3/check.py`

## 结果（源于 output.txt）
```
total_count=17 latest_run=48721798911 crawl-auction workflow_dispatch completed/failure created=2026-12-11T05:35:21Z new_runs_since_189=0 formal_passing=none
```

PAT list-runs 最新 5 条：48721798911 crawl-auction failure、48708210159 fetch-daily success、48666700417 realtime-akshare-test failure、48648414379 crawl-draft-test success、48624723278 backfill-ann cancelled。不重跑、不改工作流。

## 结论
crawl-auction失败run 48721798911仍为最新运行（total_count=17，与189版一致），12-14前启用确认仍悬，无过线候选
