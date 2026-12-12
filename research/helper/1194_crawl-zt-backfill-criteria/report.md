# 第1194项：crawl-zt 补齐判据与防复发只读核对（dispatch date=20261211 参数、发布后验收、迟到档防复发）

| P2 固定表 | 值 |
|---|---|
| 类型 | 补齐判据与防复发只读核对（非回测，不 dispatch、不推送、不改 HELPER_TODO/SUMMARY、不下单） |
| 样本数（笔数／独立周数） | 不适用（核对项）；本地 12-11 参考 74 行（zt 53／zb 15／dt 6，dup_keys=0），Release ztpool 资产 1 个，list-runs 最近 5 条中 crawl-zt 1 条 |
| 区间 | 核对时点 2026-12-13（周日）；目标日 2026-12-11（周五，weekday=4）；backfill 窗口 2026-11-01..2026-12-11 |
| 宇宙与 ST/退市口径 | 不适用（核对项）；crawl/zt.py 主板过滤未改，本项不重算信号 |
| 入场与离场时点 | 不适用（核对项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（核对项） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | 0 组（未调参、未改规则；仅对 2 种 dispatch 参数组合做窗口算术） |
| 结论一句 | 补 12-11 的最小正确参数是 dispatch crawl-zt 且 inputs `{"date":"20261211","force":"0","backfill":"0"}`（只抓 12-11 三池 3 个请求、upsert 后发布），backfill=1 只在多日缺失或资产可疑时才值得（41 自然日／30 个工作日／90 个请求）；截至本轮核对 Release 仍未补（资产 size=131348、updated_at=2026-12-10T19:06:36Z 与 1189 基线完全一致，最近 5 条运行中 crawl-zt 仍只有迟到的 #2 schedule），而当前代码/workflow 无任何迟到自愈或验收环节（无 max_date/gap/alert、4 个 step 无 verify、非交易日 SystemExit(0) 绿灯退出），迟到跨日必再丢日，防复发须改代码做缺口回补＋发布后校验，本项只记录未执行。 |

可复跑命令：`~/workspace/venv-paper/bin/python run.py > output.txt`（本目录；PAT 只读 get-file/list-runs/run-jobs/get-release＋本地 `--help` 文本与本地 parquet，stdout 原样存 output.txt；403/429 即停不重试，本轮未触发；绝未 dispatch）

前置：1189 双因结论（本地 skip publish 按设计＋周五 16:00 北京档迟到至周六 08:59 北京、取执行日判非交易日退出）。本轮复核 workflow/zt.py/common.py 的 sha 与 1189 一致（61acb42c7c5c／7671ccefa278／567d2bd600fd，output.txt），即 1189 后代码未改、补齐未发生。

## 1. dispatch 参数判据（只记录，本项未 dispatch）

workflow 输入定义（crawl-zt.yml:3-7、17）：`date`（交易日 YYYYMMDD，空=今天北京时间，default ""）、`force`（1=非交易日也跑，default "0"）、`backfill`（1=回抓最近 40 天，default "0"），经 env DATE/FORCE/BACKFILL 传入 `cd crawl && python zt.py`（yml:23）；PAT helper 的 dispatch 形态为 `--inputs` JSON 对象（output.txt dispatch_help_lines，仅取 --help 未执行）。

- **推荐（最小补齐）：`date=20261211, force=0, backfill=0`。** 代码路径：`target_date()` 解析 DATE=20261211（common.py:20-22，去连字符后 %Y%m%d，故 "2026-12-11" 也可，但按 workflow 描述用 YYYYMMDD）→ `exit_if_not_trading(12-11)`：周五，is_trading 即使 eltdx/baostock 日历都失败也退回工作日判断通过（1189 common.py:25-42），无需 force → `fetch_asset` 下载已有 zt_2026.parquet（zt.py:40，ON_GH 时真下载）→ `days=[d]` 只抓 12-11 一天（zt.py:41）、三池 3 个请求、sleep 0.3s（output.txt params 行）→ upsert 按 [date,pool,code] 去重 keep=last（zt.py:54、common.py:89）→ ON_GH 发布 `--clobber`（common.py:75）。inputs 值用字符串 "0" 与 workflow default 类型一致；传数字是否被 GitHub 强转未核实，不冒这个险。
- **force=1 不用。** FORCE=1 只是绕过非交易日退出（common.py:45-47）；12-11 是交易日周五，force=1 无收益且掩盖日期填错（如误填周末也会硬抓空池）。仅当交易日历把 12-11 误判为非交易日（与周五工作日兜底矛盾，未核实、无证据）时才考虑。
- **backfill=1 是备选不是默认。** `date=20261211, backfill=1` 窗口为 2026-11-01..2026-12-11 共 41 自然日（range(40,-1,-1) 含两端），跳周末后抓 30 个工作日、90 个池请求、sleep 合计 9.0s（output.txt params 行），是最小参数的 30 倍请求量。收益：顺带回补窗口内其它缺日、刷新已有日期（upsert keep=last，源站空返回不删旧行）；代价：源站只保留约 1 个月历史（zt.py:1），窗口前段（11 月初）大概率已超保留期返回空、白抓，且若源站对旧日返回修订/残缺数据会覆盖旧行。适用条件：确认不止 12-11 一天缺失、或资产内容可疑需整体刷新时；只缺 12-11 时用 backfill=0。
- **date 绝不能留空。** DATE="" 时 target_date 取执行日 today_cn()（common.py:22），这正是 1189 迟到丢日的机制；周一 dispatch 空 date 只会抓周一、12-11 仍缺，且 days=[d] 不回补（zt.py:41-43 仅 BACKFILL=1 或资产缺失才展开 40 天）。
- **资产缺失时自动展开。** 若 fetch_asset 返回 None（Release 无 zt_2026.parquet），即使 backfill=0 也自动抓 41 天窗口（zt.py:42-43）；当前资产存在（见下），故 backfill=0 确为只抓一天。
- **时限：** 源站保留约 1 个月（zt.py:1），12-11 数据的精确过期日未核实（「约」字），按字面约至 2027-01-11 前后；核对时点 12-13 距目标日 2 天，窗口充足但不应拖到保留期末端再补。concurrency group=crawl-zt、cancel-in-progress=false（yml:12），dispatch 若撞上 schedule 运行会排队不取消，timeout 60 分钟（yml:16）对两种参数都充足。

## 2. 发布后验收判据（补齐执行者照此验收；本项只定判据）

**补前基线（本轮 output.txt 实测，验收时对照）：** Release `ztpool` 仅 1 资产 `zt_2026.parquet`，size=131348，created_at=2026-12-10T19:06:35Z、updated_at=2026-12-10T19:06:36Z（北京 12-11 03:06，早于 12-11 收盘，内容不可能含 12-11）；最近 5 条运行中 crawl-zt 仅 #2（schedule，success，created_at=2026-12-12T00:59:08Z，zt.py 步骤仅 3 秒），dispatch_in_latest5=1 是 crawl-auction #2 的 failure、与 zt 无关。即截至 12-13 本轮核对，12-11 仍未补、代码未改。本地参考计数：12-11 共 74 行，zt=53／zb=15／dt=6，dup_keys=0（本地 parquet 共 153 行、max_date=2026-12-11，但本地是无资产起步的残缺累积，总行数不可用作 Release 验收值）。

验收分三层，**全过才算补齐**：

1. **运行层：** 出现新的 crawl-zt 运行，run_number>2、event=workflow_dispatch、conclusion=success、created_at 在 dispatch 之后；`cd crawl && python zt.py` 步骤全 success 且时长明显长于 #2 的 3 秒（3 秒=非交易日退出的指纹；backfill=1 时应更久）。run success 本身不构成补齐证据（#2 就是 success 却什么都没发布）。
2. **Release 层：** ztpool 的 zt_2026.parquet updated_at 晚于 dispatch 时刻，且 size≠131348（新增 74 行后通常变大；若 size 恰好不变，必须靠第 3 层内容判定，不许凭 updated_at 放行）；资产仍为 1 个、同名。
3. **内容层（必须下载资产核，PAT helper 无此能力，见未核实）：** ① 含 date=2026-12-11 且三池齐全；② 12-11 行数=74、zt=53／zb=15／dt=6，与本地参考逐池相等（源站事后修订的可能性未核实，若不等须逐 code 对本地参考查差，不许直接判过也不许直接判死）；③ [date,pool,code] 重复键=0；④ 旧日期不丢失：总行数=补前基线行数+74（前提：补前无 12-11 且期间无其它新日期；若 dispatch 时已过 12-14 周一档、max_date 已推进，则改查 12-11 存在性而非 max_date=2026-12-11）；⑤ 12-10 等既有日期计数与补前一致（backfill=0 时不应有任何旧行被改动）。

**判未补齐的分支：** run success 但资产 updated_at/size 未动＝非交易日退出或 skip publish 类空跑，判未补；资产已更新但无 12-11 或计数对不上＝参数 date 填错或源站保留期问题，判未过、查 inputs；run failure 且日志为 all pools empty（zt.py:50）＝源站对该日三池全空，判未补并记录。补前若未下载资产留基线行数，④⑤ 无从核——故执行 dispatch 前应先下载当前资产记录总行数/max_date/逐日计数作基线，本轮因 helper 能力缺失未能代做（见未核实）。

## 3. 迟到档防复发路径（当前缺口证据＋可选改法，均未实施）

**当前缺口（output.txt 原样证据）：** ① 目标日=执行日：schedule inputs 为空→DATE=""→today_cn()（common.py:22），迟到跨北京午夜即抓错日或判非交易日；② 无缺口回补：days=[d] 只抓目标日（zt.py:41），zt.py/common.py 中 max_date/gap/missing/last_trading/prev_trading 计数全为 0，从不读已有资产的 max_date 算缺日，昨天丢了今天不补；③ 失败被绿灯掩盖：非交易日 SystemExit(0)（common.py:50），workflow 仅 4 个 step（checkout/setup-python/pip/zt.py，yml:19-23），verify/max_date/alert/notify/fail 关键词计数全为 0（check 的 1 次是 checkout），无发布后校验、无告警，丢日只能靠人事后发现（1189 即如此）；④ concurrency 排队与 60 分钟 timeout 只防并发冲突，防不了迟到。

**防复发改法（按性价比排序，改代码/改 workflow 均不在本项授权内）：**

1. **缺口回补（根治，改 zt.py）：** fetch_asset 后读已有资产 max_date，目标日改为「最近交易日」，并把 max_date 之后到目标日之间的缺失交易日逐日补抓（上限如 7 天或 40 天）。迟到多久都能自愈，且正常日只多读一次 parquet。
2. **目标日回退（改 common.py target_date 或 zt.py 入口）：** schedule 空 date 时取「不晚于 today_cn() 的最近交易日」而非执行日本身，周六迟到运行会补周五；但若迟到跨多个交易日仍只补最近一天，须与 1 组合才完整。
3. **schedule 默认 backfill（改 workflow env 或 zt.py 默认）：** 每日抓 41 天窗口自带回补，代价是请求量从 3 涨到约 90/日、且源站约 1 个月保留使窗口前段常为空抓；能用但浪费，不如 1 精准。
4. **发布后校验＋响亮失败（改 workflow 加 step 或 zt.py 末尾）：** 发布后核资产 updated_at/max_date 是否达到预期交易日，未达则非零退出（红灯）或告警；同时非交易日退出应区分「计划内周末/假日」与「工作日档迟到落到非交易日」，后者不应 SystemExit(0)。这一条把「静默丢日」变成「可见失败」，应与 1/2 任一组合。
5. **人工 SOP（不改代码的兜底）：** 每日 16:00 北京档后如 17:00 前无 crawl-zt 新运行、或次日晨检发现资产 max_date 落后于最近交易日，立即按第 1 节最小参数 dispatch 缺失日并按第 2 节三层验收；在源站约 1 个月保留期内处理。
6. **单独加次晨 schedule 档无效甚至有害：** schedule 不能传 inputs，次晨空 date 运行在交易日会抓当日盘前三池（空则 all pools empty 红灯、残缺则先发布残缺行、晚间 upsert 覆盖同键但不删多余 code），在周末则重演非交易日退出；必须先有 1/2 的日期逻辑，加档才有意义。

## 未核实（缺失写证据，不编）

- **Release 资产内容基线（总行数/max_date/逐日计数）：未核实。** PAT helper 子命令只有 get-user/get-repo/list-runs/push-file/dispatch/get-run/run-jobs/get-release/download-artifact/get-file（output.txt pat_subcommands），无 Release 资产下载、无运行日志下载；get-release 只给元数据。验收判据第 3 层与补前基线须由执行者在 dispatch 前后另行下载资产核对。
- **schedule 为何迟到约 16 小时 59 分：未核实**（承 1189，helper 无 schedule 延迟/丢弃记录）；防复发改法按「迟到会再发生」设计，不依赖该原因。
- **源站保留期精确截止、12-11 三池计数事后是否被源站修订：未核实**（zt.py:1 仅「保留约 1 个月」）；验收以本地 53/15/6 为参考、差异须查 code 级 diff。
- **dispatch inputs 传数字而非字符串的强转行为、Actions 内 eltdx 日历对 12-11 的判定：未核实**；判据已用字符串 "0" 与周五工作日兜底绕开这两处不确定性。
- **crawl-zt #1 与 12-10 19:06Z 那次发布的触发方式：未核实**（不在最近 5 条内，承 1189），与本项判据无关。

无过线候选（核对项不产生候选）；未 dispatch、未推送、未改 HELPER_TODO/SUMMARY，不下单不动真钱。
