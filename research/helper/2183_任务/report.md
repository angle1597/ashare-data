# 2183 首日停记触发表：2178何时停+2176二次FAIL+2174值域盲区合成停记触发矩阵（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑三情形+盲区+二次FAIL，全组合枚举384，checks 20，trials=0 |
| 区间 | 2026-12-14首日停记判据；源2178/2176 PAT status 200核实，2174本地可读 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST留空=G1，两腿口径未核实（2178） |
| 入场离场时点 | 不适用：不改腿规则、不下单；停记判据在S8守恒/对账门后 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用：不算收益 |
| 终值中位p10p90 | 不适用/未核实：无收益样本 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：五情形停/不停互比+384枚举唯一性，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS为纸面采集 |
| 结论一句 | 停记触发矩阵有序首命中定唯一停/不停：A不停纸面主判、B不停只记录、C首FAIL不停回退重跑、盲区不停只记存在性标UNVERIFIED、二次FAIL停分母/汇总/判停，384枚举每组恰一码，checks 20/20，不下单、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0327-1214/2183 && python3 run.py > output.txt 2>&1`（纯本地构造，不联网不下单；`SUMMARY checks=20 pass=20 fail=0`）

## 来源
- 2178 `research/helper/2178_任务/report.md` PAT status 200（sha 7a94110）：何时停有序6行——S8守恒破停入账、对账FAIL/无PASS/分母None停汇总分母判停、GAP+分母>0停纠正、GAP+0只记录、无GAP+PASS+>0纸面主判、无GAP+PASS+0空账；cum未达30/43/97/385不判停不偷看；三情形A/B/C。
- 2176 `research/helper/2176_任务/report.md` PAT status 200（sha 3ea3048）：首FAIL非终态、回退S6/S7重跑至多1次，二次FAIL才落NO_GO_REFUSE_DENOM（分母None、不入S9）；守恒破不入门；2173情形C的FAIL在此机为首FAIL。
- 2174 本地 `helper-0317-1214/2174/`（report/output可读，未做PAT核对）：terminal 18个互斥拼写/类型、正式leg 4种标签并存、无定版枚举/正式码；只记存在性原样值标UNVERIFIED，不验合法性、不归一化、不进判停分母；缺失/空白/错账/额外字段拒记。

## 停记触发矩阵（有序首命中，本项合成）
作用域优先序（本项合成口径，未经真实首日验证）：全日停 > 行级拒记 > 暂缓重跑 > 不停记录。值域盲区为正交标注`+UNVERIFIED_VALUE`，不单独成行、不翻转停/不停——盲区停的是合法性判定与进分母资格，不是存在性记录本身（2174）。

| 序 | 触发条件 | 停/不停 | 唯一动作 |
|---|---|---|---|
| 1 | S8守恒破 | 停 | `STOP_BOOKING`停入账排查，不入门、不入S9 |
| 2 | 对账二次FAIL | 停 | `STOP_REFUSE_DENOM`停官方汇总/分母/判停，分母None，不入S9 |
| 3 | 对账无PASS | 停 | `STOP_REFUSE_DENOM_NO_PASS`停汇总/分母/判停，待对账 |
| 4 | PASS但`denom_main_filled_verified`=None | 停 | `STOP_REFUSE_DENOM`同行2 |
| 5 | PASS+GAP任一触发+该分母>0 | 停 | `STOP_INCONSISTENT`停，纠正降级误计后新一轮重对账，本轮不循环救活 |
| 6 | 身份行无效：terminal/leg缺失空白、leg错账、额外字段 | 停（行级） | `STOP_RECORD_ROW:*`只拒记该行，非全日停 |
| 7 | 对账首FAIL（无更高序触发） | 不停（暂缓） | `NOT_STOP_ROLLBACK_RETRY`回退S6/S7重跑≤1次，重跑前不定终态、不出官方分母 |
| 8 | PASS+GAP触发+该分母=0 | 不停 | `NOT_STOP_RECORD_ONLY`只记身份5与限定分母原值，不计主判 |
| 9 | PASS+无GAP+该分母>0 | 不停 | `NOT_STOP_PAPER_MAIN`纸面主判计数资格（非下单）；cum未达30/43/97/385不判停不偷看 |
| 10 | PASS+无GAP+该分母=0 | 不停 | `NOT_STOP_EMPTY_RECORD`空账记录，不判停 |

注：停记≠策略判停。cum里程碑未达不触发停记；盲区行即使落在行9，探针行本身仍不进判停分母、不作填充/判定证据（2174），行9资格来自限定分母`denom_main_filled_verified`而非探针值域。

## 干跑（构造，非真实发生；output.txt原样）
- A全就绪假设：PASS+无GAP+分母2+盲区标注→不停`NOT_STOP_PAPER_MAIN+UNVERIFIED_VALUE`；现实GAP8仍在，不可宣称全就绪。
- B组合B降级{G1,G2,G4,G5}：PASS+GAP+分母0→不停`NOT_STOP_RECORD_ONLY+UNVERIFIED_VALUE`。
- C对账器FAIL（2178原情形）：按2176为首FAIL→不停终态`NOT_STOP_ROLLBACK_RETRY`，修正2178直接落NO_GO的读法；重跑再FAIL才转行2停。
- 盲区情形：terminal=WHATEVER、leg=FORMAL未核实，PASS+无GAP+分母0→不停`NOT_STOP_EMPTY_RECORD+UNVERIFIED_VALUE`，只记存在性，不验合法性、不归一化、不进分母、不凭盲区造主判分母。
- 二次FAIL：→停`STOP_REFUSE_DENOM`，分母None、不入S9。
- 全组合枚举384组（守恒2×门序4×GAP2×分母3×身份4×盲区2）每组恰一码：停366/不停18；机检盲区翻转永不改变停/不停与基码、二次FAIL必停、S8必停入账、不停必（PASS或首FAIL）+身份OK+守恒未破。checks 20/20。

## 边界与未核实
只判据不下单、不推送、不改HELPER_TODO/已有文件；真实首日GAP触发、对账结果、限定分母、cum与值域定版均未核实，须实测后套本矩阵，不得以干跑结论冒充当日停/不停。作用域优先序为本项合成口径，真实运行若需改序须先改矩阵并重验唯一性，不得临场分叉。正式过线0，292分半门槛不变，不报过线。
