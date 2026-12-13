# 2173 首日go/no-go判据矩阵：2168执行单+GAP8+对账器PASS+分母状态（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；判据6行+全组合枚举132+干跑3情形，trials=0 |
| 区间 | 2026-12-14开盘日判据；源2168/2164/2166/2167/2156 PAT拉取status 200核实 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST留空=G1 |
| 入场离场时点 | 不适用：责任时点09:25/09:31/盘后/判停位，不改腿规则、不下单 |
| 成本0.25/0.5/1%三列 | 不适用/未核实三档均不算 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：三情形结论互比，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS=12-14起纸面 |
| 结论一句 | 有序6行判据矩阵（守恒破/对账FAIL优先NO_GO，GAP触发至多GO_RECORD_ONLY，无GAP+PASS+分母>0才GO_PAPER_MAIN）全组合132枚举每组唯一结论，三情形干跑落GO_PAPER_MAIN/GO_RECORD_ONLY/NO_GO_REFUSE_DENOM，checks 11/11，正式过线0不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2173/out && python3 run.py > output.txt 2>&1`（纯本地，不联网不下单；`SUMMARY checks=11 pass=11 fail=0`）

## 输入合成
- 2168执行单9步：S1备单、S2–S5对应G1–G4（09:25/09:31）、S6盘后入账、S7对应G5–G8、S8守恒验、S9判停检查位（cum里程碑30/43/97/385，未达不判停不偷看）。
- GAP8（2156源2152）：G1 isST留空、G2记录器可达性、G3 `capture_ts_auction`未落盘、G4首分钟bar源未verified、G5 `primary_ledger`未定、G6未填充计分子/递补未裁定、G7补账/冲减未实现、G8校验器语义盲区/枚举占位；任一触发不可宣称全就绪。
- 对账器PASS（2164 reconciler-2164-v1）：R1版本矩阵/R2跨账唯一/R3逐腿守恒/R4总行守恒全过才发PASS，无PASS拒绝给判停分母（分母=None）。
- 分母状态：2166正常型主判单计issued6/attempts3（拒×4的24/12）、逐腿cum未达30；2167降级型filled2全降级、主判分母0只记录。

## 判据矩阵（有序，首命中即唯一结论）
| 序 | 条件 | 结论 | 含义 |
|---|---|---|---|
| 1 | S8守恒破 | `NO_GO_STOP_BOOKING` | 停入账排查，不宣称完成 |
| 2 | 对账器FAIL/无PASS/分母None | `NO_GO_REFUSE_DENOM` | 拒绝官方汇总与判停分母，缺口显性 |
| 3 | GAP任一触发且主判分母>0 | `NO_GO_INCONSISTENT` | 降级filled误计主判，纠正后重对账 |
| 4 | GAP任一触发且分母=0 | `GO_RECORD_ONLY` | 降级记录，只记录不计主判 |
| 5 | 无GAP+PASS+分母>0 | `GO_PAPER_MAIN` | 纸面主判计数资格；cum未达里程碑不判停 |
| 6 | 无GAP+PASS+分母=0 | `GO_PAPER_EMPTY_RECORD` | 空账记录，分母0不判停 |

GO仅指纸面记录/主判计数资格，非真钱、非下单、非策略过线。

## 干跑与枚举（output.txt原样）
- 全组合枚举132组（GAP代表类11×对账2×分母3×守恒2）每组恰一结论：NO_GO_STOP_BOOKING 66、NO_GO_REFUSE_DENOM 44、NO_GO_INCONSISTENT 10、GO_RECORD_ONLY 10、GO_PAPER_MAIN 1、GO_PAPER_EMPTY_RECORD 1；对账FAIL恒NO_GO、GAP触发恒非全GO。
- 情形A全就绪（假设）：无GAP+PASS+attempts分母3→`GO_PAPER_MAIN`；现实GAP8仍在，不可宣称全就绪（2168）。
- 情形B组合B降级{G1,G2,G4,G5}：PASS+分母0→`GO_RECORD_ONLY`（2167 filled2全降级）。
- 情形C对账器FAIL：无GAP+分母None→`NO_GO_REFUSE_DENOM`，即使无缺口也不得官方汇总。
- 三情形结论互异唯一；附加负例守恒破优先、G1单项只记录、空账记录均捕获。checks 11/11。

## 局限与未核实
- 构造干跑非真实发生；12-14真实GAP触发、记录器可达性、HF覆盖、primary_ledger、对账结果与分母均未核实，须开盘按2168执行单实测后套本矩阵。
- 任一GAP触发一律至多只记录为保守口径（源2156不可宣称全就绪+2167分母0）；G3等单项是否可保留主判未核实，不在本项放宽。
- 只判据不下单、不改HELPER_TODO/已有文件；判据矩阵≠策略证据，正式过线0，292分半门槛不变，不报过线。
