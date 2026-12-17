# 5710 腾讯3缺口修复补丁合入前验收：修复点对应齐全但非 drop-in，12 冲突须处置，机检 46/46

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 合入前验收项，无真抓样本：只读拉 5695/5705/5700 各 report.md/run.py/output.txt 共 9 文件机检；纸面 62/548/632 各 0/30 |
| 区间 | 本项不抓行情（仅 PAT 只读仓库文件）；源版本 blob sha 见下 |
| 宇宙与 ST/退市口径 | 无真实宇宙；5700 首批选样 sha256 `5bab620c…` 仅核算法一致；PIT isST 缺口与 HOLD 不变，不回填不解冻 |
| 入场与离场时点 | n/a（合入验收，无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为 5695 源守卫 vs 5705 修复副本逐锚点核对 + 5 负对照（剥 run_start/伪锚点/伪兼容声明均被检出） |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | 5705 三缺口修复点与 5695 源守卫对应齐全（冷却落盘重建/run_start 绑定/payload+fsync+flock，参数与选样 sha 算法、manifest.jsonl/crawl.lock 路径名均对齐），但**非 drop-in 合入**：12 冲突须逐项处置（保留 5695 批/令牌桶、load 元数、fetch 返回、锁与 payload 核验接线、墙钟来源等），回滚 5 步已列；**只验收不合入**，真实限流阈值等未核实，不真抓不全量不回填，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0827/5710_task && python3 run.py > output.txt`（PAT 只读拉 9 文件，实跑 exit=0、46/46 PASS、复跑逐字一致）。

formal_pass=0（合入前验收，不涉及过线候选，不跑五线/分半；只写本地 5710_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不动真钱/不下单）。

## 版本锚（blob sha 前 12，output.txt 原样）

- 5695 run.py `2163f10e5de5`（241 行）/ report `729618db9a61` / output `987d7912d0cb`（30/30）。
- 5705 run.py `cca3da179322`（323 行）/ report `992155471ab4` / output `9f7e423bae6a`（22/22，报告明说补丁未合入源）。
- 5700 run.py `e9a4940d2b18` / report `31cabd9be3e2` / output `ff70d23d6fef`（21/21）。

## 3 缺口修复点 ↔ 源守卫对应

| 缺口 | 5695 源（缺失实锤） | 5705 修复（锚点） |
|---|---|---|
| 1 跨进程冷却丢失 | `circuit_open` L122–123 只落虚拟 `t`，`load()` L50 只重建 success，冷却靠进程内 `circuit` dict（`run_once` L95–101） | `circuit_open` L146–147 落墙钟 `opened_at`；`load()` L87–91 重建未解除熔断、`circuit_cleared` 解除；`run_fixed` L133–139 冷却未满拒绝、满后落 cleared |
| 2 无选样绑定 | 源码无 `run_start`（机检） | `ensure_run_start` L93–104：首行绑 selection_sha256+n+batch/cooldown/bucket_cap/bucket_refill_s，逐字段校验；旧 manifest 无 run_start 拒载 L71–72 |
| 3 success 无 payload 绑定/无 fsync/锁 | success L126–128 只有 symbol hash[:12]；源码无 `fsync`/`flock`（机检） | `PAYLOAD_FIELDS` L53 + success L150–154 增 rows/amount_nonempty/turnover_nonempty/payload_hash；`load()` L76–86 校验齐全/不越界/hash64；`verify_payload` L105–114；`append` L56–60 flush+fsync；`FileLock` L37–49 flock 非阻塞 |

对齐项：参数两边同为批50/冷却120.0/桶容量1·1.2s；`sel_sha`（5705 L26–27，`"\n".join` sha256）与 5700 选样 sha 算法逐字同构，真抓 run_start 应绑 5700 首批 `5bab620c0e4c95f1e58fc03d6eef00ec4a10eb7d164e968802c8e9f5889c2a03`（非 5705 mock 选样）；状态文件名 `manifest.jsonl`+`crawl.lock` 与 5700 拟用路径（`~/workspace/tencent_gap_crawl/batch50_first/`）一致。

## 合入清单（文件/函数/行级锚点，机检 13 锚全在）

目标文件为真抓守卫脚本（5695 本体为副本原型，合入时以其为基线逐项移植，不整文件覆盖）：

1. imports（5695 L9）：增 `fcntl, os`（5705 L12 的 importlib/socket 封禁 harness 不带入，见 C12）；增 `sel_sha`（5705 L26）、`payload_hash`（L33）、`FileLock`（L37）。
2. `Manifest`（5695 L47）→ 移植 `ManifestFixed`（5705 L51）逻辑：`append` 加 flush+fsync（L56–60）；`load` 改 4 元组并加 run_start 首行/payload/circuit 重建校验（L61–92）；增 `ensure_run_start`（L93）、`verify_payload`（L105）。类名二选一并全改调用点（C6）。
3. `run_once`（5695 L95）：**保留**分批/批冷却/batch_done/令牌桶骨架，只把入口换成 `ensure_run_start`+落盘冷却检查（5705 `run_fixed` L130–139 逻辑）、403/429 分支改落 `opened_at`+`circuit_cleared`、success 记录增 payload 四字段；不整段替换为 `run_fixed`（C2）。
4. fetch 接口：真抓 fetch 须返回 `(status, payload)` 或等价结构供 payload 计数/哈希（C3）；payload 落盘位置须先定（C8，未核实）。
5. 入口接线：启动先取 `FileLock(crawl.lock)` 再跑、结束释放（C7）；`wall` 传 `time.time()`（C11）；续跑跳过已完成只时按落盘 payload 复核 `verify_payload`（C8）。
6. 合入后复验门槛：5695 30/30 场景（175 只双熔断续跑）+ 5705 22/22 场景在合入版同跑全过，再谈首批真抓；本项未跑合入版（只验收不合入）。

## 冲突点（12，机检逐项实锤，合入时必须处置）

- C1 `load()` 返回 2 元组→4 元组，5695 内 ≥5 处 `.load()` 调用点须全改。
- C2 `run_fixed` 无分批/`batch_done`/`batch_cooldown`/令牌桶——整段替换会丢定版批50/批间冷却/速率上限，必须保留 5695 骨架只移植三修复。
- C3 fetch 返回 `status` 整数→`(status, payload)` 元组，真抓抓取层接口须同步改。
- C4 success 字段丢 `batch`/`t`/`hash[:12]`、增 payload 四字段——合入建议保留 batch/t 以便批级审计（旧字段去留须明定，不静默丢）。
- C5 `circuit_open` 丢虚拟 `t`、增墙钟 `opened_at`——建议双记，虚拟节拍与墙钟冷却各表一义。
- C6 同名 `check`/参数常量两边都有；`Manifest→ManifestFixed`、`CircuitOpen→CircuitOpenFixed` 改名须全改引用或留别名。
- C7 `FileLock` 未接进 `run_fixed`（5705 仅独立测锁）——合入必须在入口接线，否则锁形同虚设。
- C8 `verify_payload` 未在续跑跳过路径调用（全文件仅定义+2 测试调用），且 payload 本体不入 manifest——续跑核验依赖 payload 另行落盘，位置未定则绑定只防篡改记录、防不了数据丢失。
- C9 格式不兼容双向不对称：新代码拒载旧 manifest（fail-closed，好）；但旧代码能静默读新 manifest 的 success 集（只认 success、忽略 run_start/circuit_cleared）——回滚后若拿旧代码续跑新 manifest，三保护全失且无报错，严禁（见 R2）。
- C10 锁文件存在≠被持有（flock 随 close 释放、文件留存）：5700「锁已存在拒绝启动」与 FileLock `open("a+")` 可重取是两道不同检查，合入须明定取哪道/双道。
- C11 `wall` 由调用方传入（5705 假墙钟 WALL0），源码无 `time.time`——合入传错时钟（虚拟钟）冷却即失效，须固定传墙钟并测。
- C12 5705 `main` 经本地路径 import 5695 本体复现缺口——合入版须删该 harness，勿把 `~/workspace/5695_task/run.py` 路径依赖带进真抓脚本。

## 回滚步骤（5）

- R1 守卫文件回退到 5695 基线（blob `2163f10e5de5` 对应版本），不留半合入状态。
- R2 新格式 manifest 整体归档改名（如 `manifest.jsonl.bak-日期`），**禁止旧代码在其上续跑**（C9 静默失保护）；要续抓须新开 manifest。
- R3 确认无进程持有后归档/删除 `crawl.lock`（先查持有者，勿删活锁文件致双进程各锁一 inode）。
- R4 反向亦然：旧格式 manifest 不能在新代码下续跑（无 run_start 拒载），归档后以新 run_start（绑当时选样 sha）重开，已抓 symbol 靠归档 manifest 人工对账，不自动迁移（迁移脚本未核实/未写）。
- R5 回滚或合入任一方向落地后，先 mock 复跑 5695 30/30 + 5705 22/22 场景全过，再考虑真抓；未过不抓。

## 未核实 / 边界

- 真实限流/封禁阈值、403/429 真实响应形态、冷却 120s 是否足够、令牌桶定版速率（1.2s 未核实与 5690 定版一致）、fsync 后目录同步/断电语义（5705 只 fsync 文件、未 fsync 目录）、payload 落盘位置与续跑复核接线、锁在真抓部署形态（单机假设）、合入版整体行为均未核实——本项只核锚点/清单/冲突，未合入、未跑合入版。
- 本项不合入、不真抓、不全量、不回填、不解冻；62/548/632 纸面 HOLD 0/30 维持。验收结论为「可按清单合入、不可直接覆盖」，不构成真抓放行。
