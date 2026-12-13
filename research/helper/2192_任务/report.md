# 2192 filled_verified 明示0与None判据落点复核：2185的0可记/None不可记入2175限定名矩阵重枚举

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑：2175原132组合复现＋扩档220组合（分母5档）＋0/None逐对88对＋2185的32例×4语境＋混淆负测试15例，trials=0 |
| 区间 | 不适用/未核实：逻辑干跑，无时间区间；源2185/2175/2179 report.md经PAT拉取status 200核实 |
| 宇宙与ST口径 | 不适用/未核实：不选股、无股票宇宙 |
| 入场离场 | 不适用：不下单、无入场离场 |
| 成本三列（0.5%/0.7%/1%） | 不适用/不适用/不适用：无交易、无成本 |
| 终值中位p10p90 | 不适用/未核实：无回测终值 |
| 回撤 | 不适用/未核实 |
| 两段（2021–23/2024–26） | 不适用/未核实 |
| 逐年 | 不适用/未核实 |
| 周t | 不适用/未核实 |
| 对照组差t | 不适用/未核实：明示0档与None档互比，非收益对照 |
| 滚动OOS | 不适用/未核实 |
| 结论一句 | 明示0在守恒完好+对账PASS时继续判定落GO码、None恒落NO_GO_REFUSE_DENOM，可判语境22/22对主码不同、全部88对完整落点（含pinpoint）无一同码，bool/"0"/0.0等混淆值全拒，checks 15/15，正式过线0不报过线。 |

可复跑命令：`python research/helper/2192_任务/run.py`（本地交付副本同内容：`cd ~/workspace/goals/goal-4/hidden_files/helper-0347-1214/2192_任务 && python3 run.py`，`output.txt`为其实测输出，exit 0，纯本地不联网不下单。）

## 源裁定（PAT status 200）

- **2185**（`research/helper/2185_任务/report.md`）：三前置齐备才可记`filled_verified`（含明示0）——P1逐行分类明示、P2 `main_counted`明示、P3对账PASS且`issued>=attempts>=denom>=0`；缺任一恒`None`不填0、落`NO_GO_REFUSE_DENOM`；8组合×4行集32例，齐备值2/0/0/0，缺失28例全None。
- **2175**（`research/helper/2175_任务/report.md`）：裸分母改限定名三元组`(denom_issued, denom_attempts, denom_main_filled_verified)`，有序首命中矩阵（行1守恒破/行2对账FAIL或任一None/行2b层级破/行3 GAP且fv>0/行4 GAP且fv=0/行5无GAP+PASS+fv>0/行6a空账/行6b尝试只记录），132组合分布66/44/10/10/1/1；A源版`(6,3,None)`被拒。
- **2179**（`research/helper/2179_任务/report.md`）：A源版`filled_verified=None`不可记（非0非2）；明示0（2167降级分区）与缺失None判据落点不同，0不可移植填缺失。

## 重枚举与验收（output.txt实测）

- **2175原132复现**：GAP代表类11（10有GAP+1无GAP）×对账2×分母档3`[(None,None,None),(6,3,0),(6,3,2)]`×守恒2，分布与2175逐码一致（STOP_BOOKING 66/REFUSE_DENOM 44/INCONSISTENT 10/RECORD_ONLY 10/PAPER_MAIN 1/ATTEMPTS_ONLY 1）。
- **扩档220**：分母5档并列入矩阵——全None、A源版`(6,3,None)`、明示0`(6,3,0)`、构造`(6,3,2)`、空账明示0`(0,0,0)`；分布STOP 110/REFUSE 77/INCONSISTENT 10/RECORD_ONLY 20（明示0两档各10）/PAPER_MAIN 1/ATTEMPTS_ONLY 1/EMPTY_RECORD 1。A源版守恒完好时4语境（GAP×对账）全`NO_GO_REFUSE_DENOM`带`fv_none` pinpoint；明示0对账PASS时GAP落`GO_RECORD_ONLY`、无GAP落`GO_RECORD_ATTEMPTS_ONLY`、空账落`GO_PAPER_EMPTY_RECORD`——0可记继续判定，None拒绝。
- **0 vs None逐对**：`(6,3,0)vs(6,3,None)`与`(0,0,0)vs(0,0,None)`在44语境（GAP类11×对账2×守恒2）共88对。可判语境（守恒完好+对账PASS）22对主码全不同（0落GO_*、None落REFUSE）；全部88对完整落点`(code,row,reasons)`无一相同。同主码仅出现在高优先停机语境（守恒破44对同`NO_GO_STOP_BOOKING`、对账FAIL 22对同`NO_GO_REFUSE_DENOM`），但None恒多带`fv_none` pinpoint、0不带——停机优先不掩盖缺失，落点不同码验收以完整落点为准，此为本项明示口径，未核实项不以同主码冒充同落点。
- **2185入矩阵**：8前置组合×4行集32例，fv按2185规则生成后入2175矩阵4语境（守恒完好）：缺任一前置28例×4=112落点全`NO_GO_REFUSE_DENOM`带`fv_none`；明示0三行集（全降级/verified全非main/空集）对账PASS时6落点全GO_*继续判定。
- **混淆负测试**：fv取`False/True/"0"/"None"/""/0.0/-0.0/[]/{}/nan`共10例全拒`NO_GO_REFUSE_DENOM`（`invalid_type` pinpoint，精确`type is int`判，bool不吞成0）；issued/attempts侧混淆5例（`True/"3"/"6"/3.0/0.0`）全拒；fv=-1与fv=4>attempts落行2b`NO_GO_INCONSISTENT_DENOM_TRIPLE`，与0/None均不同码；正对照fv=1落`GO_PAPER_MAIN`，矩阵非全拒。

checks：**15/15 PASS**（`SUMMARY checks=15 pass=15 fail=0`）。

## 边界与未核实

- 本项只验判据逻辑与构造验收；真实首日数据源能否提供三前置明示位、真实GAP/对账/三分母值均未核实，不编。
- 只写本地文件、不推送、不改其他文件；不动真钱、不下单；不涉及策略过线候选，无五线/分半判定，正式过线0，不报过线。
