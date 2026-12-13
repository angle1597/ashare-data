# 2210 2205模板改版稿采纳验收

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；构造验收35项，trials=0 |
| 区间 | 不适用/未核实：模板验收，不取行情 |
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
| 结论一句 | 2210判据35/35全过，2205改版稿文本层采纳验收通过；原模板未核实未替换、生产采纳未核实，维持降级fail-closed，只判据不下单，正式过线0。 |

可复跑命令：`python research/helper/2210_任务/run.py`（加载同级`../2205_任务/run.py`独立判据重演，不联网不下单；output.txt为实际输出，checks 35/35）

## 逐项验收（任一缺判未采纳，本轮无缺）
- A四码落点9项：`go_code`恰四全名`GO_PAPER_MAIN`/`GO_RECORD_ONLY`/`GO_RECORD_ATTEMPTS_ONLY`/`GO_PAPER_EMPTY_RECORD`，四码各有合法落点（分母1,1,1/gap真1,1,0/1,2,0/0,0,0），fv=0永不落主码，简称`ATTEMPTS_ONLY`/`EMPTY_RECORD`与表外值全拒。
- B gap_flag 5项：必填bool明示位，缺位/None/字符串`'true'`/整数1全拒，不得由空缺推断无GAP。
- C五情形七列7项：`scenario_id`/`dry_run_terminal`/`measured_time`/`measured_announcement`/`measured_terminal`/`measured_denom`/`consistent_with_dry_run`逐列存在、必填、缺失即拒。
- D五情形5项：A全顺/B首FAIL回退成功预置`GO_PAPER_MAIN`、C二次FAIL/E同刻`NO_GO_REFUSE_DENOM`、D污染`GO_RECORD_ONLY`，逐项与2203干跑终态一致。
- E未定义7组7项+全组合2项：24组枚举未定义集恰7组（无GAP issued>0/attempts=0/fv=0共1组、GAP+fv>0共6组），每组derive=None且填任一四码全拒，fail-closed落点成立、不硬凑；已定义17组四码全可达。

## 残余探针（超出2210判据，不计checks，生产采纳前须补）
2205校验器仍放行：scenario与dry_run_terminal不一致、measured列任意值/consistent任意串、三前置全False、不可能分母(0,0,1)落主码。四探针errs均=[]（output.txt）。故本轮只判文本层采纳条件满足；原首日记录模板未核实（2201路径404）、未被本稿替换、生产采纳未核实，维持降级fail-closed，补齐残余校验并完成生产替换核实前不得解除。只判据不下单，正式过线0。
