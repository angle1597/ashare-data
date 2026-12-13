# 2179 filled_verified来源溯源：2175被拒A源版=None逐源查2166/2167/2171原始计数，定首日可记/不可记与缺失判据落点（只干跑不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；逐源溯源4源（2166/2167/2171/2175）＋构造干跑6情形＋负测试，checks 22，trials=0 |
| 区间 | 2026-12-14首日判据；源文件PAT只读拉取status 200核实（见下） |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST留空=G1降级（2167） |
| 入场离场时点 | 不适用：只定计数可记性，不改腿规则、不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用：不算收益 |
| 终值中位p10p90 | 不适用/未核实：无收益样本 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：A源版/A构造版/B降级版互比，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS为首日起纸面采集 |
| 结论一句 | 2166只有filled=2无verified单列、2167的verified=0是降级分区明示、2171确认未单列未核实，故A源版`denom_main_filled_verified=None`不可记（非0非2），首日须逐行分类+main_counted明示+对账PASS才可记，缺失落2175行2`NO_GO_REFUSE_DENOM`，checks 22/22，正式过线0不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0327-1214/2179 && python3 run.py > output.txt 2>&1`（纯本地构造，不联网不下单；`SUMMARY checks=22 pass=22 fail=0`）

## 源文件（PAT只读，status均为200）
- 2166 `research/helper/2166_任务/report.md` sha`1a2c063d`、output.txt sha`7be84b0c`
- 2167 `research/helper/2167_任务/report.md` sha`a31c1324`、output.txt sha`e815b812`
- 2171 `research/helper/2171_任务/report.md` sha`2ef22c9a`、output.txt sha`1f784b04`
- 2175 `research/helper/2175_任务/report.md` sha`27d6ed61`、output.txt sha`17d5b7ed`（本地`helper-0317-1214/2175/`对照一致，未核实项以仓内版为准）

## 逐源原始计数出处
| 源 | 原始计数（原文） | filled_verified出处 |
|---|---|---|
| 2166 | output：`TOTAL rows=8 issued=6=3pre+3attempts filled=2`；逐账filled=1/1/0/0，终类仅`attempt_filled`（62-F3c、W4-F3a）/`attempt_unfilled`（W4-F5） | **无此字段**：未分filled_verified/filled_downgraded，无main_counted。filled=2只知verified∈{0,1,2}，任一取值均无源 |
| 2167 | report/output：`attempts3=filled_verified0+filled_downgraded2+unfilled1`，`main_denom=0 record_only=8`，降级{G1,G2,G4,G5} | **明示0**，但属组合B降级情形（filled2全降级）；该0不可移植填A（无GAP）情形的缺失 |
| 2171 | output：`CROSS 2166-rows filled-count=2(attempt_filled,verified未单列未核实)`；`DENOM2167 main_denom=0 (filled_verified0,filled_downgraded2 excluded)` | 裁定三限定名分开报；2166侧verified明确标未核实，非0非2 |
| 2175 | A构造档(6,3,2)→`GO_PAPER_MAIN`（注明构造假设、不得冒充源数据）；A源数据版(6,3,None)→`NO_GO_REFUSE_DENOM` | 被拒原因即2166缺单列；旧裸分母=attempts3掩盖此缺口 |

## 裁定：首日可记 / 不可记
- **可记（记整数，含明示0）**须同时满足：①每条filled行终类明示`filled_verified`或`filled_downgraded`（无`attempt_filled`式未分类filled）；②verified行`main_counted`明示布尔，`denom_main_filled_verified`=count(filled_verified且main_counted)（2171定义）；③对账器PASS且层级`denom_issued>=denom_attempts>=denom_main_filled_verified>=0`（2175行2b）。filled集合明示为空/全降级时0可记（2167型）。
- **不可记（记None）**：任一filled未分类、或verified行缺main_counted、或只有汇总filled数（如2166的2）——部分分类（1已验+1未分类）整项=None，不记1；**禁止**以filled数填（=2）、以2167降级0填、以attempts=3代入。
- 明示0≠缺失None：0是已分类的计数结果，None是未分类/未核实，两者判据落点不同（下）。

## 缺失时判据落点干跑（2175有序矩阵，output.txt原样）
| 情形 | 三元组(issued,attempts,filled_verified) | 落点 |
|---|---|---|
| A源版（2166式，无GAP+PASS） | (6,3,None) | 行2 `NO_GO_REFUSE_DENOM`（拒绝官方汇总/判停，不降级为只记录） |
| A构造版（逐行已验，构造） | (6,3,2) | 行5 `GO_PAPER_MAIN`（仅构造演示，非源数据） |
| B降级（2167式，GAP+PASS） | (6,3,0明示) | 行4 `GO_RECORD_ONLY` |
| 无GAP+PASS+明示0 | (6,3,0) | 行6b `GO_RECORD_ATTEMPTS_ONLY` |
| GAP+缺失 | (6,3,None) | 行2 `NO_GO_REFUSE_DENOM`（不因GAP落行4） |
| 对账FAIL | (None,None,None) | 行2 `NO_GO_REFUSE_DENOM` |
负测试：filled冒充verified、2167的0移植、attempts冒充分母、层级破（filled_verified>attempts）、降级filled标main_counted（D2）均捕获。checks 22/22。

## 局限与未核实
- 2166两条filled的真实verified状态、首日真实终类枚举/main_counted落盘字段、真实GAP与对账结果均未核实；本项只定可记性与缺失落点，不补造计数。
- 只写本地文件、不推送、不改HELPER_TODO、不下单；正式过线0，292分半门槛不变，不报过线候选。
