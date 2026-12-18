# HELPER 6506 竞价快照采集链路诊断

机制：09:25竞价填充与滑点决定成本假设；只诊断不改工作流。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | crawl-auction双跑可回溯09:25撮合15:36系另一采集器迟跑96项改指Release最小修复,formal_pass=0（6506_task） |

可复跑：`python3 ~/workspace/6506_task/run.py`（exit=0），输出存同目录 output.txt。

```text
auction_2026-12-14.json snapshot_time 15:36:00 test_mode False note volume_at_snapshot at 9:30 ~= auction matched volume + seconds of continuous trading; in test mode (after 9:30) it is intraday cumulative volume, NOT an auction snapshot.
auction_2026-12-16.json snapshot_time 15:36:00 test_mode False note volume_at_snapshot at 9:30 ~= auction matched volume + seconds of continuous trading; in test mode (after 9:30) it is intraday cumulative volume, NOT an auction snapshot.
repo .github/workflows/crawl-auction.yml (PAT API 2026-12-18): cron '30 1 * * 1-5' = Beijing 09:30 main run; cron '30 8 * * 1-5' = Beijing 16:30 backfill
repo crawl/auction.py: eltdx opening_match_history = 09:25 formal match fetched retrospectively, publishes Release 'auction' auc_YYYYMM.parquet + aucseries; updated_at 2026-12-17T15:24:11Z
diagnosis: 15:36 files are research/data/auction/auction_YYYY-MM-DD.json, a different collector stamping snapshot_time at collection moment; run/dispatch at 15:36 => volume is intraday cumulative, not auction (its own note says so). Producing script/workflow for that path: unverified in repo listing checked
fix_list_minimal: 1) point item96 judge to Release auc_202612.parquet 09:25 formal match (backfillable, no 09:25 attendance needed); 2) if keeping research collector, schedule 09:26-09:30 Beijing and reject snapshot_time>09:31 as non-auction; 3) stamp source+trigger event in json; 4) do not count 12-14/16 15:36 files
verdict: crawl-auction本身09:30/16:30双跑且可回溯09:25撮合,15:36系另一采集器迟跑打戳,96项改指Release auc文件最小修复,不改工作流
formal_pass=0
```
formal_pass=0。
