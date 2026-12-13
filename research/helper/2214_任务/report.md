# 2214 任务

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；补扫文件2份（唯一内容1份），trials=0 |
| 区间 | 不适用/未核实：代码定位审计，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；被扫代码内 universe(n) 定义不在本文件，未核实 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 2212的P0清单为对照（backtest_gate.py×2未扫），差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | P0两份backtest_gate.py补扫完成：同sha同内容，是市场宽度regime分组回测脚本，无对账/分母判定命名与拦截路径，此两文件疑点解除，但星号导入的backtest.py未扫、生产属性仍未核实维持fail-closed，只定位不改代码，正式过线0。 |

可复跑命令：`python research/helper/2214_任务/run.py`（纯本地复扫内嵌原文并生成output.txt，不联网不下单）

## 范围（明示）
- 只扫2212的P0中backtest_gate.py两份：`research/scripts/backtest_gate.py`、`research/all/backtest_gate.py`（2026-12-14 PAT get-file，均status200）。
- 两份sha同为`e9239babd13a2bb53aaf4699c811b0fb890ee46d`，各2186字符51行，逐字相同，唯一内容1份，以下行号两份通用。
- 未扫（不在本项范围）：P0其余两处screener.py、research/all/screen_err.txt；星号导入的backtest.py（universe/kline_cached/limit_pct/features/outcome/stats/rotation定义均不在本文件，未核实）；scripts/all其余文件。命中/未命中只对上述2文件×19词成立。

## 关键词扫描（19词，大小写不敏感）
- 0命中18词：对账/对帐/核对/校验/门禁/放行/拦截/分母/denom/denominator/verify/valid/gate/check/reconcile/assert/raise/sys.exit。
- 唯一命中：exit 1处（L35字段名`exit_d`，非退出/拦截逻辑）。
- 文件名含gate但代码内无gate一词，无assert/raise/sys.exit，即无对账拦截/放行路径。

## 路径/函数/字段定位
- 实际功能：市场宽度regime分组脚本。L4-6 `universe(n)`（n默认400）→`kline_cached(symbol,250)`；L10-18逐日宽度`br={mean,upr,lu}`；L20-26等权指数nav/MA20/前5日收益r5；L28-35事件筛选；L37-51按regime分组打印。
- 本文件函数仅1个：`rep(name,fn)`（L37，筛选事件后打印`stats(v)`与`rotation(...)`）。其余调用universe/kline_cached/limit_pct/features/outcome/stats/rotation均来自L3 `from backtest import *`，定义未核实。
- 字段：输入`symbol/code`、K线`d/c`、features输出`base_ok/score/smart/lim`、事件`d/exit_d/sym/br{mean,upr,lu}/above/r5`、输出`signals/rot`。
- 判定路径（比较21处）：`len(k)<80`跳过（L11/L29）；涨停判定`p>=lim-0.3`（L16）；事件门槛`base_ok`且`score>=70`且`smart>0`（L32）、`outcome`为空跳过（L34）；分组门槛above（idx>MA20，L41-42）、lu%≥1/≥2（L43-45）、upr>0.5（L46-47）、r5<-2/≥2（L48-49）、mean≥1（L50-51）。均为分组统计门槛，非对账放行/拦截。

## 分母路径（除法5处）
- L14 `k[i].c/k[i-1].c`：前收为分母，本文件无零值守卫，数据来源kline_cached未核实。
- L18 `sum(x>0)/len(up[d])`与`lu[d]/tot[d]*100`：days取自up键、tot与up同循环配对累加（L15），文件内构造上分母非零。
- L22 `br.mean/100`：常数分母。L26 `idx[j]/idx[j-5]`：nav连乘值，无零值守卫（mean=-100时为零，未核实是否可能）。
- MA20（L23，j>=19守卫）与r5（L26，j>=5守卫，L48-49再判None）有窗口守卫；ma20为None时L35以`or 0`兜底。
- 无显式分母判定/对账校验代码；分母风险若存在，在未扫的backtest.py与数据层，未核实。

## 结论
2212降级依据中「backtest_gate.py×2未扫」一项已补扫解除：两文件无对账/分母判定/拦截代码。2204/2212其余漏扫（scripts/all其余py、screener.py、screen_err.txt、backtest.py星号导入）不变，生产路径仍未核实，维持fail-closed，不得宣称门已修复或全仓无对账代码。只定位不改代码。正式过线0（未做292代码末位奇偶分半两半五线验证，不报过线）。
