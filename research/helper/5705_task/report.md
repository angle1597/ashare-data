# 5705 腾讯熔断留痕3缺口最小修复副本干跑：修复前可复现，修复后拦截/恢复 22/22

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 修复干跑项，无真抓样本：修复前复现 3 例 + 修复后 mock 6 只（403@idx2 一次熔断）+ 锁/旧 manifest/篡改等 fail-closed 例；纸面 62/548/632 各 0/30 |
| 区间 | 假墙钟 WALL0=1800000000.0 起、冷却对照 +30s/+120s；本项不联网（socket 硬封禁） |
| 宇宙与 ST/退市口径 | 合成 symbol mock000000..mock000005，无真实宇宙/ST 口径；PIT isST 缺口与 HOLD 不变，不回填不解冻 |
| 入场与离场时点 | n/a（守卫修复干跑，无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为修复前 5695 本体实跑（3 缺口均复现）vs 修复后副本同场景拦截/恢复 |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | 5700 三缺口在守卫副本上最小修复并 mock 验证 22/22 PASS：跨进程冷却落盘重建（+30s 续跑被拒、0 请求，+120s 解除续跑完成）、run_start 绑定选样 sha256（换选样被拒、0 请求，旧 manifest 无 run_start 拒载）、success 绑定 payload（rows/amount_nonempty/turnover_nonempty=6/6/6 + payload_hash，篡改被检出）且 append flush+fsync（续跑进程 fsync=5/appends=5）+ flock 单进程锁；**补丁未合入 5695 源**，真实限流阈值等未核实，不真抓不全量不回填，formal_pass=0 |

可复跑：`cd ~/workspace/5705_task && python3 run.py > output.txt`（socket 硬封禁、纯 mock、假墙钟，实跑 exit=0、22/22 PASS、复跑逐字一致）。

formal_pass=0（守卫修复干跑，不涉及过线候选，不跑五线/分半；只写本地 5705_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不动真钱/不下单）。

## 修复前复现（import 5695 本体，output.txt 原样）

- 缺口1 跨进程冷却丢失：`circuit_open` 只有虚拟 `t=23.7`、无 `opened_at`；换新进程内存态（新 circuit dict）后冷却 elapsed=0s 即续跑成功、requested=5——120s 冷却可被重启绕过。
- 缺口2 无选样绑定：manifest 已有 success 后换名单 `['other00000', 'other00001']` 续跑 requested=2、无任何报错；5695 源码无 `run_start`。
- 缺口3 success 无 payload 绑定：success keys=`['batch', 'event', 'hash', 'run', 'status', 'symbol', 't']`（hash 仅 symbol 哈希），无 rows/amount_nonempty/turnover_nonempty/payload_hash；源码无 `fsync`/`flock`。

## 最小修复（副本内，`ManifestFixed`/`run_fixed`/`FileLock`）

1. **冷却落盘跨进程重建**：`circuit_open` 增墙钟 `opened_at`；`load()` 重建未解除熔断（`circuit_cleared` 解除）；续跑先查 `wall-opened_at<120` 即拒绝（不发请求），满 120s 先落 `circuit_cleared` 再续跑。状态全从 manifest 重建，不靠内存 dict。
2. **run_start 绑定选样**：空 manifest 首行写 `run_start`（selection_sha256 + n + batch=50/cooldown=120.0/bucket_cap=1/bucket_refill_s=1.2）；续跑逐字段校验，不一致 fail-closed；非空 manifest 首行非 run_start（旧版未绑定）直接拒载，不静默兼容。
3. **success 绑定 payload + fsync + 锁**：success 增 rows/amount_nonempty/turnover_nonempty/payload_hash（payload 规范 JSON 的 sha256 全长）；`load()` 校验字段齐全、计数不越界、hash 长度 64；`verify_payload` 重算比对；每次 append 后 flush+`os.fsync`；启动取 `flock` 非阻塞单进程锁（第二持有者被拒）。

## 修复后干跑结果（原样出自 output.txt）

- 选样 sha256=`563579d180102bba07621b3129e7200a208eae188da71f2737083ab728d28f8a`（mock 6 只，非 5700 首批 50 选样 `5bab620c…`；真抓时 run_start 应绑后者）。
- run1：403@mock000002、opened_at=1800000000.0，events=`['run_start', 'success', 'success', 'circuit_open']`，done=2。
- 新进程 +30s 续跑被拒：`circuit cooldown 30.0s < 120.0s`，0 新请求；换选样续跑被拒：`run_start mismatch selection_sha256: 563579d1… != 3ae1b6c0…`，0 新请求。
- +120s 续跑完成：requested=4、skipped_done=2，events 增 `circuit_cleared` 后 4 条 success，共 9 行，manifest_sha256[:16]=`07558dfef90b9ec4`；每只恰 1 次 success，总尝试 7=6+1 故障。
- payload：success[0] rows=6、amount_nonempty=6、turnover_nonempty=6、payload_hash=`153938afba614aeb…`；原 payload 核验通过，篡改 amount 后核验报 payload_hash mismatch。
- fsync：续跑进程 fsync=5/appends=5（circuit_cleared+4 success 逐条 fsync）；锁：第二持有者 `lock held: crawl.lock` 被拒，释放后可重取。
- 幂等与 fail-closed 不退化：同选样重跑 0 请求（skipped_done=6）；旧 manifest 无 run_start、success 缺 payload 字段、计数>rows、重复 success、损坏行均拒载。

## 未核实 / 边界

- **补丁未合入源**：修复只在 `5705_task/run.py` 副本内，5695 守卫本体未改、未推仓库；真抓脚本须先合入三修复（run_start 绑 5700 首批选样 sha `5bab620c…`）再开抓，本项不构成真抓放行。
- 真实限流/封禁阈值、403/429 真实响应形态、冷却 120s 是否足够、令牌桶定版速率（副本沿用 5695 的容量 1·1.2s，未核实）、fsync 后断电/文件系统语义、锁在真抓部署形态（单机假设）均未核实——mock 只验留痕逻辑。
- 本项不真抓、不全量、不回填、不解冻；62/548/632 纸面 HOLD 0/30 维持。
