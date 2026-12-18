# 6548_task 评分榜12-21采集失败留痕格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成样例12例+判定转移6例（非交易样本） | 版次日2026-12-21（6538首个适用版次日） | 评分榜排除清单，主板口径同6533；只排除不作买入信号 | 版次日约09:00榜更新后（S1），本项不采集 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 失败留痕格式已冻结：未采/采失败/缺版三态可区分，合成验证全过，只列格式不采集 |

可复跑命令: `python research/helper/6548_task/run.py`（合成样例只打印，不采集、不落行、不改定时任务）

## 冻结格式（衔接6538 S1-S8、6543二情形dry-run；6533账本3行：12-16在册/12-17缺版/12-18在册）

机制：低分首板排除逐日积累，缺版须可区分「根本没采」与「采了失败」，否则缺版行无法审计、排除线HOLD原因不明。

- 字段（顺序冻结，一条留痕=一次尝试或一次判定，append-only）：`edition_date,attempt_no,attempt_time,state,reason_code,reason_detail,retry_count,max_retries,next_retry_at,retry_exhausted,missing_decision,decision_time,decision_basis,ledger_action,exclusion_line`。时点=attempt_time/decision_time（Asia/Shanghai ISO），原因=reason_code+reason_detail，重试=retry_count/max_retries/next_retry_at/retry_exhausted，缺版行判定=missing_decision+decision_time+decision_basis+ledger_action。
- 状态枚举：`未采=NOT_ATTEMPTED`（attempt_no=0、无attempt_time、retry_count=0，原因仅not_yet_due/scheduler_not_run）；`采失败=COLLECT_FAILED`（attempt_no≥1、attempt_time与真实原因必填，S7）；`缺版=MISSING_EDITION`（终局判定态非尝试态，write_missing_row+append_missing+排除线HOLD，S5/S7）；`在册=ON_FILE`仅作重试成功闭合（no_missing_row_onfile+append_onfile，S3/S4）。
- 原因枚举：none/not_yet_due/scheduler_not_run/board_not_updated/stale_edition/network_error/http_403_429_stop/parse_error/empty_board/unknown。旧版未更新记采失败（stale_edition/board_not_updated），绝不以旧版冒充当日版（S1）。
- 重试规则：同版次日内有界重试（max_retries冻结为配置，合成例=2）；403/429立即停、retry_exhausted=true、不绕过不重试风暴；重试未尽不得先判缺版。
- 缺版行判定：未采/采失败在判定点（cutoff）前或重试未尽时=pending、不落任何账本行、排除线HOLD；过判定点或重试耗尽/终局停=write_missing_row落缺版行（计数留空，S5）；缺版行落行后任何补采回填REJECT（S5/S6，6543已验）。判定点具体时刻未核实，须接线落地时冻结为配置并写入decision_basis，本项不预设钟点。
- 守卫衔接：S1时点/S2采集/S5缺版/S6拒绝（重放/回填/未来日/更新前）/S7失败留痕（本格式即S7的字段化）/S8只排除不作买入信号；6543在册/缺版二情形副本dry-run守卫全过为落行侧证据，本项补尝试侧留痕。
- 合成验证12例：未采二例、采失败四例（可重试/耗尽/403停/旧版）、缺版终局、重试成功在册均OK；回填、采失败缺时点、未采伪造尝试、重试未尽先判缺版四例均REJECT；判定转移6例与规则一致。

本项只列格式，未采集、未落行、未改定时任务。formal_pass=0。

## output.txt

```
format_fields=edition_date,attempt_no,attempt_time,state,reason_code,reason_detail,retry_count,max_retries,next_retry_at,retry_exhausted,missing_decision,decision_time,decision_basis,ledger_action,exclusion_line
states=未采=NOT_ATTEMPTED 采失败=COLLECT_FAILED 缺版=MISSING_EDITION 在册=ON_FILE
reason_codes=board_not_updated,empty_board,http_403_429_stop,network_error,none,not_yet_due,parse_error,scheduler_not_run,stale_edition,unknown
decisions=no_missing_row_onfile,pending,write_missing_row ledger_actions=append_missing,append_onfile,none,reject_backfill
rule_未采=attempt_no0+no_attempt_time+reason(not_yet_due|scheduler_not_run);未过判定点=pending不落行,过判定点才判缺版
rule_采失败=attempt_no>=1+attempt_time+真实原因(S7);同版次日内可有界重试,403/429立即停(retry_exhausted,no bypass)
rule_缺版=终局判定非尝试态:write_missing_row+append_missing+decision_time/basis+排除线HOLD(S5/S7);落行后回填REJECT(S6,6543)
rule_旧版=stale_edition/board_not_updated记采失败,绝不以旧版冒充当日版(S1);排除线全程HOLD直至在册(S8只排除)
cutoff_note=缺版判定点(decision cutoff)具体时刻未核实,须接线落地时冻结为配置并写入decision_basis;本项不采集不落行
case A_未采_未到时点 state=未采 reason=not_yet_due retry=0/2 exhausted=False decision=pending ledger=none validate=OK
case B_未采_调度未跑_过判定点 state=未采 reason=scheduler_not_run retry=0/2 exhausted=False decision=pending ledger=none validate=OK
case C_采失败_可同日重试 state=采失败 reason=network_error retry=0/2 exhausted=False decision=pending ledger=none validate=OK
case D_采失败_重试耗尽 state=采失败 reason=network_error retry=2/2 exhausted=True decision=pending ledger=none validate=OK
case E_采失败_403停 state=采失败 reason=http_403_429_stop retry=0/2 exhausted=True decision=pending ledger=none validate=OK
case F_采失败_旧版冒充拒绝 state=采失败 reason=stale_edition retry=0/2 exhausted=False decision=pending ledger=none validate=OK
case G_缺版_终局落行 state=缺版 reason=network_error retry=2/2 exhausted=True decision=write_missing_row ledger=append_missing validate=OK
case H_重试成功在册 state=在册 reason=none retry=1/2 exhausted=False decision=no_missing_row_onfile ledger=append_onfile validate=OK
case I_缺版后回填拒绝 state=在册 reason=none retry=3/2 exhausted=False decision=no_missing_row_onfile ledger=append_onfile validate=REJECT:backfill_after_missing_row(S5/S6,6543)
case J_采失败缺时点拒绝 state=采失败 reason=network_error retry=0/2 exhausted=False decision=pending ledger=none validate=REJECT:采失败_requires_attempt_no>=1_and_attempt_time(S7)
case K_未采伪造尝试拒绝 state=未采 reason=scheduler_not_run retry=0/2 exhausted=False decision=pending ledger=none validate=REJECT:未采_must_have_attempt_no=0,no_attempt_time,retry_count=0
case L_重试未尽先判缺版拒绝 state=采失败 reason=network_error retry=0/2 exhausted=False decision=write_missing_row ledger=append_missing validate=REJECT:retry_still_open_cannot_decide_缺版_yet
decide 未采_未过点 -> pending
decide 未采_过点 -> write_missing_row
decide 采失败_重试中 -> pending
decide 采失败_耗尽 -> write_missing_row
decide 采失败_过点 -> write_missing_row
decide 在册 -> no_missing_row_onfile
wiring=6538 S1时点/S2采集/S5缺版/S6守卫拒绝/S7失败留痕/S8只排除;6543二情形dry-run守卫为落行侧证据
synthetic_only=True collection_not_run=True ledger_not_written=True cron_not_changed=True
formal_pass=0
```
