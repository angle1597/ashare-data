# 第1238项：crawl-auction hunk2 重生成草案（以 1233 HEAD 版为基线，合并空守卫语义）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫补丁 diff 草案重生成＋本地模拟（非回测；不推仓库、不 dispatch、不改 workflow、不下单） |
| 样本数（笔数／独立周数） | 不适用（模拟项）；25 个模拟场景（P1–P9 plan_days 真代码抽取、A1–A4 _asset_dates 真代码抽取、S1–S12 尾段镜像）＋apply 实测＋文本自检，checks=68 |
| 区间 | 基线为 1233 于 2026-12-13 02:14 CST 只读拉取的仓库 HEAD `crawl/auction.py`（blob sha `bae85087ccc7dccc6057d9e3e1595472f4720fd1`，97 行）；模拟合成日历 2026-11-20..2026-12-28（合成长假 2026-12-24..31） |
| 宇宙与 ST/退市口径 | 不适用（补丁草案项；真实脚本宇宙为主板 `is_main`，本项未改未测） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（模拟项） |
| 逐年 | 不适用（模拟项） |
| 按周等权 t 值 | 不适用（模拟项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（确定性模拟非抽样；对照基线=1233 判定不可应用的 1228 草案 hunk2 冲突 5/15 行） |
| 滚动样本外（前3年定参测下一年） | 不适用（模拟项；唯一参数 MAX_GAP=15 交易日承 1223/1228 设计，未调参） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 以 HEAD 97 行版为基线重生成的完整 diff 草案（124 行、2 hunk，patched 185 行）对 HEAD 副本 `git apply --check`／`patch --dry-run`／实 apply 双法均 exit 0 且结果逐字节一致、`py_compile` 过，25 场景模拟 checks=68/fails=0、静默丢总计 0；无过线，未推仓库、未 dispatch、未改 workflow。 |

可复跑命令：`python3 run.py > output.txt`（本目录；离线，读同目录 `head_auction.py`＋`patch_draft.diff`，数字源于 output.txt）

交付文件：`report.md`＋`run.py`＋`output.txt`＋`patch_draft.diff`（124 行，sha256=`a41f9f6521f7a8be9c71be8623a01755495576a6bacc184c0c7c962b6eef1193`，只动 `crawl/auction.py`）＋`head_auction.py`（1233 HEAD 副本，97 行／4525 字节，sha256=`783ac71581e52e50fe635b9ebba67d4fb698173bfa9a80ebfb6886943d883281`，不含令牌）。

## 1. 按 1233 七条清单的重生成（逐条对应）

1. **换基线**：以 HEAD 97 行版为基线；hunk1 `@@ -9,6 +9,64 @@` 与 1228 原样（MAX_GAP/_is_workday/_asset_dates/plan_days），hunk2 重做为 `@@ -75,20 +133,50 @@`，旧侧覆盖 HEAD:75–94（START 分支→series upsert 前）。
2. **空数据语义合并、勿双写**：全空失败只一条——HEAD:82 `if a.empty and s.empty` 保留、文案改为 `LOUD_FAIL_EMPTY no auction rows`（patched 中该守卫 count=1，output.txt 实测）；当日 pending 警告统一为一条 `WARN_TODAY_FORMAL_PENDING no auction rows, series only missing=… series rows=…`，保留 HEAD:87–88 实测注释（9:30 主跑未入库、2026-12-11 午间 recs=0、16:30 补跑）。缺口批中仅当日 pending（已有历史有效行）走同一 token 的另一分支打印。
3. **删草案 groupby 守卫**：1228 的 `(a.groupby… if not a.empty else [])` 已删（文本自检 `(a.groupby` 不在 patched），保留 HEAD if/else 结构，条件改为 `a_pub.empty`（见 §2 新增一）。
4. **插入点**：发布前校验插在 `run()` 之后、任何 upsert/publish 之前（output.txt 顺序实测：RATE_LIMIT_STOP@6438、LOUD_FAIL_SERIES@7231、首个 upsert@8143）；HEAD errors print 保留在校验之后、upsert 之前。顺序：err 列 403/429→`RATE_LIMIT_STOP`；历史日无正式撮合→`LOUD_FAIL_EMPTY`；全空→`LOUD_FAIL_EMPTY`；series 缺日→`LOUD_FAIL_SERIES`（见 §2 新增二）。
5. **保留 HEAD 尾部**：series 分支、publish、末尾空行原样作 context，未改。
6. **复验**：`git apply --check`＋`patch --dry-run` 双 exit 0、双法实 apply 逐字节一致、patched 185 行 sha256=`c43efba32ae5d1533ebc9f29d5159fa09aabca7429c3f8b7b719d5dde56a45a3`、`py_compile` 过、场景重跑含当日 pending 三变体（S2/S3/S4）、diff 只动 `crawl/auction.py`（文件头实测，不含 workflow/common.py）。
7. **落地前另核两件**：common.py HEAD 版 `DATA`／`ON_GH`／`gh` 签名、现行 schedule 无 `LIMIT`／`CODES_SHARD` 依赖——本项未拉取，仍**未核实**（见 §4），父级落地前须核。

其余承 1228 语义不变：MAX_GAP=15 缺口回补、合法 SKIP 仅 `SKIP_NO_GAP`+`SystemExit(0)`、手动 DATE 严格化 `LOUD_FAIL_DATE`、资产缺失/日历失败响亮失败、schedule 路径 `LOUD_FAIL_PARTIAL` 拦截 LIMIT/CODES_SHARD、资产下载与源站 err 双路 403/429 停不重试。

## 2. 重生成时新增两处防静默丢（超出 1233 清单，写明理由）

- **err 行不落盘（`a_pub`）**：`one()` 的 err 行带 `date`；1228 草案当日 pending 且 a 全为 err 行时 groupby 会把 err 行 upsert 进 auc 资产，`_asset_dates` 读 date 列将误判当日已捕获、max_date 越过 pending 日，次日缺口不再含当日——静默丢。重生成版只发布 `auc_price` 非空行（`a_pub`），err 行不落盘；S3 模拟验证当日不记、次档补齐。
- **series 整日缺失响亮失败（`LOUD_FAIL_SERIES`）**：`one()` 吞 series 异常（`pass`），HEAD/1228 均不校验 series；a 有效但 series 整日空时旧语义 exit 0 静默丢过程快照。重生成版在 `want_series` 且日期 ≥2025-07-22（series 起始日，HEAD 注释）时校验每日期 series 有行，缺日发布前响亮失败整批不落盘；`SERIES=0` 与 2025-07-22 前历史日不拦截（S6/S7/S8/S12 验证）。代价：series 源站整日故障时正式撮合也暂不落盘、下跑重抓，宁红勿静默。

## 3. 本地模拟结果（数字源于 output.txt）

三层验证：apply 实测（双法 exit 0＋逐字节一致＋py_compile）；从 patched 文件 AST 抽取真实 `MAX_GAP/_is_workday/_asset_dates/plan_days` 代码执行（stub gh/DATA/ON_GH，非镜像重写）；尾段为 `__main__` 内联代码，用等价镜像函数＋真 pandas DataFrame 模拟（校验顺序/语义与 patched 一致，文本自检绑定 token 与顺序）。

- plan_days 真代码 P1–P9：正常周一、缺 1 日迟到回补、缺 15 日边界全抓 15 日、缺 16 日 `LOUD_FAIL_GAP`、周五迟到周六回补、周末/假中无缺口 `[]` 合法 SKIP、假前日迟到假中回补、日历失败 `LOUD_FAIL_CALENDAR`。
- _asset_dates 真代码 A1–A4：gh 下载 403/429 均 `RATE_LIMIT_STOP`、三月资产全缺 `LOUD_FAIL_ASSET_MISSING`、读资产成功得日期集 {2026-12-04, 2026-12-07}。
- 尾段镜像 S1–S12：正常 OK；当日 pending a 空（S2）/err-only（S3）均 series-only 警告、auc 不记当日、次档补齐；缺口批历史有效+当日 pending（S4）历史落盘当日不记；全空（S5）`LOUD_FAIL_EMPTY`；series 应有却空（S6）`LOUD_FAIL_SERIES` 不发布，`SERIES=0`（S7）与 2025-07-22 前（S8）合法；历史日空 series 有（S9）响亮失败整批不落盘；err 403/429（S10/S11）`RATE_LIMIT_STOP`；批内 series 缺历史日（S12）`LOUD_FAIL_SERIES`。

合计 **SCENARIOS=25，CHECKS=68，FAILS=0，silent_lost_total=0，trials=0**（静默丢定义：intended 日未捕获且全程 exit 0；响亮失败与 pending 后补齐不计）。

## 4. 未核实／残余风险

- common.py／workflow 的 HEAD 现行版未拉取：`DATA`／`ON_GH`／`gh`／`today_cn`／`target_date` 可用性与签名、schedule 参数（LIMIT/CODES_SHARD）兼容性未核实，落地前须核（1233 清单第 7 条）。
- 基线时点后 HEAD 是否有新提交未核实；结论只对 blob `bae85087…` 成立，落地时须重拉比对 sha，若变须再重生成。
- 日级校验残余：单日部分股票 err（非 403/429）但已有有效行时不拦截、series 部分股票缺失不拦截，个股级静默缺失未核实（承 1228 已知限制）；max_date 之前的内部空洞不自愈（承 1223 设计）。
- `publish` 上传重试中的 403/429 在 common.py 内，草案未改；MAX_GAP=15 耗时上界承 1228 参数化估算（假设未核实），本项未重测。
- 草案未落地：模拟通过不等于生产已修复；未推仓库、未 dispatch、未改 workflow/HELPER_TODO/SUMMARY，不下单不动真钱。

无过线候选（补丁草案项不产生候选）。
