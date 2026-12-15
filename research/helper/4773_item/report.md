# 4773 62名称快照09:25前落盘执行清单预注册（续4768，只预注册不补数）

## 为何可能10日涨50%（先写机制，再冻结；本项不验证收益）

62冷门池假设：主板低位、长期冷门非ST股关注度与筹码基数低，资金回流/题材点火时连续大阳或涨停可在10个交易日内累积+50%量级，爆发日不入槽避开候选拥挤日的同质化追高。此为待纸面验证假设，未核实。其前提是信号日09:25前点时剔除真实ST（4763：未解释假阴性零容忍）；4768已证现状是散落`*_task/`手动跑、无统一目录、无自动落盘本地证据、真重叠日=0——不先冻结落盘规格与失败处置，之后每天的快照都会在命名/字段/时点上各说各话，4763验收永远无法计数。故本项只冻执行清单，不补数、不入账。

## P2固定表

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 无交易；合成校验演练17例+命名/清单演练+本地真实文件盘点10份（output.txt B–D段） | 合成日2026-12-16（虚构）；真实快照仅2026-12-15（另1份同名异义人气快照2026-12-11） | 主板含退市面板口径沿4763；点时isST缺失fail-closed；快照行数带3000–3400冻结 | 未测（只预注册，T+1/涨跌停沿62冻结规格） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 落盘规格冻结，合成17/17判对，统一目录尚不存在，HOLD纸面0/30，formal_pass=0 |

## 冻结规格（见新快照前冻结；改规格=新预注册且4763重叠日计数清零，禁事后放宽）

### 统一目录与命名
- 唯一目录：`~/workspace/data-3y/name-snapshot/`（与主板日线同域；output.txt A段：现不存在exists=0，本项不创建、不改cron，建目录与挂调度交主控执行项）。
- 唯一文件名：`snapshot_YYYY-MM-DD.csv`＋同名`snapshot_YYYY-MM-DD.manifest.json`。后缀变体（`_run2/_midday/_night`等）一律非canonical，不得供信号（演练C段：5种命名仅标准式canonical=1）。
- 原子落盘：先写`snapshot_YYYY-MM-DD.csv.tmp`，校验全过后rename为正式名，最后写manifest作提交标记；无manifest或sha256不符=未落盘（演练：manifest_missing/sha_mismatch均FAIL_CLOSED）。
- 不覆盖：正式名已存在且sha256相同→保留原文件记duplicate_ok；不同→新文件改名`snapshot_YYYY-MM-DD_conflict_HHMMSS.csv`隔离待人工裁定，绝不覆盖、绝不取「较新一份」冒充。

### 字段（顺序写死，多一列少一列换序全FAIL）
`date,symbol,name,name_has_ST,fetch_ts,source`；source恒`sina_hq_name_snapshot`；symbol须主板格式（sh600/601/603/605、sz000/001/002/003，创业板/科创板混入即FAIL）；name非空；name_has_ST∈{0,1}且必须与name含「ST」子串派生一致（不一致即FAIL，不自动修正）；行date与文件名日期一致；无重复symbol。

### fetch_ts时限
每行fetch_ts为ISO8601带+08:00；全部行日期=文件名日期；**max(fetch_ts)<当日09:25:00**（恰等于09:25:00即迟到，演练late_exactly_092500=FAIL_CLOSED）；采集窗span≤1800秒（防拼凑跨时段行）；前一日fetch冒充当日即FAIL。迟到文件保留原名原时点标注late，仅可按4763判据1供次日信号参考，**不得改时点、不得供当日信号、当日纸面维持HOLD/空仓**。

### 行数与覆盖
行数带3000–3400（外即FAIL_CLOSED待查，不截断不补行）；name_has_ST计数带50–300仅作 sanity 闸（外即FAIL待人工解释，禁调带救活）；当日主板日线分母已知时覆盖率须≥99%（4763判据2，演练3191/3300=0.9670判FAIL），缺失股逐只列出fail-closed排除，绝不填False。分母未知时校验结论只能写「覆盖率未核实」，不得写PASS全称——manifest verdict此时记`PASS_PRE0925_COVERAGE_UNVERIFIED`，不计入4763重叠日。

### manifest字段
`date,rows,st_count,fetch_min,fetch_max,sha256,source,validator,verdict`（validator=`4773-v1`）；verdict∈{PASS_PRE0925, PASS_PRE0925_COVERAGE_UNVERIFIED, FAIL_CLOSED}，FAIL时另记reasons数组原文。

## 每日执行清单（冻结时序，执行项照此挂调度，本项未挂）

| 时刻（Asia/Shanghai） | 动作 | 失败处置 |
|---|---|---|
| 08:30 | 启动采集（4033脚本口径）写.tmp | 403/429立即停手记录，不重试风暴、不换源冒充 |
| 08:45 | 跑4773-v1校验（字段/行数/ST带/fetch窗） | FAIL→查因后至多重采1次，仍FAIL记reasons |
| 09:00 | 校验过→rename+manifest提交 | manifest写失败=未落盘，删正式名回.tmp重提交 |
| 09:20 | 硬截止：未提交即宣告当日无合规快照 | 之后采到的只标late供次日参考 |
| 09:25 | 信号侧只认canonical目录当日PASS_PRE0925文件 | 无此文件→当日62纸面HOLD/空仓，不用旧快照、不倒推 |
| 盘后 | 当日结果记一行台账（verdict/rows/st_count/fetch_max/reasons） | 缺台账日按未落盘计，不补记 |

## 与4763判据衔接（冻结映射）

- 判据1（重叠日≥3、fetch<09:25）：只有canonical目录PASS_PRE0925文件计快照日；late/异名/异目录文件永不计。
- 判据2（覆盖≥99%）：分母未知日不计重叠日（见上COVERAGE_UNVERIFIED）。
- 判据3–6（一致率/假阴性=0/假阳性≤2/逐只处置）：本规格只保证输入可审计，不预判结果；验收仍按4763原文实跑。
- 判据7（仅向前）：2026-12-09/10/11/14永BLOCKED；12-15三份盘前文件即使内容PASS（见下）也不转正式、不入账。
- 判据8（持续复核）：baostock每次刷新后对新增重叠日重跑4763；出现未解释假阴性立即停用快照补数回HOLD。

## 合成演练结果（数字抄output.txt B–C段）

17例全判对（matched=17）：正常盘前PASS；迟到（09:25:00整、10:00）、字段缺/换序、行数2500/3500、重复symbol、空名、ST标记不一致、行日期错位、前日fetch、创业板混入、ST计数=0、覆盖0.9670、采集窗12000秒、source错误，全部FAIL_CLOSED且reasons可定位。命名演练5式仅标准式canonical；manifest正常PASS、缺失/sha不符FAIL。

## 真实本地盘点（output.txt D段，只读不联网）

`snapshot_2026-*.csv`共10份：12-15名称快照9份（各3191行，含4768的8份＋4128_task night份）＋12-11人气快照1份（200行、异字段，内容校验FAIL，属同名异义文件——正说明canonical目录+字段闸的必要性）。按4773-v1内容校验PASS_PRE0925者3/10（4033/4072/4083_run2，均为12-15盘前），其余12-15六份皆late FAIL；canonical命名3/10（其中1份为人气快照仅名字合规、内容FAIL）。统一目录不存在、canonical文件0——**落盘流程仍未建成，本项只是把建成标准冻结**。

## 边界

只预注册+合成演练+本地盘点：未联网、未爬、未建目录、未改cron、未补isST、未入账，纸面0/30；无策略过线结论，未跑奇偶分半（无过线候选），formal_pass=0。统一标准其余项（成本0.25/0.5/1%、按周等权t、两段、对照组、滚动样本外）无交易样本均未测，不造数。下一步触发：主控按清单建目录挂08:30调度后，首个canonical PASS_PRE0925日起累计，baostock延段覆盖同日满3个重叠日再按4763实跑验收。

## 结论一句（供打勾）

4773 ✅ 落盘规格冻结：统一目录`~/workspace/data-3y/name-snapshot/`（尚不存在）、唯一命名snapshot_YYYY-MM-DD.csv+manifest原子提交不覆盖、六字段写死、max(fetch_ts)<09:25:00且span≤1800s、行数3000–3400/ST带50–300/覆盖≥99%、一切异常FAIL_CLOSED当日HOLD不倒推，与4763八判据映射冻结；合成演练17/17判对，真实盘点10份仅3份内容盘前PASS且皆12-15旧文件不转正式，HOLD纸面0/30，formal_pass=0（4773_item）。

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-0437-1216/4773_item && python3 run.py > output.txt`（只读本地，不联网、不改cron/数据）。
未核实：name_has_ST与baostock isST定义等价性、12-15覆盖率同日分母、采集源长期可用性与限流、08:30调度挂载（未执行）、62机制本身。
