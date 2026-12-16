# 5645 09:32 实采就绪清单终检：5638 脚本＋5641 彩排＋5633 账本守卫三件套对当日（2026-12-17）09:32 的命令/时序/失败分支一页清单，盘前干跑校验

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 终检项，不新增回测/实测样本。存在性＋干跑校验 checks=14，passed=14/14；三件套干跑标记：5638 mock 6 用例（ok 1＋fail-closed 5）、5633 顺序 6 步（accept 1/reject 5）、5641 串联 13/13；纸面 62/548/632 各 0/30，滑点计入腿数 0 |
| 区间 | 盘前干跑 2026-12-17 06:20 CST（before_0932=True）；目标实采窗当日 09:32:00±5s（Asia/Shanghai），本项未到点、未真抓盘口 |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5631：主板、PIT isST、含退市；isST/amount 缺口与 548/632 当日新信号本项未核实，故当日仍按 HOLD 口径（62 代码/价留空计入 0、548/632 HOLD 0/30） |
| 入场与离场时点 | 本项不产生入场/离场，只终检 09:32 时序：盘前终检→数据门→09:32:00±5s 单票快照→≥09:32 守卫追加当日行→事后核验；两处实采缺口见下（live 快照 stub、账本真写入口缺失） |
| 成本 0.25%/0.5%/1% | n/a（终检项，不跑回测、不产生收益数字） |
| 终值中位 p10 p90 | n/a（纸面各 0/30、滑点计入 0 腿，无可计终值） |
| 最大回撤 | n/a（同上） |
| 两段 2021–23/2024–26 | n/a（账本/示例仅 2026 年） |
| 逐年 | n/a（同上） |
| 按周等权 t | n/a（无收益序列） |
| 对照组及差值 t | n/a（无对照组收益序列；失败分支对照见清单：守卫 REJECT、快照 fail-closed 5 类、EXAMPLE 禁计、缺字段 INVALID/REJECT） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 HOLD 0/30） |
| 结论一句 | 三件套盘前干跑就绪 14/14（三脚本在盘、子进程干跑 exit=0 且输出与存档一致、4 源文件 SHA 不变），但当日 09:32 实采未就绪：5638 `--live` 为 stub（盘前实测 exit=2 REFUSE、fetch_live_single 未接 main，窗内亦只返回 2 不抓盘口）、5633/5641 仅副本干跑无真写源账本入口，formal_pass=0 不报过线 |

可复跑命令：`cd ~/workspace/5645_task && python3 run.py > output.txt`（exit=0；只读核三件套＋子进程干跑 mock/副本，不碰源账本、不真抓盘口、不下单）。

formal_pass=0（终检项，不涉及过线候选，不跑五线/分半；不推仓库、不改 HELPER_TODO、不动真钱/不下单）。

## 干跑校验明细（数字原样出自 output.txt）

- **存在性 7/7**：5638/5641/5633 各 report.md+run.py+output.txt 齐（run.py 12040/13047/6995B）；源文件 4 个在盘：5611 账本 1201B、5630 滑点模板 2624B、5631 的 548/632 账本 802/839B，SHA 见 output.txt。
- **AST 2/2**：5638 `fetch_live_single/build_row/dry_run/main` 存在，但 `main` 调用集不含 `fetch_live_single`（fetch_called_in_main=False）、源码含 live stub 文本；5633 `guard/append_with_guard/daily_append` 存在、只写临时副本（tempfile）。
- **子进程干跑 3/3**：`python3 ~/workspace/{5638,5641,5633}_task/run.py` 均 exit=0、关键标记命中（6 用例/13/13/6 步）、输出与各存档 output.txt 一致（5638 耗时行归一后）、stderr 0B。
- **live 门控 1/1**：盘前 `python3 ~/workspace/5638_task/run.py --live` exit=2、`REFUSE live outside 09:32:00+-5s window`、fetched=False；源码核：窗内亦打印 stub 并 return 2，即当前无任何时点可真抓。
- **源未动 1/1**：4 源文件干跑前后 SHA 全等。汇总 `SUMMARY checks=14 passed=14/14`；`READINESS dry_run_ready=True live_capture_ready=False ledger_live_write_ready=False paper=0/30 slip_counted=0`。

## 当日 09:32 一页清单（命令/时序/失败分支）

| 时序 | 命令/动作 | 期望 | 失败分支 |
|---|---|---|---|
| 盘前 | `python3 ~/workspace/5645_task/run.py > ~/workspace/5645_task/output.txt` | checks 14/14、exit=0 | 任一 ok=False 停，不进 09:32 实采，先修对应件 |
| 盘前 | 依次 `python3 ~/workspace/5638_task/run.py`、`5633_task/run.py`、`5641_task/run.py` | exit=0，6 用例/6 步/13 项全过，源 SHA 不变 | 任一失败停，不带病实采 |
| 盘前 | 核 isST/amount 缺口、548/632 新信号（本项未核实，须另核） | 缺口已解证据落文件才改行内容 | 未解/未核实：62 当日 HOLD 行代码/价留空计入 0，548/632 维持 HOLD 0/30，禁填码回填 |
| 09:32:00±5s | 单票快照：**【缺口】三件套内无可执行实采命令**（5638 `--live` stub exit=2）；真抓须父级先把 `fetch_live_single` 接入 live 路径并小闭环验证接口格式（未核实） | 真实 snap_time 偏窗 ≤5s、bid1/ask1 非空非零不交叉 | 无真实快照：滑点行 `INVALID_MISSING_FIELDS` 留痕、count_in_30leg=0，不用开盘/收盘价冒充；超时/缺 bid-ask/零价/交叉盘/偏窗>5s 五类 fail-closed 留空计 0；403/429 停并记录不绕过 |
| ≥09:32 | 账本追加：**【缺口】5633/5641 仅副本干跑，无真写入口**；真写须父级另行把 `daily_append()->append_with_guard()` 接到 5611 源账本，只追加当日一行 | ACCEPT、行数恰 +1、旧字节精确前缀 | 守卫 REJECT（09:32 前提前写/重复当日/回填缺口日/未来日）：不写一字节、不重试改日期改代码绕过、不回填，记录 reason 停当日追加；EXAMPLE 行禁计 30 腿，548/632 缺字段信号行 REJECT |
| 事后 | 核行数+1/前缀/新行日期=2026-12-17/状态/计入计数/源 SHA 变化仅因当日行/纸面仍 0/30（缺口未解时），留 output 日志 | 全符 | 任一不符停并记录，不回填改写 |

## 未核实与边界

- 新浪单票 hq 接口可达性/响应字段序/09:32 耗时与时间戳精度、cum_vol 单位：未核实（沿 5638，本项未真抓）；bid1_vol/ask1_vol/open_vol 本地不可得留空（5635）。
- isST/amount 缺口是否已解、548 新鲜披露、632 当日新信号与披露时点：本项未核实，全程 HOLD 口径。
- 三件套之外的当日实采/真写通道（如定时任务自带脚本）本项未核，结论仅限三件套内无 live 入口；父级若另有通道须自行核其命令与失败分支。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO、未改任何源文件。
