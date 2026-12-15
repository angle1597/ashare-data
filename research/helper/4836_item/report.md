# HELPER_TODO 4836：548/632 台账字段对齐规格（续4831，只建规格不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实纸面腿 548=0/30、632=0/30；合成校验例见下 | 无真实区间（规格冻结） | 未核实/HOLD（不测收益、不涉宇宙/ST/退市） | 无入场/离场，未入账；只冻结表头与换算 | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 548/632统一28列表头与bps↔pct口径冻结，纸面0/30不变，formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py` 真实校验，exit=0，`ALL_ASSERTIONS=PASS`）；规格表见 `ledger_header_spec.csv`（28行）。

## 冻结的统一表头（两候选同一表头）

4825十字段为核心、顺序不变作前10列，其后18列扩展（`candidate` + 548原17个非code字段全部保留为扩展列）：

```
date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark,candidate,signal_pub_date,stat_date,eps_prev,eps_ttm,buy_date,pos60_prev,ret20_prev,prev_close,open_paper,shares_paper,exit_date_paper,exit_close_paper,slippage_buy_bps,slippage_sell_bps,net_ret,status,note
```

- **行粒度变更（关键）**：548旧台账一行为一笔往返，统一表头**一行一腿**（buy/sell分行），往返键=`candidate+code+buy_date`；`net_ret` 只填卖腿，买腿留空，防重复计数。
- **632从零**：无台账目录（`paper632_dir_exists=0`），首建即用同一28列表头、`candidate=632`；548专属扩展列（`signal_pub_date/stat_date/eps_*/pos60_prev/ret20_prev` 等）留空，通用扩展列（`buy_date/shares_paper/status/note` 等）可复用，列序永不重排、新增字段只能尾部追加。
- 格式：`date`=YYYY-MM-DD（腿事件日）；`code`=6位字符串保前导零；`direction`=`buy|sell` 小写；价格2位小数按源记录；`sealed_deferred/downgrade_mark` 每行显式0/1、无静默默认。
- 空值口径：仅封板 `slippage_pct=NA`；封板 `fill_price` 留空（代码中None，永不写0）；其余缺失扩展列留空，不写NA/0冒充。

## 548原18字段逐字段映射（映射完整性断言18/18）

实测548台账只有表头、数据行0（sha256 `57b6f6df…6da`，本轮未改，`assert_548_ledger_unchanged=PASS`）。分层计数：core=1、core+ext=4、derived+ext=2、ext=11。

| 548原字段 | 去向 | 腿 | 口径 |
|---|---|---|---|
| signal_pub_date | ext保留 | 两腿 | 披露日，不是core `date` |
| stat_date | ext保留 | 两腿 | 报告期 |
| code | core | 两腿 | →core `code` |
| eps_prev | ext保留 | 两腿 | 信号审计 |
| eps_ttm | ext保留 | 两腿 | 信号审计 |
| buy_date | core+ext | 买腿 | 买腿core `date=buy_date`；两腿保留ext作往返键 |
| pos60_prev | ext保留 | 两腿 | 门审计（点时前日） |
| ret20_prev | ext保留 | 两腿 | 门审计 |
| prev_close | ext保留 | 两腿 | 买腿 `signal_price=prev_close`（仅审计，永不作滑点分母） |
| open_paper | core+ext | 买腿 | 买腿 `fill_price=open_paper`；**不替代** p0927/p0932 |
| shares_paper | ext保留 | 两腿 | 纸面股数 |
| exit_date_paper | core+ext | 卖腿 | 卖腿core `date=exit_date_paper`；两腿保留ext |
| exit_close_paper | core+ext | 卖腿 | 卖腿 `fill_price=exit_close_paper`，卖腿 `signal_price` 同值仅审计 |
| slippage_buy_bps | derived+ext | 买腿 | 买腿 `slippage_pct=slippage_buy_bps/100`（前提见下）；bps保留ext，卖腿留空 |
| slippage_sell_bps | derived+ext | 卖腿 | 卖腿 `slippage_pct=slippage_sell_bps/100`（前提见下）；bps保留ext，买腿留空 |
| net_ret | ext保留 | 卖腿 | 往返收益只填卖腿 |
| status | ext保留 | 两腿 | 如 open/closed/deferred |
| note | ext保留 | 两腿 | 如 fill以p0932代理必须在此注明 |

548旧表头缺失、须新采/新派生的core字段：`direction`（拆腿派生）、`signal_price`（548买=prev_close/卖=exit_close_paper审计；632=决策时信号参考审计）、`p0927`（入场/离场日09:27新采，**不能**由open_paper/exit_close_paper推导，缺失则 `slippage_pct=NA` 且该腿不可裁决）、`p0932`（09:32新采，与fill对账，fill可不同于p0932）、`sealed_deferred`（新，显式0/1）、`downgrade_mark`（派生，见下）。

## bps↔pct换算与符号/精度冻结

- **换算**：1bp=0.01%，`slippage_pct = bps/100`，`bps = slippage_pct×100`。`slippage_pct` 单位为百分点（0.15即0.15%，不是0.0015）。
- **符号**：不利方向为正，买卖统一。买入 `(fill-p0927)/p0927×100`；卖出 `(p0927-fill)/p0927×100`。有利为负、不触发降级标记。
- **降级标记**：未舍入 `slippage_pct` 严格 `>0.15`（即 `>15bp`）记 `downgrade_mark=1`，否则0；恰好15bp/0.1500%记0。此为单腿演练标记；真实裁决仍须≥30腿（且买卖各≥10）后中位单边>0.15%才降级。
- **精度**：`slippage_pct` 4位小数、`ROUND_HALF_UP`（0.12345→0.1235）；bps最多2位小数；判定用未舍入值（15.0001bp显示0.1500但标记=1，合成例已验）。
- **旧bps语义未核实**：548旧台账0行，`slippage_*_bps` 的分母与符号定义无文档。换算算术已冻结，但「旧bps=对p0927的不利为正」这一等价性**未核实**；首笔真实入账时必须声明bps定义，若旧义为原始带符号涨跌，卖腿须取负后再换算，不得直接套公式。

## 合成校验例（run.py断言，数字见output.txt）

| 例 | 输入 | 结果 |
|---|---|---|
| bps→pct | -5/0/10/15/15.0001/16/20 bp | -0.0500/0.0000/0.1000/0.1500/0.1500/0.1600/0.2000 %，标记 0/0/0/0/1/1/1 |
| 阈值 | 15bp恰达 vs 16bp | 15bp标记0，16bp标记1（>15bp才降级标记） |
| 价格派生·买 | p0927=10.00 fill=10.02 / 9.99 | +0.2000%标记1 / -0.1000%标记0 |
| 价格派生·卖 | p0927=10.00 fill=9.98 / 10.02 | +0.2000%标记1 / -0.2000%标记0（符号不利为正） |
| 封板 | fill=None | `slippage_pct=NA, sealed_deferred=1, downgrade_mark=0, booked=0`，不入账、不计腿数、不进中位（可记审计事件行） |
| 中位演练 | 已入账3腿 0.1000/0.2000/0.1600 | 中位0.1600（仅演练；真实裁决门槛见上） |
| 映射完整性 | 读548现有表头断言 | 18/18全覆盖、无遗漏无重复；统一表头28列无重复、前10列=4825核心、632表头与548对齐表头逐列相同 |

## 边界

只建规格：未入账（`booked_this_run=0`）、未改548现有台账文件、未建632台账、纸面548=0/30、632=0/30不变；不测收益，收益相关项全部未核实/HOLD；无新过线候选，`formal_pass=0`。后续首笔入账须按本规格采p0927/p0932并声明旧bps语义，否则滑点不可裁决。

## 结论

一句：548/632台账对齐规格已冻结（4825十字段核心+18扩展共28列同一表头、548原18字段映射18/18、bps/100换算与>15bp降级标记/封板NA不入账口径合成校验全过），只建规格未入账、纸面0/30不变，formal_pass=0。
