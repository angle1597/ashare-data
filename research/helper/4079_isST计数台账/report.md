# 4079 isST快照连续计数台账首版：4072起逐日快照计数表与4037解锁条件进度（连续20日+变更≥3），只记账不启用信号

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 台账真实行1行（2026-12-15 pending）、pass_days=0（无交易笔数/独立周数，本项只记账）；新回测trials=0 | 起账日2026-12-15（4072快照日）；不回填任何历史日 | 主板3191只；名称含大写子串「ST」记name_has_ST=1（139只）、否则0（3052只）；baostock isST为对照真值、未对照、等价性未启用 | 不适用（无入场/离场，只记账） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（台账项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（无主板等权/随机对照；baostock同日对照pending，mismatch=NA未核实） | 不适用（不产生信号；解锁后亦只向前生效、不回填） | 台账首版落账1行pending、解锁进度连续0/20+变更0/3（两方向各0/1）、干跑18断言全过，只记账不启用信号，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0747/4079_isST计数台账 && python3 run.py`（只读脚本内冻结的4072/4037/4043核实数字、不联网不抓取；输出打印并写入同目录output.txt；表内数字从output.txt复制）

## 依据（gh_pat.py get-file 核实，2026-12-15）

- 4072 `research/helper/4072_isST快照今日落盘/`：`covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 hard_gate_pass=1 requests=40 triggered_403_429=0 consecutive_pass_real=0 day_verdict=pending_baostock`，快照 sha256=`bed2977b3abb8e6f452e366a61f5df8b651af5670a0178eda0fef6fe56fb16ff`；同日4033快照逐只零差异（仅名称一致性、非baostock等价性）；交易日历未核实。
- 4037 `research/helper/4037_名称快照等价性规格/`：解锁=连续20个交易日同日对照全过（mismatch容忍0）+窗口内isST变更累计≥3且0→1/1→0各≥1；当前连续0日、信号未启用。
- 4043 `research/helper/4043_快照值班规格/`：主跑08:45、重试≤3、403/429当日零重试、覆盖≥99.9%、缺失/mismatch清零、pending不增计数不清零、非交易日不计数不打断、日历未核实不计入连续计数。

## 逐日计数表格式（冻结，一日一行）

列：`date|calendar|universe|covered|coverage|name_has_ST|hard_gate|baostock_compare|mismatch|unexplained|only_baostock|transitions_up|transitions_down|verdict|consecutive_after|quota_up|quota_down|quota_total|quota_met|unlocked|evidence`

- 一日一行：同日多份快照（如2026-12-15的4033+4072）只记一行、evidence注明，不重复计数；重复日期/逆序日期脚本断言拒绝。
- 对照未做时 `mismatch/unexplained/only_baostock/transitions_*=NA`（未核实），不写0冒充已对照；变更数只在对照完成的pass日计入当前连续窗口配额。
- evidence 必填快照 sha256/对照文件引用，无证据行不入账。

## 台账首版真实行（复制自output.txt）

| date | calendar | covered/universe | name_has_ST | hard_gate | baostock_compare | mismatch | verdict | consecutive_after | quota_up/down/total | unlocked |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-15 | unverified | 3191/3191=1.0000 | 139 | 1 | pending | NA | pending_no_increment_no_unlock_no_clear | 0 | 0/0/0 | 0 |

`REAL_LEDGER rows=1 pass_days=0 pending_days=1 fail_days=0 clears=0 consecutive=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0`

## 解锁进度（4037条件，复制自output.txt）

`UNLOCK_PROGRESS consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 progress_consecutive_pct=0.0 unlocked=0 signal_enabled=0`

- 还差：20个pass日（每pass日须快照硬门+baostock同日对照mismatch=0+覆盖≥99.9%+unexplained=0+only_baostock≤0.1%全过），且窗口内变更≥3、两方向各≥1；20日到但配额未满不解锁、逐日延长直至配额满（干跑A2验证）。
- 2026-12-15能否转为pass日取决于日历确认+baostock同日对照补做结果，未核实前保持pending、不预支计数。

## 缺失清零规则（4043对齐4037，脚本状态机实现）

| 情形 | 计数动作 |
|---|---|
| pass（硬门+对照全过） | consecutive+1，变更计入配额；≥20且配额满→unlocked=1（次交易日起生效口径同4043） |
| 缺失快照/硬门失败/覆盖<99.9%/mismatch>0/unexplained>0/only_baostock>0.1% | consecutive与配额清零、unlocked撤销（解锁后亦撤销） |
| baostock对照pending / 日历未核实 | 记行、不增计数、不解锁、不清零；pending日变更数不计配额 |
| 已确认非交易日 | 不计数、不打断连续性 |
| 改映射/判据/宇宙 | 新规格版本、连续计数清零重来（4037） |

## 干跑校验（合成数据，不并入真实台账，复制自output.txt）

- `DRY_A consecutive=20 quota_up=2 quota_down=1 unlocked=1`；配额2/3时20日仍锁、第21日配额满解锁；3上0下方向配额不满足仍锁。
- 缺失清零后从1重启；覆盖/mismatch/unexplained/only_baostock四类失败各自清零；pending/非交易日/日历未核实保连续不增计数；解锁后mismatch撤销；重复/逆序日期拒绝。
- `DRYRUN asserts_passed=18 synthetic_rows_merged_into_real=0`

## 边界与未核实

1. 只记账不启用信号：名称ST标记与baostock isST等价性未核实，不得作正式isST源；formal_pass=0。
2. 非PIT、不回填：台账从2026-12-15起账，历史缺失日不补、不以现名回填。
3. baostock同日对照与交易日历落盘均未完成（未核实），2026-12-15保持pending；值班调度（08:45）未在本项启用。
4. 本项只写本地交付目录，未推仓库；后续逐日行由值班/对照完成后按本格式追加，追加前先跑run.py断言。
