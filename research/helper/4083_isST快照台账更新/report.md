# 4083 isST快照今日第二跑与台账更新：按4079台账追加今日行并核连续计数（403/429停，非PIT不回填）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 第二跑快照宇宙3191只、落盘3191行、covered_preopen=3191；台账真实行仍1行（同日不重复计）；新回测trials=0 | 快照日2026-12-15第二跑（fetch_ts 08:34:25..08:35:46+08:00，盘前<09:30）；宇宙日2026-12-14（面板最新日）；不回填任何历史日 | 主板3191只；名称含大写子串「ST」记name_has_ST=1（139只）、否则0（3052只）；baostock isST为对照真值、未对照、等价性未启用 | 不适用（无入场/离场，只落盘记账） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（落盘记账项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（无主板等权/随机对照；与4072同日快照逐只一致性对照见下，非收益对照、非baostock等价性） | 不适用（不产生信号；解锁后亦只向前生效、不回填） | 今日第二跑3191/3191全覆盖、name_has_ST=139、与4072逐只名称/ST标记零差异、4043硬门全过、无403/429；台账同日只更新evidence不新增行，连续仍0/20、变更0/3、pending未解锁，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4083_task && python3 run.py`（宇宙=本地面板最新日symbol；40请求、80只/批、间隔0.6秒、403/429立刻停当日零重试；输出写入output.txt，快照写入snapshot_2026-12-15_run2.csv，台账写入ledger_4079_updated.csv；同日重跑断点续跑跳过已存非空行、不重复抓取；表内数字从output.txt复制）

## 依据与口径

- 4072 `~/workspace/4072_task/`（今日07:49:04..07:50:11）：3191/3191、name_has_ST=139、sha256=`bed2977b3abb8e6f452e366a61f5df8b651af5670a0178eda0fef6fe56fb16ff`、hard_gate_pass=1、无403/429、pending_baostock、连续0。
- 4079 `research/helper/4079_isST计数台账/report.md`（PAT get-file核实）：台账一日一行、同日多份快照只记一行evidence注明不重复计数、重复/逆序日期拒绝；首版真实行2026-12-15 pending、连续0/20、变更0/3（两方向各0/1）；对照未做mismatch/transitions=NA不写0冒充。
- 4037解锁=连续20个交易日同日对照全过（mismatch=0）+窗口内isST变更≥3且两方向各≥1；4043值班规格：覆盖≥99.9%、403/429当日零重试、pending不增计数不清零、日历未核实不计入连续计数。

## 实跑结果（复制自output.txt）

- 请求：`FETCH_SUMMARY requests_made=40 batches_total=40 batches_done=40 fetched_rows=3191 stop_reason=none triggered_403_429=0`（39批×80+末批71，逐批status=200、name_nonempty与requested相等；全新抓取、RESUME already_done_nonempty=0，非复用4072文件）。
- 落盘：`SNAPSHOT file=snapshot_2026-12-15_run2.csv fields=date,symbol,name,name_has_ST,fetch_ts,source rows_written=3191 sha256=0277e02e0b457ab82560f72ae3eff7970f623660b8a8327c6108776b088efd40`（sha与4072不同仅因fetch_ts不同）。
- 覆盖：`VALIDATE universe_total=3191 snapshot_rows=3191 covered_preopen=3191 coverage=3191/3191=1.0000 min_covered_for_99.9pct=3188 max_missing_allowed=3 name_empty=0 missing_symbols=0 duplicate_symbol=0 name_has_ST1=139 name_has_ST0=3052`。
- 硬门：`HARD_GATE_4043 header_exact=1 coverage_ge_99.9pct=1 duplicate_symbol=0 bad_symbol=0 date_ok=3191/3191 source_ok=3191/3191 internal_recompute_mismatch=0 st1_in_0_300=1 hard_gate_pass=1`；`SNAPSHOT_TS fetch_ts_min=2026-12-15T08:34:25+08:00 fetch_ts_max=2026-12-15T08:35:46+08:00 counted_preopen_rows=3191/3191`。
- 与4072逐只对比：`COMPARE_4072_SAMEDAY prev_rows=3191 prev_name_has_ST1=139 compared=3191 name_diff=0 st_flag_diff=0`——仅证明两时点名称截面一致，不是baostock等价性证据。
- 台账更新：`LEDGER_4079_UPDATED file=ledger_4079_updated.csv rows=1 date=2026-12-15 verdict=pending_no_increment_no_unlock_no_clear consecutive_after=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0 evidence=4072_snapshot_sha256_bed2977b+4083_run2_sha256_0277e02e_same_day_name_diff_0_st_diff_0`。4079台账今日行已存在，本项按一日一行规则只把第二跑证据追加进该行evidence、不新增第二行（新增即重复日期、4079断言拒绝）。
- 连续计数核对：`UNLOCK_PROGRESS consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0`；`SUMMARY snapshot_date=2026-12-15 run=2 covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 hard_gate_pass=1 requests=40 triggered_403_429=0 stop_reason=none ledger_rows=1 consecutive_pass_real=0 quota_total=0 equivalence_enabled=0 formal_pass=0`。

## 计数规则（同日第二跑为何不增计数）

1. 一日一行（4079冻结格式）：连续计数单位是交易日不是抓取次数；同日第N跑只增加evidence强度，不新增台账行、不重复计连续天数。
2. pending不增不清（4037/4043）：pass日须快照硬门+baostock同日对照mismatch=0等对照门全过；对照未做（未核实）+交易日历未核实，今日保持pending，连续0、配额0，不预支、不清零。
3. 解锁仍须连续20个pass日+窗口变更≥3且两方向各≥1；今日两跑零差异不产生变更配额（变更只在对照完成的pass日计入）。

## 边界与未核实

1. 当日截面、非PIT历史：只证明2026-12-15盘前两时点名称ST标记一致；不回填任何缺失日，现名回填不采。
2. 等价性未启用：名称含ST与baostock isST逐只等价性未核实；同日两跑零差异不能判等价，不得作正式isST源、不得启用信号。
3. 值班调度、交易日历落盘、baostock对照队列未启用；宇宙=面板2026-12-14有行股3191只，宇宙边界逐只原因未核实。
4. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0；paper only，不动真钱、不下单；只新增research/helper/4083_isST快照台账更新/，未改HELPER_TODO.md及既有文件。
- 机制一句：同日第二跑把名称截面稳定性钉成3191只零差异，同时按一日一行把台账证据加厚而不虚增连续天数，防止抓取次数冒充通过天数。

formal_pass=0
