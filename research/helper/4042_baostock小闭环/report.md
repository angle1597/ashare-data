# 4042 baostock同日对照小闭环可行性（只验通道不启用信号，403/429停）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 样本股6只（快照name_has_ST=1前3只+普通前3只）；实际对照compared=0（login失败，未查到isST）；无交易笔数/独立周数；新回测trials=0 | 快照日2026-12-15；计划查询2026-12-01..2026-12-15取最近交易日，未取得任何行 | 4033快照3191只（name_has_ST1=139、name_has_ST0=3052）；名称含大写子串「ST」记1为被验口径，baostock isST为对照真值（字段语义未核实，login未通） | 不适用（只验通道、无交易、无信号启用） | 不适用/不适用/不适用（不测收益） | 不适用（非回测） | 不适用（无净值序列） | 不适用（通道验证无分段收益） | 不适用（同上） | 不适用（无周收益样本） | 同日对照组未建成：compared=0、match=0、mismatch=0、same_day_compared=0；4037规格要求连续20日同日mismatch=0+变更≥3才解锁，当前连续通过0日 | 不适用（不产生信号；解锁后亦只向前生效、不回填） | 装库与import通（baostock-0.9.4、13.6秒），login被网络重置挡住（error_code=10002007 网络接收错误），通道未验通、正式信号不启用、fail-closed维持，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4042_task && python3 run.py`（输出打印并写入同目录 output.txt；未装时单次限时180秒 pip install 到 /tmp/4042_vendor，不改系统环境；login+查询限时90秒；403/429立刻停、不重试；表内数字从 output.txt 复制）

## 实测过程（output.txt 原样要点）

- 样本（确定性取自 4033 快照 csv，按 symbol 排序）：`SNAPSHOT rows=3191 name_has_ST1=139 name_has_ST0=3052 date=2026-12-15`；ST 三只 sh600053 *ST九鼎、sh600079 ST人福、sh600080 ST金花（name_has_ST=1）；普通三只 sh600000 浦发银行、sh600004 白云机场、sh600006 东风股份（name_has_ST=0）。
- 装库：初始 `IMPORT_FAIL ModuleNotFoundError: No module named 'baostock'`；单次 `pip install --target /tmp/4042_vendor baostock`（限时180秒）`PIP_RESULT returncode=0 elapsed_s=13.6`，装上 baostock-0.9.4 + pandas-3.1.2 + numpy-2.5.5 等（全部 Using cached 轮子，PyPI 实时网络是否可达未核实——缓存命中不能证明）；随后 `IMPORT ok version=00.9.40`。
- 登录：`LOGIN error_code=10002007 error_msg=网络接收错误。`（控制台另见连接被对端重置字样，未落入 output.txt，不作数字依据）。login_ok=0，未发起任何 query_history_k_data_plus 查询，queried=0/6，无 403/429 触发（错误为网络接收错误，非 HTTP 限流），按规则不重试风暴、本轮单次尝试即停。
- 对照：`COMPARE compared=0 match=0 mismatch=0 same_day_compared=0 same_day_match=0 same_day_mismatch=0 login_ok=0 queried=0/6 latest_dates=none`；`VERDICT channel_verified=0 signal_enabled=0 consecutive_pass_days=0 formal_pass=0`。

## 卡点清单

1. **baostock 登录服务器连接被重置（主卡点）**：装库/import 均通，login 阶段网络接收错误（10002007）。baostock 走自有 TCP 连接而非 HTTP，本沙箱出站到该服务器不通（与既往 TDX TCP 被挡同类，未核实具体 host/port 与拦截点）。通道未验通前，isST 字段语义、代码格式（计划映射 sh600053→sh.600053，未实测）、停牌日有无行、数据滞后天数全部未核实。
2. **依赖冲突风险**：baostock-0.9.4 拉入 numpy-2.5.5/pandas-3.1.2，pip 报 `scipy 1.11.4 requires numpy<1.28.0,>=1.21.6, but you have numpy 2.5.5`。本次装在 /tmp vendor 隔离目录未污染系统环境；若装入主环境会与现有 scipy 冲突，正式接入须用独立 venv/vendor 并固定版本。
3. **vendor 目录不持久**：/tmp/4042_vendor 为临时目录，重启即失；逐日对照积累（4037 要求连续20日）需要持久安装位置（如 workspace 内 venv）+ 每日盘前快照与同日对照的定时任务，本项均未建。
4. **同日性未验**：即便 login 通，baostock 最近交易日 isST 日期是否等于快照日（2026-12-15）未核实；若数据滞后，同日对照须等数据到齐后补做（4037 §6 允许对照滞后、不许快照事后补抓）。

## 最小验证步骤（下一步，按序，每步不过不进下一步）

1. 在出站可达 baostock 登录服务器的环境（或确认沙箱放行该 TCP 连接）重跑 `python3 run.py` 一次：判据 LOGIN error_code=0。仍失败则记录新错误原文，不重试风暴、不绕。
2. login 通后脚本自动对样本6只查 2026-12-01..2026-12-15 的 date,code,isST：核代码格式映射可逆、isST∈{0,1}、最新行日期与快照日同日性（same_day_compared），6只 match/mismatch 逐只落盘。
3. 样本6只全对且同日后，再按 4037 §2 扩到全宇宙3191只同日对照（覆盖≥99.9%、mismatch容忍0、only_* 逐只给据），单日结果落盘。
4. 每交易日盘前留存名称快照 + 同日对照，累计连续20日全过且窗口内 isST 变更≥3（两方向各≥1）才谈解锁；此前正式信号不启用、fail-closed 维持，缺失日清零不回填。

## 边界

- 只验通道不启用信号：signal_enabled=0、consecutive_pass_days=0；4037 规格（连续20日同日 mismatch=0+变更≥3解锁、当前0日不启用）不变，本项未推进连续计数。
- 试验计数=0（通道验证，不测新规则、不扫阈值）；paper only，不动真钱、不下单；未推仓库、未改 HELPER_TODO。
- 机制一句：把「baostock 能否作 isST 对照真值」拆成装库→登录→样本查询→同日对照四级小闭环逐级实测，本轮卡在登录级并留错误原文，避免在通道未通时先写全量对照代码或误报等价性进展。

formal_pass=0
