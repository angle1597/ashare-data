# 5648 09:32 实采缺口最小修复实证：5638 `--live` stub 接 fetch 单票抓取的最小改动副本干跑（mock 响应）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 干跑实证项，不新增实测样本。mock 用例 7（正常 1＋fail-closed 5＋窗外拒绝 1），全部 `EXAMPLE_NOT_MEASURED`、`count_in_30leg=0`；计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 盘前干跑 2026-12-17 06:29 CST（mock 时钟 09:32:01、mock snap_time 09:32:02 均为合成值，非实测）；未真抓盘口，socket 守卫封网 |
| 宇宙与 ST/退市口径 | 沿 5638/5630：主板、PIT isST、含退市。本项只接线不筛宇宙，isST_entry/sealed_open/suspended 留空待实采日冻结口径填，mock 不冒充 |
| 入场与离场时点 | 沿 5625 冻结：09:32:00±5s 单票快照。5638 窗口门控（Asia/Shanghai 显式时区）原样保留；最小补丁只把窗内 stub 两行换成 fetch 接线，窗外仍 REFUSE exit=2 且不调用 fetch（mock 实证 fetch_calls=0） |
| 成本 0.25%/0.5%/1% | n/a（接线干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；mock slip_exec=0.000477 为合成一档价差演示，不与 0.15% kill 线判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（失败分支对照见下：5 类异常全 fail-closed 留空计 0） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 最小补丁副本干跑通：2 hunk（+26/−2 行）把 5638 `--live` stub 接到既有 `fetch_live_single`，mock 7/7（正常填 37 列一行、5 类异常 fail-closed、窗外拒绝不抓），但补丁未合入源文件、接口可达性未核实、未实测不计 30 腿，formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0627/5648_task && python3 run.py > output.txt`（本地实跑 exit=0；只读 5638 源文件生成补丁副本、mock fetch＋mock 时钟、封网、不下单）。

formal_pass=0（干跑实证项，不过线、不下单、不动真钱、不改冻结规则、纸面 0/30 不变）。

## 缺口与最小补丁（5645 定位，数字出自 output.txt）

- **缺口**：5638 已有 `fetch_live_single()`（新浪单票 hq、3s 超时、买入/卖出列保留）与 `build_row()`（fail-closed 校验），但 `main()` 从不调用 fetch——窗内只打印 stub 并 return 2（5645 AST 实证 `fetch_called_in_main=False`）。缺的只是接线，不是抓取/校验逻辑。
- **补丁（2 hunk，+26/−2 行，unified diff 全文在 output.txt）**：① `+import os`；② stub 两行替换为接线：解析 `--live CODE SIDE SIG_CLOSE [SIGNAL_DATE] [LEG_ID]`（参数不全/side 非法/sig_close 非数字→USAGE exit=2）→ `fetch_live_single(code)`，任一异常（超时/403/短 payload）→ `build_row(fetch_error=...)` fail-closed 行，正常 → `build_row(resp,...)`；打印 37 列 CSV 一行；exit 0=有效行、3=fail-closed 行、2=拒绝/用法错。`record_type` 默认 `MEASURED_0932`，可用环境变量 `SNAP_RECORD_TYPE` 覆盖（本干跑设 `EXAMPLE_NOT_MEASURED` 强制计 0）。
- **副本干跑方式**：run.py 只读 `~/workspace/5638_task/run.py`，断言 stub 前提（stub 文本恰 1 处、main 未调用 fetch）后在临时文件生成补丁副本并导入，注入 mock fetch＋mock 时钟（窗内 09:32:01 / 窗外 06:30:00）；5638 源文件 SHA 前后不变（`56e14a6b…cf82`，output.txt 全值），未改源文件、未推仓库。补丁合入与否、合入后 09:32 真抓排期均归父级。

## 干跑结果（7 用例，output.txt 实数）

| 用例 | exit | fetch_calls | valid_status | count_in_30leg |
|---|---|---|---|---|
| mock_ok（600000 买，snap 09:32:02） | 0 | 1 | EXAMPLE_NOT_MEASURED_EXCLUDED（bid1/ask1=10.4700/10.4800，bench_mid=10.4750，slip_exec=0.000477） | 0 |
| mock_timeout（>3.0s） | 3 | 1 | MISSING_TIMEOUT，价格/派生全留空 | 0 |
| mock_fetch_error_403like | 3 | 1 | MISSING_FETCH_ERROR，留空 | 0 |
| mock_short_payload（fields=3） | 3 | 1 | MISSING_FETCH_ERROR，留空 | 0 |
| mock_missing_ask（卖出="") | 3 | 1 | MISSING_BID_ASK，留空 | 0 |
| mock_stale_snap（09:32:15，+15s） | 3 | 1 | INVALID_STALE_SNAP，留空 | 0 |
| outside_window_refuse（06:30） | 2 | 0 | REFUSE 无行，fetch 未调用 | 0 |

汇总 `SUMMARY cases=7 passed=7/7 mock_ok=1 fail_closed=5 refuse_outside_window=1 counted_in_30leg=0 paper=0/30`；`READINESS wiring_mock_proven=True live_measured=False endpoint_reachability=未核实 patch_merged_to_source=False`。

## 未核实清单

- 新浪单票 hq 接口在沙箱的可达性、响应字段序、09:32 单票耗时与时间戳精度、cum_vol 单位：**未核实**（沿 5638，本项封网 mock，未真抓）；补丁接线只证明代码路径通，不证明接口通。首次真抓须父级合入补丁后在 09:32 小闭环实测，403/429 停并记录不绕过。
- 真抓时 `SNAP_RECORD_TYPE` 须未设（默认 MEASURED_0932 才计腿）；误设 EXAMPLE 会使真行计 0——合入时建议父级核对该环境变量纪律，或改走显式参数（本项为最小改动保留 env）。
- signal_date 为可选参数、缺省留空；账本真写入口缺口（5633/5641 仅副本干跑）不在本项范围，仍未就绪（沿 5645）。
- isST/amount 缺口 HOLD 是否已解未在本项重查（沿既有记录纸面 0/30）；bid1_vol/ask1_vol/open_vol 本地不可得留空（5635）。
- 本项未推仓库、未改 HELPER_TODO、未改 5638 源文件、未联网、未下单。
