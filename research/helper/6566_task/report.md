# 6566 评分榜12-21首采执行包合成演练

## 机制依据
- 机制=低分首板排除须逐日积累、不可跨日沿用。评分榜排除线仅排除、非买信号。
- 已核实: 12-16版42行/<60主板26、12-17缺版、12-18版50行/<60主板36, 两版<60主板重叠仅1、新增35、退出25, 不可跨日沿用(6523/6528)。
- 6533积累账本首建3行(12-16在册/12-17缺版/12-18在册), 守卫6522五拒绝(重放/同日改价/空白HOLD回填/未来日/决策时点前)+append前缀。
- 6538接线S1-S8首个适用版次日2026-12-21; 6548失败留痕15字段四态枚举; 6552冻结09:00首采、重试10:30/13:30上限2次、15:00缺版判定点; 6557五情形合成5/5过、403停不重试、过点回填REJECT。
- 本项按冻结钟点合成演练全流程, 内存副本只打印, 不采集、不真落、真账本未碰。合成值标注SYN, 不编真实数字。

## 演练场景表
| # | 场景 | 钟点 | 期望 | 结果 |
|---|---|---|---|---|
| S1 | 首采成功落行 | 09:00 | append在册行(副本) | PASS |
| S2 | 首采失败→重试成功 | 09:00败→10:30 | 不落行等重试, 10:30 append | PASS |
| S3 | 两次失败→再试 | 09:00/10:30败→13:30 | 第2次重试(上限内)append | PASS |
| S4 | 判定缺版行 | 三败→15:00 | 15:00前落缺版REJECT, 15:00 append缺版行, 当日排除不可用不沿用旧版 | PASS |
| S5 | 403停不重试 | 09:00遇403 | STOP重试0次, 15:00缺版路径 | PASS |
| S6 | 过点回填拒绝 | 15:00判缺版后15:30回填 | REJECT | PASS |
| S7 | 重放拒绝 | 同行重复append | REJECT, 副本行数不变 | PASS |

合成演练汇总 7/7 PASS。

## P2固定表
| 项目 | 数值 |
|---|---|
| 样本数 | 合成场景7, 真实样本0 |
| 区间 | 目标日2026-12-21(未到,未核实); 依据版次2026-12-16~12-18 |
| 宇宙与ST/退市口径 | 不适用(流程演练, 无选股); 排除线<60主板口径见6523/6528 |
| 入场与离场时点 | 不适用; 冻结钟点09:00/10:30/13:30/15:00 |
| 成本三列 | 不适用 |
| 终值中位 p10 p90 | 不适用 |
| 最大回撤 | 不适用 |
| 两段 | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组及差值 t 值 | 不适用 |
| 滚动样本外 | 不适用 |
| 结论一句 | 12-21首采执行包七场景合成演练7/7过, formal_pass=0, 真采集待12-21按冻结钟点执行。 |

formal_pass=0(流程演练非策略回测, 不报过线候选)。

## output.txt全文
```
6566 合成演练 目标日2026-12-21 (真实版次未到,未核实; 合成值标注SYN)
副本账本初始(6533首建3行): [{'date': '2026-12-16', 'status': '在册', 'rows': 42, 'lt60_main': 26}, {'date': '2026-12-17', 'status': '缺版', 'rows': None, 'lt60_main': None}, {'date': '2026-12-18', 'status': '在册', 'rows': 50, 'lt60_main': 36}]
冻结钟点: 09:00首采 -> 10:30重试1 -> 13:30重试2(上限2) -> 15:00判定缺版; 403停不重试
  [留痕合成] scenario=S1 attempt=1 time=09:00 outcome=success state=在册 target=2026-12-21
[PASS] S1 09:00首采成功落行: APPEND 副本行(只打印,真账本未碰); 副本4行 末行={'date': '2026-12-21', 'status': '在册', 'rows': 'SYN', 'lt60_main': 'SYN'}
  [留痕合成] scenario=S2 attempt=1 time=09:00 outcome=fail_retryable state=未采 target=2026-12-21
  09:00失败(合成可重试) -> 等10:30重试, 不落行不沿用旧版
  [留痕合成] scenario=S2 attempt=2 time=10:30 outcome=success state=在册 target=2026-12-21
[PASS] S2 首采失败10:30重试成功: APPEND 副本行(只打印,真账本未碰); 副本4行
  [留痕合成] scenario=S3 attempt=1 time=09:00 outcome=fail_retryable state=未采 target=2026-12-21
  [留痕合成] scenario=S3 attempt=2 time=10:30 outcome=fail_retryable state=采失败 target=2026-12-21
  09:00+10:30两败(合成) -> 13:30第2次重试(上限2次内), 仍不落行
  [留痕合成] scenario=S3 attempt=3 time=13:30 outcome=success state=在册 target=2026-12-21
[PASS] S3 两次失败13:30再试成功: APPEND 副本行(只打印,真账本未碰); 重试次数=2=上限
  [留痕合成] scenario=S4 attempt=1 time=09:00 outcome=fail_retryable state=采失败 target=2026-12-21
  [留痕合成] scenario=S4 attempt=2 time=10:30 outcome=fail_retryable state=采失败 target=2026-12-21
  [留痕合成] scenario=S4 attempt=3 time=13:30 outcome=fail_retryable state=采失败 target=2026-12-21
  [留痕合成] scenario=S4 attempt=0 time=15:00 outcome=judged_missing state=缺版 target=2026-12-21
[PASS] S4 15:00判定缺版行: 13:30提前落缺版REJECT=True; 15:00 APPEND 副本行(只打印,真账本未碰); 当日排除不可用不可沿用12-18版
  [留痕合成] scenario=S5 attempt=1 time=09:00 outcome=http_403 state=采失败 target=2026-12-21
  09:00遇403(合成) -> STOP 不重试, 不绕过; 15:00按缺版判定路径(留痕注明403)
[PASS] S5 403停不重试: 重试次数=0; 15:00缺版行 APPEND 副本行(只打印,真账本未碰)
  [留痕合成] scenario=S6 attempt=0 time=15:30 outcome=backfill_attempt state=过点 target=2026-12-21
[PASS] S6 过点回填拒绝: REJECT 过点回填(6557,判定点15:00后改行)
  [留痕合成] scenario=S7 attempt=0 time=09:05 outcome=replay_attempt state=在册 target=2026-12-21
[PASS] S7 重放拒绝: REJECT 重放(6522); 副本仍4行

合成演练汇总: 7/7 PASS
真账本未碰(合成): 全程内存副本只打印, 无文件写/无采集/无网络
formal_pass=0 (流程演练非策略回测, 不报过线)
```

## 未核实
- 12-21真实版次未到, 未核实: 当日是否出榜、行数、<60主板数均未知, 合成值SYN不代表真实。
- 真账本未碰、未采集、未联网; 6548留痕15字段在本演练只打印子集示意, 全字段落痕待真执行核对。
- 12-21是否为交易日/首采可达性以当日实际为准, 未核实。
