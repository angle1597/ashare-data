# 5715 腾讯3缺口合入版整体副本组装干跑：十二冲突逐项处置后 mock 全量 39/39，只副本不合入源

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 合入版副本组装干跑，无真抓样本：mock 175 只（50/50/50/25）、attempts 177（175+403/429 各 1 故障）；纸面 62/548/632 各 0/30 |
| 区间 | 本项不抓行情（socket 封禁）；组装基线 5695/5705 本地副本（`~/workspace/5695_task/`、`~/workspace/5705_task/` 均在，已读 run.py 全文）+ 5710 报告十二冲突 |
| 宇宙与 ST/退市口径 | 无真实宇宙（mock000000–mock000174）；PIT isST 缺口与 HOLD 不变，不回填不解冻；真抓 run_start 应绑 5700 首批选样 sha（5710 载 `5bab620c…`，本项未复核该值，未核实） |
| 入场与离场时点 | n/a（守卫干跑，无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为正负对照机检：正向 175 只双熔断跨进程续跑恰成功 1 次，负向早续跑/换选样/篡改·缺失 payload/锁持有/旧格式/墙钟回拨/缺字段/计数越界/重复/损坏均 fail-closed 且 0 请求 |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | 合入版副本已按 5710 清单组装（5695 批50/批冷却/batch_done/令牌桶骨架 + 5705 三修复，C1–C12 逐项处置见下表），mock 全量干跑 39/39、exit 0、复跑逐字一致；**只副本不合入源、不真抓不全量**，真实限流阈值等未核实，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5715_task && python3 run.py > output.txt`（exit=0、39/39 PASS、复跑 diff 逐字一致；manifest_sha256[:16]=`f3cbbb2ffda0cfb0`、187 行、虚拟总时 4591.8s 与解析式一致）。

formal_pass=0（组装干跑，不涉及过线候选，不跑五线/分半；只写本地 5715_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不动真钱/不下单）。

## 组装形态（合入版副本 = run.py 自包含一份）

- 入口 `run_merged(run_id, symbols, workdir, source, bucket, clock, wall_fn=time.time)`：取锁 → `ensure_run_start` → 落盘冷却检查 → 跳过集 payload 复核 → 批50 循环（批冷却/令牌桶/fetch/payload 落盘/success 绑定/batch_done）→ 释放锁。
- 跨进程状态全从 `manifest.jsonl` 重建（无进程内 circuit dict）；干跑每 run 新建 Manifest/TokenBucket 模拟新进程。
- funnel（output.txt 原样）：symbols=175 attempts=177 success=175 unique=175 circuit_open=2 circuit_cleared=2 batch_done=4 batch_cooldown=3 payload_files=175。

## 十二冲突逐项处置表（5710 C1–C12 → 本副本处置 → 机检）

| # | 冲突（5710） | 本副本处置 | 机检证据 |
|---|---|---|---|
| C1 | `load()` 2→4 元组，≥5 调用点须全改 | 统一 4 元组 `(done, events, run_start, circuit)`，副本内全部调用点同构 | 双熔断后 `load()` 解包 4 元组重建 circuit/done PASS |
| C2 | `run_fixed` 无分批/batch_done/批冷却/令牌桶，整段替换丢定版 | 保留 5695 骨架，只移植三修复进批循环 | batch_done=4、batch_cooldown=3×120s、批大小 50/50/50/25、桶 acquires=177、虚拟总时与 5695 节拍解析式一致 PASS |
| C3 | fetch 返回 status→(status,payload) | `MockSource.fetch` 返回元组，403/429 时 payload=None；真抓抓取层须同步改（未核实） | 集成全程元组解包 PASS |
| C4 | success 丢 batch/t/hash[:12] 增 payload 四字段 | 双保留：batch/t/hash[:12] + rows/amount_nonempty/turnover_nonempty/payload_hash | 175 条 success 字段全集+hash 长度机检 PASS |
| C5 | circuit_open 丢虚拟 t 增墙钟 opened_at | 双记：`t`（虚拟节拍）+ `opened_at`（墙钟冷却） | 两次熔断记录 t 与 opened_at 同在 PASS |
| C6 | 同名 check/常量；Manifest→ManifestFixed 改名 | 单一名 `Manifest`/`CircuitOpen`/`check`，无 *Fixed 类 | 源码自检 PASS |
| C7 | FileLock 未接进 run_fixed | 入口 `run_merged` 先取 `crawl.lock`、finally 释放 | 锁被持有时入口拒绝且 0 请求 PASS |
| C8 | verify_payload 未在续跑跳过路径调用；payload 本体不入 manifest、落盘位置未定 | 定版副本口径：payload 落 `payloads/<symbol>.json`（先落盘 fsync+目录 fsync 再落 success）；续跑跳过前逐只复核，缺失/篡改 fail-closed | 幂等重跑 verified_skip=175；篡改/删除 payload 均拒绝 0 请求 PASS |
| C9 | 格式不兼容不对称：旧代码静默读新 manifest 失保护 | 新格式 `run_start.format=2` 标记 + 新代码拒载旧格式；旧代码静默读**无法由新代码阻止**，回滚归档禁续跑纪律不变（5710 R2） | 旧格式无 run_start 拒载 PASS；旧代码读新格式未在本项复现（5710 已实锤） |
| C10 | 锁文件存在≠被持有，两道检查须明定 | 明定只认 flock 持有（`open("a+")`+LOCK_NB），文件存在不拒启动 | 释放后锁文件仍在仍可重取、持有时第二持有者被拒 PASS |
| C11 | wall 由调用方传入，传错时钟冷却失效 | `wall_fn` 默认 `time.time` 固定生产路径；干跑注入假墙钟；新增墙钟回拨（elapsed<0）拒绝 | 源码自检默认 time.time + 回拨负对照 0 请求 PASS |
| C12 | 5705 main 经本地路径 import 5695 本体 | 副本自包含，删 harness，无 5695/5705 路径依赖、无 importlib | 源码自检 PASS |

## 正负对照汇总（39 项）

- 正向：批边界 4 + 令牌桶 2；175 只 403（idx73）/429（idx131）双熔断均为该 run 最后一请求、故障只未记 success、冷却满跨进程续跑完成、每只恰 1 次 success、attempts=177、故障只 2 次其余 1 次、串行 max_inflight=1、fsync 每 append 一次、幂等重跑 0 请求。
- 负向（均 0 新请求）：冷却未满跨进程早续跑 ×2、换选样续跑 ×2、payload 篡改/缺失、入口锁持有、旧格式 manifest、墙钟回拨、success 缺 payload 字段、计数>rows、重复 success、损坏行。

## 未核实 / 边界

- 真实限流/封禁阈值、403/429 真实响应形态、冷却 120s 是否足够、令牌桶定版速率 1.2s 与 5690 定版是否一致、fsync+目录 fsync 后断电语义、真抓 fetch 接口改造与 payload 真实形态/体积、锁在真抓部署形态（单机假设）、5700 首批选样 sha 本项未复核——均未核实。
- 本项只组装副本干跑：未合入 5695/5705 源、未推仓库、未真抓未全量未回填未解冻；62/548/632 纸面 HOLD 0/30 维持。合入源/首批真抓仍须另行放行，干跑全过不构成真抓放行。
