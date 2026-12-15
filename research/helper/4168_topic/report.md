# 4168 premLT20 排雷纸面验证台账规格（12-16 起新回购事件标记与 H20/H60 跟踪）

| 编号 | 主题 | 日期 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|
| 4168 | premLT20 排雷纸面验证台账：2026-12-16 起新回购事件 premLT20 标记与 H20/H60 跟踪规格 | 2026-12-15 | 台账规格与模板已冻结（38 字段、真实台账当前 0 行、合成 3 行干跑校验通过），只排除非买入，待 12-16 起新样本纸面验证 | formal_pass=0 | `cd 4168_topic && python3 run.py > output.txt`（生成 ledger_template.csv 并干跑校验，确定性、无外部数据依赖；已实跑） |

## 背景证据（引前项，不重测）

- 4126 预注册：回购价格上限溢价 `premium = cap_yuan / 公告日含前最近收盘 − 1`，`premium < 0.20`（premLT20，阈值 20% 为 4066 既有值、冻结不扫）的事件 H20 超额 −0.0101、周 t=−1.0012，H60 超额 −0.0254、周 t=−3.0297，两段四格全负；只预注册为排雷排除、非买入信号，补集 premGE20 亦非买入信号、不加分。
- 4131 去 2024 簇复核：剔 2024 年公告后 premLT20 仍负（H20 超额 −0.0124、周 t=−1.7148；H60 超额 −0.0265、周 t=−2.9992），负超额非 2024 簇撑起。
- 4144 市值分层：小市值误杀代价高，但不事后改规格、不设市值豁免；台账只记录入场市值作描述审计，不参与标记与判据。
- 本项新测收益 0 次；未来验证计 1 个假设族 / 2 个持有期检验（沿 4126）。纸面记录，不下单、不动真钱。

## 台账文件与入账纪律

- 模板：`ledger_template.csv`，38 字段、仅表头。真实台账自公告日 ≥2026-12-16 的新回购事件起逐行入账，当前真实行数 = 0（2026-12-15 尚无样本）；干跑合成行不写入台账。
- 入账时机：每个交易日对当日回购公告做全量扫描入账（不合格行也入账记 `exclude_reason`，保证漏斗可对账），`premium` 与 `prem_lt20_flag` 须在入场日收盘前算死并记 `recorded_at`；逾期补录（入场后才发现）只作审计行、`exclude_reason=late_record`，不进判定样本，防事后挑样本。
- 每日漏斗打印并对账：当日公告总数 → title_group=keep → 双字段齐全（cap_yuan 与 amt_high_wan）→ 剔 hard_anomaly → 同 code 同日去重 → 入场合格 → premLT20 / premGE20 / NA 三分计数；任一步计数对不上，当日台账标未核实、先修后记，不带病累积。
- 中途只报计数与漏斗，不看超额改规则；判定在样本达标且最后一笔 H60 走完后一次性进行（见判据）。

## 事件入账字段（38 列，顺序即 CSV 列序）

| 分组 | 字段 | 口径 |
|---|---|---|
| 事件 | `event_id` | announce_date+code+art_code 派生唯一键，入账生成、不复用 |
| 事件 | `announce_date` / `code` / `art_code` | 公告日（须 ≥2026-12-16）/ 6 位代码 / 公告原文编号（同 code 同日去重排序键） |
| 事件 | `title_group` | 须 =keep（4121 七格标准方案/报告书子集），子集外类型不入判定样本、不外推 |
| 事件 | `cap_yuan` | 回购价格上限（元），双字段之一 |
| 事件 | `amt_high_wan` / `amt_low_wan` | 回购金额上限/下限（万元）；上限为双字段之一，下限源有则记、缺失不阻断 |
| 事件 | `ref_close` / `ref_close_date` | 公告日含前最近收盘（前向填充口径沿 4131）及其交易日，`ref_close_date ≤ announce_date` |
| 事件 | `premium` / `prem_lt20_flag` | `premium = cap_yuan/ref_close − 1`，入账算死不事后改；flag：1=`premium<0.20`（排雷标记），0=`premium≥0.20`，NA=不可算。比较用 Decimal 精确运算（浮点 12/10−1=0.19999… 会把恰 =20% 误标，干跑已抓到并修复） |
| 事件 | `hard_anomaly` | 1=解析硬异常，剔除（沿 4131） |
| 漏斗 | `dedup_status` | keep_first / dup_same_code_day（同 code 同公告日只留 art_code 首篇） |
| 漏斗 | `entry_date` / `entry_close` / `entry_week` | 公告日后首交易日（T+1，真实交易日历）/ 入场收盘 / 入场日 ISO 年-周（weekly_t 分组键） |
| 漏斗 | `entry_eligible` | 入场日资格：主板前缀 600/601/603/605/000/001/002/003、上市 ≥120 日、PIT isST<0.5（点时口径，不按现名删历史）、价 ≥3、当日有成交；含面板内退市股 |
| 漏斗 | `entry_sealed_lu` | 入场日封涨停（沿 4131 近似：有成交、日收益 ≥9.5%、收盘 ≥ 最高价×0.999）则跳过 |
| 漏斗 | `entry_mktcap_yuan` | 入场市值，仅描述审计（4144），不作豁免、不改规格；缺失记未核实、不阻断 |
| 漏斗 | `exclude_reason` | 空=进 H20/H60 跟踪；否则写明淘汰步，该行不进判定 n |
| H20/H60 | `h{20,60}_due_date` | 入场日后第 20/60 个交易日（不含入场日），真实交易日历 |
| H20/H60 | `h{20,60}_exit_date` / `h{20,60}_exit_close` | 实际离场日/收盘：due 日起首个有成交且未封跌停日（封跌停近似：日收益 ≤−9.5%、收盘 ≤ 最低价×1.001），停牌/封跌停顺延并留痕 |
| H20/H60 | `h{20,60}_stock_ret` | 个股入场收盘→离场收盘收益（累计收益口径沿 4131：日收益绝对值 >25% 置 0 后连乘） |
| H20/H60 | `h{20,60}_ctrl_ret` | 对照：同期主板 elig 等权同窗收益（每日以昨日 elig 宇宙等权、同样截尾，连乘入场次日至离场日） |
| H20/H60 | `h{20,60}_excess` | `stock_ret − 0.005 − ctrl_ret`（0.5% 往返成本为判据口径；0.25%/1% 只作敏感性描述、不作判据） |
| H20/H60 | `h{20,60}_status` | pending / complete / delayed_exit（顺延后完成，计入判定）/ incomplete_beyond_data（数据未到，不计入、不插补）/ excluded |
| 审计 | `source_ref` / `recorded_at` / `notes` | 公告原文与行情源可回溯 / 入账时间戳 / 未核实项与顺延原因；不写令牌、密码、邮件、持仓 |

## H20/H60 跟踪时点与对照口径（冻结沿 4121/4126/4131）

- 入场：公告日后首交易日收盘（T+1）；离场：入场后第 20/60 个交易日收盘，封跌停/停牌顺延至首个可离场日；入场封涨停或不合格跳过（记漏斗，不进样本）。
- 超额：`excess = 个股收益 − 0.5% 往返成本 − 同期主板 elig 等权同窗收益`，两持有期同式；对照组为同期主板 elig 等权（已扣入超额），premGE20 同期事件只作相对对照（见判据④），不作买入/加分。
- weekly_t：按入场周分组、周均超额跨周 t；重叠相关未消除、显著性偏乐观，判据中只作 ≤−1.0 的弱门槛、不单独定性。
- 填写节奏：H20 到期填 H20 五列、H60 到期填 H60 五列，未到期保持 pending；数据未覆盖到离场日保持 incomplete，不用最新价冒充离场价。

## 判据（4126 预注册，本项只操作化、事后不得改）

- 样本量门槛：premLT20 完整事件（status=complete 或 delayed_exit）H20 与 H60 各 n≥60，且各持有期入场周数 ≥40；未达标只报计数，结论写未核实/继续积累。达标且最后一笔 H60 走完后一次性判定，中途不看收益改规则。
- 排雷成立（保留为排雷排除过滤，仍非买入信号、formal_pass 仍 =0），须全满足：①H20 与 H60 excess_mean 均 <0；②两持有期 weekly_t 均 ≤−1.0；③新样本按公告日中位分前后两段（操作化冻结于 2026-12-15 样本开始前：各持有期完整 premLT20 事件按 announce_date、code、event_id 排序，前 floor(n/2) 为前段、余为后段），两段×两持有期 4 格 excess_mean 均 <0；④同期 premGE20 excess_mean > premLT20（两持有期均成立，仅相对对照；premGE20 完整 n=0 时判据不可验，按未核实处理、不得保留）。
- 排雷失效（停用/降级观察，只写文件）：任一持有期 excess_mean ≥0，或 weekly_t >−1.0，或任一段 ≥0，或④不成立。
- 禁救活：不得扫阈值（如改 15%/25%）、不得换分段/分半方式、不得只挑单持有期、不得加市值豁免（4144）；改阈值或口径即新假设，须另行预注册并计入试验计数。

## Fail-closed 规则（宁可不记判定、不猜测）

- 字段缺失：cap_yuan / amt_high_wan / ref_close 任一缺失或 ≤0 → premium 不可算、flag=NA、`exclude_reason` 写明，不插补、不猜测、不把 NA 当 LT20 也不当 GE20。
- 时点异常：announce_date <2026-12-16（旧样本）不入真实台账；ref_close_date > announce_date → 该行作废记原因；逾期补录不进判定（见入账纪律）。
- 宇宙不合格：非主板、上市 <120 日、PIT ST、价 <3、入场无成交、入场封涨停、title_group≠keep、hard_anomaly=1、同 code 同日重复 → 记漏斗淘汰，不进判定 n；排除只针对「因该回购公告而入选」的候选，其他策略其他时点选中同股不自动否决（未测，不外推）。
- 日历未核实：真实交易日历未核实前 entry_date / due_date 留空标 pending_calendar，严禁用工作日冒充交易日（干跑合成日历仅演示偏移计数）。
- 数据未到：离场日行情/对照收益未覆盖 → status=incomplete_beyond_data，excess 留空，不用最新价、不用 0 填充；对照组 elig 宇宙为空或收益不可算 → 该事件该持有期不计入判定并记原因。
- 精度：premium 标记用 Decimal 精确比较，恰 =0.20 不标记；存储 premium 至少 6 位小数，flag 以精确比较为准、不以四舍五入后的显示值为准。
- 来源不可回溯（无公告原文编号/链接）→ 不入判定样本，只记审计行。

## 干跑校验（合成 3 行，非真实事件，未写入台账）

`output.txt` 原样节选：

```
LEDGER_TEMPLATE fields=38 header_only=True real_rows=0 start>=2026-12-16 file=ledger_template.csv
DRYRUN tag=DRYRUN-1_LT20 announce_date=2026-12-16 code=600000 cap_yuan=11.0 ref_close=10.0 premium=0.1 prem_lt20_flag=1 entry_date_synthetic=2026-12-17 h20_due_synthetic=2027-01-14 h60_due_synthetic=2027-03-11 status=pending_tracking
DRYRUN tag=DRYRUN-2_EQ20_boundary announce_date=2026-12-18 code=000001 cap_yuan=12.0 ref_close=10.0 premium=0.2 prem_lt20_flag=0 entry_date_synthetic=2026-12-21 h20_due_synthetic=2027-01-18 h60_due_synthetic=2027-03-15 status=pending_tracking
DRYRUN tag=DRYRUN-3_missing_cap announce_date=2026-12-16 code=002001 cap_yuan=None ref_close=10.0 premium=None prem_lt20_flag=NA entry_date_synthetic=2026-12-17 h20_due_synthetic=2027-01-14 h60_due_synthetic=2027-03-11 status=excluded_missing_cap
DRY_RUN checks: lt20_flag=1 eq20_flag=0 missing_cap=NA_fail_closed due_offset=H20/H60_after_entry all_pass=True
REAL_LEDGER rows=0 (2026-12-16起新公告才入账; 本日2026-12-15尚无真实样本)
```

干跑覆盖：LT20 标记、恰 =20% 边界不标记（Decimal 修复浮点误标）、cap 缺失 NA fail-closed、入场=T+1 与 H20/H60 到期偏移（周一至周五合成日历演示，非真实交易日历、节假日未核实，真实到期日以核实日历为准）。

## 未核实与边界

- 真实交易日历来源、每日公告全量扫描的完整性、公告披露时戳逐篇、解析值与原文逐字一致、真封单（现为价格近似）、精确复权/分红、入场市值来源：未核实，入账首日须先核实日历与扫描源再记第一行。
- 排除过滤对组合终值/其他策略候选池的增量：未测，未核实；本规格不声称组合改善，不构成买入信号，formal_pass=0，未过线只写文件、不打扰用户。
