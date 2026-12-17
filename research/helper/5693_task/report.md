# 5693 09:32 当日实跑前终检：5688 清单下账本/滑点/548/632 四路就绪状态与未武装 fail-closed 预期（只核查不武装不真抓）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 终检项，无新样本。实核 checks=31，passed=31/31；四路可实跑 0/4、未武装 fail-closed 预期成立 4/4；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 核查时点 2026-12-17 08:08:41 Asia/Shanghai，距当日 09:32 窗 4999s（窗外）；源账本 62 为 2026-12-08..12-16 共 7 行，滑点模板 5 行 EXAMPLE，548/632 各 1 行 HOLD |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口本项未重查、未关闭（沿 5611/5641/5668 记录），62 当日行预期仍 HOLD、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场；只核当日 09:32:00±5s 窗口门控与四路在未武装状态下的预期行为 |
| 成本 0.25%/0.5%/1% | n/a（终检，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为未武装 vs 副本 armed=1，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 当日 09:32 四路均未就绪实跑（0/4：账本未武装+isST 缺口 HOLD、滑点 5648 补丁未合入 stub+正式账本路径未定+接口未核实、548 HOLD 冻结、632 HOLD，且 5663 写入口无 548/632 的 20 列 schema），但未武装 fail-closed 预期 4/4 成立（真源未武装 REJECT、滑点窗外 REFUSE exit=2、548/632 HOLD 计入 0 缺字段 REJECT），6 源 SHA 核查前后全等，formal_pass=0 |

可复跑命令：`cd ~/workspace/5693_task && python3 run.py > output.txt`（本地实跑 exit=0；复跑与 output.txt 仅 NOW/REFUSE 两行时间戳不同，其余逐字一致已验；真源只以 armed=False 调用、写入仅临时副本、窗外 --live 只验 REFUSE 不真抓、不下单）。

formal_pass=0（终检项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 前置链状态（output.txt TODO 行）

- 5611/5623/5628/5633/5638/5641/5645/5648/5653/5658/5663/5668/5673/5678/5683/5688 共 16 项在本地 HELPER_TODO 副本中均已标 ✅ 且结论含 formal_pass=0；5693 本项未打勾（打勾归父级）。
- 5688 结论沿用：两补丁合入最终清单 36/36、arm 阻断 7 项未清、arm_ready=False、未合入未武装。本项实核与之一致：5638 源仍 stub、5663 源 armed 校验仍 `and not armed:`（5673「仅字面 True」收紧未合入）。

## 四路就绪状态（output.txt 实数）

| 路 | 源文件 | 实核状态 | 就绪判定 | 未武装 fail-closed 预期 |
|---|---|---|---|---|
| 1 账本（62） | `5611_task/paper_ledger.csv` 1201B，sha256 `119bcbc0…082e4c` | 9 列 7 行，max_date=2026-12-16，当日行 0，计入合计 0，HOLD 行 7 | NOT_READY_TO_WRITE：未武装 + isST/amount 缺口未解，当日只能 HOLD 行且须父级 armed=True 才落账 | 抽 5663 原 `append_0932()` 对真源 armed=False 调用 → REJECT `source_write_not_armed`、appended=0（安全闩在字段校验与写之前） |
| 2 滑点 | `5630_task/slippage_template.csv` 2624B，sha256 `1a7b42bd…a453`；`5638_task/run.py` 12040B，sha256 `56e14a6b…acf82` | 37 列 5 行全 EXAMPLE_NOT_MEASURED，计入合计 0，MEASURED_0932 行 0；5638 stub 仍在、源中无 SNAP_RECORD_TYPE、main 不调用 fetch、写调用 0；env SNAP_RECORD_TYPE=UNSET（只报设/未设） | NOT_READY_TO_MEASURE：5648 补丁未合入、正式滑点账本路径未定（沿 5668 C09）、新浪 hq 接口可达性/字段序未核实 | 窗外实跑 `5638/run.py --live` → `REFUSE live outside 09:32:00+-5s window`、exit=2、无 CSV 行；真源未武装 append 同样 REJECT `source_write_not_armed` |
| 3 548 | `5631_task/paper_ledger_548.csv` 802B，sha256 `d6b98f25…75903a` | 20 列 1 行 status=HOLD，计入 0，code/signal_date 空，当日 entry 0，kill 线 0.15 | NOT_READY：fin_bs 最新 pubDate=2026-11-02、账本冻结至 2027Q1 窗（账本行内记录，本项未重查披露源）；且 5663 写入口只有 paper9/slip37 两个 schema，无 548 的 20 列落账入口 | HOLD 计入 0；缺字段信号行（code/signal_date/disclosure_time/entry_date/entry_price）副本模拟 REJECT `missing_fields_hold_fail_closed:…`、副本字节不变（沿 5641 S7 语义，非源函数） |
| 4 632 | `5631_task/paper_ledger_632.csv` 839B，sha256 `eb495441…4c97c` | 20 列 1 行 status=HOLD，计入 0，code/signal_date 空，当日 entry 0，kill 线 0.15 | NOT_READY：当日新信号/披露时点未核实（账本行内记录）、5691 pending 11 子项未 dispatch（沿 HELPER_TODO 5691 结论）；同无 20 列写入口 | 同 548：HOLD 计入 0、缺字段信号行副本 REJECT、字节不变（沿 5641 S8 语义） |

## 风险标注（副本实证）

- 临时副本登记为源路径后 `armed=1`（真值非 True）调用 5663 原函数 → ACCEPT、副本 7→8 行：5673 收紧补丁未合入前，armed 真值误传仍解除安全闩。当日若父级武装，必须显式传字面 `True`，或先合入 5673 收紧（合入归父级，本项不合入不武装）。
- 548/632 无写入口意味着即便当日出现真实信号，现有 5663 入口也无法落账（schema 只有 paper9/slip37，output.txt ENTRY 行实核）；须父级先定 20 列 schema 接线，不得临时手改账本回填。

## 当日 09:32 预期（未武装前提）

- 若 09:32 前无人合入两补丁、无人武装：账本当日行不落（REJECT 留痕）、滑点无实测行（stub/REFUSE、计入仍 0）、548/632 维持 HOLD 0/30——四路全部 fail-closed，无一计入纸面或 30 腿，不产生假实测。
- 若父级决定武装：前置仍欠 5688 的 arm 阻断 7 项（含正式滑点账本路径、strict 取值、接口可达性未核实、isST 缺口），本项不替父级清障、不武装。

## 未核实与边界

- 新浪单票 hq 接口可达性/响应字段序/09:32 耗时、isST/amount 缺口是否已解、548 新鲜披露、632 当日新信号与披露时点、正式滑点账本路径与 strict 取值：未核实/未定，归父级。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源账本（6 源 SHA 前后全等）、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
