# 4096 isST快照三次差异台账：摘帽/戴帽事件对62候选影响（同日三次截面零差异，非PIT不回填、不启用信号）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 三次快照各3191行/3191只、两两compared各3191、三方交集3191；62影子候选3只、近窗候选并集12只；无交易笔数/独立周数，新回测trials=0 | 快照日均为2026-12-15同日三时点：4033 fetch_ts 06:37:15..06:38:30+08:00、4072 07:49:04..07:50:11+08:00、4083_run2 08:34:25..08:35:46+08:00；62影子信号日2026-12-14（4089/4094）；不回填2026-12-09..14及任何历史日 | 主板3191只；名称含大写子串「ST」记name_has_ST=1（三次均为139只）、否则0（3052只）；戴帽=0→1、摘帽=1→0（名称口径事件，非baostock isST认定）；baostock isST未对照、等价性未核实未启用；62 elig口径同4089/4094（PIT isST<0.5等，2026-12-09后isST全缺失fail-closed） | 不适用（无入场/离场，只做差异台账与候选核对；62正式信号0、不进槽不下单） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（台账项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（无主板等权/随机对照；三次快照两两逐只一致性对照见下，非收益对照、非baostock等价性） | 不适用（不产生信号；纸面真样本外0/30未启动，解锁后亦只向前生效、不回填） | 三次同日快照逐只零差异（摘帽0、戴帽0、名称差异0），对62影子候选3只影响0、正式信号不变0，快照非PIT不回填不启用信号，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4096_task && python3 run.py > output.txt`（本地只读核对三份已落盘快照+4079台账更新件，不抓取、无403/429问题；生成output.txt与diff_ledger.csv；表内数字从output.txt复制）

## 依据与口径

- 4072 `~/workspace/4072_task/`、4083 `~/workspace/4083_task/`、4079台账（4083内`ledger_4079_updated.csv`）：一日一行、同日多份快照只记一行evidence不重复计数、pending不增不清、连续20日+变更≥3（两方向各≥1）解锁；对照未做mismatch/transitions=NA不写0冒充。本项三次差异是同日截面稳定性核对，不产生变更配额、不增连续天数。
- 4089/4094口径：62冻结规格信号日PIT isST完整才有正式信号，2026-12-09/10/11/14 isST全缺失fail-closed；2026-12-14影子elig=2836、影子候选3只（sh603380、sz001234、sz001368）未核实、爆发门未触发、正式信号0。本项只核这3只（及4094近窗候选并集12只）在三次快照中的name_has_ST，不用快照替代PIT isST。
- 本地三次名称快照实际存在性：`find`核得本地仅三份`snapshot_*.csv`，即4033/4072/4083_run2下表三份，无其他日期快照文件（未核实仓库侧canonical账本，本项不冒充）。

## 实跑结果（复制自output.txt）

- 文件存在性：`4033_task/snapshot_2026-12-15.csv exists=1 bytes=266613 sha256=6d60d2a89adb362ad3bd2fe80a7040f7dec7dc89dab057025214a7f266975d9d`；`4072_task/snapshot_2026-12-15.csv exists=1 bytes=266613 sha256=bed2977b3abb8e6f452e366a61f5df8b651af5670a0178eda0fef6fe56fb16ff`；`4083_task/snapshot_2026-12-15_run2.csv exists=1 bytes=266613 sha256=0277e02e0b457ab82560f72ae3eff7970f623660b8a8327c6108776b088efd40`（sha不同仅因fetch_ts不同）。
- 逐份统计（三次相同）：`header=date,symbol,name,name_has_ST,fetch_ts,source rows=3191 unique_symbols=3191 duplicate=0 name_empty=0 name_has_ST1=139 name_has_ST0=3052 st_other=0 recompute_mismatch=0 dates=['2026-12-15'] source=['sina_hq_name_snapshot']`。
- 两两差异（明细见diff_ledger.csv，3行）：`4033->4072 compared=3191 only_4033=0 only_4072=0 name_diff=0 st_flag_diff=0 dai_mao_up_0to1=0[] zhai_mao_down_1to0=0[]`；`4033->4083_run2`与`4072->4083_run2`同为compared=3191、only各0、name_diff=0、戴帽0[]、摘帽0[]。增减名单均为空，如实记0。
- 三方汇总：`TRIPLE compared_intersection=3191 union=3191 st1_counts=[139, 139, 139] st_intersection=139 st_union=139 total_dai_mao_events=0 total_zhai_mao_events=0`。
- 4079台账：`ledger_4079_updated.csv exists=1 bytes=451`，行`date=2026-12-15 verdict=pending_no_increment_no_unlock_no_clear consecutive_after=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0 name_has_ST=139`；本项零差异与台账配额0一致，不改台账、不增计数。
- 62影响：`SHADOW_62 signal_day=2026-12-14 elig=2836 cand=3 cands=['sh603380', 'sz001234', 'sz001368'] burst_gt20=False formal_signal=0`；3只在三次快照中名称/name_has_ST均不变且均为0（sh603380易德龙0、sz001234泰慕士0、sz001368通达创智0，`st_in_any=0 changed_across_snapshots=0`）；近窗候选并集12只三次name_has_ST全为`['0','0','0']`。汇总`IMPACT_62 st_diff_symbols_total=0 intersect_shadow_cand n=0 intersect_recent_cand_union n=0 shadow_cand_st1_in_latest=0/3 formal_signal_change=0 signal_enabled=0`。
- elig逐只名单本地无文件（`elig_member_list_file=NOT_FOUND_LOCAL_UNVERIFIED`），故elig全集逐只核对未核实；但三次ST标记全集零差异，任何elig子集的ST差异必为0，此推论不依赖名单。elig计数2836引4089/4094，未在本项重算。
- 汇总：`PAPER 0/30 orders=0 real_money=0 trials_new_backtest=0 formal_pass=0`。

## 边界与未核实

1. 同日截面、非PIT历史：三次均为2026-12-15盘前时点，只证明该日06:37..08:35名称ST标记稳定；零摘帽/戴帽不等于2026-12-09..14无真实ST变更（该段isST仍全缺失），不回填、现名回填不采。
2. 等价性未启用：名称含ST与baostock isST逐只等价性未核实；同日三次零差异不是等价性证据，不得作正式isST源、不得据此解除62 fail-closed、不得启用信号。解锁门槛不变（连续20个pass日+窗口变更≥3两方向各≥1，现连续0/20、配额0/3）。
3. 对62结论仅为「快照差异对影子候选影响0」；影子候选本身仍未核实（代理2026-12-08 isST），正式信号仍0，解除条件同4089（isST回填+引擎延伸+口径对齐），已fail-closed日不回填。
4. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0（只读台账核对，不测新规则、不扫阈值）；paper only，不动真钱、不下单；只写本地4096_task，未推GitHub、未改HELPER_TODO。
- 机制一句：把三次同日快照钉成3191只逐只零差异、摘帽/戴帽各0、62影子候选3只全程非ST不变三个可复算数，同时写死非PIT/不回填/不启用，防止截面稳定性被误读成ST事件已核实或信号可解锁。

formal_pass=0
