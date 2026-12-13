# 2216 2210残余探针放行负测试

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；构造穿透31例+对照5例，trials=0 |
| 区间 | 不适用/未核实：模板校验负测试，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 构造对照5例（合法放行1+已知非法拒4，证明校验器存活），非收益对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 2210残余4处放行逐条穿透全部成立（31/31，errs=[]），判模板校验须加层；只测试不改模板，维持降级fail-closed，只判据不下单，正式过线0。 |

可复跑命令：`python research/helper/2216_任务/run.py`（加载同级`../2205_任务/run.py`校验器构造穿透用例，不联网不下单；output.txt为实际输出，checks 36/36）

## 4处放行原文（2210 report.md残余探针节，已核对）
「2205校验器仍放行：scenario与dry_run_terminal不一致、measured列任意值/consistent任意串、三前置全False、不可能分母(0,0,1)落主码。四探针errs均=[]」

## 穿透结果（任一穿透判须加层，本轮4处全穿透）
- P1 scenario/dry_run不一致 10/10穿透：A+dry=GO_RECORD_ONLY（原探针）、A+dry=NO_GO_REFUSE_DENOM、C/D/E情形+dry=GO_PAPER_MAIN落主码、B+dry=NO_GO、dry=任意串XYZ/空串/None/整数123，全errs=[]。校验器只查scenario_id∈A-E，不查dry_run_terminal类型/值域、不查与SCENARIOS预置一致。
- P2 measured任意值 8/8穿透：measured_terminal=乱填+consistent=X（原探针）、consistent=N明示不一致仍落主码、consistent=Y但实测终态≠干跑终态、measured_denom=(9,9,9)≠分母(1,1,1)、measured_time=25:99:99、measured五列全None/全整数、consistent=空串，全errs=[]。五列只查存在，不查类型/值域/与分母及干跑终态一致；2203「任一不一致即停汇总复核」在校验层无落点。
- P3 三前置False 6/6穿透：三前置全False+主码（原探针）、任一单False+主码（3例）、全False+空账码、全False+ATTEMPTS_ONLY，全errs=[]。三前置只查bool类型，不查须为True。
- P4 不可能分母 7/7穿透：(0,0,1)落主码（原探针）、(1,0,1)、(0,1,1)、(1,1,99) fv远超issued/attempts、(2,3,3) fv>issued、(3,1,2) fv>attempts、(0,5,5)，全errs=[]。derive_go_code只看fv>0+无GAP即落主码，不查fv≤attempts、fv≤issued、issued=0⇒attempts=fv=0等分母自洽。

## 判定与须加层清单（只测试不改模板，未实施）
判：模板校验须加层，生产采纳前须补齐——(1)dry_run_terminal须等于SCENARIOS[scenario]预置（或等价映射）且类型/值域受限；(2)measured五列类型/值域校验+consistent∈{Y,N,待填}且与实测/干跑终态、分母三元组一致性校验，consistent=N不得落主码；(3)三前置须全True才可落码（或至少主码）；(4)分母自洽：fv≤attempts、fv≤issued、issued=0⇒attempts=fv=0、attempts=0⇒fv=0。补齐前维持2210降级fail-closed，原模板未核实未替换、生产采纳未核实。只测试不下单，正式过线0。
