# 2694 amount/turnover当前日快照防再缺验证：新浪Market_Center小样本分页/字段/覆盖通过，可每日收盘后落盘防延段再缺（不补历史、不改面板）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 探针11次network_calls（计数3+hs_a分页3+大页长2+sh_a/sz_a首页2+尾页1），串行间隔≥1.2s；去重样本581只（bj300+sh100+sz181）；试验数=1个诊断配置，回测0、参数0 |
| 区间 | 当前日2026-12-14收盘后快照（探针18:05 CST，ticktime 15:30:00~15:35:45+）；不补2026-12-09~11历史 |
| 宇宙与 ST/退市口径 | hs_a总数5581=sh_a 2317+sz_a 2905+bj 359（差值推算）；主板面板3446只为子集，精确映射未核实；name含ST样本14/581，名称ST语义等价isST未全市场核实（承2687，只作观察层） |
| 入场与离场时点 | 不适用（数据通道验证，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；分段对照：面板12-14 amount/turnover覆盖0/3191 vs 本通道样本amount/turnoverratio非零580/581 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；一致性对照：样本主板200只与面板2026-12-14 close逐值全等200/200（maxdiff=0.0000）、volume逐值全等200/200 |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | 新浪Market_Center.getHQNodeData当前日快照可作每日收盘后amount/turnover/name落盘防再缺：计数端点可用（hs_a=5581）、分页sort=symbol无重叠且尾页56页81行与总数自洽（55×100+81=5581）、页长上限100（num=200/1000均只回100）故全量56页（或sh_a 24+sz_a 30=54页）串行≥1.2s约数分钟、字段amount/turnoverratio非零580/581且主板200只close/volume与面板逐值全等；但payload无日期字段须拉取方盖日期戳、turnoverratio与baostock turn等价性未核实、全量56页限速未实测（本轮11次无403/429），且只能防今后、补不了12-09~11历史、fail-closed不解除，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py`（同目录；串行≥1.2s、403/429立即停并记录，写output.txt/results.json；只读本地data-3y对账，不改面板、不全量拉）

## 分页与覆盖（output.txt原样）

- 计数端点 `Market_Center.getHQNodeStockCount?node=` http=200：hs_a='5581'、sh_a='2317'、sz_a='2905'（bj=5581-2317-2905=359，推算）。
- hs_a num=100 page1~3：各100行，symbol升序（page1 bj920000~bj920145、page2 bj920146~bj920368、page3 bj920370~bj920765），两两overlap=0。注意排序下前3页全为北交所，主板在后段页。
- 页长上限：num=1000与num=200均只回100行且与num=100 page1逐只相同——有效页长=100，全量hs_a须56页。
- 尾页page56=81行（sz301557~sz302132），55×100+81=5581与计数端点精确自洽，分页覆盖完整性在小样本下成立（全量逐页去重计数未实测）。
- sh_a首页sh600000~sh600133、sz_a首页sz000001~sz000518，均为100行主板码段。
- 每日落盘估算：hs_a 56页或sh_a+sz_a 54页，串行间隔1.2s+单页耗时约0.8~2.3s，全量约2~3分钟（算术估算，全量实测未核实）；本轮11次调用无403/429，56页连续拉取的限速行为未核实，须保留403/429停+漏斗打印（拉取行数 vs 计数端点、去重后行数、主板过滤后行数逐级打印）。

## 字段与语义（output.txt原样）

- 字段20个：amount/buy/changepercent/code/high/low/mktcap/name/nmc/open/pb/per/pricechange/sell/settlement/symbol/ticktime/trade/turnoverratio/volume。**无日期字段**——快照日期只能由拉取方盖戳，次日盘前拉取是否仍为前一日数据未核实，落盘必须记录拉取时点+ticktime分布防串日。
- 完整性（去重581只）：symbol/code/name/settlement/ticktime/mktcap/nmc 581/581非零；trade/open/high/low/volume/amount/turnoverratio 580/581非零，1只全零（疑停牌，未核实是哪只/原因）——落盘须保留零行并标注，不可静默丢弃（否则与停牌股混淆）。
- amount语义：amount/(volume×trade) n=580，min=0.9534、median=1.0009、max=1.0566，与「amount=成交额（元）=VWAP×volume」一致；与baostock amount逐值等价性未核实（延段无对照值）。
- turnoverratio：n=580，min=0.10944、median=1.4095、max=59.00619，量级与「换手率%」一致（单位推定，未核实）；与baostock turn（%）逐值等价性未核实，baostock恢复后须回测核对，未核对前只作观察层、不进正式规则。
- ticktime：bj样本15:30:00（300只），sh/sz样本15:34:58~15:35:45+多档——收盘后快照时点不齐，落盘时点建议≥15:40且逐行保留ticktime。
- name含ST样本14/581（如sh600053 *ST九鼎、sh600079 ST人福），可作戴帽/摘帽diff候选（承2687路线），语义等价性未全市场核实。

## 与面板对账

样本主板200只（sh_a/sz_a首页）与本地面板2026-12-14（3191行）匹配200只，close逐值全等200/200、volume逐值全等200/200——本通道当前日OHLCV与既有新浪K线段同源同值，amount/turnoverratio为面板缺失字段的当前日补位候选。面板12-14 amount/turnover仍全空，本项不改面板、不回填。

## 每日落盘判据（防再缺，前向）

可落盘，条件：①收盘后（≥15:40）串行≥1s拉sh_a 24页+sz_a 30页（或hs_a 56页），403/429立即停、当日标记缺失不重试风暴；②漏斗必印：计数端点总数→拉取行数→去重行数→主板过滤行数，任一级对不上当日快照标不可用；③逐行保留symbol/name/trade/volume/amount/turnoverratio/ticktime+拉取日期戳，零行保留标注；④与面板当日OHLCV抽查对账（close/volume逐值），对不上停用当日快照；⑤turnoverratio/名称ST在与baostock回测核对前只作观察层，不解锁fail-closed、不进正式信号。历史段12-09~11本通道补不了（只有当前日），延段正式信号继续锁2026-12-08（承2687/2688）。

## 边界

- 只验当前日快照分页/字段/覆盖估算，小样本11次调用，不全量拉、不补历史、不改面板；只新增research/helper/2694_topic/，不改HELPER_TODO.md与已有文件。
- 串行≥1.2s，403/429停规则内嵌run.py，本轮未触发；不绕过验证、不自动注册。
- 未核实项：全量56页限速、turnoverratio与baostock turn等价性、amount与baostock amount逐值等价性、主板3446精确映射、1只零行原因、次日盘前串日行为、名称ST全市场等价性。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
