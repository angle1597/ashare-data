# HELPER 6513 632增持计划公告源新鲜度实查

机制：中标后增持计划双确认重定价。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 632本地无日更公告增量源可核实纸面HOLD 0/30维持,formal_pass=0（6513_task） |

可复跑：`python3 ~/workspace/6513_task/run.py`（exit=0），输出存同目录 output.txt。

```text
local_announcement_like_files ['topic-ann-narrow.md', 'topic-ann-buyback-increase.md', 'topic-ann-restructure-contract.md', 'topic-ssl-channel-flip-lowpos.md', 'topic-lowshannon-firstmid.md', 'topic-bidinc-lowcold.md', 'topic-bidincseq-lowcold.md', 'topic-bidincseq-exec-audit.md']
topic_report ~/workspace/topic-bidincseq-lowcold.md dated 2026-12-15; trigger fields: 中标公告日/增持计划公告日/code/低位冷票字段
fresh_incremental_source: unverified - no local daily announcement increment file found in checked patterns; 632 paper remains HOLD 0/30 under isST gap regardless
verdict: 632本地无日更公告增量源可核实,纸面HOLD 0/30维持不跑收益
formal_pass=0
```
formal_pass=0。
