# HELPER 6510 Release竞价文件实查

机制：09:25正式撮合量决定竞价填充与滑点成本。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | Release仅aucseries_202612更新至12-17正式撮合auc文件未核实96项先用过程快照代理,formal_pass=0（6510_task） |

可复跑：`python3 ~/workspace/6510_task/run.py`（exit=0），输出存同目录 output.txt。

```text
release auction assets_total 1000 (PAT API 2026-12-18, list may be capped at 1000)
non_bf_assets [('aucseries_202612.parquet', 1190430, '2026-12-17T15:24:11Z')]
auc_202612.parquet non-bf: NOT in asset list; bf_s*_auc_202612 shards dated 2026-12-10 only
interpretation: 09:30 main run publishes aucseries (09:25 process snapshots) daily; formal-match auc_202612 either not yet published by 16:30 backfill or hidden beyond 1000-asset cap - unverified which
item96 repoint: aucseries gives 09:25 virtual match price/volume path, usable for fill/slippage proxy; formal match file still unverified
verdict: Release仅aucseries_202612更新至12-17,auc_202612正式撮合文件未核实,96项可先用竞价过程快照代理
formal_pass=0
```
formal_pass=0。
