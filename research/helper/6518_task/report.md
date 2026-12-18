# HELPER 6518 三候选纸面解封条件总表

机制：62/548/632公告/冷票重定价纸面验证。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 三候选解封总表:62/632待isST解封日未核实548待2027-04-01全纸面HOLD 0/30,formal_pass=0（6518_task） |

可复跑：`python3 ~/workspace/6518_task/run.py`（exit=0），输出存同目录 output.txt。

```text
candidate 62 burst-day冷票 | unblock: PIT isST/amount缺口22336行解封(新源过2824验收,6498)+16:40逐日落行接线(6517) | earliest: 未核实(解封日未知) | paper: 0/30 HOLD | note: 滑点kill:中位单边>0.15%;@1%成本1.0177 ex-sh605058 0.9544
candidate 548 epsTTM负转正x低位冷票 | unblock: fin_bs新鲜披露(pubDate>2026-11-02增量源,6496无)+四月披露窗 | earliest: 2027-04-01(距104天,6508) | paper: 0/30 HOLD | note: 58.48%披露在4月;10日+50%命中0.65%
candidate 632 中标后增持计划x低位冷票 | unblock: PIT isST缺口解封+日更公告增量源(6513无可核实源) | earliest: 未核实 | paper: 0/30 HOLD | note: 滑点容忍薄:临界约0.070%,>0.035%只标记
common: none is a ten-day doubling picker; all paper-only; no real money before 30 counted legs + slippage judge
verdict: 三候选解封条件总表已列62/632待isST解封548待2027-04四月窗全HOLD 0/30,formal_pass=0
formal_pass=0
```
formal_pass=0。
