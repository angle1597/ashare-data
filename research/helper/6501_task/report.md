# HELPER 6501 竞价快照积累进度实查

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定进度实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 96项真实09:25竞价快照0/20,12-14/16为15:36快照不计距满20差20,formal_pass=0（6501_task） |

可复跑：`python3 ~/workspace/6501_task/run.py`（exit=0），输出存同目录 output.txt。

```text
auction_2026-12-14.json date 2026-12-14 snapshot_time 15:36:00 rows_main_board 3191
auction_2026-12-16.json date 2026-12-16 snapshot_time 15:36:00 rows_main_board 3189
repo_listing research/data/auction: auction_2026-12-14/16 json+parquet only (PAT API 2026-12-18 09:0x), no 12-15/17/18 file
real_0925_snapshot_days 0 []
excluded_non_0925 [('2026-12-14', '15:36:00'), ('2026-12-16', '15:36:00')]
judge_threshold 20 remaining 20
verdict: 96项真实09:25快照0/20,12-14/16为15:36快照不计,距满20差20,成本实测不可判
formal_pass=0
```
formal_pass=0。
