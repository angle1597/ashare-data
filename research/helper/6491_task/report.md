# HELPER 6491 548 fin_bs新鲜度与四月窗口距今构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | fin_bs最新pubDate=2026-11-02距今46天、距2027-04-01四月窗104天,548纸面HOLD 0/30未验收益不立过滤,formal_pass=0（6491_task） |

可复跑：`python3 ~/workspace/6491_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
rows 110761 pubDate_min 2018-04-04 pubDate_max 2026-11-02 statDate_max 2026-09-30
rows_at_latest_pubDate 1
asof 2026-12-18 days_since_latest_pubDate 46 days_to_2027-04-01 104
548_ledger_rows 1 counted 0 paper 0/30 statuses ['HOLD'] ledger_sha256 d6b98f2530f2c57100064a0eb4a68c4f8eab997586cae647e586b3e94175903a
april_share_pct_prior_58.48 not_recomputed_this_item
verdict: fin_bs latest pubDate 2026-11-02 stale, April window in 104 days, 548 paper HOLD 0/30 no fresh disclosure source, no return, no filter
formal_pass=0
```
formal_pass=0。
