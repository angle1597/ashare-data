# HELPER 6508 548/632纸面下一触发窗日历

机制：公告催化重定价须在披露窗前备好账本；未到窗只报日历不跑收益。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 548下一窗2027-04-01距104天632/62待isST解封三候选HOLD 0/30,formal_pass=0（6508_task） |

可复跑：`python3 ~/workspace/6508_task/run.py`（exit=0），输出存同目录 output.txt。

```text
today 2026-12-18
548: trigger=季报epsTTM负转正披露x低位冷票; fin_bs latest pubDate 2026-11-02, no fresher source (6496); 58.48% disclosures in April; next judge window 2027-04-01, days_away 104 paper 0/30 HOLD until fresh disclosures
632: trigger=中标后31-365日内增持计划x低位冷票; blocked by isST gap 22336 rows fail-closed (6498), no verifiable PIT backfill; earliest judge = first trading day after isST gap resolved, date unverified; paper 0/30
62: trigger=burst-day cold-stock; same isST gap HOLD 0/30, slippage kill median one-sided >0.15%
verdict: 548下一窗2027-04-01距104天,632/62待isST缺口解封日期未核实,三候选纸面HOLD 0/30未到窗只报日历
formal_pass=0
```
formal_pass=0。
