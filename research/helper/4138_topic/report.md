# 4138 isST快照落盘与台账更新（续）（3191/3191、name_has_ST=139、与今日前八次ST差异0，pending连续0/20，非PIT不回填）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 续跑快照3191行/3191只、与今日前八次各compared=3191；台账追加续跑行后rows_total=7（同日不重复计数）；无交易笔数/独立周数，新回测trials=0 | 快照日2026-12-15，fetch_ts 2026-12-15T11:09:13+08:00..2026-12-15T11:10:20+08:00（续跑任务实跑时点如实记）；对照4033/4072/4083_run2/4113_midday/4119_afternoon/4123_evening/4128_night/4133_late同日八时点；不回填任何历史日 | 主板3191只（panel_latest_date=2026-12-14）；名称含大写子串「ST」记name_has_ST=1（139只）、否则0（3052只）；戴帽=0→1、摘帽=1→0（名称口径，非baostock isST认定）；baostock对照pending、等价性未核实未启用；交易日历unverified | 不适用（无入场/离场，只落盘快照+台账；不进槽不下单） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（台账项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（无主板等权/随机对照；与今日前八次同日一致性对照见下，非收益对照、非baostock等价性） | 不适用（不产生信号；纸面0/30未启动，解锁后亦只向前生效、不回填） | 续跑快照3191/3191、name_has_ST=139、与今日前八次ST差异均为0（与4113午间/4119午后/4123傍晚/4128夜间/4133续跑名称差异亦0；与更早三次名称差异5只均为XD前缀变化、ST标记不变），台账追加续跑行pending不增不清、连续0/20、配额0/3、未解锁，非PIT不回填，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4138_task && python3 run.py > output.txt`（新浪名称快照80只/批sleep0.6、403/429立刻停不绕过；生成output.txt、snapshot_2026-12-15_4138.csv、ledger_4079_updated.csv；表内数字从output.txt复制。注：已落盘快照存在时脚本走RESUME不重复抓取）

## 实跑结果（复制自output.txt）

- 抓取：`FETCH_SUMMARY requests_made=40 batches_total=40 batches_done=40 fetched_rows=3191 stop_reason=none triggered_403_429=0`（40批全status=200，未触发403/429）。
- 快照：`SNAPSHOT file=snapshot_2026-12-15_4138.csv rows_written=3191 sha256=ff59354cf7ef4d05e0f1daa5c75594f470b07f50d916e6cdd4ec27114b22160f`；`VALIDATE universe_total=3191 snapshot_rows=3191 covered=3191 coverage=3191/3191=1.0000 name_empty=0 missing_symbols=0 duplicate_symbol=0 name_has_ST1=139 name_has_ST0=3052`；`HARD_GATE ... internal_recompute_mismatch=0 hard_gate_pass=1`。
- 与今日前次差异：对照4033/4072/4083_run2各`compared=3191 only_prev=0 only_cur=0 name_diff=5['sh600282', 'sh600826', 'sh601939', 'sh603155', 'sh603882'] st_flag_diff=0 dai_mao_up_0to1=0[] zhai_mao_down_1to0=0[]`；对照4113_midday、4119_afternoon、4123_evening、4128_night与4133_late各`compared=3191 only_prev=0 only_cur=0 name_diff=0[] st_flag_diff=0 dai_mao_up_0to1=0[] zhai_mao_down_1to0=0[]`（八次prev_rows=3191、prev_name_has_ST1=139）。5只名称差异为XD除息前缀增减（4113已核），name_has_ST前后均为0，不构成戴帽/摘帽。
- 台账：`LEDGER_4079_PRIOR rows=6`（4133台账六行pending）→`LEDGER_4079_UPDATED rows_total=7 prior_rows=6 appended_4138_rows=1 date=2026-12-15 verdict=pending_no_increment_no_unlock_no_clear consecutive_after=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0 evidence=4138_snapshot_sha256_ff59354c_same_day_append_evidence_only_no_double_count`。
- 连续计数：`UNLOCK_PROGRESS consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0`；同日续跑行只记evidence不重复计数，baostock对照pending+日历unverified双重不计入，连续计数不变0。
- 汇总：`SUMMARY snapshot_date=2026-12-15 session=4138_cont covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 hard_gate_pass=1 requests=40 triggered_403_429=0 stop_reason=none ledger_rows_total=7 consecutive_pass_real=0 quota_total=0 equivalence_enabled=0 formal_pass=0`。

## 边界与未核实

1. 当日截面、非PIT历史：只证明2026-12-15该时点名称ST标记139只且与同日前八次一致；不回填2026-12-09..14及任何历史日，现名回填不采。
2. 等价性未启用：名称含ST与baostock isST逐只等价性未核实（mismatch/transitions=NA不写0冒充）；不得作正式isST源、不得解除62 fail-closed、不得启用信号。解锁门槛不变（连续20个pass日+窗口变更≥3两方向各≥1，现连续0/20、配额0/3）。
3. 宇宙取本地面板2026-12-14的3191只、交易日历unverified，该日按4079规则不计入连续计数，与pending结论一致。
4. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0；paper only，不动真钱、不下单；只新增research/helper/4138_topic/文件，未改HELPER_TODO.md。
- 机制一句：续跑再钉一份3191只全覆盖快照并追加台账行，ST标记与同日前八次逐只一致（139只、差异0），同时写死pending不增计数，防止同日多跑被误算成连续天数推进。

formal_pass=0
