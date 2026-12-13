# 2220 2216加层校验稿

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；2216穿透31例重演+合法对照6例+已知非法对照4例，trials=0 |
| 区间 | 不适用/未核实：模板加层校验稿，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 合法6例不误拒+已知非法4例仍拒（构造对照），非收益对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 加层稿R1-R4重演2216的31穿透全拒（10/10+8/8+6/6+7/7）、合法6例不误拒，稿可采纳；只稿不改模板，生产是否采纳未核实，维持fail-closed，只判据不下单，正式过线0。 |

可复跑命令：`python research/helper/2220_任务/run.py`（加载同级`../2205_任务/run.py`校验器，31例构造照抄2216 run.py，不联网不下单；output.txt为实际输出，checks 44/44）

## 加层校验规则稿（逐条对应2216四处穿透，只稿不改模板）

- R1 dry_run预置一致（对P1）：`dry_run_terminal`须为str且恰等于情形预置——A/B→`GO_PAPER_MAIN`、C/E→`NO_GO_REFUSE_DENOM`、D→`GO_RECORD_ONLY`（预置源2205 `SCENARIOS`：A全顺/B首FAIL回退成功/C二次FAIL/D污染/E同刻）。任意串/空串/None/整数/与情形不符一律拒。
- R2 measured类型一致（对P2）：五列（measured_time/announcement/terminal/denom/consistent）须全为str；`consistent∈{Y,N,待填}`；`measured_terminal∈{待填}∪四码∪{NO_GO_REFUSE_DENOM}`；`measured_time`为待填或合法HH:MM:SS（时<24、分秒<60）；`measured_announcement`为待填或非空str；`measured_denom`为待填或`(i,a,f)`且三元组恰等于(issued,attempts,filled_verified)；回填成套——全待填+consistent待填，或四实测列全填+consistent∈{Y,N}；consistent=Y须measured_terminal==dry_run_terminal且分母三元组相等；consistent=N一律拒落码（停汇总复核，fail-closed，2203「任一不一致即停汇总复核」落点）。
- R3 三前置须True（对P3）：classification_explicit/main_counted_explicit/reconciliation_pass须全`is True`才可落任一码（含空账码/ATTEMPTS_ONLY）；任一False拒。
- R4 分母自洽（对P4）：filled_verified≤attempts、filled_verified≤issued、issued=0⇒attempts=filled_verified=0、attempts=0⇒filled_verified=0。不要求attempts≤issued（2205落点attempts=2、issued=1的ATTEMPTS_ONLY为合法，合法对照已覆盖）。

## 重演结果（output.txt实际输出）

- 保真：31例在原2205校验器下仍31/31放行（errs=[]），与2216穿透结论一致，构造未漂移。
- 全拒：加层后P1/R1拒10/10、P2/R2拒8/8、P3/R3拒6/6、P4/R4拒7/7，合计31/31全拒，每例拒绝理由命中对应R条（见output.txt逐例加层errs）。
- 不误拒：合法6例（A待填base、A实测全填consistent=Y、B回退、D污染RECORD_ONLY、ATTEMPTS_ONLY、空账EMPTY_RECORD）加层后errs全=[]；已知非法4例（fv=0冒充主码/gap_flag=None/GAP+fv>0/scenario_id=F）仍拒。
- checks 44/44。

## 判定与边界

判：稿可采纳——4处穿透逐条有对应加层规则且重演全拒、合法不误拒。只稿不改模板：未改2205校验器、未改原模板（原模板未核实）、未改HELPER_TODO；生产是否采纳本稿未核实，采纳前维持2210/2216降级fail-closed。规则稿未覆盖项未核实（如measured_announcement内容语义、C/E情形合法落码组合），不编。只判据不下单，正式过线0。
