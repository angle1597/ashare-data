# 5638 09:32 单票快照采集脚本干跑实证

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 干跑实证项，不新增实测样本。mock 用例 6（正常 1＋fail-closed 5），全部 `EXAMPLE_NOT_MEASURED`、`count_in_30leg=0`；计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 盘前干跑 2026-12-17 06:15 CST（mock snap_time 2026-12-17 09:32:02 为合成值，非实测）；未到 09:32、未真抓盘口 |
| 宇宙与 ST/退市口径 | 沿 5630/5625：主板、PIT isST、含退市。本项单票脚本不筛宇宙，isST_entry/sealed_open/suspended 留空待实采日由冻结口径填，mock 不冒充 |
| 入场与离场时点 | 沿 5625 冻结：09:32:00±5s 影子快照。按 5635 结论单票抓（全市场 spot 约 77s 超窗），保留新浪买入/卖出列（bid1/ask1，helper-02 曾丢弃）；live 双门控（`--live`＋窗内，Asia/Shanghai 显式时区），盘前实测 `--live` 被拒 exit=2 |
| 成本 0.25%/0.5%/1% | n/a（采集干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；mock slip_exec=0.000477 为合成一档价差演示，不与 0.15% kill 线判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 单票采集脚本干跑通：mock 正常行按 5630 模板 37 列填出 6/9 目标字段（bid1/ask1/snap_time/cum_vol/last_px/cum_amt），bid1_vol/ask1_vol/open_vol 按 5635 留空 missing，5 类失效全部 fail-closed 留空不冒充，formal_pass=0 |

可复跑命令：`cd ~/workspace/5638_task && python3 run.py > output.txt`（本地实跑 exit=0；socket 守卫封网、只用 mock、不抓盘口、不下单）。

formal_pass=0（干跑实证项，不过线、不下单、不动真钱、不改冻结规则、纸面 0/30 不变）。

## 脚本设计（run.py，数字出自 output.txt）

- **单票源**：`fetch_live_single()` 走新浪单票 hq 接口（`hq.sinajs.cn/list=sh/sz+代码`，3s 超时预算须塞进 ±5s 窗），字段映射到与 akshare spot 相同的中文列 dict，**买入/卖出列保留**（bid1/ask1）；干跑不调用该函数，接口响应格式**未核实**，须 09:32 小闭环实测后才算通。
- **校验 fail-closed**（任一不过→实测/派生字段全留空、`count_in_30leg=0`、valid_status 写原因，不用代理价冒充）：超时/抓取异常、空响应、代码不符、snap_time 缺失/日期不符/偏离 09:32:00 超 5s、bid1/ask1 缺失、bid1/ask1 为 0（停牌/封板嫌疑）、交叉盘（bid1>ask1）、last/open 缺失、cum_vol/cum_amt 缺失。
- **公式沿 5630/5625**：bench_mid=(bid1+ask1)/2，买腿 sim_fill=ask1、slip_exec=sim_fill/bench_mid−1（卖腿同构取 bid1），drift 与 participation_rate=notional/cum_amt 分开记账；record_type 非 EXAMPLE 时 count_in_30leg 才置 1。
- **表头防漂移**：run.py 直接读 `~/workspace/5630_task/slippage_template.csv` 首行作 37 列 HEADER 并断言列数，模板改列脚本即报错，不静默错位。

## 干跑结果（6 用例，output.txt 实数）

| 用例 | valid_status | bid1/ask1 | bench_mid/slip_exec | count_in_30leg |
|---|---|---|---|---|
| mock_ok（600000 买，snap 09:32:02，+2s） | EXAMPLE_NOT_MEASURED_EXCLUDED | 10.4700/10.4800 | 10.4750/0.000477 | 0 |
| mock_timeout（>3.0s） | MISSING_TIMEOUT | 留空 | 留空 | 0 |
| mock_missing_ask（卖出="") | MISSING_BID_ASK | 留空 | 留空 | 0 |
| mock_zero_bid（买入=0） | INVALID_BID_ASK_ZERO | 留空 | 留空 | 0 |
| mock_stale_snap（09:32:15，+15s） | INVALID_STALE_SNAP | 留空 | 留空 | 0 |
| mock_crossed_book（bid>ask） | INVALID_CROSSED_BOOK | 留空 | 留空 | 0 |

mock_ok 其余派生：last_px=10.4800、cum_vol=12345600、cum_amt=129000000.00、drift_vs_sigclose=0.005278、drift_vs_open=0.001434、participation_rate=0.000078（notional=10000）；bid1_vol/ask1_vol/open_vol 留空。mock 解析＋校验耗时约 6ms（仅本地解析，**非**网络延迟）。完整模板行与 5 行 fail-closed 行见 output.txt。

## 未核实清单

- 新浪单票 hq 接口在沙箱的可达性、响应字段序、09:32 单票请求耗时与时间戳精度均**未核实**（本项封网干跑，未真抓）；bid1/ask1 在 09:32 的非空率、封板/停牌时取值未核实——首次实采须先小闭环验证，验证前 6 字段仍只算 5635 的「条件可得」。
- cum_vol 单位（股 vs 手）随接口格式未核实，实采时须与 cum_amt/last_px 量级交叉核对后再落表。
- isST/amount 缺口 HOLD 是否已解未在本项重查（沿既有记录纸面 0/30）。
- 本项未推仓库、未改 HELPER_TODO、未联网、未下单；live 路径仅留双门控骨架，启用须父级在 09:32 排期。
