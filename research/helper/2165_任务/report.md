# 2165 2159修订稿49字段入2163一页动作：占位→None生成器后续处置与首日校验顺序写死干跑（只清单不改生成器）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；干跑构造行18类checks（正5+恒拒/条件拒8+乱序/误转/幂等/处置唯一/冻结5），trials=0 |
| 区间 | 2026-12-14首日入账顺序；不取数、不跑回测 |
| 宇宙与ST/退市口径 | 不适用/未核实（校验顺序清单）：不选股 |
| 入场离场时点 | 不适用：只定09:25前/盘后入账校验先后，不改任何腿规则 |
| 成本0.25/0.5/1%三列 | 不适用/未核实：不算收益 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：对照为正确顺序 vs 乱序/误转/漏转干跑 |
| 滚动样本外 | 不适用/未核实：真OOS样本仍0 |
| 结论一句 | 占位→None转换点写死在生成器侧、校验器之前且仅限两日期字段，校验器对残留占位恒拒，S0–S8顺序干跑18/18、乱序/误转/漏转均被捕获，入2163第2条09:25前唯一动作，不改生成器、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0307-1214/2165_任务 && python3 run.py > output.txt 2>&1`（自包含干跑，不联网、不下单；`SUMMARY checks=18 pass=18 fail=0`）

## 来源（2026-12-14 PAT拉取，status 200）

- 2159（`research/helper/2159_任务/report.md`）：49字段修订稿——HALVE代REDUCE、verdict=MISSED_GAIN/AVOIDED_LOSS/None+censored正交新增第49字段、data_status月检O（None=月末未填）/逐笔R未核实、counted=0落点check_date可None、占位"UNVERIFIED"两日期字段BAD_FORMAT；生成器占位→None为后续处置、本项未改，生成器现产出仍被校验器拒绝属预期；174行0错误，checks 27/27。
- 2163（`research/helper/2163_任务/report.md`）：一页5条，第2条枚举4不一致09:25前唯一动作原为「只登记待后续修订、不以2150校验器大批误报为准入判据」；本项以2159修订稿更新该条动作（见下），其余4条不动。正式过线0。

## 写死顺序 S0–S8（生成器后续处置+首日校验，唯一顺序）

| 步 | 做什么 | 为什么不可换 |
|---|---|---|
| S0 | 原始行冻结留档，转换产生新行+日志，不原地改 | 漏转/误转可追溯、可重跑 |
| S1 | 占位扫描仅限`check_date`/`ind_through`两日期字段查`=="UNVERIFIED"` | `data_status=="UNVERIFIED"`是2159保留四值之一，全字段转换会毁合法值（负测试实证：逐笔行PASS→MISSING） |
| S2 | **生成器侧转换点（校验前唯一转换点）**：两日期字段占位→None，逐处记日志，其余字段不转，幂等 | 2159处置④是改生成器产出、不是放宽校验器；校验器内静默转换会使恒拒失效、占位永不清零 |
| S3 | 49字段集齐（含censored）先验，缺/多先拒 | 字段集错时枚举判定无意义 |
| S4 | 枚举：HALVE合法、REDUCE拒；verdict两值+None，FALSE_STOP/CENSORED/简写拒 | 死值不复活（2159） |
| S5 | censored int{0,1}/None、bool禁，与verdict正交任意组合 | 2155共现2段实证 |
| S6 | data_status月检O（None可、填须四值）、逐笔R（None拒，未核实沿2159） | 填写时点在月末 |
| S7 | 日期条件：残留占位串**恒拒BAD_FORMAT**（先于条件放行）；PENDING双None可；counted=0落点check_date可None但ind_through须合法日期；counted=1非PENDING任一None=MISSING | 转换只清占位、不制造放行：counted=1占位转None后仍MISSING |
| S8 | 处置唯一：按S3→S7首个错误定唯一REJECT码，全过=PASS（可带转换日志），不叠加、不事后改码 | 同行多错只报首错，防双计处置 |

生成器后续处置清单（本项不执行）：①生成器落点/模板行两日期字段改产None、不再产"UNVERIFIED"；②改完以本顺序对真实产出行实跑，转换日志应为0条（日志非0=生成器未改净）；③在改净前，入账管线以S2转换层过渡、日志逐条登记，不许把转换层并入校验器。生成器是否已改、真实产出行形态：未核实。

## 干跑结果（output.txt原样）

- 正5：落点counted=0占位转None过、模板PENDING双占位转None过、HALVE+MISSED_GAIN+censored=1+data_status=None月检过、data_status=UNVERIFIED不转换过、AVOIDED_LOSS+censored=1过。
- 恒拒/条件拒8：漏转占位直入恒拒BAD_FORMAT、counted=1转None仍MISSING、counted=0 ind_through转None MISSING、逐笔data_status=None拒、REDUCE/FALSE_STOP/CENSORED死值拒、censored=True拒。
- 负测试5：校验先于转换误拒落点行（乱序捕获）、全字段转换毁data_status合法值（误转捕获）、转换幂等、多错只报首错（处置唯一）、原始行冻结不原地改。
- checks 18/18。49字段中42个沿2150未变更字段在干跑以占位名表示、只验字段计数与7关键字段语义——全字段逐项语义未核实，真实账本入账前须以2159修订稿校验器实跑。

## 入2163一页动作（第2条更新，其余4条不动）

09:25前唯一动作（替换2163第2条原动作）：首日入账一律走S0–S8——先冻结原始行、仅两日期字段占位→None并记日志、再以2159修订稿49字段校验（HALVE/MISSED_GAIN/censored正交/data_status月检None均合法，不再以2150误报为准入判据），残留占位恒拒不入账、转换日志非0登记为生成器未改净；不宣称枚举全对齐（data_status四值/episode_id/row_kind/action/逐笔必填仍未核实）。

## 边界

只清单干跑：不改生成器、不改校验器、不真抓取、不下单；校验顺序≠策略证据，正式过线0，292分半门槛不变，不报过线。
