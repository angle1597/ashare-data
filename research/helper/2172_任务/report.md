# 2172 占位→None生成器补丁规格：2165转换点写成2129生成器最小补丁规格+174行回归预期干跑（只规格不改生成器）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；干跑180行（2129内嵌HIST174+落点3+2027-01模板3），trials=0 |
| 区间 | 历史2022-02~2026-11月检174行（2129内嵌账本）+2026-12落点+2027-01模板；不取数、不跑回测 |
| 宇宙与ST/退市口径 | 不适用/未核实（补丁规格）：不选股 |
| 入场离场时点 | 不适用：只改两日期字段产出值，不改任何腿规则/判别线/权重 |
| 成本0.25/0.5/1%三列 | 不适用/未核实：不算收益 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：对照为补丁前产出 vs 补丁后产出逐格diff、及2165 S2转换层等价性 |
| 滚动样本外 | 不适用/未核实：真OOS/影子计数样本仍0 |
| 结论一句 | 2129生成器最小补丁仅2个调用点+1处打印字面（"UNVERIFIED"全文件4处），补丁后174行历史逐格零差异、落点/模板仅9个日期格占位→None、2165转换日志9→0判改净，checks 16/16，只规格不改生成器、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2172 && python3 run.py > output.txt 2>&1`（自包含：内嵌2129的HIST174行与make_row/validate_row原样逻辑，不联网、不下单；`SUMMARY checks=16 pass=16 fail=0`）

## 来源（2026-12-14 PAT拉取，status 200）

- 2165（`research/helper/2165_任务/report.md`+run.py+output.txt）：转换点写死生成器侧、校验器之前、仅限`check_date`/`ind_through`两日期字段，`data_status=="UNVERIFIED"`禁转，残留占位恒拒BAD_FORMAT，改净判据=转换日志0条，checks 18/18。
- 2129（`research/helper/2129_任务/report.md`+run.py+output.txt）：三影子31字段生成器，HIST174行、落点3行`check_date="UNVERIFIED"`、2027-01模板3行双日期`"UNVERIFIED"`，checks 16/16，影子计数样本0。实测其run.py中`"UNVERIFIED"`共4处：落点调用1、模板调用同行2参、LAND打印字面1；HIST174行零占位；其`validate_row`不查日期格式（占位行现校验违规0，补丁价值在2159/2165口径下恒拒清零）。
- 2159（`research/helper/2159_任务/report.md`）：49字段修订稿，counted=0落点check_date可None、PENDING双None可、占位串BAD_FORMAT。

## 最小补丁规格（P1–P4，本项不落码到2129）

| # | 位置（2129 run.py） | 改法 | 禁改/理由 |
|---|---|---|---|
| P1 | 落点行构造 `make_row("2026-12","UNVERIFIED","2026-11-30",…)` | 第二参→`None`：`make_row("2026-12",None,"2026-11-30",…)` | `ind_through="2026-11-30"`是真实指标截止日，不动；counted=0不变 |
| P2 | 模板行构造 `make_row("2027-01","UNVERIFIED","UNVERIFIED",leg,None,…)` | 两日期参→`None,None` | 指标三值/权重本已None，state=PENDING、counted=1不变 |
| P3 | LAND打印字面 `check_date=UNVERIFIED` | →`check_date=None`（或改`f"check_date={r['check_date']}"`） | 只影响日志文本，不影响行数据；不改则日志与数据不一致 |
| P4 | 全文件 | 禁全局替换`"UNVERIFIED"`、禁在校验器加静默转换、禁改`make_row`签名/`validate_row`/判别线/权重/`data_status` | `data_status=="UNVERIFIED"`是2159保留合法值（2165 S1负测试实证全局转换毁合法值）；校验器恒拒残留占位（2165 S2/S7） |

落码后验收顺序（沿2165 S0–S8）：原始行冻结→S2转换层日志应为0条（非0=未改净）→2159修订稿49字段校验→残留占位恒拒不入账。生成器是否已按本规格落码、真实产出行形态：未核实（本项未改、未查仓库外副本）。

## 174行回归预期（干跑实测，output.txt原样）

- 历史174行：补丁不触HIST构造，独立重生成逐格diff=0，占位格0，state逐行复现账本、2129校验违规0，月数62=26/3/22/7、W4=43/11/3/1、恐慌=34/13/8/3，停腿腿月33/174不变。
- 落点3行：仅`check_date`占位→None，`ind_through=2026-11-30`/STOP/counted=0不变，2129校验[]、2165 S7=PASS；补丁前S7恒拒BAD_FORMAT（预期）。
- 模板3行：双日期占位→None，PENDING/counted=1不变，2129校验[]、S7=PASS。
- 全180行diff恰9格（落点3+模板6），字段集仅{check_date,ind_through}，state/三权重/counted/data_status逐行不变。
- 等价性：2165 S2转换层作用于补丁前180行=补丁后180行逐行全同，日志9条；作用于补丁后日志0条——即补丁≡把过渡转换层前移到产出处，落码后转换层可退役、恒拒保留。
- 负测试：合成`data_status="UNVERIFIED"`行转换层不触（日志[]）；落点改counted=1后None仍MISSING（补丁不制造放行）；落点`ind_through=None`仍MISSING。
- checks 16/16。49字段全字段语义、逐笔行形态未核实（沿2165），真实入账前须以2159修订稿校验器实跑。

## 边界

只规格干跑：不改2129生成器、不改校验器、不改HELPER_TODO.md/已有文件、不真抓取、不下单；补丁规格≠策略证据，正式过线0，292分半门槛不变，不报过线。
