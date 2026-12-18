# HELPER 6516 W4判别50笔时限判定

机制：首板低开次日反包晚段衰减须及时判别。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | W4判别50笔按0.387笔/日需约129交易日自isST解封起算最早约2027年中不降门槛,formal_pass=0（6516_task） |

可复跑：`python3 ~/workspace/6516_task/run.py`（exit=0），输出存同目录 output.txt。

```text
band_rate 0.3867/day (6512: 87 band / 225 entry days, 2026 isST-complete) days_to_50 129.3 trading days
monthly band 2026-01..12: 1,2,6,10,2,9,19,14,2,3,16,3 (6512) - rate is clustered, 129d is mean-rate estimate only
if_isST_resolved 2026-12-21 +130 weekdays -> 2027-06-21 (holidays unverified, actual later)
if_isST_resolved 2027-01-04 +130 weekdays -> 2027-07-05 (holidays unverified, actual later)
if_isST_resolved 2027-04-01 +130 weekdays -> 2027-09-30 (holidays unverified, actual later)
judge: do NOT lower 50 threshold - at 0.387/day even 30 needs ~78 trading days and widens CI on a decayed/failed-split-half line (W4 observation only); keep 50, judge when reached, no parameter change
verdict: W4判别50笔按0.387笔/日需约129交易日且自isST解封起算不降门槛,formal_pass=0
formal_pass=0
```
formal_pass=0。
