# 5728 09:32 留痕写入方最小设计副本干跑：5718 唯一写入方/5723 真查预期下写入方接口/原子写/四路字段副本 mock 干跑（只副本不武装不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 设计 mock 干跑项，无新样本。checks=40，passed=40/40（正例 8：mock 写入完整 4 行/产物合 5723 真查预期/渲染逐字确定/无 tmp 残留/二次写拒绝且原字节不变/link 前崩溃目标缺席/预存未知文件字节保留/源账本 SHA 不变；负对照 32）；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑模板日 2026-12-17 09:32（Asia/Shanghai）；前置 5713 四路字段定版、5718 唯一写入方/十门、5723 事后真查预期 |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5713/5718/5723），ledger62 预期仍 REJECT 未武装 |
| 入场与离场时点 | 本项不产生入场/离场；锚写入时序：父级宣布武装→唯一写入方 09:32 一次原子创建→退出→5723 只读真查（本项只在临时副本模拟，未武装、未安装写入方） |
| 成本 0.25%/0.5%/1% | n/a（设计干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为 mock 正例 vs 32 个负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 写入方最小设计副本 mock（本项未武装、未部署）：调用方不传路径、只传结构化四路 rows，写入方按 5713 冻结规格校验后自行渲染，同目录 tmp+fsync+`os.link` 原子 create-once（出现即完整、已存在即拒绝且保留证据、link 前崩溃目标缺席不留半成品），未武装/非交易日/非唯一写入方/时钟非 09:32/四路任一缺陷一律拒绝且不创建任何文件、状态未知判未核实/NO-GO，产物合 5723 武装+退出后真查预期；副本干跑 40/40，源账本 SHA 前后不变，formal_pass=0 |

可复跑命令：`cd research/helper/5728_task && python3 run.py > output.txt`（本地实跑 exit=0；run.py 只写临时副本目录、源账本仅读 SHA，不联网、不写源文件、不武装、不真抓、不下单；输出确定性，无当前时间戳。mock 中 `armed_declared=True` 仅为模拟参数，不构成武装宣布）。

formal_pass=0（设计干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 写入方接口（最小设计，run.py IFACE 行）

`write_trace(root, date, clock_date, clock_hhmm, writer_id, armed_declared, trading_day, rows) -> (status, detail)`

| 设计点 | 定版 |
|---|---|
| 路径 | 调用方不传路径/文件名，写入方由 `date` 派生 canonical `trace_<date>_0932.log`（真实根 `research/helper/trace/`，5713；mock 根=临时副本目录，真实目录是否已建未核实）；`date` 须严格 `YYYY-MM-DD` 且=时钟日期，派生路径天然挡穿越/旧日期冒充 |
| 唯一写入方 | `writer_id` 须=5718 拟名 `daily-pick-0932-trace-writer`（实际身份/权限未核实）；人工/第二写入方/空 id 一律拒绝 |
| 状态门 | `armed_declared`/`trading_day` 三态：True 才继续，False 拒绝（未武装/非交易日），None（未知）判「未核实/NO-GO」；写入方不得自武装，宣布权在父级（5718 G10：留痕武装≠源账本武装） |
| 时钟门 | `clock_hhmm` 须严格 `09:32`（容差未核实，沿 5718 严格口径）；09:31 早写/09:40 迟写拒绝 |
| 四路入参 | 结构化 rows（恰 4 个 dict，顺序 ledger62/slip/548/632）；每路键集须与 5713 必填字段逐字相等（多键如 `order=`、缺键如 slip 缺 `exit` 均拒绝），verdict 冻结 REJECT/REFUSE/HOLD/HOLD 不可由调用方翻转 |
| 字段钉死 | `appended/today_row/counted/counted_sum/measured_today=0`、`paper=0/30`、`exit=none` 逐值校验；任一非零拒绝——写入方无落账/下单能力（5718 G7） |
| 文本卫生 | `reason`/`note` 须单 token（`[A-Za-z0-9_./-]+`，挡空格字段注入与换行伪造第 5 行），且全行不得含危险字样 `armed=True`/`MEASURED_0932`/`order=`/`counted=1`/`counted_sum=1`/占位 `<TRACE_FILE` |
| 渲染 | 写入方按冻结字段序自行渲染 4 行（调用方不传自由文本行），渲染确定性、逐字可复现，产物即 5723 C06 恰 4 行+C08 exit=1 的真查对象 |
| 返回 | `written_mock` / `refused`+原因码 / `未核实/NO-GO`；拒绝时不创建任何文件（目标与 tmp 均无），不留半成品供误判 |

## 原子写（create-once，禁覆盖/追加/补写）

1. 目标已存在→直接拒绝 `preexisting_preserve_evidence`，原字节不动（未知写入方证据保留，沿 5718/5723 异常处置）。
2. 同目录建 tmp（`.trace_<date>_0932.log.tmp-<writer_id>`，O_EXCL）→写完整 4 行→`fsync` tmp。
3. `os.link(tmp, target)`：原子出现——目标要么不存在、要么完整 4 行，真查方永不见半成品；竞态下目标已被他人创建则 link 失败、拒绝并清 tmp、保留对方文件。
4. `unlink` tmp→`fsync` 目录，落盘闭环；成功后目录内仅 canonical 文件、无 tmp 残留。
5. link 前崩溃（mock failpoint 模拟）：目标缺席、仅留孤儿 tmp——5723 真查按状态判（武装+退出后缺席=异常），不会把半成品误判合规；孤儿 tmp 的真实处置/清理权未核实，不得由真查方顺手改删证据。

## 副本 mock 干跑结果（output.txt SCENARIO 行，40/40）

- 正例（8）：mock 写入完整 4 行；产物合 5723 武装+退出后预期「符合预期fail-closed」（C06 恰 4 行、C08 无命中）；渲染与 5713 模板逐字一致；成功后无 tmp 残留；二次写拒绝且原字节不变；link 前崩溃目标缺席（仅孤儿 tmp）；预存未知写入方文件拒绝且字节保留；四源账本（5611/5630/5631）SHA 前后不变。
- 负对照拒绝且不创建任何文件（30）：未武装、非交易日、错/第二/空写入方、09:31 早写、09:40 迟写、日期与时钟不符、坏日期格式、日期穿越 `../`、缺路 3 行、多路 5 行、路序交换、verdict 翻 PASS、counted=1、counted_sum=1、paper=1/30、appended=1、today_row=1、measured_today=1、缺/空 reason、缺 note、slip 缺 exit、多键 `order=buy`、note 含 `armed=True`、占位 reason、reason 换行注入、note 空格字段注入、rows 非 list。
- 负对照判「未核实/NO-GO」（2）：武装状态未知、交易日历未知（均不创建文件）。

## 未核实与边界

- 父级是否已武装/宣布、实际写入方身份与权限、canonical 目录 `research/helper/trace/` 是否已建及权限、当日是否交易日、写入时间容差、孤儿 tmp 处置、异常停用路径是否实现、当日 09:32 实际留痕是否存在：未核实。本项为写入方最小设计建议，未部署、未武装；设计通过不等于可武装，武装仍须 5718 十门全绿+父级宣布。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未写任何源账本、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
