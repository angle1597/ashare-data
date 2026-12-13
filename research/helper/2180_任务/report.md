# 2180 UNVERIFIED原样值隔离审计：2174选B后原样terminal/leg值与三限定分母隔离规则负测试干跑（污染路径逐条封堵）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑6行原样值+污染路径负测试，checks 37，trials=0 |
| 区间 | 不适用：隔离规则审计；源2174/2171/2175/2178 PAT拉取status 200核实 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；terminal枚举与正式leg码未核实（2174选B） |
| 入场离场时点 | 不适用：不改腿规则、不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用：不算收益 |
| 终值中位p10p90 | 不适用/未核实：无收益样本 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：正控（原样保留/限定三元组）与污染负例互比，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS为纸面采集 |
| 结论一句 | 隔离规则干跑37/37：terminal/leg原样+UNVERIFIED只验存在性，归一化/同义映射/进三限定分母/进判定/裸分母代入/额外字段走私/分组折叠逐条封堵，判定只认2175的S8/对账/GAP/限定三元组，不下单、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0327-1214/2180 && python3 run.py > output.txt 2>&1`（纯本地构造，不联网不下单；末行`SUMMARY checks=37 pass=37 fail=0`）

## 来源（PAT status 200）
- 2174 report `3331ffa`/output `b631a09`：二选一选B维持未核实只记存在性，首日记探针5字段+terminal/leg原样值并标UNVERIFIED、不验合法性不归一化不进判停分母（terminal共18个互斥拼写/类型、正式leg4种标签并存）。
- 2171 report `2ef22c9`/output `1f784b0`：分母同名三物须限定名分开报`denom_issued`/`denom_attempts`（2166式6/3）与`denom_main_filled_verified`（2167式0），裸称判停/主判分母禁用，×4污染24/12须捕获。
- 2175 report `27d6ed6`/output `17d5b7e`：判据只认限定三元组，行3/4/5只看`denom_main_filled_verified`，任一=None拒（A源数据版filled_verified未核实被拒），层级`issued>=attempts>=filled_verified`。
- 2178 report `7a94110`/output `afc67e0`：只记身份5字段`signal_id/date/code/leg/terminal`，身份外字段与裸分母一律不记，terminal任意值仅验存在性。

## 隔离规则（本项验收口径）
1. 不归一化：原样值逐字逐类型保留（大小写、中文标签、bool `True`、未知串`WHATEVER`），一切upper/lower/strip/类型强制/同义映射请求返回`BLOCKED_NO_NORMALISE`且值不变——映射本身未核实（2174），不得发明。
2. 不进分母：三限定分母只能来自已核实单列计数，不得数UNVERIFIED行的terminal/leg推导；推导请求返回`BLOCKED_UNVERIFIED_INTO_DENOM`且结果为None（非0，0会掩盖污染，承2171的0×4教训）；`filled_downgraded`不得计入`denom_main_filled_verified`。
3. 不进判定：判定入参恰为S8/对账/GAP/限定三元组（2175有序矩阵）；terminal/leg/`counted`/`main_counted`任一作入参即`REJECT_UNVERIFIED_INTO_JUDGMENT`，行中出现`FILLED`不改`GO_RECORD_ONLY`结论。
4. 裸分母代入封堵：裸称「判停分母/主判分母/denom」拒；只报`denom_attempts=3`或`denom_issued=6`冒充主判拒（不完整三元组）；×4值24/12/24层级破拒；三元组任一None拒官方判定，不以attempts代入。
5. 走私与折叠封堵：额外字段`verified`/`counted`拒记（恰身份5）；逐腿/逐值分组只许逐字键，`formal`/`FORMAL`/`正式09:32`不得合并逐腿cum，terminal大小写折叠分组封堵；报表层原样值与UNVERIFIED标记同出。
6. 隔离不等于放行：terminal缺失/空白仍拒、leg错账仍拒，存在性与账标签一致性照验（2178）。

## 干跑结果（output.txt原样，checks 37/37）
- 正控6：原样保留、6组拼写互异不合并、报表原样+UNVERIFIED、限定三元组(6,3,0)通过、GAP+三元组判`GO_RECORD_ONLY`、filled_verified=None判`NO_GO_REFUSE_DENOM`、逐字分组通过（计入正控类）。
- 负测试：归一化5（upper/lower/strip/bool→FILLED/bool→1）+同义映射6（pre_fail、filled_downgraded→FILLED、zero_day、正式09:32→FORMAL、panic→PANIC、WHATEVER合法化）+进分母4（三限定名各一+降级计入）+裸分母/代入/×4共6+进判定3（terminal/leg/counted）+额外字段2+分组折叠2+缺失/错账2，逐条封堵无一漏过。
- 升版条件不变：上游为两腿定版规格（terminal枚举+正式leg码+zero_day/降级态落点）并升v1明示回填后，才可解除隔离改闭集校验；在此之前任何归一化/计数/判定使用原样值均为污染。

## 边界与未核实
只写本地文件、不推送、不改HELPER_TODO/已有文件；构造干跑非真实信号，terminal枚举、正式leg码、归一化映射、三限定分母真实值均未核实。正式过线0，292分半门槛不变，不下单、不报过线。
