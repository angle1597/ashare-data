# 2159 2155四类不一致处置入校验器：2150定版修订稿（49字段）+升级校验器干跑174行复现，只修订稿不改2129生成器

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；174行结构复现（58月×3腿，按2155计数合成：HALVE 62:3/W4:11/PANIC:13、data_status恒None，其余档位分布未核实）+落点3+模板3+负/正测试22类；trials=0 |
| 区间 | 未核实/不适用（干跑修订）：不取数、不跑回测；合成月份仅为结构复现，非真实账本区间 |
| 宇宙与ST/退市口径 | 未核实/不适用（干跑修订）：不取数 |
| 入场离场时点 | 未核实/不适用（干跑修订）：不改任何规则/生成器 |
| 成本0.25/0.5/1%三列 | 未核实/不适用（干跑修订）：不算收益 |
| 终值中位p10p90 | 未核实/不适用（干跑修订） |
| 最大回撤 | 未核实/不适用（干跑修订） |
| 两段 | 未核实/不适用（干跑修订） |
| 逐年 | 未核实/不适用（干跑修订） |
| 按周等权t | 未核实/不适用（干跑修订） |
| 对照组及差值t | 未核实/不适用（干跑修订）：对照为2150原版校验器 vs 本修订稿校验器同喂174行 |
| 滚动样本外 | 未核实/不适用（干跑修订）：真OOS样本仍0 |
| 结论一句 | 四处置全部入修订稿与校验器：174行修订稿0错误全过、原2150误报174行/201实例（data_status174+HALVE27）被消除，死值REDUCE/FALSE_STOP/CENSORED作verdict被拒、censored正交共现合法，checks 27/27，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2159/2159_任务 && python3 run.py > output.txt 2>&1`（自包含干跑，不联网、不下单）

## 来源（2026-12-14 PAT拉取）

- 2155唯一处置：①state/prev REDUCE→HALVE（改定版）；②verdict=MISSED_GAIN/AVOIDED_LOSS/None、删CENSORED、新增censored int∈{0,1}正交字段（48→49）；③data_status月检R→O（None=月末未填）、四值保留标未核实、逐笔维持R未核实；④生成器占位"UNVERIFIED"→None（后续改生成器，本项不改）+定版补counted=0落点行check_date可None例外。
- 2150原版：48字段、prev/state含REDUCE、verdict=FALSE_STOP/AVOIDED_LOSS/CENSORED、data_status两行型均R、check_date/ind_through为C（PENDING可None、余必填合法日期）。

## 2150定版修订稿（仅四处变更，其余44字段类型/必填性/约束沿2150原文不动）

| # | 字段 | 2150原版 | 修订稿 | 依据 |
|---|---|---|---|---|
| 1 | prev_state/state | CONTINUE/**REDUCE**/STOP/RECOVER（state另+PENDING） | CONTINUE/**HALVE**/STOP/RECOVER（state另+PENDING）；REDUCE为非法值，校验器BAD_ENUM | 2129生成器实值+174行中HALVE 27行（2155） |
| 2 | verdict + **censored（新增第49字段）** | verdict=FALSE_STOP/AVOIDED_LOSS/CENSORED或None，月检O/逐笔F | verdict=**MISSED_GAIN**/AVOIDED_LOSS或None，月检O/逐笔F，简写MISSED/AVOIDED非法；**censored int∈{0,1}或None（bool禁），月检O/逐笔F，与verdict正交、任意组合合法**（含AVOIDED_LOSS+censored=1共现，2155实证2段）；CENSORED作verdict非法 | 生成器episode_accounting实值+独立censored标志（2155） |
| 3 | data_status | 四值枚举，月检R/逐笔R | 四值（CONSTRUCTED_DRYRUN/PENDING/VERIFIED/UNVERIFIED）不变但**月检R→O**（None=月末未填，填则须四值之一）；逐笔维持R（未核实）；四值本身仍未核实，生成器月末结账实际写入其一后才算对齐 | 生成器恒None、填写时点在月末（2155） |
| 4 | check_date/ind_through | C：PENDING可None、余必填合法YYYY-MM-DD | C不变，**补例外：counted=0落点行check_date可None**（非PENDING、日期未核实只登记不计数；ind_through仍须合法日期，落点合成值未核实）；占位串"UNVERIFIED"两字段均BAD_FORMAT；counted=1非PENDING日期None仍MISSING | 落点/模板占位实值（2155）；生成器占位→None待后续改生成器执行，本项未改 |

未变更未核实项沿2155：episode_id=str（无实值）、row_kind/action（无生成器对应物）、data_status四值与逐笔必填性——修订稿不宣称对齐。

## 升级校验器干跑（output.txt原样数字）

- 174行复现：修订稿errs=0全过；同批喂2150原版（去censored字段）误报174/174行、错误实例201=data_status缺失174+HALVE BAD_ENUM 27，与2155预估一致；落点3行（counted=0、check_date=None）与模板3行（PENDING、双日期None）修订稿全过。
- 负测试14类全捕获：REDUCE（state/prev）、FALSE_STOP、CENSORED作verdict、简写MISSED、censored=2/True、data_status=OK、check_date/ind_through="UNVERIFIED"、counted=1非PENDING日期None、2026-12 counted=1、小写panic、state=HOLD。
- 正测试6类全过：HALVE state+prev、MISSED_GAIN+censored=1、AVOIDED_LOSS+censored=1、verdict=None+censored=1、data_status月检None、月末填VERIFIED；逐笔data_status=None仍拒、填值过。
- checks 27/27 PASS（复现5+负14+正6+逐笔2）。

## 判定与边界

2155四类不一致在定版层已清零：修订稿与2129生成器实值（HALVE/MISSED_GAIN/censored正交/data_status填写时点）一致，174行不再误报，死值全部转非法。仍未清零：①生成器占位"UNVERIFIED"→None未执行（本项只修订稿、不改生成器，生成器现产出落点/模板行仍会被修订稿校验器以BAD_FORMAT拒绝——这是预期行为，逼占位清除而非放宽校验）；②data_status四值、episode_id类型、row_kind/action、逐笔data_status必填性未核实；③174行为按2155计数合成的结构复现，非真实账本逐行重验，真实账本入账前须以修订稿校验器实跑。2146前置①入账前必跑、④row_kind过滤为流程纪律，干跑不证明。不构成策略证据，不报过线。
