# 4043 名称快照逐日积累值班规格：4033脚本每日盘前运行时点/存档/重试/清零写死与干跑校验（只规格）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4033现有快照3191行内容校验门实测+三场景状态机模拟（无交易笔数/独立周数，本项只规格）；新回测trials=0 | 快照日2026-12-15（fetch_ts 06:37:15..06:38:30+08:00）；模拟合成交易日2026-12-16起仅跳周末、节假日未建模 | 主板3191只；冻结映射同4037：名称含大写子串「ST」记name_has_ST=1（139只）、否则0（3052只）；baostock isST为对照真值、未装未对照 | 不适用（无入场/离场，只规格不启用信号） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（规格项无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 不适用（同日baostock对照组尚不存在，差日锚点对照不计入N，见4037） | 不适用（不产生信号；解锁后亦只向前生效、不回填） | 值班规格v1写死（主跑08:45、重试上限3次、403/429当日零重试、覆盖≥99.9%、缺失/mismatch清零、连续20日+变更≥3解锁），三场景干跑25断言全过，真实连续通过仍为0日、值班任务未启用，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4043_task && python3 run.py`（只读4033现有快照、不联网不抓取；输出打印并写入同目录output.txt；表内数字从output.txt复制）

## 依据

- 4033 `~/workspace/4033_task/report.md`+`run.py`+`snapshot_2026-12-15.csv`：当日截面快照3191/3191、name_has_ST=139、40请求（80只/批、间隔0.6秒）无403/429、字段写死`date,symbol,name,name_has_ST,fetch_ts,source`、断点续跑跳过已存非空行、403/429立刻停；非PIT历史、不回填2026-12-09..14、与baostock isST等价性未核实。
- 4037 `~/workspace/4037_task/report.md`：等价性规格v1冻结——同交易日对照、mismatch容忍0、连续20个交易日全过且窗口内isST变更累计≥3（0→1与1→0各≥1）才解锁、缺失日（未抓/覆盖<99.9%/fetch_ts盘后）清零、非交易日不抓不计数不打断、baostock对照可滞后但解锁只能在对照完成后、解锁只向前生效、未证边缘类别解锁后首次出现当日fail-closed、解锁后每月至少1日复核。本项是4037 §6每日积累的值班执行规格，不改4037任何判据；本项与4037冲突时以4037为准并须升版（见§8）。

## 值班规格v1（冻结）

### 1. 运行时点与交易日判定

- 主跑：交易日D **08:45 Asia/Shanghai** 启动4033脚本（`--date D`，宇宙默认本地面板最新日）。选08:45的理由：4033实测全量约75秒（06:37:15..06:38:30、40请求），08:45距09:30有45分钟容纳至多2次断点续跑（§4）与调度延迟；名称变更生效时点（盘前何时改名完成）未核实——若名称在08:45后才更新，当日对照mismatch会触发清零（4037判据兜底），不靠时点假设放行。
- 补跑检查点：09:00、09:12（仅当当日覆盖未达标且§4允许重试时）；**最迟启动09:20，09:25后不发新请求**。计入覆盖的行须`fetch_ts`日期=D且时刻<09:30（4037原口径，无下界——4033在06:37抓的2026-12-15快照因此仍是合格盘前截面、待baostock对照后才可能计入N）；09:30后抓到的行不计覆盖、永不合并进当日canonical快照，盘后诊断抓取只能落`snapshot_D_postopen_diag.csv`单独文件。
- 交易日判定：以交易所交易日历为准，**星期几不作判定依据**（节假日/调休会误判）。日历文件须在值班启用前落盘并在值班日志记录来源与版本（当前未落盘、来源未核实，见边界）；日历须覆盖未来至少30个自然日，覆盖不足或文件缺失时按「日历未核实」处理（下条）。
- 日历未核实/冲突时fail-closed但不丢数据：照常盘前抓取落盘（当日截面事后不可复原），日志标`calendar_unverified=1`，该日**不计入连续计数**；日历确认后回判——确认是交易日且各门全过则按快照日D计入序列（同baostock滞后对照的记账方式），确认是非交易日则移出序列、不打断连续性。已确认非交易日：不抓、不计数、不打断（4037原口径）。
- 宇宙日校验：宇宙=面板最新日symbol（4033行为）；日志记录`universe_date`，应为D的上一交易日。宇宙日滞后（面板未更新）不单独判该日失败——照常抓取、标`universe_stale=1`，该日最终判定由覆盖门与baostock对照`only_*`门决定（新上市股若因此缺失会在`only_baostock`暴露）；但对照完成前该日保持pending、不增计数。

### 2. 存档路径与命名

Canonical目录（仓库内，启用后）：`research/helper/name_snapshots/`，只新增不改已有文件。

| 文件 | 命名 | 内容/规则 |
|---|---|---|
| 当日快照 | `snapshot_YYYY-MM-DD.csv`（与4033一致） | 字段写死`date,symbol,name,name_has_ST,fetch_ts,source`，`source=sina_hq_name_snapshot`，按symbol排序、utf-8；09:30后冻结，永不覆盖改写、永不删除；更正只能另写`snapshot_YYYY-MM-DD.errata.md`说明，不改原行 |
| 对照结果 | `compare_YYYY-MM-DD.csv` | baostock同日对照逐只结果与汇总（§6），含mismatch/only_*逐只清单 |
| 值班尝试日志 | `duty_attempts.csv` | 每次调用一行（§7字段），append-only |
| 值班日账本 | `duty_days.csv` | 每个交易日一行最终判定（§7字段），连续计数由账本按日期序重放导出，`state.json`如有只是缓存、非事实源 |
| 解锁声明 | `unlock_declaration_YYYY-MM-DD.md` | 解锁时写：窗口起止、逐日判定、变更配额、未证边缘类别、生效日（解锁次一交易日） |

- 同日文件已存在时只许4033断点续跑补缺口（跳过name非空行），已落盘非空行不许被后续抓取覆盖（4033既有合并规则）；冻结时记录文件sha256入日账本，对照必须对冻结哈希版本执行。
- 缺失日不补文件、不回填：账本记`verdict=fail_missing`即为该日全部记录（现名回填=现名删改历史，4033/4037共同禁令）。

### 3. 行数/字段校验门（单日快照侧，全部满足才进对照）

以4033实测量级为基准（宇宙3191、ST139），门分硬门（不过=该日失败清零）与告警（只记录调查、不单独判失败，最终由baostock对照裁决）：

硬门：
1. 表头与字段顺序精确等于`date,symbol,name,name_has_ST,fetch_ts,source`。
2. 覆盖：`covered_preopen / universe_total ≥ 99.9%`，其中covered只数name非空且fetch_ts日期=D、时刻<09:30的行。3191量级下即至少3188只、至多缺3只（output.txt：`min_covered_for_99.9pct=3188 max_missing_allowed=3`；公式`ceil(universe_total*0.999)`随宇宙量级走，不写死3188）。
3. `duplicate_symbol=0`；symbol格式`^(sh|sz)\d{6}$`全过；`date`字段全=D、`source`全=`sina_hq_name_snapshot`。
4. 内部一致性：逐只用名称重算`int("ST" in name.upper())`与存档`name_has_ST`比对，`internal_recompute_mismatch=0`（防落盘/解析bug冒充口径差异）。
5. `name_has_ST1`量级硬界：0<ST1<300（139量级下ST1=0或≥300必为映射/解析故障）；界外该日失败清零并查因，不许改映射救活该日。

告警（记录+人工看一眼，不清零）：
- `universe_total`较上一交易日变化>1%，或落在3000..3400之外（新上市/退市正常量级未核实，故只告警不判失败）。
- `name_has_ST1`较上一快照日变化绝对值>10（isST变更有季节性、4037实测淡季整月1–3次而4–6月单月数十次；单日大跳变可能是真实批量戴帽/摘帽，也可能是口径故障——告警后以当日baostock对照mismatch裁决，不预判）。
- 边缘类别计数（4037 §3清单：`*ST`/`ST`前缀、退市标记、other_contains_ST、S前缀、XD/DR、小写st/全角ＳＴ、含空格等）逐日随对照落盘；出现规格未列新形态先登记再判该日（4037 §2.3）。

4033快照对硬门的实测（output.txt原样）：`SNAPSHOT_GATE file=snapshot_2026-12-15.csv header_exact=1 rows=3191 covered_name_nonempty=3191 coverage=3191/3191=1.0000 name_empty=0 duplicate_symbol=0 name_has_ST1=139 name_has_ST0=3052 internal_recompute_mismatch=0 bad_symbol=0 date_ok=3191 source_ok=3191`；`SNAPSHOT_TS fetch_ts_min=2026-12-15T06:37:15+08:00 fetch_ts_max=2026-12-15T06:38:30+08:00 counted_preopen_rows=3191/3191`。即快照侧硬门全过，但无baostock对照，该日仍pending、真实连续通过=0。

### 4. 失败重试上限与间隔、403/429停

- 脚本内不重试（4033行为：任一HTTP/网络错误停并记`stop_reason`，已取部分落盘标覆盖率）。值班层重试=重新调用4033断点续跑（只补缺口symbol），上限与间隔写死：
  - **当日调用总上限3次**（主跑+至多2次续跑），相邻两次启动间隔**≥5分钟**，补跑只在09:00/09:12检查点评估、最迟09:20启动、09:25后不发新请求。
  - 分批≤80只/请求、请求间隔≥0.5秒（4033断言，值班不许调大batch或调小sleep赶进度）。
  - 进程崩溃/超时（单次调用超时上限10分钟，超时杀进程）计一次尝试；超时后文件状态以落盘内容为准，续跑规则同上。
- **403/429：立刻停、当日零重试**——不续跑、不换源、不改请求头/IP绕验证（AGENTS.md边界）。已完成批次照常落盘；该日按硬门与对照门判定：覆盖<99.9%即缺失类失败清零；若停前覆盖已≥99.9%且对照各门全过，可计通过但日志必须标`triggered_403_429=1`并逐只列缺失symbol（`only_baostock`仍受0.1%上限约束）。次日照常主跑，不因昨日403跳过或降频到错过盘前窗口；连续2日403/429触发人工介入评估数据源，期间每日按缺失/失败记账清零，不拼凑连续日。
- 非403/429的HTTP/网络错误、空名行：允许在上限内续跑补缺口；3次用尽或过09:20仍未达覆盖门，该日记失败清零，不盘后补抓冒充。
- 重试决策干跑断言（output.txt）：403/429禁重试、网络错误第2/3次允许、第4次禁、09:21启动禁，共5断言全过。

### 5. 缺失日与mismatch日的连续计数清零（对齐4037）

状态机状态：`consecutive_pass`（当前连续通过交易日数）、`quota_up/quota_down`（当前连续段内baostock isST 0→1/1→0变更累计）、`unlocked`。逐交易日按日期序处理（账本重放，见§6滞后记账）：

- **通过日**（快照硬门+对照门全过：compared≥快照行数99.9%、mismatch=0、unexplained_exclusions=0、only_baostock≤快照行数0.1%）：`consecutive_pass+=1`，当日变更计入配额（变更定义§6）；`consecutive_pass≥20`且配额累计≥3、两方向各≥1时解锁，**次一交易日起生效**；20日已满但配额未满则逐日顺延继续计数、配额按当前连续段累计（不滚动丢弃早期变更），未满不解锁、无顺延上限。
- **失败日清零**（任一触发）：快照缺失/未抓、覆盖<99.9%、fetch_ts盘后冒充、硬门任一不过、mismatch>0、unexplained_exclusions>0、only_baostock超0.1%。动作写死：`consecutive_pass=0、quota_up=quota_down=0、unlocked=False`（已解锁则撤销并标受影响信号日），失败原因逐项入账本；次日从0重新积累。**不许跳过失败日拼凑20日、不许换分半/阈值/映射救活该日**（改映射/宇宙/真值源=新规格版本、清零重来，4037原口径）。
- **非交易日**：不计数、不打断、不清零。
- **对照pending日**：不增计数、不解锁、不清零（快照已冻结待对照）；pending期间后续交易日照常抓取记账，解锁判定只能在对照实际完成后作出，不预支。
- 解锁后维持：每日值班照常；每月首个交易日做baostock全宇宙复核（4037「每月至少1日」的确定性落点），未证边缘类别首次出现当日信号fail-closed直至同日对照逐只等值；复核或任一日mismatch>0立即撤销解锁+清零+标记自上次复核通过以来的信号日。

### 6. 与baostock对照日的衔接

- 对照对象：D日冻结快照（哈希入账）vs baostock isST日期=D，逐只对照（4037 §1-2判据原文执行，本项不复述放宽）。代码格式映射须首次对照前写死并逐只可逆校验（baostock未装、格式未核实）。
- 对照时点：baostock D日数据可用后执行，可滞后于D；值班每日盘后检查一次待对照队列（检查时点与baostock数据可用时点未核实，启用时以实测落账），对照完成日记`compare_done_ts`，但该日计数归属快照日D。pending超过5个交易日未对照告警人工介入（防队列 silently 卡死），pending本身不清零。
- 账本重放记账：连续计数按交易日日期序对已判定日重放导出；某日对照晚到只改变该日判定、其后已判定日的计数随重放自动修正，解锁生效日以重放结果为准且不早于对照完成日的次一交易日。缺失日判定在D日09:30后即可落账（不依赖baostock），但其对连续段的影响同样经重放体现——pending日在缺失日之前后来通过，也不能越过缺失日拼段。
- 变更配额计数：当日变更=baostock isST_D vs isST_上一交易日、两侧均有行且isST∈{0,1}的symbol逐只比对，0→1记up、1→0记down；上一交易日快照是否通过不影响变更计数（变更是真值源属性、试金石在D日名称是否跟上），但上一交易日baostock数据缺失则当日变更记「未核实」且不计配额、该日对照判pending待补齐，不估算。
- 对照产物`compare_YYYY-MM-DD.csv`至少含：compared/match/mismatch、only_snapshot/only_baostock逐只及原因、unexplained_exclusions、边缘类别计数、changes_up/changes_down、快照哈希、判定结论。

### 7. 值班日志字段

`duty_attempts.csv`（每次调用一行）：`date, attempt_no, trigger_ts, start_ts, end_ts, calendar_source, is_trading_day, calendar_unverified, universe_date, universe_total, universe_stale, snapshot_file, rows_written, covered_preopen, coverage_ratio, name_empty, missing_symbols, duplicate_symbol, name_has_ST1, name_has_ST0, st1_delta_vs_prev, requests_made, batches_done, batches_total, stop_reason, triggered_403_429, retry_decision, snapshot_sha256, operator_note`。

`duty_days.csv`（每交易日一行，判定更新时追加新行并标`ledger_rev`，旧行不改）：`date, is_trading_day, day_verdict(pass/fail/pending/non_trading), fail_reasons, covered_preopen, universe_total, coverage_ratio, name_has_ST1, hard_gate_pass, baostock_compare_status(pending/done/not_applicable), compare_done_ts, compared, mismatch, only_snapshot, only_baostock, unexplained_exclusions, changes_up, changes_down, consecutive_pass_after, quota_up_cum, quota_down_cum, unlocked, unlock_effective_date, triggered_403_429, snapshot_sha256, spec_version, operator_note`。

日志纪律：字段缺失写空并在`operator_note`说明，不填0冒充实测；数字与快照/对照文件可复算一致；日志不含令牌、密码、邮件、持仓。

### 8. 版本与变更纪律

映射、宇宙定义、真值源、覆盖/对照阈值、计入覆盖的fetch_ts口径、N与配额——任一变更=新规格版本、连续计数清零重来（4037）。纯日志字段增补、告警阈值调整不清零，但须在账本`spec_version`与`operator_note`留痕。值班时点（08:45主跑）在窗口内微调不清零（计入覆盖口径未变），但调整原因入账。

## 干跑校验（复制自output.txt）

三场景用4033快照统计量（3191行、ST139、覆盖门3188）驱动状态机，合成交易日仅跳周末、变更配额为模拟注入（非实测）：

- 场景A正常日：20连续pass、变更注入第3日up1/第7日down1/第12日up1（quota_up=2、quota_down=1）。第19日`consecutive=19 unlocked=0`，第20日`DAY 2027-01-12 verdict=pass consecutive=20 quota_up=2 quota_down=1 quota_met=1 unlocked=1 unlock_effective=2027-01-13`（合成日期）；`SCENARIO_A_RESULT consecutive=20 quota_total=3 unlocked=1 clears=0`。子场景A2配额未满：20日pass但变更仅2，`SCENARIO_A2 quota_short day20 consecutive=20 quota_total=2 unlocked=0`，第21日补1变更顺延解锁`consecutive=21 unlocked=1`。
- 场景B缺失日：5 pass（中间插入合成非交易日2026-12-19，`verdict=non_trading_no_count_no_break consecutive=5`不打断）后缺失日`verdict=fail_missing CLEAR reason=missing_day consecutive=0`、配额同步清零，次日pass从1计（`consecutive=1`，非6）；覆盖3100/3191=0.9715<0.999同样清零（`fail_coverage_0.9715_lt_0.999`）；对照pending不增计数（`verdict=pending_baostock_no_increment_no_unlock`）。`SCENARIO_B_RESULT clears=2 consecutive=1 unlocked=0`。
- 场景C mismatch日：19 pass配额已满后第20日mismatch=1，`verdict=fail_mismatch_1 CLEAR consecutive=0 unlocked=0`不解锁；已解锁后复核mismatch=2撤销解锁并清零；unexplained=1、only_baostock=4（>0.1%×3191=3.191）同样清零。`SCENARIO_C_RESULT clears_C=1 clears_revoke=1 clears_C2=2 unlocked=0`。
- 汇总行：`SUMMARY snapshot_rows=3191 name_has_ST1=139 scenarios=3 asserts_passed=25 fetch_performed=0 signal_enabled=0 duty_job_enabled=0 consecutive_pass_real=0 formal_pass=0`。25断言=快照硬门5+重试决策5+场景A/A2 5+场景B 5+场景C 5，全过。

## 边界与未核实

1. 只规格：值班任务**未实际启用/未调度**（`duty_job_enabled=0`）、未抓取、未装baostock、未启动对照；启用（日历落盘+调度+首日对照）另行立项。真实连续通过=0日，2026-12-15快照待对照pending，不预支计数。
2. 交易日历来源/文件未落盘、baostock数据可用时点与代码格式、名称变更盘前生效时点、宇宙日变化与ST1日变化的正常量级——全部未核实；规格中相应阈值（告警1%/3000..3400/ST1变化>10、pending告警5日）为事前写死的运维选择、非实测结论，启用后以实测修订走§8纪律。
3. 干跑合成交易日仅跳周末、未建模节假日（如合成序列含2027-01-01），日期仅作状态机标签、非真实交易日断言；变更注入为模拟，非isST实测。
4. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0（只规格+状态机干跑，不测新规则、不扫阈值；N=20/配额3/覆盖99.9%沿用4037冻结判据，08:45时点与重试上限3为本项事前运维规格）；paper only，不动真钱、不下单。
- 机制一句：把4037的等价性判据落成每日可执行的值班动作——08:45主跑、3次重试上限、403/429零重试、99.9%覆盖硬门、缺失/mismatch清零、账本重放记账——并用三场景状态机断言证明清零与解锁逻辑自洽，防止逐日积累在运维层 silently 拼凑出假连续段。

formal_pass=0
