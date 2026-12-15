# HELPER_TODO 4851：62台账v2字段规格（续4845，只建规格不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验12例（真实腿0） | 无真实区间（规格冻结） | 未核实/HOLD（不测收益；v2补点时isST位、缺失fail-closed） | 无真实入场/离场，未入账 | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 62台账v2共20字段（4825核心10+尾部追加10）冻结，合成12例4接受仅规格/5 fail-closed拒绝/2冲突拒绝/1封板递延，纸面0/30，formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py` 真实运行，exit=0，`ALL_ASSERTIONS=PASS`）；表头见 `ledger_header_v2.csv`（sha256见output）。对齐源：4845（缺口清单）、4825（62十字段）、4840（声明23字段）、4836（28列口径），均经PAT helper拉取。统一标准（主板/含退市/点时isST fail-closed/T+1/涨跌停/成本/按周t/两段/对照组）本项只作字段口径规格、不测收益，收益相关项全部未核实/HOLD；无策略结论，未做五线/代码末位奇偶分半，`formal_pass=0`。

## v2表头（4851-62v2-20col，列序永不重排、新增只能尾部追加）

4825核心10顺序不变作前10列，其后尾部追加10列补4845四项缺口：

```
date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark,candidate,point_in_time_isST,p0927_time,p0927_source,p0932_time,p0932_source,fill_time,fill_source,fill_is_proxy,ledger_header_version
```

- **candidate含62**：本台账 `candidate` 枚举只含 `62`（4845冲突：4840模板枚举548|632不含62，62套用被拒）；填548/632或其他值拒绝，不得静默套用548/632声明或28列表头版本，`ledger_header_version` 须为 `4851-62v2-20col`。
- **点时isST**：`point_in_time_isST` 显式0/1、点时口径不用现名；缺失/空白 fail-closed 拒绝（不默认非ST），=1 宇宙拒绝。真实ST剔除与退市口径本身未核实/HOLD，本项只给留痕位与校验。
- **时点/来源**：`p0927_time=09:27 Asia/Shanghai`、`p0932_time=09:32 Asia/Shanghai` 固定标签，`p0927_source/p0932_source/fill_time/fill_source` 全必填、无静默默认；p0932只作对账，不替代p0927（滑点分母）/fill。
- **fill代理**：`fill_is_proxy` 显式0/1 须与 `fill_source` 一致（=1时source须含proxy、=0时不得含proxy）；代理源为p0932时 `fill_price` 须等于p0932，否则拒绝——代理性质不再如4825十字段那样丢失，事后可区分真实成交与代理。
- 沿用口径：`date`=YYYY-MM-DD、`code`=6位主板、`direction=buy|sell`、`signal_price` 仅审计非滑点分母、`slippage_pct` 为百分点且不利为正（买 `(fill-p0927)/p0927×100`、卖 `(p0927-fill)/p0927×100`，入账时由价格重算核对）、`downgrade_mark` 由未舍入滑点严格 `>0.15` 派生不得自填、封板 `fill_price` 留空（永不写0）且 `slippage_pct=NA` 不入账不计腿。旧/外部bps分母与符号语义仍未核实，不得直接 `/100` 入本台账（4845未核实状态不变）。

## 合成校验例（12例，数字见output.txt；全部 booked_real=0）

| 例 | 场景 | 判定 | slippage_pct | downgrade_mark |
|---|---|---|---|---|
| A | 合法买腿、fill为p0932代理、isST=0、来源齐 | ACCEPT_SPEC_ONLY | 0.1000 | 0 |
| B | 滑点0.2000>0.15 | ACCEPT_SPEC_ONLY | 0.2000 | 1（仅标记，非裁决） |
| B2 | 恰0.1500边界 | ACCEPT_SPEC_ONLY | 0.1500 | 0（严格>0.15才标记） |
| C | 缺点时isST | REJECT_FAIL_CLOSED | NA | 0 |
| C2 | isST=1 | REJECT_FAIL_CLOSED（宇宙拒绝） | NA | 0 |
| D | candidate=548 | REJECT_FAIL_CLOSED（枚举只含62） | NA | 0 |
| E | 缺p0927_source | REJECT_FAIL_CLOSED | NA | 0 |
| E2 | fill_is_proxy=1但source无proxy | REJECT_FAIL_CLOSED | NA | 0 |
| F | 封板、fill空 | DEFERRED_SEALED_NOT_BOOKED（NA、不入账、不计腿） | NA | 0 |
| G | 封板但fill有值 | REJECT_CONFLICT | NA | 0 |
| H | 卖腿不利为正0.2000 | ACCEPT_SPEC_ONLY | 0.2000 | 1 |
| I | downgrade_mark自填与派生不符 | REJECT_CONFLICT | NA | 0 |

汇总：`cases=12 accept_spec_only=4 reject_fail_closed=5 reject_conflict=2 deferred_sealed=1`。单腿标记不等于降级裁决；真实裁决仍须≥30腿（买卖各≥10）后中位单边>0.15%。

## 边界

只建规格不入账：未改4825/4840/4836任何文件、未建真实台账、未收到真实首笔，`booked_real=0 paper_62=0/30 spec_only=1 formal_pass=0`；不推仓库、不改HELPER_TODO（由父任务处理）。真实首笔入账须按v2二十字段全填并通过上述校验，否则拒绝入账、滑点不可裁决。

## 结论

一句：62台账v2规格已冻结（4825核心10+尾部追加10共20字段，补点时isST fail-closed/时点来源/fill代理显式标记/candidate枚举含62且只含62），合成12例4接受仅规格/5 fail-closed/2冲突/1封板NA递延全过断言，只建规格未入账、纸面0/30、formal_pass=0。
