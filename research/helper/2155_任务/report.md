# 2155 枚举实值对齐核查：2129生成器实值逐项对2150定版枚举，只核查不改生成器

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；2129生成器代码实值集（174历史行+3落点+3模板+13段的取值域）对2150定版枚举，干跑负测试18类；trials=0 |
| 区间 | 未核实/不适用（干跑核查）：不取数、不跑回测 |
| 宇宙与ST/退市口径 | 未核实/不适用（干跑核查）：不取数 |
| 入场离场时点 | 未核实/不适用（干跑核查）：不改任何规则/生成器 |
| 成本0.25/0.5/1%三列 | 未核实/不适用（干跑核查）：不算收益 |
| 终值中位p10p90 | 未核实/不适用（干跑核查） |
| 最大回撤 | 未核实/不适用（干跑核查） |
| 两段 | 未核实/不适用（干跑核查） |
| 逐年 | 未核实/不适用（干跑核查） |
| 按周等权t | 未核实/不适用（干跑核查） |
| 对照组及差值t | 未核实/不适用（干跑核查）：对照为2129代码实值 vs 2150定版表 |
| 滚动样本外 | 未核实/不适用（干跑核查）：真OOS样本仍0 |
| 结论一句 | leg=PANIC与生成器实值完全对齐，但另有4类不一致（state/prev的HALVE对REDUCE、verdict的MISSED_GAIN对FALSE_STOP/CENSORED、data_status恒None对必填R、日期占位UNVERIFIED对日期型），2150枚举前置未清零，每项唯一处置见下表，checks 23/23，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2155/2155_任务 && python3 run.py > output.txt 2>&1`（自包含干跑，不联网、不下单）

## 来源（2026-12-14 PAT拉取，实值以生成器代码为准）

- 2150定版：leg=62/W4/PANIC；data_status=CONSTRUCTED_DRYRUN/PENDING/VERIFIED/UNVERIFIED（两行型均R必填）；prev_state=CONTINUE/REDUCE/STOP/RECOVER；state同+PENDING；verdict=FALSE_STOP/AVOIDED_LOSS/CENSORED或None；episode_id=str或None；check_date/ind_through为C（PENDING可None、余必填合法日期）。2150自标PANIC/data_status/verdict/episode_id对齐未核实。
- 2129 run.py实值：LEGS=["62","W4","PANIC"]（L13）；next_state/BASE_W/HIST的档位=CONTINUE/HALVE/STOP/RECOVER+PENDING模板（L15/24-30/36-41）；episode_accounting的verdict=MISSED_GAIN/AVOIDED_LOSS（L77），make_row行内verdict恒None待月末（L42-46未赋值）；EPISODES内嵌标签=MISSED/AVOIDED+独立censored标志0/1（L258-264）；data_status在EXEC_FIELDS（L22）但make_row从不赋值、恒None；落点check_date="UNVERIFIED"、2027-01模板check_date=ind_through="UNVERIFIED"（L310/315）；episode_id从不赋值、恒None；notes三实值均为str。

## 逐项对齐与唯一处置（不一致不留二选一）

| # | 字段 | 生成器实值 | 2150定版 | 判定 | 唯一处置 |
|---|---|---|---|---|---|
| 1 | leg | 62/W4/PANIC | 62/W4/PANIC | ✅对齐 | 无动作，PANIC定版成立（2150最担心的占位码实际无误） |
| 2 | state/prev_state | CONTINUE/**HALVE**/STOP/RECOVER(+PENDING) | CONTINUE/**REDUCE**/STOP/RECOVER(+PENDING) | ❌不一致：HALVE在定版外、REDUCE为死值；174行中HALVE月27行（62:3/W4:11/PANIC:13，2129报告月数）按2150校验全BAD_ENUM | **改2150定版REDUCE→HALVE**，生成器与174行账本命名不动（改生成器会断2116账本链）；改后重跑2150负测试中state=HOLD类用例并补HALVE正例 |
| 3 | verdict | **MISSED_GAIN**/AVOIDED_LOSS/None；删失为独立censored∈{0,1}，且与AVOIDED共现2段（W4/PANIC各1） | **FALSE_STOP**/AVOIDED_LOSS/**CENSORED**或None | ❌不一致：MISSED_GAIN在定版外；FALSE_STOP/CENSORED为死值；CENSORED与判读正交（共现实证），塞进verdict必丢信息 | **改2150定版verdict=MISSED_GAIN/AVOIDED_LOSS/None，删除CENSORED，并新增censored int∈{0,1}字段**（48→49字段，后续定版修订执行）；EPISODES简写MISSED/AVOIDED只是源数据标签，入账行只许写全称（负测试已验简写被拒） |
| 4 | data_status | 恒None（174+3+3行全None，月末执行层字段未填） | 四值枚举且R必填非None | ❌不一致：必填性冲突；四值在生成器中从未产生、全为死值（CONSTRUCTED_DRYRUN源自2142构造、非2129） | **改2150定版月检行data_status由R→O**（None=月末未填，与2129填写时点设计一致，不逼生成器在月检时编值）；四值保留为月末填值域但标未核实，生成器月末结账时必须实际写入其一后才算对齐；逐笔行2129无对应、维持R未核实 |
| 5 | check_date/ind_through | 落点/模板占位字符串"UNVERIFIED" | C：合法YYYY-MM-DD，PENDING可None | ❌不一致："UNVERIFIED"两种情形均BAD_FORMAT（负测试已验） | **改生成器占位"UNVERIFIED"→None**（后续改生成器时执行，本项不改），且**2150定版补一条例外：counted=0的2026-12落点行check_date可None**（非PENDING但日期未核实、只登记不计数）；模板行PENDING的None已在现定版内，无需例外 |
| 6 | episode_id | 恒None、从不赋值 | str或None | ⚠️未核实：无实值可对，类型无证据 | 保留2150的str定版，生成器月末填episode_id时必须写str；首次真实填值后复核此项，在此之前不宣称对齐 |
| 7 | notes | 三个str实值 | str必填 | ✅对齐 | 无动作 |
| 8 | row_kind/action | 2129无此字段（源自2142/2135） | MONTH_CHECK/TRADE_EXIT、RECORD_ONLY | ⚠️未核实：无生成器对应物 | 本项不判，待逐笔生成器实值出现时另行对齐 |

## 干跑负测试（output.txt，18类全符预期）

2150枚举迷你校验器喂生成器实值：PANIC/62/W4/AVOIDED_LOSS/verdict=None被接受；HALVE（state与prev）、MISSED_GAIN、data_status=None、check_date="UNVERIFIED"、简写MISSED、小写panic被拒绝；REDUCE/FALSE_STOP/CENSORED/CONSTRUCTED_DRYRUN/VERIFIED被定版接受但生成器从不产生（死值实证）。checks 23/23 PASS（负测试18+对齐断言5）。

## 判定与边界

2150的②枚举前置**仍未清零**：PANIC一项对齐，但state/verdict/data_status/日期占位4类不一致意味着按2150校验器验2129生成器现有产出会大批误报（HALVE 27行+data_status 180行）。处置方向以「谁有实证改谁」为准：有174行账本与代码实证的（HALVE、MISSED_GAIN、censored正交、data_status填写时点）改定版表；纯占位污染类型的（UNVERIFIED日期串）改生成器。全部处置均为后续修订项，本项只核查、未改生成器与定版表任一文件。episode_id类型、row_kind/action、data_status四值、逐笔行data_status必填性仍未核实。不构成策略证据，不报过线。
