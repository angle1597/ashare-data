# 5658 09:32 真抓前置环境核查：5653 前置条件逐项实核（盘前只核查不真抓）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 核查项，无新样本。实核 29 项全过（output.txt `checks_failed=0`）；mock/实测计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 盘前核查 2026-12-17 06:50 CST（Asia/Shanghai，距 09:32 窗 −9697s，窗外）；未真抓行情、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5638/5630：主板、PIT isST、含退市；本项只核环境/门控/写入口，不重查 isST/amount 缺口 HOLD（沿既有记录） |
| 入场与离场时点 | 沿 5625 冻结：09:32:00±5s（Asia/Shanghai）单票快照；门控代码逐项实核见下 |
| 成本 0.25%/0.5%/1% | n/a（环境核查，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5653 前置条件实核 29/29 与记录一致（env 未设、源 sha/行数未漂移、窗外 REFUSE exit=2、门控齐全），但真抓仍 NOT_READY：5648 补丁未合入、无账本真写入口、接口可达性未核实，formal_pass=0 |

可复跑命令：`cd ~/workspace/5658_task && python3 run.py > output.txt`（本地实跑 exit=0；只读本地 5638 源＋窗外跑一次 `5638/run.py --live` 验 REFUSE，5638 main 不调用 fetch，不真抓行情、不下单、不改源文件；env 只报设/未设，不打印任何密钥类 env）。

formal_pass=0（核查项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 逐项实核结果（output.txt 实数）

- **env**：当前 shell `SNAP_RECORD_TYPE=UNSET`（只报设/未设，值未打印）。真抓时未设→补丁默认 `MEASURED_0932` 才计腿，此项 PASS；但注意 5638 源本身不读该 env（源中无 `SNAP_RECORD_TYPE`/`MEASURED_0932` 字符串），默认逻辑只存在于未合入的 5648 补丁。
- **5638 源未漂移**：`~/workspace/5638_task/run.py` sha256=`56e14a6bb68582e695aecfb85032d64bd7a8cb74141441e557450125962acf82`、237 行，与 5653 记录逐字一致；核查前后 sha 不变（探针无写副作用）。
- **补丁仍未合入**：源中无 `import os`、无 `--live CODE SIDE SIG_CLOSE` 参数解析、stub 打印仍在第 231 行；AST 实核 `main()` 调用仅 ZoneInfo/abs/dry_run/print 等，不调用 fetch；`fetch_live_single` 定义 1 处、全源调用点 0。
- **窗外 --live**：06:50 CST 实跑 `5638/run.py --live` → `REFUSE live outside 09:32:00+-5s window now=06:50:22`，exit=2，无 CSV 行。
- **窗口门控代码**：`ZoneInfo("Asia/Shanghai")`、`TARGET_HMS=(9,32,0)`、`WINDOW_S=5`、`TIMEOUT_S=3.0`、`urlopen(req, timeout=TIMEOUT_S)`、窗外比较 `abs((now-target).total_seconds()) > WINDOW_S`→REFUSE return 2、`build_row` 内 snap 偏离 >5s→`INVALID_STALE_SNAP` fail-closed，逐项 PASS。
- **写入口缺口（仍在）**：源码搜索 `open(`=0、`.write(`=0、`write_text`=0、ledger/账本=0；`.append(`=6 全为干跑 `cases.append` 内存列表；`read_text`=1（读 5630 模板）；CSV 经 `io.StringIO` 构建只 print，37 列行无文件落点。5648 补丁同样只打印 CSV，账本真写入口缺口未关闭，真抓行须父级另行捕获落账。
- **计数纪律**：行默认 `count_in_30leg="0"`、`EXAMPLE_NOT_MEASURED_EXCLUDED` 排除 mock、37 列模板 assert，均在源中实核。

## 真抓前逐项清单（output.txt READY 段）

| 项 | 判定 |
|---|---|
| env SNAP_RECORD_TYPE 未设（默认 MEASURED_0932） | PASS |
| 5638 源 sha/行数与 5653 一致 | PASS |
| 窗口门控 Asia/Shanghai 09:32:00±5s | PASS |
| fetch 超时预算 3.0s | PASS |
| 窗外 --live REFUSE exit=2 无 CSV | PASS |
| 5648 补丁已合入（--live 接线） | FAIL（未合入，合入归父级，步骤见 5653 report） |
| 账本真写入口（落账） | FAIL（缺口仍在，补丁只打印 37 列 CSV） |
| 单票参数 CODE/SIDE/SIG_CLOSE 人工核对 | 未核实（真抓时父级人工核，sig_close 手填不自检） |
| 新浪 hq 接口可达性/字段序/09:32 耗时 | 未核实（从未真抓） |
| 403/429 立停纪律 | PASS（5653 已记录；补丁 fail-closed 不重试，当日停抓不补抓） |
| mock 计 0 / 纸面 0/30 | PASS |
| 当前处于 09:32 窗内 | FAIL（盘前 06:50，预期窗外） |

总判定 `READY_OVERALL NOT_READY`：FAIL 项为补丁未合入、无写入口、当前窗外；前两项不关闭不得排真抓，窗内时点与单票参数届时另核。

## 未核实清单

- 新浪单票 hq 接口可达性、响应字段序、09:32 耗时与时间戳精度、cum_vol 单位：未核实（本项未真抓，沿 5638/5648/5653）。
- 合入后文件 sha（5653 预期 `c8487454…c367`）、账本落账路径、首次真抓结果：未发生，未核实。
- isST/amount 缺口 HOLD、bid1_vol/ask1_vol/open_vol 本地不可得：沿既有记录，本项未重查、未关闭。
- 本项未推仓库、未改 HELPER_TODO/DAILY、未改 5638 源、未联网抓行情、未下单；只交付本地三文件。
