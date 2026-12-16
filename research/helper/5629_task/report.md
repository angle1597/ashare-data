# 5629 isST补数小闭环探活：baostock 5只样本探活12-09后isST/amount

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 探活样本 5 只主板（sz.001234 普通/5623账本候选、sh.600053 与 sh.600079 本地 data-3y 2026-12-08 isST=1 的 ST 样本、sh.600000 与 sz.000001 普通，本地 12-08 isST=0）；登录失败，实际查到 0 只、0 行；纸面入账 0 笔、62/548/632 各 0/30；独立周数 n/a（探活项，不跑收益） |
| 区间 | 拟查 2026-12-09..2026-12-16 日线（缺口六交易日 12-09/10/11/14/15/16，沿 5624）；探活时点 2026-12-17 06:0x CST（盘前）；实际返回 0 行，日期覆盖无 |
| 宇宙与 ST/退市口径 | 主板 5 只样本（2 只 ST 历史/现状、3 只普通，选取依据本地 data-3y 12-08 isST 实测）；拟查字段 date,code,open,high,low,close,volume,amount,turn,tradestatus,isST，不复权（adjustflag=3）；未查到数据，isST/amount 有无均未核实 |
| 入场与离场时点 | n/a（探活项）；无入账、无入场/离场，冻结口径未改，不全量不解冻 |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账，纸面净值恒 1.0000） |
| 终值中位 p10 p90 | n/a/未核实（0 笔，无终值分布） |
| 最大回撤 | 纸面 0.0000（净值恒 1.0000） |
| 两段 2021–23/2024–26 | n/a/未核实（本项不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实（纸面周收益全 0） |
| 对照组及差值 t | n/a/未核实（0 入账无可比序列） |
| 滚动样本外 | 未核实（HOLD 0/30 未解除，无真 OOS） |
| 结论一句 | baostock 已装（venv 内 00.9.40）但登录即连接重置（error_code=10002007 网络接收错误），按规矩立停不重试、5 只样本 0 只查到，12-09 后 isST/amount 是否可补未核实，62/548/632 纸面 HOLD 0/30 维持，formal_pass=0 |

可复跑：`python3 -m venv /tmp/baostock-venv && /tmp/baostock-venv/bin/pip install baostock && cd research/helper/5629_task && /tmp/baostock-venv/bin/python run.py > output.txt`（本机系统 pip 被 externally-managed/PEP 668 拒绝，故用 venv；baostock 为 PyPI 正式包。exit=0，stdout 原样见 output.txt）。

formal_pass=0（只探活、不全量、不解冻、不入账、不报过线；不涉及过线候选）。

## 探活实测（原样出自 output.txt）

- 安装：系统 `pip3 install --user baostock` 被 externally-managed-environment 拒绝（PEP 668 原文）；改建 `/tmp/baostock-venv` 后 `pip install baostock` 成功，`baostock_version=00.9.40`。
- 登录（仅 1 次）：`[Errno 104] Connection reset by peer` / `接收数据异常，请稍后再试。` / `login error_code=10002007 error_msg=网络接收错误。`
- 按约束立停：未重试登录、未发任何个股查询（每只 0 次），5 只样本 isST/amount 均无返回、日期覆盖为空。无 403/429 字样（baostock 为 TCP 接口，返回的是连接重置/网络接收错误）。
- 脚本结论行：`conclusion=探活未通(登录失败,立停不重试) HOLD维持 formal_pass=0`；TOTAL 行未打印（登录失败提前返回）。

## 判读

5624 指出的唯一真值路线（重跑原 Baostock 源补六日 isST/amount）本轮第一步就断在登录连接层：包能装、服务连不上。这与既往记录的沙箱内 TDX TCP/Eastmoney push2 被挡同类，但本项未做网络层归因验证，断因（沙箱出口限制/源端拒绝/临时故障）未核实，不得据此断言源端无 12-09 后数据。下一步若要续探，须先解决出口连通性（或换可达网络环境），再按同一 5 只样本小闭环重跑，通了也只写探活结论、全量补数与解冻另行定规；在此之前缺口 19,146 行不变、解冻五条件仍全未满足（沿 5624）、纸面 HOLD 0/30 不动。

## 未核实清单（明说）

- baostock 源端 2026-12-09 后 isST/amount/turn 是否已更新、厂商 isST 口径/生效时点——未核实（登录未通，0 行返回）。
- 连接重置的断因未核实；是否限速/封 IP 未核实（仅登录 1 次，未重试试探）。
- 5 只样本 12-09..12-16 逐日 isST/amount 值未核实（无数据，不编）。
- 本项未推仓库、未改 HELPER_TODO、未改冻结、未动真钱/未下单；交付仅本地三文件，父级统一推。
