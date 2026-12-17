# 5735 腾讯端点出处本地证据搜寻实证：A1 出处本地可核实（akshare 1.20.76 双端点），探活仍 NO-GO

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 本地证据搜寻项，无真抓样本：搜 `~/workspace/*_task` 720 个目录（排除本项）共 2149 个文件（report.md/run.py/output.txt）+ 本地已装 akshare 2 个源码文件；纸面 62/548/632 各 0/30 不变 |
| 区间 | 本项不联网（socket 封禁）；既有探活记录标注区间 2026-12-08..12-16（5660/5665/5670 report 原文）；端点今日是否仍有效未核实（本项未真抓） |
| 宇宙与 ST/退市口径 | n/a（出处搜寻项）；PIT isST 缺口与 HOLD 不变，不回填不解冻 |
| 入场与离场时点 | n/a（无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为机检 7/7 PASS：5660 完整 URL 与 akshare 源码逐字一致、第二端点存在、5670 双 host 各 10 次全 200、三处版本/模块一致、函数名命中目录恰 4 个、5680/5685/5720/5725/5730 本地均不存在、mock 链无腾讯系真实 URL |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | **A1 blocker 的出处证据本地存在**：akshare 1.20.76 源码字面记双端点（kline `https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get` + weekTrends `https://web.ifzq.gtimg.cn/other/klineweb/klineWeb/weekTrends`），5660 report 完整 URL 与源码逐字一致，5670 实测双 host 20/20 HTTP 200；但无腾讯官方文档出处、endpoint_id 未定版、且单只调用实为 2 次 HTTP 与 5730 探活 max_requests=1 形状冲突须先裁决，探活仍 NO-GO，formal_pass=0 |

可复跑：`cd ~/workspace/5735_task && python3 run.py > output.txt`（exit=0、7/7 PASS、复跑 diff 逐字一致；纯本地只读，无外部依赖；注：720/2149 计数为本轮运行时本地快照，后续新增 task 目录会使计数变化，证据判定不依赖该计数）。

formal_pass=0（证据搜寻项，不涉及过线候选，不跑五线/分半；只写本地 5735_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不真抓、不动真钱/不下单）。

## 背景与矛盾点（5730 A1）

- 本轮先经 PAT 拉仓库 `research/helper/5730_task/report.md`：段A A1「端点出处」状态 unverified，要求「查官方文档或既有已核实代码出处并记录版本/日期；禁凭记忆拼 URL（本地 5720/5725 均无真实端点记录）」，并称 A1 为首要 blocker。
- 本地核查：5720/5725/5730 目录本地均不存在（5730 仅仓库有），5730 该句在其所述范围内成立；但更早的 5660/5665/5670 探活链本地俱在且记有真实出处——5730 的「无记录」是范围限定结论，不能外推为本地全无出处。本项即补这段搜寻，不编 URL、不真抓。

## 搜寻清单（原样出自 output.txt）

- 范围白名单：`*_task/{report.md,run.py,output.txt}` 720 目录/2149 文件 + akshare 源码 2 文件；明确不扫 custom-connectors/.env/密钥类文件/data-3y/custom-skills/goals，命中只报文件名与计数，证据行只摘 URL/host/版本/模块白名单模式，未搜出或记录任何令牌密码。
- 关键词命中文件数：`stock_zh_a_hist_tx` 9、`proxy.finance.qq.com` 8、`ifzqgtimg` 1、`gtimg` 5、`newfqkline` 1、`腾讯` 17。
- 含函数名的 task 目录恰 4 个：5660/5662/5665/5670；含完整 path（ifzqgtimg/newfqkline）的只有 5660 report.md 1 个文件。
- 任务点名的 5680/5685 本地目录不存在（仓库侧是否有记录本项未核实；5700 report 亦称 5680/5685 两批构成未核实）；mock/守卫链 5695/5700/5705/5707 腾讯系真实 URL 均为 0 个。

## 证据分级

| 级 | 对象 | 证据 |
|---|---|---|
| A | 本地 akshare 1.20.76 源码 | `akshare/stock/quote/stock_hist_tx.py` 函数 `stock_zh_a_hist_tx` 定义 + kline url 赋值字面（sha256 `41a66b7f…b59ab5`）；`akshare/index/index_stock_zh.py` weekTrends url 赋值字面（sha256 `960c31f3…893e0c7e`）；dist-info Name=akshare Version=1.20.76 |
| A | 5660_task | report 记完整 kline URL，与源码逐字一致（机检）；output 记版本 1.20.76/模块 `akshare.stock.quote.stock_hist_tx`/源码含 host=True；5/5 探活命中 |
| A- | 5670_task | output 实测 HTTP 20 次：proxy.finance.qq.com 10 次全 200 + web.ifzq.gtimg.cn 10 次全 200；版本/模块同上；report 无完整 path |
| B | 5665_task | output 版本/模块/源码含 host 同上，5/5 冷门/ST 探活命中；report 无完整 URL |
| C | 5662/5667/5672_task | 仅转述 5660/5665/5670 结论，无新出处 |
| D | 5695/5700/5705/5707_task | mock/守卫链，无腾讯系真实 URL |
| D | 5680/5685/5720/5725/5730_task | 本地目录不存在，本地无记录（不等于仓库无） |
| D | 腾讯官方文档 | 本地搜寻范围内无官方文档出处记录，其存在与否未核实 |

出处链（函数名→库→URL→实测）：`akshare.stock_zh_a_hist_tx`（模块 `akshare.stock.quote.stock_hist_tx`，版本 1.20.76）→ 内部先调 `get_tx_start_year`（weekTrends 端点）再调 kline 端点，kline 请求 params 键源码字面为 `_var`/`param`/`r`（值语义与 `r` 硬编码出处未核实，本项不摘录值）→ 5660/5665 各 5/5、5670 10/10 探活命中且 20/20 HTTP 200。

## 对 A1 的判定与新冲突

- A1 要求「官方文档**或**既有已核实代码出处 + 版本/日期」：本地证据满足后一分支的证据面（代码出处=akshare 1.20.76 源码双端点+sha256，版本三处一致，探活区间标注 2026-12-08..12-16）。故 A1 不再是「无出处可查」，而是「出处已定位、待 endpoint_id 定版确认」；本项不擅自宣布 A1 过线，定版与放行仍须人工（5730 A14 不变），段A 其余项未补前探活仍 NO-GO。
- 新冲突（须裁决后才能定探活形状）：5730 探活计划 max_requests=1，但实证单只调用=2 次 HTTP（weekTrends + kline，5670 逐次记录）。两条路二选一、未核实哪条合规：①直调 kline 端点 1 次（跳过 start_year，须另行核实 params 构造与 `r` 值出处，属 A2）；②修订探活计划为 1 只 2 请求并重过形状校验。本项只摆证据不裁决。
- 完整 URL 仅 5660 一处记录、weekTrends 完整 URL 本地 task 记录中无（只有 host），两端点完整字面目前靠 akshare 源码单点支撑；若库升级/源码变更，出处须以 sha256 复算为准（run.py 已内置复算）。

## 未核实 / 边界

- 腾讯官方文档出处、端点今日有效性、服务条款/限流阈值、params 值语义、5680/5685 仓库侧记录——均未核实（本项不联网、不真抓）。
- 本项只搜寻分级：未探活、未全量、未回填、未解冻、未推仓库、未改 HELPER_TODO；62/548/632 纸面 HOLD 0/30 维持。下一步若推进：先裁决 1 请求 vs 2 请求形状 + endpoint_id 定版，再补段A 其余项申请单只探活。
