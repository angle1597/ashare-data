# 4072 isST快照今日落盘与连续计数：按4043值班规格跑今日名称快照并更新连续天数（403/429停，非PIT不回填）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 快照宇宙3191只、落盘3191行、covered_preopen=3191（无交易笔数/独立周数，本项只落盘计数）；新回测trials=0 | 快照日2026-12-15（fetch_ts 07:49:04..07:50:11+08:00，盘前<09:30）；宇宙日2026-12-14（面板最新日）；不回填任何历史日 | 主板3191只；名称含大写子串「ST」记name_has_ST=1（139只）、否则0（3052只）；baostock isST为对照真值、未对照、等价性未启用 | 不适用（无入场/离场，只落盘） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（落盘项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（无主板等权/随机对照；同日4033快照一致性对照见下，非收益对照、非baostock等价性） | 不适用（不产生信号；解锁后亦只向前生效、不回填） | 今日盘前快照3191/3191全覆盖、name_has_ST=139、4043硬门全过、无403/429，与同日06:37的4033快照逐只名称/ST标记零差异；但无baostock同日对照该日pending、连续通过仍为0日、等价性未启用，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4072_task && python3 run.py`（宇宙=本地面板最新日symbol；40请求、80只/批、间隔0.6秒、403/429立刻停当日零重试；输出打印并写入同目录output.txt，快照写入snapshot_2026-12-15.csv；同日重跑断点续跑跳过已存非空行；表内数字从output.txt复制）

## 依据与口径

- 4043 `~/workspace/4043_task/report.md` 值班规格v1：主跑08:45（本次07:49盘前抓取，fetch_ts<09:30计入覆盖口径同4043，无下界）、覆盖≥99.9%硬门、403/429当日零重试、缺失/mismatch清零、连续20日+变更≥3（两方向各≥1）解锁、对照pending不增计数不清零、交易日历未核实时该日不计入连续计数。
- 4033 `~/workspace/4033_task/report.md`+`run.py`：字段写死`date,symbol,name,name_has_ST,fetch_ts,source`、`source=sina_hq_name_snapshot`、分批≤80、sleep≥0.5、断点续跑、403/429停；非PIT历史、不回填、名称口径与baostock isST等价性未核实。本项脚本沿用该口径并加4043硬门校验、sha256、同日4033一致性对照与连续计数行。
- 本次为同日第二份独立抓取（4033为06:37:15..06:38:30，本次07:49:04..07:50:11），两份均为2026-12-15盘前截面；canonical冻结/账本落盘（4043 §2 research/helper/name_snapshots/）未启用，本项快照随本目录交付，不冒充账本判定。

## 实跑结果（复制自output.txt）

- 请求：`FETCH_SUMMARY requests_made=40 batches_total=40 batches_done=40 fetched_rows=3191 stop_reason=none triggered_403_429=0`（39批×80+末批71，逐批status=200、name_nonempty与requested相等）。
- 落盘：`SNAPSHOT file=snapshot_2026-12-15.csv fields=date,symbol,name,name_has_ST,fetch_ts,source rows_written=3191 sha256=bed2977b3abb8e6f452e366a61f5df8b651af5670a0178eda0fef6fe56fb16ff`。
- 覆盖：`VALIDATE universe_total=3191 snapshot_rows=3191 covered_preopen=3191 coverage=3191/3191=1.0000 min_covered_for_99.9pct=3188 max_missing_allowed=3 name_empty=0 missing_symbols=0 duplicate_symbol=0 name_has_ST1=139 name_has_ST0=3052`。
- 硬门：`HARD_GATE_4043 header_exact=1 coverage_ge_99.9pct=1 duplicate_symbol=0 bad_symbol=0 date_ok=3191/3191 source_ok=3191/3191 internal_recompute_mismatch=0 st1_in_0_300=1 hard_gate_pass=1`；`SNAPSHOT_TS fetch_ts_min=2026-12-15T07:49:04+08:00 fetch_ts_max=2026-12-15T07:50:11+08:00 counted_preopen_rows=3191/3191`。
- 同日一致性：`COMPARE_4033_SAMEDAY prev_rows=3191 prev_name_has_ST1=139 compared=3191 name_diff=0 st_flag_diff=0`——仅证明两时点名称截面一致，不是baostock等价性证据。
- 连续计数：`CONSECUTIVE_RESULT date=2026-12-15 day_verdict=pending_baostock hard_gate_pass=1 consecutive_pass_real=0 quota_up=0 quota_down=0 unlocked=0`。按4037/4043，通过日须快照硬门+baostock同日对照mismatch=0等对照门全过；对照未做（baostock未装/未对照，未核实），pending不增计数、不解锁、不清零；先前连续亦为0（4043），故更新后仍为0日。交易日历未落盘未核实（calendar_unverified=1），按4043该日亦不计入连续计数，与pending结论一致；日历确认+对照完成后才可能按快照日记账。
- 汇总行：`SUMMARY snapshot_date=2026-12-15 covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 hard_gate_pass=1 requests=40 triggered_403_429=0 stop_reason=none consecutive_pass_real=0 equivalence_enabled=0 formal_pass=0`。

## 边界与未核实

1. 当日截面、非PIT历史：只证明2026-12-15盘前两时点名称ST标记；不回填2026-12-09..14及任何缺失日，现名回填=现名删改历史，不采。
2. 等价性未启用：名称含ST与baostock isST逐只等价性未核实（退市整理等边缘情形）；同日两份名称快照零差异不能据此判等价，不得作正式isST源、不得启用信号。解锁门槛仍为连续20个交易日全过+窗口内isST变更累计≥3且两方向各≥1（4037/4043冻结判据，本项未改）。
3. 值班未启用：调度（08:45主跑）、交易日历落盘、duty_attempts/duty_days账本、baostock对照队列均未启用（4043边界）；本项为手动盘前一跑，连续天数如实记0，不拼凑、不预支。
4. 宇宙=面板2026-12-14有行股3191只；新上市/退市等宇宙边界逐只原因未核实，最终由未来baostock对照only_*门裁决。
5. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0（只落盘校验计数，不测新规则、不扫阈值）；paper only，不动真钱、不下单。
- 机制一句：按4043规格把今日名称截面钉成3191/3191覆盖、ST139、硬门全过、与同日早间快照零差异四个可复算数，同时把pending、连续0日、等价性未启用写死，防止单日快照被误读成等价性已证或连续段已起步。

formal_pass=0
