# HELPER 6495 评分榜12-18版09:00后实采与对账

机制：低分首板后续买盘弱、评分只作排除避坑，须逐日积累封板史；旧版禁用、缺版不补。本项 09:01 后浏览器实采受阻：本地仅存 sharecode MIJLZYVWFW、无完整 URL，搜索未索引该码，无法由分享码还原入口，未猜域名、未登录。

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为采集对账，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 12-18版实采受阻于缺完整分享URL（仅sharecode、搜索无结果），当日版未采到，仅12-16版42行<60主板26、12-17/12-18缺版，排除线HOLD旧版禁用缺版不补，须用户重发完整URL恢复逐日采集,formal_pass=0（6495_task） |

可复跑：`python3 ~/workspace/6495_task/run.py`（exit=0），输出存同目录 output.txt。

```text
now_context 2026-12-18 09:01+ Asia/Shanghai; collection attempted after 09:00 via browser
browser_attempt search Workbuddy MIJLZYVWFW no result; sharecode alone cannot restore URL; no login, no settings changed
local_url_search memory+topic-scoreboard files: no workbuddy URL found, only sharecode MIJLZYVWFW
collection_4880_exists True
board T=2026-12-15 T+1=2026-12-16 premarket_to=2026-12-16_08:37 stale=0
rows_total 42
lt60_total 28 lt60_mainboard 26 lt60_non_mainboard 2
ge60_total 14 ge60_mainboard 13
excl_flag_mismatch 0
dup_codes 0
score_desc_ok True
must_avoid_lt60_bottom5 春兰股份600854,大连热电600719,法尔胜000890,电子城600658,*ST美丽000010
formal_pass=0 exclusion_only_not_buy_signal
input_sha256 74fbd6b0b316880c3e7dbdfe2a4e28972b2dbee9dda4a04e03e6d559f4f8fb5a
editions_on_disk [('2026-12-16', 42)] rows 42 lt60_mainboard 26
has_2026-12-18_edition False has_2026-12-17_edition False
verdict: 12-18 edition NOT collected - blocker is missing full share URL (only sharecode on disk, search unindexed); HOLD, old 12-16 edition banned for picking/exclusion, 12-17/12-18 gaps not backfilled; needs user to re-send full URL to resume daily collection
formal_pass=0
```
formal_pass=0。
