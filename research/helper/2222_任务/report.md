# 2222 2216穿透回填污染面：31穿透用例逐类映射2213回填五列误判落点

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；2216构造穿透31例逐类映射，trials=0 |
| 区间 | 不适用/未核实：模板校验污染面映射，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 无收益对照；映射对照为2213五列定义，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | STOP：31例中22例可直接致GO误判、4例潜在可致，2213回填五列全列受污染（终态28/一致17/分母10/宣告8/时刻3），明示停汇总复核不入S9、维持fail-closed，只判据不下单，正式过线0。 |

可复跑命令：`python3 research/helper/2222_任务/run.py`（纯本地映射干跑，不联网不下单；output.txt为实际输出，checks 10/10）

## 依据原文（PAT拉取核对，未猜）

- 2216 `research/helper/2216_任务/report.md`：穿透4类——P1 scenario/dry_run不一致10/10、P2 measured任意值8/8、P3 三前置False 6/6、P4 不可能分母7/7，合计31/31、errs=[]；判模板校验须加层，补齐前维持降级fail-closed。
- 2213 `research/helper/2213_任务/report.md` A7：按2203五列回填（时刻/宣告/终态/分母/与干跑一致），不一致=STOP_SUMMARY_REVIEW停汇总复核不入S9；当前态五情形唯一终态全NO_GO_REFUSE_DENOM。
- 本项GO风险分级为映射判定、非新实测：direct=按2216原文落主码或GO不被拦截；potential=干跑锚点任意化、无法排除GO误判；no_upward=降级/空账类终态误判、不向上误判GO。校验器现状与加层实施状态未核实（沿2216：未实施）。

## 逐类映射（31例全表见output.txt）

- P1（10例）→终态+与干跑一致：dry_run本身不在五列内，污染只能在终态列与一致列显形，且校验器不查dry与SCENARIOS预置一致，故一致列失去锚点。其中C/D/E+dry=GO_PAPER_MAIN共3例direct（C/E应NO_GO、D应GO_RECORD_ONLY）；dry=任意串/空串/None/整数4例potential；A降级两例与B+dry=NO_GO共3例no_upward（终态仍误判，按2203不一致亦应停汇总）。
- P2（8例）→对应measured列+一致列：8例全direct。最重为consistent=N明示不一致仍落主码——2213 A7的STOP_SUMMARY_REVIEW在校验层无落点；consistent=Y但实测≠干跑、measured_denom=(9,9,9)≠(1,1,1)、measured_time=25:99:99、五列全None/全整数、consistent=空串/乱填均不拦截GO。五列只查存在、不查类型/值域/一致性，回填本身即污染源。
- P3（6例）→宣告+终态：三前置本身不在五列内，回填五列无从检出前置False，污染落点是宣告列（宣告前提不实）与终态列（应NO_GO_REFUSE_DENOM却落码）。全False+主码与任一单False+主码共4例direct；全False+空账码/ATTEMPTS_ONLY 2例no_upward。
- P4（7例）→分母+终态：7例全direct。derive_go_code只看fv>0+无GAP即落主码，不查fv≤attempts、fv≤issued、issued=0⇒attempts=fv=0；(0,0,1)/(1,0,1)/(0,1,1)/(1,1,99)/(2,3,3)/(3,1,2)/(0,5,5)等不可能分母经回填分母列进入汇总，若measured_denom同源复制还会假一致（此为映射推论，未核实）。

## 污染面汇总与STOP判定

- 逐列落点命中（总66）：终态28、与干跑一致17、分母10、宣告8、时刻3——五列无一列干净，终态列近乎全覆盖。
- GO风险：direct=22、potential=4、no_upward=5。任一可致GO误判即明示STOP，本项22例direct已远超触发线。
- 明示STOP：停汇总复核（STOP_SUMMARY_REVIEW，不入S9）；2213回填五列在2216四项加层（dry预置一致、measured五列类型/值域/一致性且consistent=N不得落主码、三前置须全True、分母自洽）补齐并复测通过前，不得作GO判定依据；维持2213 fail-closed终态NO_GO_REFUSE_DENOM与唯一宣告，不自动落GO。
- 边界：只映射不改模板、不改HELPER_TODO与已有文件；只判据不下单、不动真钱；不涉及策略过线候选，292分半门槛不变，正式过线0。
