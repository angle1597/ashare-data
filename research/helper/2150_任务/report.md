# 2150 2146两前置冻结：leg/data_status枚举与48字段逐字段类型/必填性定版表+校验器升级干跑，判条件式判定前置是否清零

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；独立构造合法表4行（月检2+逐笔2）+类型盲区负测试35类，非市场数据；trials=0 |
| 区间 | 未核实/不适用（干跑）：只定版规格与验校验器，不取数、不跑回测；构造行沿2142落点2026-12/模板2027-01（未核实） |
| 宇宙与ST/退市口径 | 未核实/不适用（干跑）：不取数；主板3446/逐日真实isST沿2142原文，本项未独立核实 |
| 入场离场时点 | 未核实/不适用（干跑）：不改任何规则；月检定档沿2129、熔断action恒RECORD_ONLY沿2135（经2142转述） |
| 成本0.25/0.5/1%三列 | 未核实/不适用（干跑）：不算收益，无成本口径 |
| 终值中位p10p90 | 未核实/不适用（干跑）：不跑回测、不判收益 |
| 最大回撤 | 未核实/不适用（干跑）：同上 |
| 两段 | 未核实/不适用（干跑）：无回测分段 |
| 逐年 | 未核实/不适用（干跑）：同上 |
| 按周等权t | 未核实/不适用（干跑）：不判收益显著性 |
| 对照组及差值t | 未核实/不适用（干跑）：对照为2146结构校验器与本升级校验器（加类型层）互比，非收益对照组 |
| 滚动样本外 | 未核实/不适用（干跑）：真OOS为2027-01月检起影子计数+62纸面逐笔，均未核实、样本0 |
| 结论一句 | 48字段类型/必填定版+升级校验器干跑checks 42/42、类型盲区负测试35类全捕获，但leg恐慌码/data_status/verdict枚举与2129生成器实际取值对齐未核实，2146条件式判定前置未完全清零、维持条件式，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261214-0247/2150_任务 && python3 run.py > output.txt 2>&1`（自包含构造干跑，不联网、不下单）

## 前置来源（2026-12-14 PAT拉取原文）

- 2146条件式判定四条件：①入账前必跑校验器；②冻结枚举（leg恐慌腿码、data_status、state/verdict取值域）；③冻结逐字段类型与必填性（2146明示类型错位如字符串填数值字段当前不捕获，为已知盲区）；④查询纪律先按row_kind过滤。本项只做②③，①④为流程纪律、干跑不能清零。
- 2142：48字段=2129三十一+2135十六+row_kind，共享4（row_kind/leg/data_status/notes）、月检专属28、逐笔专属16；leg恐慌腿英文码未列、干跑占位PANIC，data_status构造值CONSTRUCTED_DRYRUN。
- 2129：三腿62/W4/恐慌、档位CONTINUE/REDUCE/STOP/RECOVER+PENDING模板、停腿段判读误杀/躲亏/删失；原文未列恐慌腿英文码、data_status取值域、verdict英文码、episode_id类型——以下定版中这些为新定版选择，标未核实，不冒充与生成器对齐。

## 枚举定版表

| 字段 | 定版取值域 | 来源/核实状态 |
|---|---|---|
| row_kind | MONTH_CHECK / TRADE_EXIT | 2142原文 |
| leg | 62 / W4 / PANIC | 62、W4原文；PANIC为2142占位定版为正式码，未核实与2129生成器实际取值是否一致，入真实账前须对齐（若生成器用他码，改本表一处并重跑负测试） |
| data_status | CONSTRUCTED_DRYRUN / PENDING / VERIFIED / UNVERIFIED | 仅CONSTRUCTED_DRYRUN见2142；余三值为新定版，未核实 |
| prev_state | CONTINUE / REDUCE / STOP / RECOVER | 2129/2142档位原文；PENDING禁作prev（负测试捕获） |
| state | CONTINUE / REDUCE / STOP / RECOVER / PENDING | 同上 |
| verdict | FALSE_STOP / AVOIDED_LOSS / CENSORED（或None） | 2129误杀/躲亏/删失语义；英文码新定版，未核实 |
| action | RECORD_ONLY（恒） | 2135/2142原文 |

## 48字段逐字段类型/必填性定版表

必填码：R=必填非None，O=可None（时点未到/首触发前），F=强制None（对方行型，串填捕获），C=条件必填（PENDING须None、非PENDING必填，f_act126例外可None未核实）。float字段接受int/float但拒bool、拒字符串、拒NaN/inf；int字段拒bool、拒float（如trade_seq=1.0、trigger=True——Python bool为int子类，是2146盲区的典型入口）。

| 字段 | 类型 | 月检行 | 逐笔行 | 约束 |
|---|---|---|---|---|
| row_kind | enum | R | R | row_kind枚举 |
| check_month | str:YYYY-MM | R | F | 合法年月 |
| check_date | str:YYYY-MM-DD | C | F | PENDING可None;余必填合法日期 |
| ind_through | str:YYYY-MM-DD | C | F | PENDING可None;余必填;<=check_date |
| leg | enum | R | R | leg枚举;逐笔恒62 |
| sel126 | float | C | F | PENDING须None;余必填>0有限 |
| sel252 | float | C | F | 同sel126 |
| f_act126 | float | O | F | 可None(未核实);PENDING须None;>0有限 |
| prev_state | enum | R | F | prev_state枚举(无PENDING) |
| state | enum | R | F | state枚举 |
| w_full | float | C | F | PENDING须None;余必填∈{0,0.5,1} |
| w_half | float | C | F | 同w_full |
| w_nostop | float | C | F | 同w_full |
| counted | int | R | F | ∈{0,1},bool禁;2026-12须0 |
| shadow_month_factor | float | O | F | 月末填;>0有限 |
| nav_leg_full | float | O | F | 月末填;>0有限 |
| nav_leg_half | float | O | F | 同上 |
| nav_leg_nostop | float | O | F | 同上 |
| nav_combo_full | float | O | F | 同上 |
| nav_combo_half | float | O | F | 同上 |
| nav_combo_nostop | float | O | F | 同上 |
| episode_id | str | O | F | 非空串或None(类型新定版,原文未列) |
| episode_shadow_factor | float | O | F | >0有限或None |
| verdict | enum | O | F | verdict枚举或None |
| forgone_full | float | O | F | >0有限或None |
| forgone_half | float | O | F | >0有限或None |
| exec_executable | int | O | F | ∈{0,1}或None,bool禁 |
| exec_filled | int | O | F | ∈{0,1}或None,bool禁 |
| exec_slippage | float | O | F | 有限或None |
| half_lot_feasible | int | O | F | ∈{0,1}或None,bool禁 |
| data_status | enum | R | R | data_status枚举 |
| notes | str | R | R | 可空串,禁None |
| trade_seq | int | F | R | >=1,bool/float禁 |
| exit_date | str:YYYY-MM-DD | F | R | 合法日期 |
| net_ret | float | F | R | >-1有限,字符串禁 |
| nav | float | F | R | >0有限,NaN/inf禁 |
| peak_nav | float | F | R | >0有限 |
| consec_loss | int | F | R | >=0,bool禁 |
| dd_from_peak | float | F | R | ∈[-1,0]有限 |
| trigger_k3 | int | F | R | ∈{0,1},bool禁 |
| trigger_k4 | int | F | R | 同上 |
| trigger_k5 | int | F | R | 同上 |
| trigger_k6 | int | F | R | 同上 |
| trigger_dd10 | int | F | R | 同上 |
| trigger_dd15 | int | F | R | 同上 |
| trigger_dd20 | int | F | R | 同上 |
| first_trigger_any | int | F | O | >=1或None(首触发前) |
| action | enum | F | R | 恒RECORD_ONLY |
## 校验器升级与干跑（output.txt原样数字）

- 升级点（2146结构层之上加类型层）：逐字段类型检查（BAD_TYPE）、枚举闭集检查（BAD_ENUM）、日期/年月格式与合法性（BAD_FORMAT，含2026-02-30）、数值范围（BAD_RANGE：权重∈{0,0.5,1}、二值∈{0,1}、nav/peak>0、dd∈[-1,0]、net_ret>-1等）、条件必填（PENDING禁数值、非PENDING指标/权重必填）、ind_through≤check_date；保留2146串填/重复键/2026-12不计数/STOP权重/逐笔leg恒62。
- 正测试：构造4行（2026-12 STOP月检、2027-01 PENDING月检、逐笔2）errs=[]；空表合法。
- 类型盲区负测试35类全捕获：sel126字符串、counted=True、w_half字符串/0.7、check_date斜杠/非法日、check_month=2026-13、leg=panic/恐慌、data_status=OK、state=HOLD、prev_state=PENDING、verdict=误杀（中文非定版码）、episode_id整数、exec_filled=2/True、notes=None、STOP缺sel126、sel126负数、f_act126字符串、trade_seq=1.0/True、trigger_k3=True、net_ret字符串、nav=NaN/inf/负数、dd为正、first_trigger_any=0、exit_date=None、action小写、consec_loss=1.5、ind_through晚于check_date、PENDING带sel126、逐笔串填权重。
- checks 42/42 PASS（规格完整性5+正测试2+负测试35）。

## 判定：2146条件式前置是否清零

**未完全清零，维持条件式。** 分项：③类型/必填前置——干跑层面清零：48字段逐字段定版、升级校验器对2146明示的类型盲区35类变异全捕获。②枚举前置——定版表已给出且校验器强制闭集，但leg=PANIC、data_status三新值、verdict英文码、episode_id=str与2129生成器实际取值对齐未核实（原文未列），入真实账前须与生成器实值逐一对齐，对齐前枚举只是本表内部一致、非外部核实。①入账前必跑校验器、④row_kind过滤查询纪律为流程条件，本项干跑不证明执行。任一真实入账若出现定版外枚举值，应先修定版表并重跑本校验器，不得放宽校验器迁就数据。

## 未核实与边界

- leg恐慌码/data_status/verdict/episode_id类型对齐、2026-12落点f_act126、2027-01月检日期/指标、真实62逐笔：均未核实，真实样本0。
- 校验器仍未覆盖：跨行时序一致性（trade_seq连续性、first_trigger_any单调性、prev_state链）、nav恒等式复算、权重与state档位映射全表（仅STOP三权重）——属语义层后续项。
- 只干跑，不改规则、不下单、不构成任何策略证据，不报过线。
