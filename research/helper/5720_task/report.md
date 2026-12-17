# 5720 腾讯合入版首批50真抓前终检2：三缺口副本层闭合、选样/检查点就绪，但真抓入口不存在，开抓 NO-GO

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 终检项，无真抓样本：首批 50 真实 symbol（sh600000..sh600067）× mock source（403 注入 idx10，attempts 51）；纸面 62/548/632 各 0/30 |
| 区间 | 本项不联网（socket 封禁）；选样基线本地 `data-3y/gap_20261216.csv` 宇宙 3189 只，组装版为 5715 副本实代码 import 复核 |
| 宇宙与 ST/退市口径 | 首批 50 全 sh600（5700 已明说偏斜，不代表深市/ST/冷门）；选样 sha256 本项复算 `5bab620c0e4c95f1e58fc03d6eef00ec4a10eb7d164e968802c8e9f5889c2a03` 与 5700 定版一致（5715 未复核项闭合）；PIT isST 缺口与 HOLD 不变，不回填不解冻 |
| 入场与离场时点 | n/a（终检干跑，无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为正负对照机检 33/33：正向首批50 mock 403 熔断→冷却满续跑恰成功 1 次/只，负向早续跑/墙钟回拨/换选样/参数篡改/payload 篡改·缺失/锁持有/旧格式/缺字段/计数越界/损坏均 fail-closed 且 0 新请求；GO 门负对照（五项全真→GO、任一假→NO-GO） |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | **开抓判定 NO-GO**：5700 三缺口在 5715 组装版副本层逐项闭合（首批50真实 symbol mock 复核 33/33）、选样 sha 复算一致、检查点路径干净，但 5715 只有 MockSource、无真抓 fetch 适配层且非 403/429 失败处置未定，真抓入口尚不存在；真实限流阈值等未核实，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5720_task && python3 run.py > output.txt`（exit=0、33/33 PASS、复跑 diff 逐字一致；依赖同目录 `../5715_task/run.py` 实代码 import 与本地 gap 宇宙文件；拟用真抓目录 `~/workspace/tencent_gap_crawl/batch50_first/` 本项未创建、已验不存在——真抓启动后 A4 检查应 FAIL，属 fail-closed 预期）。

formal_pass=0（终检项，不涉及过线候选，不跑五线/分半；只写本地 5720_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不动真钱/不下单）。

## 5700 三缺口逐项复核（5715 组装版 × 首批50真实 symbol）

| # | 5700 缺口 | 5715 处置复核 | 机检证据（output.txt） |
|---|---|---|---|
| 缺口1 | 跨进程冷却丢失：`load()` 不重建 circuit、circuit_open 无墙钟 | circuit_open 双记 `t`+`opened_at`，`load()` 4 元组重建未解除熔断，冷却未满/墙钟回拨拒绝续跑 | run1 403@sh600016（idx10）attempts=11 全局停、故障只未入 done、done=10；早续跑拒绝 0 请求；回拨拒绝 0 请求；冷却 120s 满续跑完成 50 只恰成功 1 次、attempts=51、circuit_cleared=1 |
| 缺口2 | 无 run_start 选样绑定，换名单续跑不被发现 | 首行 run_start 绑 selection_sha256+n+批50/冷却/令牌参数+format=2，续跑逐项校验 | run_start sha = 真实首批50 `5bab620c…`（非 mock 选样，本项新闭合）；换选样拒绝 0 请求；参数篡改 batch 50→25 拒绝；旧格式无 run_start 拒载 |
| 缺口3 | success 无 payload 绑定、无 fsync、无锁 | success 增 rows/amount_nonempty/turnover_nonempty/payload_hash（保留 batch/t/hash[:12]）；payload 本体落 `payloads/<symbol>.json` 先 fsync+目录 fsync 再落 success；append 逐次 fsync；入口 flock 锁 | 50 条 success 四字段全、mock 计数 6/6/6；payload 50 文件逐只 verify 过；幂等重跑 0 请求 verified_skip=50；篡改/缺失 payload 拒绝 0 请求；锁持有入口拒绝、释放后文件留存可重取；fsync=append 计数机检 |

## 首批50选样 / 检查点 / 熔断留痕就绪

- 选样就绪：宇宙 3189 唯一 → symbol 排序首批 50（sh600000..sh600067）→ sha 复算与 5700 定版逐字一致；5715 `sel_sha` 算法与之同构且 run_start 实绑该值。
- 检查点干净：拟用 `~/workspace/tencent_gap_crawl/batch50_first/` 及 manifest.jsonl/crawl.lock/payloads 均不存在，无陈旧污染；workspace 可写、磁盘空闲 >1GB。首批单批：batch_done=1、batch_cooldown=0（批内无批间冷却，与 5700 量级估算一致；真实耗时未核实）。
- 熔断留痕就绪（副本层）：circuit_open/cleared、run_start、success payload 绑定、batch_done 均落盘可重建，负对照全 fail-closed。
- 参数：批50/冷却120s/令牌桶容量1·1.2s/format=2 与 5715 定版一致，5715 output 39/39 在盘。

## 开抓 GO/NO-GO 判定：NO-GO（blocker 不在三缺口，在真抓入口）

GO 门五项（机检 D4 负对照验门非写死）：三缺口闭合 3/3 ✓、选样就绪 ✓、检查点干净 ✓、真抓适配层 ✗、非403/429处置 ✗ → **NO-GO**。

1. **真抓 fetch 适配层不存在**：5715 只有 `MockSource`（源码无 urllib/requests/http.client/urlopen），`run_merged` 从未接过真实腾讯端点；C3 的 `(status, payload)` 元组改造在真抓抓取层未做（5715 已标未核实）。
2. **非 403/429 失败处置未定**：`run_merged` 对 status≠200/403/429 走 `assert` 崩溃、无熔断留痕（锁由 finally 释放、续跑会重试该只）；真实端点的 404/500/超时/空响应形态未核实，处置（熔断/跳过/重试上限）须适配层定版。
3. **payload 真实形态映射未核实**：mock payload 为 6 行 `{date,amount,turnover}`；真实返回行结构、amount/turnover 字段来源与缺口 6 日对齐方式未经真抓验证，success 四字段计数口径待适配层对齐。
4. 残项（非硬门）：kill-switch 未含（5700 提及 5670 设计有、补法未列）；旧代码静默读新 manifest 无法由新代码阻止，回滚归档禁续跑纪律不变（5710 R2）。

条件 GO 路径（须另行放行，本项不执行）：适配层返回 `(status, payload行含amount/turnover)` 接 `run_merged` + 非403/429处置定版 + 离线 fixture mock 复验全过后，仅首批50、串行、批50、冷却120s、403/429 全局熔断开抓；全量/回填仍不在放行内。

## 未核实 / 边界

- 真实限流/封禁阈值、403/429 真实响应形态、冷却 120s 是否足够、令牌桶 1.2s 与 5690 定版是否一致、fsync+目录 fsync 断电语义、5680/5685 两批与首批重叠、真实单只耗时/长时劣化——均未核实。
- 本项只终检：未真抓、未全量、未回填、未解冻、未合入源、未推仓库；62/548/632 纸面 HOLD 0/30 维持。三缺口闭合只证明守卫副本就绪，不构成真抓放行。
