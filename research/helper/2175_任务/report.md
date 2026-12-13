# 2175 分母限定名入判据矩阵：2173「分母>0」按2171三物逐行重写＋132重枚举＋三情形重演（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；判据8行（原6行重写＋2b层级行＋6拆a/b）＋全组合枚举132＋三情形重演，trials=0 |
| 区间 | 2026-12-14开盘日判据；源2173/2171三文件PAT拉取status 200核实 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST留空=G1 |
| 入场离场时点 | 不适用：责任时点09:25/09:31/盘后/判停位，不改腿规则、不下单 |
| 成本0.25/0.5/1%三列 | 不适用/未核实三档均不算 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：三情形及A构造版/源数据版互比，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS=12-14起纸面 |
| 结论一句 | 2173裸「分母」逐行改限定名三元组（denom_issued/denom_attempts/denom_main_filled_verified）后132组合仍每组唯一结论（66/44/10/10/1/1），三情形重演落GO_PAPER_MAIN/GO_RECORD_ONLY/NO_GO_REFUSE_DENOM，但A源数据版因filled_verified未核实=None被拒、旧裸分母=3掩盖此缺口，checks 17/17，正式过线0不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2175 && python3 run.py > output.txt 2>&1`（纯本地，不联网不下单；`SUMMARY checks=17 pass=17 fail=0`）

## 源与问题（PAT status 200）
- 2173矩阵行3–6裸写「主判分母>0/=0」，情形A取分母3（=attempts）、情形B取分母0（=filled_verified），同名两物；2171已裁定同名三物须限定名分开报、裸称禁用：2166 `denom_issued=6/denom_attempts=3`（filled2的verified未单列，未核实），2167同分区issued/attempts式6/3但 `denom_main_filled_verified=0`。

## 逐行重写（有序，首命中唯一）
| 序 | 2173原行 | 2175限定名行 | 结论 |
|---|---|---|---|
| 1 | S8守恒破 | 同，三分母取值无关 | `NO_GO_STOP_BOOKING` |
| 2 | 对账FAIL/分母None | 对账FAIL/无PASS，或三限定名任一=None | `NO_GO_REFUSE_DENOM` |
| 2b | （新增） | 负数或层级破 `not(denom_issued>=denom_attempts>=denom_main_filled_verified)` | `NO_GO_INCONSISTENT_DENOM_TRIPLE` |
| 3 | GAP且主判分母>0 | GAP且 `denom_main_filled_verified>0`（issued/attempts>0本身正常、不触发） | `NO_GO_INCONSISTENT` |
| 4 | GAP且分母=0 | GAP且 `denom_main_filled_verified=0`（即使issued=6/attempts=3） | `GO_RECORD_ONLY` |
| 5 | 无GAP+PASS+分母>0 | 无GAP+PASS且 `denom_main_filled_verified>0` | `GO_PAPER_MAIN` |
| 6a | 无GAP+PASS+分母=0 | 无GAP+PASS、filled_verified=0且issued=attempts=0 | `GO_PAPER_EMPTY_RECORD` |
| 6b | （6拆分） | 无GAP+PASS、filled_verified=0但issued/attempts>0 | `GO_RECORD_ATTEMPTS_ONLY` |

GO仅指纸面记录/主判计数资格，非真钱、非下单、非策略过线；cum里程碑（30/43/97/385）未达不判停不偷看不变。

## 132重枚举与三情形（output.txt原样）
- 枚举维度不变：GAP代表类11×对账2×分母档3×守恒2=132；分母档改三元组：`(None,None,None)`／`(6,3,0)`2167型／`(6,3,2)`构造filled_verified>0档（非声称2166 verified=2）。每组恰一结论：NO_GO_STOP_BOOKING 66、NO_GO_REFUSE_DENOM 44、NO_GO_INCONSISTENT 10、GO_RECORD_ONLY 10、GO_PAPER_MAIN 1、GO_RECORD_ATTEMPTS_ONLY 1（原2173的GO_PAPER_EMPTY_RECORD 1被6b取代，空账三元组全0为枚举外负例仍捕获）。对账FAIL恒NO_GO、GAP恒非全GO、GAP+filled_verified=0即使issued/attempts>0恒只记录。
- 情形A全就绪构造档：无GAP+PASS+(6,3,2)→`GO_PAPER_MAIN`；**A源数据版**：(6,3,None未核实)→`NO_GO_REFUSE_DENOM`——2173以attempts=3冒充分母>0掩盖了filled_verified缺口，限定名后显性拒绝，须verified单列后才可判主判。
- 情形B组合B降级{G1,G2,G4,G5}：PASS+(6,3,0)→`GO_RECORD_ONLY`；旧裸读issued>0或attempts>0会误落行3不一致，限定filled_verified=0才正确落行4。
- 情形C对账器FAIL：无GAP+(None,None,None)→`NO_GO_REFUSE_DENOM`。三情形结论互异唯一；附加负例：任一限定名None拒、层级破/负数拒、守恒破优先、三元组全0空账、无GAP尝试只记录，均捕获。checks 17/17。

## 局限与未核实
- 构造干跑非真实发生；2166 filled的verified单列、12-14真实GAP触发/对账结果/三分母真实值均未核实，须开盘实测后套本矩阵，三分母分开报、裸称禁用。
- 层级 `issued>=attempts>=filled_verified` 按2171定义（attempts⊆issued、filled_verified⊆filled⊆attempts）设定；若verified口径另定须先改定义再改矩阵，未核实前不放宽。
- 只判据不下单、不改HELPER_TODO/已有文件；判据矩阵≠策略证据，正式过线0，292分半门槛不变，不报过线。
