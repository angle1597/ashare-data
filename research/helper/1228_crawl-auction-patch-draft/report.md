# 第1228项：crawl-auction 修复补丁草案（1223 设计落成 auction.py 单日分支 diff＋本地单元模拟）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫补丁草案＋本地单元模拟（非回测；不推仓库、不 dispatch、不改 workflow、不改 HELPER_TODO/SUMMARY、不下单） |
| 样本数（笔数／独立周数） | 不适用（模拟项）；19 个场景运行 T1–T16（含 T8a/T8b、T12b、T13b）＋diff 文本自检，共 checks=51 |
| 区间 | 证据时点 2026-12-13；模拟合成日历 2026-11-20..2027-01-01（工作日=交易日，合成长假 2026-12-24..31 共 8 日） |
| 宇宙与 ST/退市口径 | 不适用（补丁草案项；真实脚本宇宙为主板 `is_main`，本项未改未测） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（模拟项） |
| 逐年 | 不适用（模拟项） |
| 按周等权 t 值 | 不适用（模拟项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 对照组=1223 旧逻辑结论（10 场景静默丢 8 日）；本项只测新草案逻辑，静默丢日 0，t 值不适用（确定性模拟非抽样） |
| 滚动样本外（前3年定参测下一年） | 不适用（模拟项；唯一参数 MAX_GAP=15 交易日承 1223 设计上限，未调参） |
| 试了多少组参数 | trials=0（0 组回测参数；耗时估算为参数化公式扫描 L 五档，非调参） |
| 结论一句 | 1223 设计已落成只动 `crawl/auction.py` 的 unified diff 草案（109 行，本地副本 91→171 行），本地模拟 19 场景 checks=51/fails=0、静默丢日恒 0，MAX_GAP=15 耗时上界参数化估算在假设下不超 120 分钟 timeout（假设未核实）；无过线，未 dispatch、未推仓库。 |

可复跑命令：`python3 run.py > output.txt`（本目录；纯本地模拟不联网；`patch_draft.diff` 须与 run.py 同目录，run.py 会自检 diff 文本）

## 1. 草案构成（patch_draft.diff，只动 crawl/auction.py）

基线为本地只读副本 `~/workspace/ashare-data/crawl/auction.py`（91 行，sha256=41a23389e350…，本轮前后哈希不变、未改原文件）；单日分支在本地 :79 `d=target_date(); exit_if_not_trading(d); days=[d]`，与 1223 证据一致。注意：1223 引用的仓库版行号（upsert 在 :91-95）与本地副本（upsert :86-90、publish :91）不完全一致，本地副本可能落后于仓库 HEAD——diff 对本地副本已验证可干净应用（`patch -p1` 成功且与目标文件逐字节一致、`py_compile` 通过），对仓库 HEAD 的可应用性**未核实**，落地时须先对 HEAD 重生成或容忍 context 偏移。

草案四块（承 1223 设计，逐项对应）：

1. **缺口回补**：新增 `MAX_GAP=15`、`plan_days(c, exec_day, have)`——`gap=(资产 max_date, 执行日]` 内交易日，`days=gap ∪ {执行日若交易日}`（同日第二档重抓当日补正式撮合，upsert 按 date+code 去重天然幂等）；`len(gap)>15` 响亮失败 `LOUD_FAIL_GAP`（退出码 1）。schedule 路径不再调用 `exit_if_not_trading`，迟到跨日/周末/假期首跑自动回补；正常日只多读资产 date 列，抓取日数与旧逻辑相同。
2. **合法 SKIP**：`days` 为空（非交易日且无缺口）才打印 `SKIP_NO_GAP` 并 `SystemExit(0)`——这是草案里唯一的 SKIP 型绿灯，与正常抓完的 exit 0 可 grep 区分。
3. **响亮失败（退出码 1，`SystemExit(字符串)`）**：手动 `DATE` 非交易日且无 `FORCE=1` → `LOUD_FAIL_DATE`（治填错参数假成功）；资产读不到/为空 → `LOUD_FAIL_ASSET_MISSING`（拒绝猜缺口，首次建仓先手动 backfill）；交易日历不可用 → `LOUD_FAIL_CALENDAR`（不退回工作日猜测）；历史缺口日源站无正式撮合行 → `LOUD_FAIL_EMPTY` 且**发布前**失败（max_date 不越过缺口，下跑重试/人工处置，代价是同批好数据也不落盘、需重抓）；全空 → `LOUD_FAIL_EMPTY`（原 `no auction rows` 同为非 0）；schedule 路径带 `LIMIT/CODES_SHARD` → `LOUD_FAIL_PARTIAL`（防部分抓取被误记整日捕获，测试须带 DATE/START——这是新增行为约束，落地前须确认无现行 schedule 依赖）。当日正式撮合未入库但 series 有数（09:30 档）→ `WARN_TODAY_FORMAL_PENDING` 警告不失败、series 先落盘，16:30 档按缺口重抓当日；为此顺带给 `a.groupby` 加了 `a.empty` 守卫（series-only 当日 a 可为空，原代码此处会崩——本地模拟审查发现）。
4. **403/429 停**：`_asset_dates` 自行调 `gh release download`（绕开 common.py `fetch_asset` 吞错误的问题，不改 common.py），stderr/stdout 含 403/429 立即 `RATE_LIMIT_STOP` 退出码 1、不重试；抓取后 `err` 列含 403/429 同样发布前停。读执行月往前 3 个月 `auc_YYYYMM.parquet` 的 date 列（覆盖 15 交易日缺口跨月）；某月下载非限流失败则试更早月份，3 个月都读不到按资产缺失响亮失败（下载失败与真不存在仍不可完全区分，但两种情形都不猜缺口、都响亮，语义安全）。

未覆盖/已知限制（写明）：max_date 之前的**内部空洞**（某日丢了但更晚日已捕获）本草案不自愈，承 1223 设计；每日期只校验正式撮合行数 >0，部分股票失败（err 占比高但非 403/429）不拦截；series 缺失不校验；`publish` 上传重试中的 403/429 在 common.py 内、本草案未改；日历只用 eltdx `c.workdays`（与 START 分支一致），不用 common.py 的 baostock 兜底，失败即响亮。

## 2. 本地单元模拟结果（数字源于 output.txt）

run.py 等价实现草案逻辑（`plan_days` 与 diff 同构，失败语义/分支顺序对应），19 场景逐一断言静默丢日=0（丢日只允许伴随 exit 1 响亮失败；output.txt 中 fetched 为落盘日，响亮失败整批不落盘故为 []）：

- 正常/重复：T1 正常周一只抓当日；T2 同日第二档重复跑仍只抓当日、捕获集去重；T16 连丢 3 日一次回补 4 日、次跑幂等只抓当日。
- 缺口边界：T3 缺 1 日迟到周二回补 [周一,周二]；T4 缺 15 日（=MAX_GAP）全抓 15 日 exit 0；T5 缺 16 日 `LOUD_FAIL_GAP` exit 1、零抓取不发布。
- 迟到/SKIP：T6 周五迟到周六仍回补周五；T7 周末无缺口 `SKIP_NO_GAP` exit 0；T8a 假中无缺口 SKIP、T8b 假前日迟到假中回补假前日。
- 限流/空数据/资产：T9 403、T10 429 均 `RATE_LIMIT_STOP` exit 1 零抓取；T11 历史缺口日源站空 → `LOUD_FAIL_EMPTY` 整批不发布；T12/T12b 资产缺失/为空响亮失败。
- 手动/当日 pending/日历：T13 DATE=周六无 FORCE 响亮失败、T13b FORCE=1 跑单日；T14 当日 pending 警告 exit 0、16:30 档重抓补齐；T15 日历失败响亮失败。
- diff 文本自检：必需 token（MAX_GAP=15、SKIP_NO_GAP、RATE_LIMIT_STOP、403/429 判断、各 LOUD_FAIL、plan_days、_asset_dates、SystemExit(0)）全在；文件头仅 `a/crawl/auction.py → b/crawl/auction.py`，不含 workflow/common.py。

合计 **checks=51，fails=0，静默丢日总计 0**（对照 1223 旧逻辑 10 场景静默丢 8 日）。

## 3. MAX_GAP 耗时上界估算（参数化，假设未核实）

1223 证据无单日实测耗时（明说未核实），故不编实测，只给公式：`run()` 把 stock-days 入队、NCLI 线程并行，每 stock-day 两次调用（opening_match_history＋series），耗时 ≈ `ceil(N_codes×days/NCLI)×L`，L=单 stock-day 两次调用合计墙钟。已核实：NCLI=12（本地源码默认值）、workflow timeout=120 分钟（1223 证据）。未核实假设：N_codes=3400（主板量级，当日实际 codes 数未核实）、L 各档取值。output.txt 计算：

| days | stock-days | L=0.1s | L=0.2s | L=0.5s | L=1.0s |
|---|---|---|---|---|---|
| 1 | 3400 | 0.5min | 0.9min | 2.4min | 4.7min |
| 15（MAX_GAP 上界） | 51000 | 7.1min | 14.2min | 35.4min | 70.8min |

15 日缺口在 120 分钟内跑完的盈亏平衡 L=1.69s/stock-day（N_codes=3400 假设下）。即除非单 stock-day 平均墙钟超过约 1.7 秒，MAX_GAP=15 不撞 timeout；但 L 与 N_codes 均**未核实**，落地前须用现行 workflow 日志里 `run()` 已打印的 `done N stock-days in Xs` 一行标定真实 L 再定 MAX_GAP（1223 同此要求）。公式未计 series 点数膨胀、线程争用、源站限速与 upsert/publish 开销，上界偏乐观，写明。

## 未核实

- 本地 auction.py 副本与仓库 HEAD 是否一致、diff 对 HEAD 可应用性：未核实（行号与 1223 引用有出入，见 §1）。
- 单日全主板真实耗时、实际 codes 数、TDX 历史竞价可回补期限：未核实（承 1223）。
- 草案未落地：未推仓库、未改 workflow/common.py、未 dispatch，模拟通过不等于生产已修复；`LIMIT/CODES_SHARD` 新增拦截与现行 schedule 的兼容性未核实。

无过线候选（补丁草案项不产生候选）；未推送、未改 HELPER_TODO/SUMMARY，不下单不动真钱。
