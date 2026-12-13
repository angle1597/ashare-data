# 2201 任务

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；构造干跑见正文，trials=0 |
| 区间 | 不适用/未核实：规格核实，不取行情 |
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
| 结论一句 | 四GO码对首日记录模板字段对表：模板本身未核实、ATTEMPTS_ONLY/EMPTY_RECORD两码无已核实字段承接，判须改模板，只判据不下单，正式过线0。 |

可复跑命令：`python research/helper/2201_任务/run.py`（纯本地构造，不联网不下单；output.txt为实际输出）

## 对表（2197四码 × 首日记录模板）
已核实字段仅2185三前置明示位（classification_explicit/main_counted_explicit/reconciliation_pass）与denom三元组（issued/attempts/filled_verified）口径；首日记录模板文件本身未核实（仓库`research/helper/paper/cold_2026-12-14.json`本项PAT查404，模板路径未核实），无`go_code`枚举字段的已核实证据，gap_flag字段亦未核实。四码所需字段与缺口见output.txt。
## 判定
缺ATTEMPTS_ONLY/EMPTY_RECORD任一承接即须改模板：两码均无已核实字段承接，判**须改模板**——模板须加`go_code`四值枚举字段+gap_flag明示位，fv=0三情形（GAP/尝试>0/空账）各有落点后另项验收；改前明示0情形按fail-closed只记录不落GO_PAPER_MAIN。正式过线0。
