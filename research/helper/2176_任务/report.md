# 2176 对账门与go/no-go串联唯一路径：2170 S8后PASS门+2173六行矩阵合成单状态机（只演练不真抓取）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；单状态机1台、三情形+二次FAIL重演4、全组合枚举198，trials=0 |
| 区间 | 不适用/未核实：构造干跑（沿2170/2173构造情形与分母），不取数不回测 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST事前失败=G1触发标签 |
| 入场离场时点 | 不适用/未核实：不改腿规则不下单；门位盘后S8后、判据在门后、S9判停位只经GO终态 |
| 成本0.25/0.5/1%三列 | 不适用/未核实三档均不算 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：四情形终态互比+198枚举唯一性，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS为纸面采集 |
| 结论一句 | 2170的S8后PASS门与2173六行矩阵合成单状态机（S1-S8→守恒→GATE→VERDICT六行→唯一终态，S9只经GO终态），三情形落GO_PAPER_MAIN/GO_RECORD_ONLY/GO_RECORD_ONLY、二次FAIL落NO_GO_REFUSE_DENOM不入S9，198枚举每组恰一终态，checks 16/16，只演练不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2176 && python3 run.py > output.txt 2>&1`（纯本地构造，不联网不真抓取不下单；`SUMMARY checks=16 pass=16 fail=0`）

## 前置核实（2026-12-14 PAT get-file，status 200）
- 2170（report/run/output sha 1b7ca76/b549c1a/b7a30fb）：序列S1>S2>…>S8>GATE_RECONCILER_PASS>S9，门唯一在S8守恒后S9前；R0/R1/R2/R4回退S6、R3隔离回退S7（多错误取最早责任步），重跑至多1次，二次FAIL停、分母None、不入S9；三情形全就绪（假设）/组合B降级（G1,G2,G4,G5）/isST事前失败（G1）均GATE:PASS入S9。
- 2173（report/run/output sha b7a9b5b/dae9afb/adfe089）：有序六行首命中唯一——1守恒破NO_GO_STOP_BOOKING、2对账FAIL/无PASS/分母None→NO_GO_REFUSE_DENOM、3 GAP触发且分母>0→NO_GO_INCONSISTENT、4 GAP触发且分母=0→GO_RECORD_ONLY、5无GAP+PASS+分母>0→GO_PAPER_MAIN、6无GAP+PASS+分母=0→GO_PAPER_EMPTY_RECORD；132枚举唯一，GO仅纸面记录/主判计数资格。

## 单状态机（本项合成定版）
- 唯一路径：`S1>S2>S3>S4>S5>S6>S7>S8>[S8守恒?]>GATE_RECONCILER_PASS>VERDICT_6ROW>TERMINAL>S9_if_GO`。终态集合恰为2173六行结论，无第七终态；每输入组合恰落一终态。
- 守恒破（行1）优先于门：S8守恒破直接落NO_GO_STOP_BOOKING，不入门（破账不可对账）、不入S9，与2173行1优先序一致。
- 门FAIL非终态（首FAIL）：按2170唯一回退映射回S6/S7、自责任步重跑至S8再入门，重跑上限1次；GAP触发是当日事实、不因补账消失，重跑后仍带入VERDICT。二次FAIL落行2终态NO_GO_REFUSE_DENOM（2170「停/无分母/不入S9」与2173行2为同一终态，不再是两套说法）；2173情形C「对账器FAIL」在此机中是首FAIL非终态，须回退重跑后才定终态。
- GATE:PASS后VERDICT按行3-6定终态；PASS但分母None仍落行2（2173原义）。NO_GO_INCONSISTENT（行3）为本轮终态不入S9，纠正须新一轮运行重新入门，本轮不循环救活、不扫阈值。
- S9进入条件唯一：终态为GO_*才入S9判停位；GO_RECORD_ONLY/GO_PAPER_EMPTY_RECORD入S9只记录不计主判分母，GO_PAPER_MAIN带分母入S9且cum未达30/43/97/385不判停不偷看（2173行5）。NO_GO_*一律不入S9。

## 重演与枚举（output.txt原样）
- 全就绪（假设）：无GAP、PASS、分母attempts3（2166构造）→GO_PAPER_MAIN入S9；现实GAP8仍在、不可宣称全就绪。
- 组合B降级（G1,G2,G4,G5）：PASS、分母0→GO_RECORD_ONLY入S9记录位（对账PASS≠计主判）。
- isST事前失败（G1）：PASS、事前失败不入填充分母故分母0→GO_RECORD_ONLY入S9记录位；与组合B同终态、触发标签不同，每情形终态唯一（不要求情形间终态互异）。
- 二次FAIL：GATE:FAIL:R1>ROLLBACK->S6重跑>GATE:FAIL:R1>NO_GO_REFUSE_DENOM，无S9、分母None。
- 附加分支：首FAIL（R3隔离）回退S7修正后PASS落GO_RECORD_ONLY；守恒破落NO_GO_STOP_BOOKING且不入门；GAP误计分母落NO_GO_INCONSISTENT；无GAP空账落GO_PAPER_EMPTY_RECORD；PASS但分母None落NO_GO_REFUSE_DENOM。
- 全组合枚举198组（GAP代表类11×守恒2×门序3[PASS首过/FAIL后PASS/二次FAIL]×分母{None,0,3}）每组恰一终态：NO_GO_STOP_BOOKING 99、NO_GO_REFUSE_DENOM 55、NO_GO_INCONSISTENT 20、GO_RECORD_ONLY 20、GO_PAPER_MAIN 2、GO_PAPER_EMPTY_RECORD 2；机检S9出现⇔GO终态、GO终态⇒曾GATE:PASS且守恒未破。checks 16/16。

## 局限与未核实
- 构造干跑非真实发生；真实首日GAP触发、对账结果、分母、cum里程碑均未核实，须按2168执行单实测后喂入本状态机，不得以干跑终态冒充当日结论。
- 「行3为本轮终态、纠正走新一轮」与「守恒破不入门」为本项串联定版口径（分别承2173行序与2170门位理由），未经真实首日验证；真实运行若需同轮纠正重对账，须先改本状态机并重验唯一性，不得临场分叉。
- 只演练不真抓取、不下单、不改HELPER_TODO与已有文件；状态机≠策略证据，正式过线0，292分半门槛不变，不报过线。
