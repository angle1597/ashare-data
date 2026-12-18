# HELPER 6517 62账本接线落地清单

机制：62纸面逐日留痕。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 62账本16:40接线最小清单已列单写者日期守卫不回填失败留痕未改定时任务,formal_pass=0（6517_task） |

可复跑：`python3 ~/workspace/6517_task/run.py`（exit=0），输出存同目录 output.txt。

```text
ledger /home/hatch/workspace/5611_task/paper_ledger.csv rows 7 last 2026-12-16 columns ['日期', '信号日', '代码', '名称', '入场价', '是否涨停买不进', '状态', '计入纸面计数', '备注']
wiring script: workspace/6511_task dry-run logic -> append mode, single writer, date-level guard (reject any date already present, reject past/future, only today after decision time)
wiring trigger: trading-day 16:40 (after 16:30 crawl), skip non-trading days via daily-bar date presence, not weekday guess
wiring row: isST/amount gap unresolved -> HOLD blank candidate counted=0; resolved -> frozen 62 rule candidate row counted per spec; never backfill 2026-12-17/18 or any missed date
wiring idempotence: append-if-absent by date; rerun same day = no-op; old bytes exact prefix of new file (preflight ledger guard)
wiring failure trace: non-zero exit or missing daily bar -> write HOLD row if trading day confirmed else log line with reason, never silent skip
wiring not done here: no cron/workflow changed by this item (checklist only)
verdict: 62账本16:40接线最小清单已列(单写者/日期守卫/不回填/失败留痕)未改定时任务,formal_pass=0
formal_pass=0
```
formal_pass=0。
