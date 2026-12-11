| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25% | 成本 0.5% | 成本 1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用（非回测） | 不适用（非回测） | 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | crawl-auction 失败(run 48721798911)仍是最新一条，其后无新运行。 |

可复跑命令：`python3 check.py`（本地，需 PAT helper `gh_pat.py list-runs angle1597 ashare-data`；输出存同目录 `output.txt`）

# 176 工作流最新运行状态盘点

> 非回测：不重跑、不改工作流、不跑回测。数字原样复制自 `output.txt`（`check.py` 实跑输出）。

## 最新5条（output.txt 原样）

- `status=200`，`total_count=17`，`returned=5`
- run1 id=48721798911 name=crawl-auction event=workflow_dispatch status=completed conclusion=failure created_at=2026-12-11T05:35:21Z updated_at=2026-12-11T05:40:55Z
- run2 id=48708210159 name=fetch-daily event=schedule status=completed conclusion=success created_at=2026-12-11T03:45:47Z updated_at=2026-12-11T08:35:25Z
- run3 id=48666700417 name=realtime-akshare-test event=workflow_dispatch status=completed conclusion=failure created_at=2026-12-10T22:51:55Z updated_at=2026-12-10T22:53:24Z
- run4 id=48648414379 name=crawl-draft-test event=workflow_dispatch status=completed conclusion=success created_at=2026-12-10T21:10:55Z updated_at=2026-12-10T21:13:57Z
- run5 id=48624723278 name=backfill-ann event=workflow_dispatch status=completed conclusion=cancelled created_at=2026-12-10T19:09:17Z updated_at=2026-12-11T02:35:59Z

## 判断

- `target_run=48721798911 in_latest5=True`，`runs_newer_than_target=0`
- judgment=crawl-auction失败(run 48721798911)仍是最新一条，其后无新运行

即 2026-12-11 crawl-auction 失败后至今（本轮盘点时）无任何新工作流运行；次新一条为同日更早的 fetch-daily（success）。失败原因本项未查（不重跑、不改工作流），标未核实。无过线候选，不报用户选股。
