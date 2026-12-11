# 470 465代码升序写入双账同日候选生成模拟（合成多候选日，非真实候选）

**合成声明**：本项全部信号日（`SYNTH_DAY_1/SYNTH_DAY_2`）、代码（`syn000101`等）、名称（合成候选01等）、价格均为模拟发明，**非真实候选、无信号、无入场、不下单**；`filled`只表示状态机在合成账内的归属。市值序仍未核实、不启用；收益未核实；不推荐任何结构或顺序。

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 合成输入15行（合成日1：12行=11个唯一合成代码+1行重复码；合成日2：3行，持仓未释放）×2账（A=1万×1槽、B=10万×8槽）=30行合成账；唯一码11 > B空槽8 > A空槽1，双账同日均触发occupied；试验数=1、0参数搜索（单一合成场景、非择优） |
| 区间 | 无真实区间（合成日1/2）；closed=0笔 |
| 宇宙与ST/退市口径 | 不适用（合成代码、非真实股票，不重筛、不代表424宇宙）；真实批次口径沿465/455转述424 |
| 入场/离场时点 | 无入场/离场（合成价`price_kind=synthetic_price_not_real`，仅判整手/闲置/成本算术；卖出额假设=买入额隔离成本，沿455）；槽位在窗口内不释放（合成日2验占用延续） |
| 成本0.25%档 | 合成已成交格total/槽：A 0.2094%、B 0.1927%-0.2008%，均在0.25%下（合成价下算术，非真实成本证据） |
| 成本0.5%档 | 同上各格均在0.5%下 |
| 成本1%档 | 同上各格均远低于1% |
| 终值中位/p10/p90 | 未核实（合成模拟、0笔到期） |
| 最大回撤 | 未核实（同上） |
| 两段 | 未核实（非回测） |
| 逐年 | 未核实（同上） |
| 按周等权t | 未核实（同上） |
| 对照组及差值t | 对照=代码升序排序后归属的解析预期（filled=最小的N个唯一码，N=槽数）；A filled=syn000101（最小1码）、B filled=syn000101+syn000102+syn000103+syn000104+syn000105+syn000106+syn000207+syn000308（最小8码），脚本逐项核对`filled==smallest_N_unique_codes=True`双账成立；日内输入反转归属不变（test1 PASS）；t未核实（确定性记账、无抽样） |
| 滚动样本外 | 未核实（合成模拟只验生成逻辑可复算，不验规则优劣；465规则验证只能来自生效后真实批次） |
| 结论一句 | **465代码升序已写入双账同日候选生成模拟并可复算：合成日1共11个唯一码（>双账空槽）下A账filled 1/occupied 10/dedup 1、B账filled 8/occupied 3/dedup 1，成交恰为代码最小的1/8个唯一码，合成日2归属按各账持仓分化（A dedup 1/occupied 2、B dedup 2/occupied 1），每行note记`order_rule=code_asc_v465`；市值序未核实不启用、收益未核实，本项不推荐任何结构。** |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0737/470_cold_order_sim && python3 run.py > output.txt 2>&1`（同时重写同目录`ledger_synth.csv` 30行40字段、`summary_synth.csv` 2行）

## 生成逻辑（465规则 × 455状态机，写入方式）

1. **排序**：同一信号日内全部候选先按`code`字典序升序（465冻结主规则），跨日按日期先后、不跨日重排；A、B双账同一顺序。合成日1输入序故意打乱（`syn000311,syn000207,syn000101,...`），排序后为`syn000101,syn000101,syn000102,syn000103,syn000104,syn000105,syn000106,syn000207,syn000308,syn000309,syn000310,syn000311`——归属由排序决定、不由输入序决定（test1日内反转输入归属不变）。
2. **状态机**（455）：排序后逐行`dedup>occupied>filled`，槽位占用至离场后释放、不排队不换仓；窗口内无离场。重复码`syn000101`在双账均记`dedup_skip`（即使A账已满、B账尚有空槽——dedup优先于occupied，test3）。
3. **留痕**（465第5条）：455的40字段不变，每行`note`记`order_rule=code_asc_v465;synthetic=1;not_real_candidate;day_seq=…;held_before=…;slots_filled_before=…;reason=…;mktcap_order=not_enabled_unverified`，使dedup/occupied归属可由note逐行复算；同日同码重复行`ledger_id`带`seq`后缀保唯一（455的`book_信号日_代码`格式对重复行会撞id，本模拟以`_seqNN`扩展，真实批次若同日同码重复入列须同样处理）。
4. **市值序**：PIT流通市值/股本数据缺失（465核实），本项**未核实、不启用、不计算**，note中明记`mktcap_order=not_enabled_unverified`；启用须按465先补数据源并新编号预注册。

## 合成模拟结果（数字源于output.txt原样）

| 账 | 合成日1（12行） | 合成日2（3行） | 成交额/敞口 | 闲置 | total（/账本） |
|---|---|---|---|---|---|
| A 1万单槽 | filled 1（syn000101，16手）、occupied_skip 10（syn000102…syn000311）、dedup_skip 1（syn000101重复行） | dedup_skip 1（syn000101）、occupied_skip 2（syn000102、syn000401） | 9600.00 / 96.00% | 394.90（3.95%） | 20.94（0.2094%） |
| B 10万八槽 | filled 8（syn000101…syn000308，代码最小8个唯一码）、occupied_skip 3（syn000309、syn000310、syn000311）、dedup_skip 1（syn000101重复行） | dedup_skip 2（syn000101、syn000102）、occupied_skip 1（syn000401） | 95950.00 / 95.95% | 4009.04（4.01%） | 196.36（0.1964%） |

归属读法（合成场景、非真实批次证据）：①候选数>空槽时B账同样被顺序咬住（465预言的情形在本模拟构造下成立：occupied的3码恰为代码最大的3个唯一码）；②同一行在两账归属可不同——合成日2的`syn000102`在A账是`occupied_skip`（A从未持有它、槽满）、在B账是`dedup_skip`（B持有它），由各账`held_before`可复算；③闲置/成本数字是合成整价（6.00-14.00元）下的取整算术，只验账目恒等式，不外推真实批次闲置分布。

## 自测（output.txt，全部PASS）

test1日内输入反转归属不变；test2状态计数（A日1 1/10/1、日2 dedup1/occ2；B日1 8/3/1、日2 dedup2/occ1）；test3 dedup>occupied（syn000101双账filled+dedup）；test4每行note含`order_rule=code_asc_v465`+`synthetic=1`且ledger_id唯一；test5已成交行现金恒等式（成交额+买费+闲置=单槽，容差0.02）。

## 未核实与局限

- 收益未核实：合成模拟、closed=0，终值/回撤/显著性均无证据；本项只证明生成逻辑按465规则可复算，不证明代码序优于任何其他顺序、不推荐结构、不过线判断。
- 市值序未核实：PIT市值/流通股本数据缺失，不启用（沿465）。
- 合成场景单一（11唯一码+1重复+次日3行）：真实同日候选数分布、重复入列频率、occupied发生率均未核实，不以本模拟外推；合成价为整价，真实价闲置分布未核实。
- 费率/最低佣金/免五、ADV/k/f：440假设、账户条款未核实（沿455，`fee_terms_verified=no`）；未含价差/tick滑点，total为下界口径（沿455）。

## 来源（本地原文，均已读）

- `~/workspace/goals/goal-4/hidden_files/helper-0727/465_cold_order/` report.md+run.py+output.txt（代码升序预注册、note留痕要求、市值序未核实）
- `~/workspace/goals/goal-4/hidden_files/helper-20261212-0707/455_cold_1slot_ledger/` report.md+run.py+ledger_template.csv（40字段、状态机dedup>occupied>filled、费用/整手/闲置口径）
