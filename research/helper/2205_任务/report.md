# 2205 首日记录模板改版稿

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；构造干跑见正文，trials=0 |
| 区间 | 不适用/未核实：模板改版稿，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 构造对照见正文，非收益对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 改版稿加go_code四值枚举+gap_flag明示位+五情形回填列，四码逐一有落点，文本层可采纳；原模板未核实未替换、生产未采纳前维持fail-closed，只改版稿不下单，正式过线0。 |

可复跑命令：`python research/helper/2205_任务/run.py`（纯本地构造，不联网不下单；output.txt为实际输出，checks 25/25）

## 改版稿字段（2201须改项落点）
- 新增`go_code`四值枚举（必填）：`GO_PAPER_MAIN`/`GO_RECORD_ONLY`/`GO_RECORD_ATTEMPTS_ONLY`/`GO_PAPER_EMPTY_RECORD`（2197全名）；简称`ATTEMPTS_ONLY`/`EMPTY_RECORD`不作合法值，防歧义。
- 新增`gap_flag`bool明示位（必填）：缺位/None/字符串/整数1一律拒，不得由空缺推断无GAP。
- 保留已核实字段（2201）：三前置明示位`classification_explicit`/`main_counted_explicit`/`reconciliation_pass`+分母三元组`issued`/`attempts`/`filled_verified`（明示0可记、None/"0"/bool不可记，2192/2197）。
- 新增五情形回填列（2198/2203）：`scenario_id`(A-E)+`dry_run_terminal`预置+`measured_time`/`measured_announcement`/`measured_terminal`/`measured_denom`/`consistent_with_dry_run`；实测列只写待填不预填，任一不一致即停汇总复核、清零前不入S9（2203）。

## 四码逐一落点（2197规则，run.py校验）
| go_code | gap_flag | 分母(issued,attempts,filled_verified) | 语义 |
|---|---|---|---|
| GO_PAPER_MAIN | false | fv>0（如1,1,1） | 正常纸面主记录 |
| GO_RECORD_ONLY | true | fv=0（如1,1,0） | GAP+明示0，只记录 |
| GO_RECORD_ATTEMPTS_ONLY | false | attempts>0、fv=0（如1,2,0） | 无GAP有尝试无成交 |
| GO_PAPER_EMPTY_RECORD | false | (0,0,0) | 空账明示0 |

全组合枚举24组四码逐一可达、fv=0永不落GO_PAPER_MAIN；2197未定义组合7组（GAP+fv>0共6组、issued>0/attempts=0/fv=0无GAP共1组）显式fail-closed拒落码待复核，不硬凑落点。负测试14条全拒（fv=0冒充主码、gap_flag缺位/字符串/1、简称与表外go_code、fv=None/"0"/bool、误填码、缺回填列、scenario表外）。

## 采纳判定
四码逐一有落点+gap_flag明示位+五情形回填列齐全，改版稿**文本层可采纳**；但原首日记录模板本身未核实（2201：模板路径PAT查404）、本稿未替换原模板、生产未采纳未核实，采纳前明示0情形维持fail-closed只记录不落GO_PAPER_MAIN。只改版稿不下单，正式过线0。
