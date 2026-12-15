# HELPER_TODO 4881：公告窄门3组通过样本纸面跟踪规格冻结（续4859）

**一句话结论：001239（restructure）/001365（increase）/002146（increase）三组纸面规格已预注册冻结（signal 2026-12-07→入场2026-12-08、持有10个交易日D+10收盘离场、滑点沿4851 v2口径、台账26字段版`4881-ann3-v1-26col`），113组isST空HOLD不入本批样本，只建规格不入账不测收益，formal_pass=0。**

数字全部取 `output.txt`（`python3 run.py` 真实运行，exit=0，`ALL_ASSERTIONS=PASS`）。源经PAT拉取：4859_ann_isst（3组代码/类别/日期、113组HOLD分布）、4851_item（台账v2二十字段）。脚本以正则解析4859/4851原文摘录并assert，不手填结论。

## 机制：为何可能10日涨50%（买方与强制流，先于规格）

- **increase（001365/002146）**：增持公告意味着大股东/董监高真金买盘在窗口内持续进场，是可预见的买方；若增持比例相对流通盘足够大、且卖方惜售，买盘被迫抬价追筹，10日内可形成陡峭上行。反之增持金额小、仅象征性表态，则无强制流、机制不成立。
- **restructure（001239）**：资产重组引入资产注入/新实控人预期，改变估值锚；低流通盘下机构与游资抢筹形成强制追价，复牌/公告后连续涨停链是10日+50%的主要形态。反之重组终止或注入资产质量差，预期逆转同样陡峭。
- 共同前提（未核实）：entry_list无公告标题/金额/比例/流通盘，三组具体买盘规模相对流通盘多大**未核实**；本规格只冻结跟踪口径，不产生买入信号，机制为待纸面验证的假设、非已证结论。

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 规格样本3组（001239 restructure、001365 increase、002146 increase）；真实纸面腿0、已入账0；113组HOLD不入样本 |
| 区间 | signal 2026-12-07、入场2026-12-08（4859原文，脚本解析assert）；规格冻结日2026-12-16，晚于入场日 |
| 宇宙与ST/退市口径 | 主板、含退市（退市处理细则未核实/HOLD）；剔真实ST：点时isST显式=0才合格、缺失fail-closed拒绝、=1宇宙拒绝，不用现名 |
| 入场口径 | signal后下一已核实交易日入场（沿4859）；09:27价`p0927`为决策/滑点分母，`p0932`只对账不替代，`fill_price`为入账价，`signal_price`仅审计 |
| 持有期/离场 | 唯一主口径：入场日=D0，持有10个交易日，D+10收盘离场（T+1自然满足）；D+1/D+5收盘只记录不作离场决策；主规格无止损/止盈/提前离场 |
| 涨跌停/成交限制 | 入场或离场封板/停牌：`fill_price`留空（永不写0）、`slippage_pct=NA`、递延至下一可成交收盘并记录`sealed_deferred`，递延腿不入账不计腿；真实封单/首封/炸板未核实/HOLD |
| 滑点字段 | 买`(fill-p0927)/p0927×100`、卖`(p0927-fill)/p0927×100`（百分点、不利为正，入账时重算核对）；`downgrade_mark`由未舍入滑点严格`>0.15`派生、不得自填，单腿标记非降级裁决；`fill_is_proxy`显式0/1须与`fill_source`一致，p0932代理时fill须等于p0932 |
| 台账字段 | 4851 v2核心20字段列序不变+尾部追加6字段（ann_category/signal_date/sample_group_id/planned_holding_trading_days/planned_exit_rule/sample_status）共26字段，版号`4881-ann3-v1-26col`；`candidate`枚举只含`ann_narrow3`，填62/548/632一律拒绝 |
| 113组HOLD | isST空113组（buyback 41/contract 20/ctrl_change 13/increase 20/restructure 19，脚本assert合计113）fail-closed不入本批；即使日后补齐isST也不得回填进本批，须另行预注册新批 |
| 追溯入账禁令 | 入场日2026-12-08已过，三组当日p0927/fill未核实：禁止事后补填、禁止用日线开盘等代理价静默替代入账；本批为规格样本，booked_real=0 |
| 成本0.25%/0.5%/1% | 未核实/HOLD（不测收益；未来评估时三档各按往返总成本分别报告，口径在此预注册） |
| 终值中位p10p90 | 未核实/HOLD（n=3无统计意义，不测） |
| 最大回撤 | 未核实/HOLD |
| 两段 | 未核实/HOLD（未来样本量足够后按统一标准分两段） |
| 逐年 | 未核实/HOLD |
| 按周等权t值 | 未核实/HOLD（未来评估口径预注册：按周等权t） |
| 对照组及差值t | 未核实/HOLD（未来评估须设对照组，定义待样本扩批时预注册） |
| 滚动样本外 | 未核实/HOLD（未做OOS/五线/代码末位奇偶分半，无策略结论） |
| trial数 | 1（规格冻结，无参数扫描；持有期10日为机制口径预注册、非扫参选出） |
| formal_pass | 0 |

## 规格表（脚本输出，规格行非台账行）

| code | ann_category | signal_date | entry_date | planned_holding | sample_status | booked |
|---|---|---|---|---|---|---|
| 001239 | restructure | 2026-12-07 | 2026-12-08 | 10个交易日，D+10收盘 | PASS_precheck_isST0_spec_only | 0 |
| 001365 | increase | 2026-12-07 | 2026-12-08 | 10个交易日，D+10收盘 | PASS_precheck_isST0_spec_only | 0 |
| 002146 | increase | 2026-12-07 | 2026-12-08 | 10个交易日，D+10收盘 | PASS_precheck_isST0_spec_only | 0 |

台账表头（26列，列序永不重排、新增只能尾部追加）：

```
date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark,candidate,point_in_time_isST,p0927_time,p0927_source,p0932_time,p0932_source,fill_time,fill_source,fill_is_proxy,ledger_header_version,ann_category,signal_date,sample_group_id,planned_holding_trading_days,planned_exit_rule,sample_status
```

时点/来源沿4851：`p0927_time=09:27 Asia/Shanghai`、`p0932_time=09:32 Asia/Shanghai`固定标签，`p0927_source/p0932_source/fill_time/fill_source`全必填、无静默默认。

## 合成校验（7例，数字见output.txt，全部booked_real=0）

| 例 | 场景 | 判定 |
|---|---|---|
| A | 合法买腿、candidate=ann_narrow3、isST=0 | ACCEPT_SPEC_ONLY（slip=0.1000、mark=0） |
| B | candidate=62 | REJECT_FAIL_CLOSED（枚举只含ann_narrow3） |
| C | 缺点时isST | REJECT_FAIL_CLOSED |
| D | isST=1 | REJECT_FAIL_CLOSED（宇宙拒绝） |
| E | 封板、fill空 | DEFERRED_SEALED_NOT_BOOKED（NA、不入账、不计腿） |
| F | 封板但fill有值 | REJECT_CONFLICT |
| G | 113组HOLD尝试入账（无点时isST） | REJECT_FAIL_CLOSED |

## 边界与未核实/HOLD

- 只建规格：未建真实台账、未入账、未测收益、未扫参、未改4859/4851任何文件；真实首笔须26字段全填并通过校验，否则拒绝入账、滑点不可裁决。
- 未核实：三组公告标题/金额/增持比例/重组方案、流通盘、入场日p0927/p0932/fill、真实封板/停牌、退市处理细则、对照组定义。
- 扩批规则（预注册）：未来新组须在入场前同门槛通过（主板、点时isST=0、窄门类别）才可按本规格入样本；113组补齐后另批预注册，不得与本批3组合并追溯。
- 报告门槛：凡涉及策略过线候选，五线全过也须先代码末位奇偶分半、两半各五线全过才报过线；本项无收益结论，formal_pass=0，只写文件不打扰。

## 复跑

```bash
python3 run.py
```

脚本解析内嵌的4859/4851原文摘录、冻结规格并跑合成校验，assert守卫3组/113 HOLD/26字段，真实输出原样见`output.txt`。

## 结论

一句：公告窄门3组（001239 restructure、001365/002146 increase，signal 2026-12-07→入场2026-12-08）纸面规格冻结完成——入场下一已核实交易日09:27决策、持有10个交易日D+10收盘离场、滑点沿4851 v2（p0927分母、>0.15派生标记、封板NA递延）、台账26字段`4881-ann3-v1-26col`且candidate只含ann_narrow3，113组HOLD不入本批且不得事后回填，只建规格不入账不测收益，formal_pass=0。
