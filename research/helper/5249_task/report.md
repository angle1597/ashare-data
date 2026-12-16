# 5249 classify源拆分字段验收规格审计（续5244）

formal_pass=0（只记录、不改源、不运行分类写入、不爬取、不推仓库、不改HELPER_TODO、新增试验0；审计类，不重判632历史五线+分半，不升级）

锚数从5229/5234/5244本地文件正则读出并交叉断言（8,340+8,303=16,643、220+216=436、tq 8,340+8,303+0=16,643），专攻5244最强判别220/0 vs 0/216的字段存在性验收。先行分级：`source`/`ei_time`/`display_time`是5229实读raw列（source em 8,340/cninfo 8,303；ei_time cninfo全空8,303/em空0；display_time双源空0），而`time_quality`只是5229日志标签、`tq`只是脚本变量名（值=守卫parse第二返回值），二者均未证为raw/classified列名，验收禁止按列名`tq`找字段；classified产物是否保留source列、是否落time_quality列、各字段dtype均未核实。结论：验收顺序F0存在性→F1类型/缺失/域→F2和对账→F3快照→F4参与拆分→F5 classified拆分（220/0=A、0/216=cn-only）→F6 tq互证→F7哨兵/coverage→F8判定，逐层停、整数零容差；缺字段只能写未核实（不以总数216/220猜拆分），域外值/空值/拆分和≠总数/双源混合（如220=219+1、216=4+212）/source与tq不一致一律停层不凑数。632纸面0/30继续HOLD。

## P2固定表

| 项目 | 数值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（审计类，0新成交）；632纸面0/30；判别对象12月raw 16,643行（em 8,340+cninfo 8,303）source/tq拆分字段验收，新增试验0 |
| 区间 | 核查截至2026-12-16（沿5244）；12月notice_date 2026-12-07..2026-12-17，12-01..12-06共0行、12-17共250行 |
| 宇宙与ST/退市口径 | 不适用（本项不选股）；isST缺口未补、632 fail-closed HOLD，本项未复核日线isST |
| 入场离场时点 | 不适用（无入场尝试，HOLD）；signal_date日历问题见5224，本项未复跑 |
| 成本0.25%/0.5%/1%三列 | 不适用（审计类，0成交） |
| 终值中位p10p90 | 不适用/未核实（0笔纸面） |
| 最大回撤 | 不适用（空仓，0.0000） |
| 两段2021-23/2024-26 | 未核实（审计类不重跑历史；原报告632篮子中位1.5274x，本项未复算） |
| 逐年 | 沿5244预期年分片2021:8,591/2022:8,355/2023:7,652/2024:7,437/2025:7,436/2026:6,347合计45,818，本项未复算逐年、只核拆分字段验收 |
| 按周等权t | 未核实（0笔，无周收益序列） |
| 对照组（主板等权+同期随机）及差值t | 不适用（审计类未构造对照）；判别对照为source×tq交叉表与失败分支判别器（明细③⑤），差值t未核实 |
| 滚动样本外 | 未核实（无新参数、无新纸面样本） |
| 结论一句 | source为raw实列（em8,340/cninfo8,303）、time_quality为派生日志名/tq为变量名（全域6值、快照仅ei_time8,340/display_time8,303/missing0），classified产物保留source/time_quality列与dtype未核实，验收F0-F8逐层停零容差、220/0与0/216须在存在性/域/和对账全过后才判，缺字段/域外/和不等/混合/source-tq不一致不凑数，formal_pass=0、632 HOLD不解除。 |

可复跑：`cd 本目录 && python3 run.py > output.txt`（从`../5229_task/`、`../5234_task/`、`../5244_task/`读锚数并断言，纯算术+规格分支枚举复算字段分级、取值域、交叉表、验收顺序、失败分支；合成向量只验判别逻辑、非新数据，不读源数据、不运行classify/finalize，exit=0，数字原样引自output.txt。前提：12月raw冻结16,643行快照，快照变则全表作废须重算）

## 明细（脚本复算，见output.txt）

### ① 字段存在性分级：source已证，time_quality/tq未证为列
已证（raw层，5229实读）：列`source`/`ei_time`/`display_time`存在，source值{em,cninfo}，ei_time cninfo空8,303/em空0、display_time双源空0。已证（派生层，5229模拟）：`time_quality`是日志标签、`tq`是变量名（`tq=pd.Series([parse_ts_guarded(r)[1]...])`），值=守卫parse第二返回值；5244简写ei/display不是字段值。未核实：classified产物parquet是否保留source列、是否落time_quality列（5244三代文件均未记录），source/ei_time/display_time的dtype亦未记录。规格：验收先查列存在性并记录列名+dtype+空值数；产物无source/time_quality列时拆分只能取classify落盘前计数/运行日志，事后仅凭coverage总数220/216结论写未核实、不判220/0或0/216——缺字段≠0，禁止以总数反推拆分。算术推论（非直测）：5229 `value_counts()`默认dropna=True，但em+cninfo=16,643=raw总数、classified em+cninfo=436=classified总数，故两层source空值/域外值均为0，tq同理ei_time+display_time+missing=16,643。

### ② 取值域/缺失/类型判别：精确字符串，禁止归一化救活
source允许域={em,cninfo}小写精确；'EM'/' em'/'em '/'cn'/''/'nan'/'None'字符串/None/NaN/NaT一律域外或缺失，禁止strip/lower/别名映射后计数（归一化会把字段污染洗成220/0）。time_quality代码全域6值={ei_time,ei_time_date_only,display_time,display_time_date_only,notice_date_only,missing}，快照实测仅ei_time 8,340/display_time 8,303/missing 0、其余3值=0（由两键和=16,643推出）；任一date_only/notice_date_only/missing>0即时间字段形态已变，停字段层查ei_time/display_time，禁止并入ei_time/display_time凑数。缺失分型计数不得合并：None/NaN/NaT（pd.isna）vs ''/纯空白 vs 字面'nan'/'None'字符串，守卫路径各异（isna跳过、''跳过、'nan'正则不匹配后回退下一列），合并会掩盖守卫回归。类型：ei_time cninfo为None落盘成NaN(float)是5229崩溃根源，验收须记dtype+isna数；em ei_time非空且原parse成功8,340行证其为可strip的日期时间字符串，cninfo display_time非空且守卫解析成功8,303行证其形态可解析，em display_time仅证非空（ei_time优先、从未被parse走到）格式未核实；数值型时间戳str()后不匹配日期正则会静默回退，须以dtype拦截。计数法`value_counts(dropna=False)`+isna单列，默认dropna=True会藏匿空值使拆分和<总数。

### ③ source×time_quality交叉表：对角自洽，非对角停字段层
全raw：em×ei_time 8,340、em×display_time 0、cninfo×ei_time 0、cninfo×display_time 8,303，合计16,643。分类子集A：em×ei_time 220、其余0，合计220；只留cninfo：cninfo×display_time 216、其余0，合计216；C双源：em×ei_time 220+cninfo×display_time 216=436。非对角读法：em×display_time>0=em行ei_time缺失/形态变（守卫回退），不是cninfo混入；cninfo×ei_time>0=cninfo行ei_time被填/字段语义变，不是em口径；任一>0先停字段层、不进入220/0判定。B跨源去重classified源拆分/tq拆分未核实（5244推论em220/cn30不作验收数），交叉表不列B。

### ④ 验收顺序F0–F8：逐层停，不越层
F0存在性：raw有source/ei_time/display_time列、classified拆分来源明确（产物列或落盘前日志计数），任一缺失→未核实停。F1类型/缺失/域：记dtype、dropna=False计数，空值>0或域外>0或tq出现date_only/notice_date_only/missing>0→停字段层，不归一化不丢弃。F2和对账：每层拆分和=该层总数（raw source和=16,643、tq和=16,643、参与source和=参与总数、classified source和=classified总数、tq子集和=classified总数），和不等→有隐藏类别/空值停。F3快照：raw 16,643且source em8,340/cninfo8,303且tq ei_time8,340/display_time8,303/missing0，任一变→快照漂移、锚作废重算。F4参与拆分：em8,340/cninfo0=A过滤、em0/cninfo8,303=只留cninfo、双源非零=C/B口径，只记总数不记拆分=规格不合格。F5 classified拆分：总数220且em220/cninfo0=A、总数216且em0/cninfo216=cn-only实锤、总数对但双源非零=混合不判A/cn、拆分缺失=未核实。F6 tq互证：子集ei_time220/display0与A一致、ei_time0/display216与cn-only一致，source与tq不一致→停字段层查交叉表非对角、不取其一放行。F7哨兵/coverage：contract34/increase35/other151只作match回归哨兵零判别（5244），coverage classified_rows须=F5总数、raw_rows=16,643零判别不可代替拆分。F8判定：F0–F7全符才判A口径计数链过，任一层失败停在该层记录分支码，禁止容差≥1行、禁止百分比/分类率、禁止contract凑判别。

### ⑤ 失败分支与四组合：总数对而拆分坏一律不判
判别器10个合成向量（只验逻辑）：字段缺失→MISSING_FIELD未核实；和219<220（空值藏匿）、总数221但220/0、总数220但0/216→SUM_MISMATCH停；域外'EM'→DOMAIN_OUT停字段层；220=219+1、216=4+212→MIXED双源非零不判A/cn（最危险的凑数形态，差4脆弱点下禁止容差放行）；220/0→OK_A、0/216→OK_CN_ONLY；216/0单源数值不符→OTHER回归/漂移。source×tq四组合：em220/cn0+ei_time220/display0一致=A，em0/cn216+ei_time0/display216一致=cn-only，em220/cn0但tq含display_time>0=em行ei_time缺失/守卫回退（不判cn混入），em0/cn216但tq含ei_time>0=cninfo行ei_time被填/语义变（不判em口径）。注：tq由ei_time/display_time派生、与source非完全独立证据，一致只证字段链自洽，不证match正确、不证修复已执行。

## 保留

- 本项只做源拆分字段验收规格审计：未改classify/finalize/ann脚本、未写classified、未改HELPER_TODO（协调者统一打勾）；全表以12月raw冻结16,643行（em8,340/cninfo8,303）快照为前提，快照变则锚全失效。
- 未核实项不编：classified产物是否保留source列/是否落time_quality列、各字段dtype、em display_time格式、B情景classified源拆分/tq拆分（推论em220/cn30不作验收数）、cn-only时coverage raw_rows取值、A方案other151分项、cninfo独有30组分类逐条真伪、signal_date日历与PIT isST，均标未核实/未补。
- 规格全对只证220/0与0/216能定性定位，不证修复已执行、不证632触发；12-01..06原始公告缺、纸面0/30继续HOLD，formal_pass=0，无新过线。
