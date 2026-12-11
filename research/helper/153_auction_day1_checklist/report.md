# 第153项：crawl-auction 12-14 首跑前处置清单（146 遗留）

| P2 固定表 | 值 |
|---|---|
| 类型 | 工作流首跑处置清单（非回测） |
| 样本/区间 | 不适用 |
| 成本/终值/回撤/对照组 | 不适用 |
| 试了多少组参数 | 不适用（未跑新参数、未重跑工作流） |
| 数据源 | 146/144 report 原文 + PAT 只读基线查询（见 output.txt） |
| 未核实 | Actions 是否启用、Actions 日志原文、GitHub cron 实际延迟（见文末） |
| 结论 | 按下方时点逐项核查；recs=0 且只存 series 属预期内，不算失败 |

可复跑命令：`python3 research/helper/153_auction_day1_checklist/run.py`（只读 PAT helper：get-file 拉 146/144、list-runs、get-release；不 dispatch、不重跑、不改工作流；403/429 停并记录，本轮全程 status 200）

依据：`research/helper/146_auction_failure/report.md`（sha `0eb839226c681f4133d8ebce7a94da94f39b1896`）、`research/helper/144_workflow_check/report.md`（sha `3ad7d4273dcac84946ff561a9cc6ad833ddfe25f`）。2026-12-14 为周一。主源 `crawl-auction`（`.github/workflows/crawl-auction.yml`，cron UTC `30 1 * * 1-5`＝北京 09:30 主跑、`30 8 * * 1-5`＝北京 16:30 补跑；脚本 `cd crawl && python auction.py`，timeout 120min，concurrency 组 crawl-auction 不取消进行中）；备查 `auction-0930` 字段/落点不同、不可互换（144 结论）。

## 基线（本轮只读实测，output.txt 原样）

- list-runs total_count 17、返回 5 条，其中 crawl-auction 仅 1 条，仍是 12-11 手动跑 run 48721798911（workflow_dispatch，completed/failure，2026-12-11T05:35:21Z 创建，run_number 2、attempt 1）；其后无更新的 crawl-auction 记录出现在返回列表中——修复版脚本未经 Actions 实跑验证（146 结论，本轮复核未变）。
- Release `auction` assets 1001；`auc_202612.parquet` size 56710、`aucseries_202612.parquet` size 1195438，updated_at 均为 2026-12-10T19:08:30Z。12-14 验收就与这组基线比 updated_at/size 是否变化。

## 逐步核查清单（北京时间）

### 09:25 前（建议 09:00 前做完）

- [ ] 确认 Actions 已启用：GitHub 仓库 Actions 页看 `crawl-auction` 未被禁用（yml 存在≠已启用，144/146 均标未核实；PAT helper 无此查询，须人工看页面，查不到写「未核实」不要猜）。
- [ ] 确认触发口径未变：yml 两条 cron 仍为 UTC `30 1 * * 1-5` 与 `30 8 * * 1-5`；脚本仍含空正式撮合只存 series 的逻辑（`a.empty and s.empty` 才硬退出、打印 `WARN no auction rows, series only`，146 已核当前版 sha `bae85087ccc7dccc6057d9e3e1595472f4720fd1`，若 sha 变了先记录新 sha 再跑，不要当场改回）。
- [ ] 记下 Release 基线（上节 size/updated_at），并确认当日为交易日；非交易日则停，禁止 force 强跑冒充真实快照。
- [ ] 09:25 竞价撮合时点本身无动作：不要在 09:30 前手动 dispatch 抢跑（正式撮合大概率尚未入库，只会制造 recs=0 噪音并占用 concurrency 组）。

### 09:30–09:45（主跑出现与否）

- [ ] 09:30 后查 list-runs（或 Actions 页）：应出现 name=`crawl-auction`、event=`schedule`、created_at 约 2026-12-14T01:30Z（GitHub cron 可延迟，延迟量未核实）、run_number>2 的新 run；记 run id。不要把同为 09:30 的 `auction-0930` run 误认主源。
- [ ] 若约 09:45 仍无 schedule run：按 146 处置，手动 dispatch 一次兜底，输入 date=20261214、force 不填（默认 "0"）、limit 不填；记录 dispatch 时刻与新 run id，并注明「schedule 未出现、手动兜底」，schedule 缺席原因（未启用/延迟/跳过）未核实前不要下结论。只兜底一次，不要连点。
- [ ] run 进行中看步骤：1 Set up job、2 checkout、3 setup-python、4 pip install、5 `Run cd crawl && python auction.py`（146 失败即第 5 步、256s 后失败；全市场采集本身要数分钟，短时 in_progress 不是卡死）。不要取消进行中的 run。

### 主跑结束后（约 09:45–10:30 内）

- [ ] 记 conclusion（success/failure）、各步 conclusion 与第 5 步时长；failure 时先抄 Actions 日志 stderr 原文（PAT helper 无 logs 子命令，须看页面；拿不到原文写「日志原文未核实」，禁止凭步名猜原因——146 教训）。
- [ ] 查日志有无 `WARN no auction rows, series only`，按下一节判定 recs=0 属于哪一类。
- [ ] 查 Release `auction`：`aucseries_202612.parquet` updated_at 是否晚于基线 2026-12-10T19:08:30Z、size 是否变化；`auc_202612.parquet` 同查。只更新 series、auc 未更新且日志有 WARN＝预期内（正式撮合未入库），不要判失败、不要喂第64项记录器，等 16:30 补跑。
- [ ] 若 auc 已更新：下载核对是否含 12-14 行且 auc_price 非空（字段 auc_price/auc_vol_lots/auc_orders，144 口径）；含行才算正式撮合到手。auction-0930 当日文件（research/data/auction/）只作 open 价交叉核对，不替代 auc。

### 16:30 补跑后（当日最终验收）

- [ ] 同 09:30 流程查 schedule run（created_at 约 2026-12-14T08:30Z）；约 16:45 仍无则同样只手动兜底一次（date=20261214、force/limit 不填）并记录。
- [ ] 验收三件套，缺一不算首跑通过：① run conclusion=success；② Release `auc_202612.parquet` updated_at 为 12-14 且含 12-14 行、auc_price 非空；③ `aucseries_202612.parquet` updated_at 为 12-14。三件套齐了才把 auc 喂第64项记录器 `--auction-parquet`。
- [ ] 若 16:30 后 auc 仍无 12-14 行：按失败记录模板留档，结论写「正式撮合未入库/未核实」并区分证据等级，不要用 series 或 auction-0930 的 open 冒充 auc_price 补数。

## recs=0 如何判定

| 现象组合 | 判定 | 处置 |
|---|---|---|
| success＋日志 `WARN no auction rows, series only`＋只更新 aucseries | 正式撮合 recs=0（TDX opening_match_history 当日正式撮合未入库），过程快照已存；预期内，非失败 | 等 16:30 补跑补正式撮合；09:30 这份不得标正式撮合、不得喂 64 |
| success＋无 WARN＋auc 与 aucseries 均更新且 auc 含 12-14 行 | 正式撮合已入库，首跑主跑通过 | 16:30 仍按清单复验（upsert 去重口径，144） |
| failure＋第 5 步＋日志 `SystemExit: no auction rows`（新版逻辑下） | a 与 s 双空：正式撮合与过程快照都没拿到，指向 TDX 7709 当时无数据 | 抄日志原文留档；不要立即重跑连试，等 16:30 补跑再看；16:30 仍双空则升级记录、查 TDX 源（原因未核实前不改脚本） |
| failure＋失败步不是第 5 步，或 stderr 不是 no auction rows | 与 recs=0 无关（环境/依赖/其他异常） | 按日志原文分类记录，不要套 146 的 recs=0 结论 |
| success＋无 WARN＋但 auc/aucseries 均未更新 | 自相矛盾，未核实 | 先核对看的是不是 12-14 的 run 与 Release 基线，再记录待查；不要判通过 |
| 约 09:45 无任何 crawl-auction run | schedule 未触发，原因未核实（未启用/延迟/跳过均可能） | 手动兜底一次（上文），并回头查 Actions 启用状态 |

注：12-11 那次 failure 是旧版 `if a.empty: raise SystemExit("no auction rows")` 在午间 recs=0 时触发（强证据、日志原文未核实，146）；新版已改双空才退出，所以 12-14 若再现 failure，不能默认还是同一个原因，必须看日志原文。

## 失败记录模板（照抄填空，查不到写「未核实」）

```text
日期/时点：2026-12-14 __:__（09:30主跑 / 16:30补跑 / 手动兜底）
run id / run_number / attempt / event：
created_at / updated_at（UTC）：
conclusion：success / failure / 无run
失败步骤（编号+名称+时长）：
日志关键行原文（WARN / SystemExit / 其他 stderr，抄原文；拿不到写未核实）：
Release auc_202612.parquet：size __ updated_at __ 含12-14行 是/否/未核实
Release aucseries_202612.parquet：size __ updated_at __
auction-0930 备查：有/无当日文件，open 交叉核对结果（只记，不替代）
判定：预期内recs=0 / 双空 / 非recs=0异常 / schedule未触发 / 未核实
已做处置：（只写实际做过的，如手动兜底一次的时间）
下一步与时点：（如等16:30补跑 / 次日09:30再验）
```

## 禁止动作

- 不重跑刷绿：同一时点不连点 dispatch、不对 failure run 反复 re-run 试运气；兜底只一次且必须记录（403/429 停并记录，不绕过、不重试风暴）。
- 不改规则凑通过：首跑当日不改 yml 定时、不改 auction.py 空表逻辑、不放宽验收三件套；发现口径问题先记录，改动另开项、另日验证。
- 不冒充数据：force=1 非交易日强跑产物、limit 测试产物、series 过程快照、auction-0930 的 open，都不得标成 12-14 正式撮合或喂第64项。
- 不手动改 Release 资产、不删旧资产、不拿 12-10 基线文件顶替当日文件。
- 不动真钱、不下单；不推任何令牌、密码、邮件、持仓；数字与原因不确定写「未核实」，不编日志原文。

## 未核实清单

- Actions 里 crawl-auction 是否启用（helper 无此查询，须 12-14 09:25 前人工确认）。
- 12-11 16:30 schedule 未见运行的原因；GitHub cron 12-14 实际延迟量。
- 12-11 failure 的 Actions 日志 stderr 原文、当时 dispatch 输入值、run_number 1 的结果（146 遗留，本项未重查日志）。
- 12-14 首份真实 auc 文件字段与脚本头自述是否一致（须当日产物落地后核对）。

## 结论一句

12-14 首跑按「09:25 前确认启用与基线→09:30 查 schedule run（09:45 无则手动兜底一次）→看第5步与 WARN 判定 recs=0 类别→16:30 补跑后以 run success＋auc 含 12-14 行＋aucseries 更新三件套验收」执行，recs=0 只存 series 属预期内不算失败、双空或非第5步失败必须抄日志原文留档，且禁止重跑刷绿/改规则/冒充数据——无过线候选（本项为处置清单，不产生候选）。
