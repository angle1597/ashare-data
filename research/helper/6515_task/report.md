# HELPER 6515 aucseries竞价过程快照可用性判定

机制：09:25虚拟匹配价/量路径决定竞价填充代理。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | aucseries字段齐全(date/code/time/price/matched_vol/unmatched_vol/unmatched_dir)可代理96项,预注册09:25前末快照口径单位节奏未核实,formal_pass=0（6515_task） |

可复跑：`python3 ~/workspace/6515_task/run.py`（exit=0），输出存同目录 output.txt。

```text
aucseries_202612 size 1190430 updated 2026-12-17T15:24:11Z date_max 2026-12-17 time_range 09:15:00..15:00:00
columns ['date', 'code', 'time', 'price', 'matched_vol', 'unmatched_vol', 'unmatched_dir']
prereg_proxy fill_proxy = last snapshot <=09:25:00 matched_vol = auction matched volume proxy
prereg_proxy price_proxy = last snapshot <=09:25:00 price = virtual match/open proxy
prereg_proxy imbalance = unmatched_vol x unmatched_dir at <=09:25:00 = residual buy/sell pressure
caveats: snapshot cadence/row counts unverified (no local parquet engine); time max 15:00:00 suggests rows beyond auction window exist, MUST filter time<=09:25:00; matched_vol unit (shares vs lots) unverified; formal auc_202612 still unverified (6510), proxy != formal match
verdict: aucseries字段齐全可代理96项填充/滑点,预注册口径=09:25前最后一快照price/matched_vol/unmatched,单位与节奏未核实
formal_pass=0
```
formal_pass=0。
