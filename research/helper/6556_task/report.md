# 6556_task 62账本单写者提案合成验收

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成账本7行种子+模拟8次尝试（非交易样本） | 模拟2026-12-18~22 | 62纸面账本合成副本，isST缺口HOLD counted=0，纸面0/30 | 模拟交易日16:40 append | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 6551单写者提案合成验收全过：16:40前/非单写者/重放/回填均拒绝，HOLD落行与失败留痕正确，C1-C8 PASS |

可复跑命令: `python3 run.py`（临时合成账本，只打印，不写真账本、不改定时任务）

机制：纸面逐日留痕须单写者（6551提案），否则并行写账/回填会污染0/30计数。按提案模拟：16:39拒绝before_1640、helper_loop冒充写者拒绝not_single_writer、16:40 HOLD空白行落行counted=0且旧字节精确前缀、重放拒绝duplicate_date、回填12-17拒绝backfill；6537的C1-C8逐条PASS。另注入12-21失败：不落行、日志留痕（时刻/原因/哈希未变）、12-22正常落行且12-21不回填。

边界：合成验收只证提案逻辑自洽，不证真账本已接线——新建16:40定时任务仍须另行授权（6551），真落行仍待16:40后按C1-C8核对真账本。formal_pass=0。

## output.txt

```
synthetic_seed rows=7 last=2026-12-16 sha16=8182bec480f99769 real_ledger_touched=False cron_changed=False
attempt date=2026-12-18 now=2026-12-18 16:39 who=writer -> REJECT before_1640 hash_unchanged=True
attempt date=2026-12-18 now=2026-12-18 16:40 who=helper_loop -> REJECT not_single_writer_lock_held hash_unchanged=True
attempt date=2026-12-18 now=2026-12-18 16:40 -> APPEND HOLD counted=0 sha16 8182bec480f99769->3b80fcce7ff3d61c prefix_ok=True
attempt date=2026-12-18 now=2026-12-18 16:41 who=writer -> REJECT duplicate_date hash_unchanged=True
attempt date=2026-12-17 now=2026-12-18 16:42 who=writer -> REJECT backfill hash_unchanged=True
C1_时点>=16:40=PASS
C2_12-18恰一行=PASS
C3_行逐字一致=PASS
C4_counted=0合计0=PASS
C5_旧字节精确前缀且行数+1=PASS
C6_重放与回填拒绝=PASS
C7_12-17仍不在账=PASS
C8_判定=PASS (C1-C7全过才PASS)
attempt date=2026-12-21 now=2026-12-21 16:40 -> FAIL_TRACE 2026-12-21 16:40 FAIL date=2026-12-21 reason=synthetic_source_error ledger_sha16=3b80fcce7ff3d61c hash_unchanged=True counted_delta=0
attempt date=2026-12-22 now=2026-12-22 16:40 -> APPEND HOLD counted=0 sha16 3b80fcce7ff3d61c->aa859006242a9214 prefix_ok=True
attempt date=2026-12-21 now=2026-12-22 16:41 who=writer -> REJECT backfill hash_unchanged=True
failure_log=2026-12-21 16:40 FAIL date=2026-12-21 reason=synthetic_source_error ledger_sha16=3b80fcce7ff3d61c hash_unchanged=True counted_delta=0
failure_day_absent=True next_day_appended=True backfill_after_failure_rejected=True
single_writer_enforced=True synthetic_acceptance=PASS
scope=synthetic_temp_ledger_only; real_ledger_not_written; cron_not_changed; proposal_not_yet_live(新建16:40任务仍须另行授权)
formal_pass=0
```
