# 1447 12-14竞价fetch_ts近似口径冻结（按1442时间戳缺口冻结fetch_ts记录格式与src_lag未核实标注规则；只冻结不实抓）

## P2 固定表（文档/规格项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-规格冻结：记录格式13字段、规则8条、合成记录4条；成交0笔、不计数 |
| 区间 | 不适用-规格冻结：目标实填日2026-12-14（未到，真实fetch_ts 0条，real_fetch=0；合成时刻仅校验格式） |
| 宇宙与ST/退市口径 | 不适用-规格冻结：沿1442/1432账内代码字段处置，本项不新增代码、不断言isST（未核实） |
| 入场与离场时点 | 不适用-规格冻结：不入场不离场；只冻结本机到齐记录口径，名义撮合09:25:00、截止09:29:00（沿1437）均为本机判定参照，非源时间戳 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-规格冻结，未核实 |
| 终值中位p10p90（0.5%） | 不适用-规格冻结，未核实 |
| 最大回撤中位 | 不适用-规格冻结，未核实 |
| 两段2021–23/2024–26 | 不适用-规格冻结，未核实 |
| 逐年2021–2026 | 不适用-规格冻结，未核实 |
| 按周t | 不适用-规格冻结，未核实 |
| 对照组及差值t | 不适用-规格冻结（无收益序列），未核实；口径对照为本机fetch_ts到齐近似 vs 源src_ts/src_lag（后者未核实、不可算） |
| 滚动样本外 | 不适用-规格冻结（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | fetch_ts13字段+8规则冻结、合成4记录校验ok、19/19变异全抓；src_ts/src_lag_s/freshness_verdict恒字面量「未核实」，到齐近似量必须带approx标注不得冒充源延迟，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0837-1213/1447_task && python3 run.py > output.txt 2>&1`（纯本地合成校验，无外部数据依赖、不实抓不联网）

前置：已读 `helper-0827-1213/1442_task/report.md` 与 `run.py`，沿用其字段映射——eltdx正式撮合行只有`date=day.isoformat()`无日内ts、mootdx分笔`time`为HH:MM字符串无秒无日期，故`src_ts=未核实`、只记本机`fetch_ts`（Asia/Shanghai）+轮询序号、1437的`src_lag≤30s`在真实源上无字段可算、只能以到齐时刻近似并标注。本项把该近似口径冻结为可机检规格。

## 1. 冻结的记录格式（13字段，output.txt FIELD1447 原样口径）

| 字段 | 类型/格式 | 口径 | 缺失/违规处置 |
|---|---|---|---|
| trade_date | str YYYY-MM-DD | 固定2026-12-14，与1442行date一致 | 不一致→整行未核实不入S2 |
| code | str 6位 | 沿1442/1432账内代码，本项不新增 | 缺失→missing_symbol未核实 |
| fetch_start_ts | str ISO8601毫秒+08:00 | 本机发起该次轮询时刻（Asia/Shanghai本地钟） | 缺失→该轮记录未核实，不得用fetch_ts倒推 |
| fetch_ts | str ISO8601毫秒+08:00 | 本机收到并解析完响应时刻；[fetch_start_ts, fetch_ts]为到齐不确定区间 | 缺失/无毫秒/无+08:00→未核实，不得补造 |
| fetch_seq | int≥1 | 本轮运行内全局轮询序号，严格递增，每轮每源一次 | 缺失/重复/倒退→时序未核实，到齐判定降级未核实 |
| src_ts | str字面量「未核实」 | 1442：真实源无日内时间戳字段 | 出现任何具体时刻→违规，整行未核实 |
| src_lag_s | str字面量「未核实」 | src_ts未核实故源延迟不可算；1437的src_lag≤30s不可验 | 出现任何数值（含0）→违规，不得判新鲜度过/不过 |
| arrival_lag_approx_s | float秒（1位小数）或未核实 | 近似量 = first_arrival_fetch_ts − 2026-12-14T09:25:00+08:00名义时刻；只是本机到齐晚于名义时刻的量，不是源延迟 | 未到齐→未核实；负值→未到齐（09:25前不得记正式撮合到齐） |
| lag_label | str字面量 `approx_arrival_not_src_lag_未核实` | 与arrival_lag_approx_s同行出现 | 缺失/改写→近似量未核实，不得单独引用数值 |
| first_arrival_fetch_ts | str ISO8601毫秒+08:00或未核实 | 该code首次行齐且date=2026-12-14且err空那轮的fetch_ts，一经写入不可回改/不可被后续轮次覆盖 | 未到齐→未核实；被改小→违规整行未核实 |
| first_arrival_seq | int≥1或未核实 | first_arrival对应的fetch_seq，不可回改 | 与first_arrival_fetch_ts不一致→未核实 |
| arrival_by_deadline | bool或未核实 | 本机口径：first_arrival_fetch_ts≤09:29:00+08:00；只判本机到齐是否赶上截止，不判源新鲜度 | 未到齐→未核实（过截止记pending_source，沿1442 delay分支） |
| freshness_verdict | str字面量「未核实」 | 源新鲜度因src_ts缺失恒未核实；近似量与deadline均不得升级为新鲜度通过 | 出现pass/fail/新鲜/陈旧断言→违规 |

示例（合成，非实抓）：`2026-12-14T09:25:06.250+08:00` 到齐 → `arrival_lag_approx_s=6.2`（1位小数）+ `lag_label=approx_arrival_not_src_lag_未核实` + `src_lag_s=未核实` + `freshness_verdict=未核实`。

## 2. 标注规则（8条，output.txt RULE1447）

- R1 三个fetch类时刻一律Asia/Shanghai ISO8601毫秒+08:00，禁UTC裸值/无时区/仅HH:MM/仅date冒充（mootdx的HH:MM与eltdx的date均不得填入fetch_ts）。
- R2 `src_ts`与`src_lag_s`恒字面量「未核实」（非null非0非空串），任何数值化即违规。
- R3 `arrival_lag_approx_s`必须与`lag_label`同行，引用时必须带approx/未核实标注，禁简写为src_lag/延迟/新鲜度。
- R4 09:25:00前fetch到的行不记first_arrival（正式撮合未发生），近似量不得为负后仍记到齐。
- R5 first_arrival一经写入不可回改，后续轮次只追加新fetch记录不覆盖首次到齐。
- R6 `fetch_seq`全局严格递增，同seq不得对应两个fetch_ts，时序靠seq+fetch_ts双记。
- R7 `arrival_by_deadline`只判本机09:29截止，`freshness_verdict`恒未核实，二者不得混同——赶上截止≠源数据新鲜。
- R8 本机钟未校时核实前，fetch_ts只作本机相对时序与到齐记录，不得宣称与交易所时钟的绝对偏差。

与1442三分支衔接：delay分支的「首次到齐fetch_ts」即本规格first_arrival_fetch_ts（近似标注）；missing/403-429分支不产生到齐记录，arrival类字段全未核实，不补造fetch时刻冒充到齐。

## 3. 合成校验实测（output.txt 原样）

- `SPEC1447 fields=13 rules=8 ok=1 fails=[]`
- `RECORDS1447 n=4 ok=1 fails=[]`（合成四例：09:25后到齐approx=6.2/by_deadline=True、未到齐全未核实、后续轮次不覆盖first_arrival、09:30:11过截止到齐approx=311.0/by_deadline=False；freshness恒未核实）
- 变异19/19全抓（MUT1447）：伪造src_ts、src_lag数值化、src_lag=0、lag_label改写、freshness判pass、fetch_ts无时区/无毫秒/UTC偏移/仅HH:MM、approx值算错、09:25前记到齐、deadline判定错、fetch_seq=0、trade_date错、新增exchange_ts字段、seq重复、first_arrival回改、规格删src_lag_s、规格删规则——全部caught=1。
- 汇总：`SUMMARY1447 spec_ok=1 records_ok=1 mutations_caught=19/19 fields=13 rules=8 real_fetch=0 orders=0 counted=0 freeze_only=1`

## 未核实清单

真实src_ts与源延迟分布、本机钟与交易所时钟偏差、eltdx在09:25当刻实时可得性（1442已记文档为收盘后跑）、12-14真实fetch_ts——均未核实（本项禁止实抓），已按恒「未核实」+approx标注预置处置，未编、未实填。试次0新策略参数。纸面only，无过线候选，未推仓库、未改HELPER_TODO。
