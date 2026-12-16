# 5653 09:32 实采补丁合入前验收：5648 补丁对 5638 源的合入清单/回滚与真抓前置条件核对（只验收不真抓）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 验收项，无新样本。实核 36 项全过（output.txt `checks_failed=0`）；mock/实测计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 盘前验收 2026-12-17 06:39 CST；未合入、未真抓盘口、未推仓库 |
| 宇宙与 ST/退市口径 | 沿 5638/5630：主板、PIT isST、含退市；isST_entry/sealed_open/suspended 仍留空待实采日冻结口径填，缺口 HOLD 沿既有记录未在本项重查 |
| 入场与离场时点 | 沿 5625 冻结：09:32:00±5s 单票快照；5638 窗口门控（Asia/Shanghai）与 3.0s fetch 超时预算原样保留（run.py 实核） |
| 成本 0.25%/0.5%/1% | n/a（合入前验收，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5648 补丁合入前验收通过（36/36）：2 hunk +26/−2 行与 5638 源行号锚点唯一对应、反向 patch 可精确回滚至源 SHA、仓内 5638 源与本地一致，但补丁未合入、接口可达性未核实、未实测不计 30 腿，formal_pass=0 |

可复跑命令：`cd ~/workspace/5653_task && python3 run.py > output.txt`（本地实跑 exit=0；只读本地 5638 源＋PAT 只读拉 angle1597/ashare-data 的 5648 三件套与仓内 5638 源，不真抓行情、不下单、不改源文件）。

formal_pass=0（验收项，不过线、不下单、不动真钱、不改冻结规则、纸面 0/30 不变）。

## 补丁 hunk 清单与 5638 源行号对应（output.txt 实数）

5638 源：`~/workspace/5638_task/run.py`，237 行，sha256=`56e14a6bb68582e695aecfb85032d64bd7a8cb74141441e557450125962acf82`；仓内 `research/helper/5638_task/run.py`（blob `f3ed6b35ec21ce41435f9f0e089eaaa35ba31b73`）内容与本地逐字一致（sha 相同，实核）。锚点行号：`import io` 第 21 行、`fetch_live_single` 定义第 41 行、`build_row` 定义第 75 行、`main` 第 223 行、stub 打印第 231 行（stub 两行 231–232）。

| hunk | diff 头 | 5638 源位置 | 改动 |
|---|---|---|---|
| 1 | `@@ -19,6 +19,7 @@` | 第 21 行 `import io` 后 | +1 行 `import os` |
| 2 | `@@ -228,8 +229,31 @@` | 第 231–232 行 stub 两行 | −2/+25 行：解析 `--live CODE SIDE SIG_CLOSE [SIGNAL_DATE] [LEG_ID]`→单票 `fetch_live_single(code)`→异常走 `build_row(fetch_error=...)` fail-closed 行、正常走 `build_row(resp,...)`→打印 37 列 CSV 一行；exit 0=有效行、3=fail-closed 行、2=拒绝/用法错 |

合计 2 hunk、+26/−2 行，补丁后 261 行，补丁副本 sha256=`c848745450aaabd34e2478cd2a869a0c313fdbfdb31b455cab3e5e82e302c367`（本项内存重构实算）。两锚点在源中各恰出现 1 次；合入前前提仍成立：5638 `main()` AST 不调用 fetch（main_calls 仅 ZoneInfo/abs/dry_run/print），本项实跑 `5638/run.py --live`（窗外）exit=2、REFUSE、无 CSV 行；5638 干跑复跑 6 用例（ok_mock=1、fail_closed=5、计 0）。

5648 三件套 PAT 只读核对（blob：report.md `282553f37d814e35a6e570b47964b772dcaa2b2f`、run.py `a56cca30bd440ac9acc6619aba04100f43879ba9`、output.txt `656b2dfd37a7c49cd2ac08868080045ece6861f9`）：报告含 2 hunk、+26/−2、7/7、formal_pass=0、未核实、count_in_30leg=0、patch_merged_to_source=False；output 含 `SUMMARY cases=7 passed=7/7`、`PATCH hunks=2 lines_added=26 lines_removed=2`、`live_measured=False endpoint_reachability=未核实 patch_merged_to_source=False`，且其记录的 5638 源 sha 与本地现值一致。

## 合入步骤（父级执行，本项未执行）

1. 合入前先验备份 SHA：目标文件 sha256 须等于 `56e14a6b…cf82`（全值见上）；不等则停，先查源漂移，不强贴补丁。
2. 按上表两 hunk 原样合入（锚点各 1 处，禁止顺手改其他行）；合入后文件须 261 行、sha256=`c8487454…c367`（全值见上），对不上即回滚重查。
3. 合入后复跑：5638 干跑 6 用例仍通；5648 mock 7/7（须设 `SNAP_RECORD_TYPE=EXAMPLE_NOT_MEASURED` 强制计 0）；窗外 `--live` 仍 REFUSE exit=2 且不调用 fetch。
4. 推仓与 HELPER_TODO/DAILY 更新归父级；本项未推、未改。

## 回滚方式

- 未推仓：反向 patch（删 `import os` 一行、接线 25 行换回 stub 两行）或直接恢复备份文件；本项实证反向 patch 后 sha256 精确回到 `56e14a6b…cf82`。
- 已推仓：revert 合入提交后同样验 sha 回到 `56e14a6b…cf82`；回滚后 `--live` 回到 stub exit=2 行为（窗外 REFUSE、窗内 stub 打印），无真写副作用需清理（补丁只打印 CSV、不写账本）。

## 真抓前置条件（全部满足才可排 09:32 小闭环，缺一不抓）

- **时点**：交易日 09:32:00±5s（Asia/Shanghai）窗内启动，单票一次 fetch（补丁 main 内 fetch 调用恰 1 处、无重试循环，实核）；3.0s 超时预算，snap_time 偏离 >5s 由 build_row 判 INVALID_STALE_SNAP fail-closed。
- **单票与参数**：`--live CODE SIDE SIG_CLOSE [SIGNAL_DATE] [LEG_ID]`，CODE/SIDE/SIG_CLOSE 人工核对（sig_close 手填、signal_date 可选缺省留空、notional 硬编码 10000，填错不自检）；参数不全/side 非法/sig_close 非数字→USAGE exit=2 不抓。
- **fail-closed**：超时/403/短 payload 等任一异常→MISSING_* 行、价格派生全留空、exit=3、计 0；bid/ask 缺失/为 0/交叉、snap 缺失/日期不符/超窗同样留空不冒充（沿 5638 校验）。
- **写入口守卫**：补丁只打印 37 列 CSV 一行，**无账本真写入口**（5645 缺口未被本补丁关闭，实核接线无 open/write/append）；真抓行须父级另行捕获落账，落账前核 record_type/valid_status/count_in_30leg。
- **环境变量纪律**：真抓时 `SNAP_RECORD_TYPE` 必须未设（默认 `MEASURED_0932` 才计腿）；误设 EXAMPLE 真行计 0，误在 mock 时未设则假行可能计 1——开抓前显式查 env。
- **403/429 立停**：补丁把 403/429 与其他异常同走 fail-closed 行（不区分、不重试）；操作纪律上遇 403/429 当日停抓并记录，不绕过、不在窗内重跑补抓。
- **不计 30 腿除非实测**：mock/干跑行一律 `EXAMPLE_NOT_MEASURED`、count_in_30leg=0；只有窗内真抓且 valid_status=VALID_MEASURED 的行才可计腿，纸面现 0/30。

## 未核实清单

- 新浪单票 hq 接口可达性、响应字段序、09:32 耗时与时间戳精度、cum_vol 单位：**未核实**（沿 5638/5648，本项未真抓）；验收通过只证明补丁可合入/可回滚，不证明接口通。
- 账本真写入口、isST/amount 缺口 HOLD、bid1_vol/ask1_vol/open_vol 本地不可得：沿既有记录未就绪/留空，本项未重查、未关闭。
- 合入后仓内新 blob SHA、首次真抓结果：未发生，未核实。
- 本项未推仓库、未改 HELPER_TODO/DAILY、未改 5638 源文件（验收前后 sha 不变，实核）、未联网抓行情（仅 PAT 只读拉仓文件）、未下单。
