# HELPER_TODO 4840：548/632 首笔入账声明模板演练（续4836，只演练不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实纸面腿 548=0/30、632=0/30；合成演练9例 | 无真实区间（模板冻结+合成演练） | 未核实/HOLD（不测收益；演练内点时isST缺失fail-closed、主板代码校验） | 无真实入场/离场，未入账；合成腿仅校验声明 | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 首笔声明模板23字段冻结，合成9例3接受(仅演练)/5拒绝/1封板递延，纸面0/30不变，formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py` 真实校验，exit=0，`ALL_ASSERTIONS=PASS`）；模板见 `declaration_template.csv`（23行）。前置4836口径沿用：28列同一表头、一行一腿、`slippage_pct`=百分点、`bps/100`、不利为正、未舍入严格 `>0.15%`（`>15bp`）记 `downgrade_mark=1`、封板 `slippage_pct=NA` 不入账不计腿。

## 冻结的首笔入账声明模板（4840-v1，23字段全必填、无静默默认）

版本/归属：`declaration_version=4840-v1`、`ledger_header_version=4836-28col`、`candidate=548|632`、`date`、`code`（6位主板）、`direction=buy|sell`、`point_in_time_isST`（显式0/1，缺失fail-closed，=1宇宙拒绝；点时口径、不用现名）。
bps语义（旧义未核实，首笔必须声明）：`bps_denominator`（**只有 `p0927` 允许直接 `bps/100`**；`prev_close/signal_price/open` 等为冲突拒绝，须由价格重算）、`bps_sign_semantics=adverse_positive|raw_signed_return`（不利为正：买 `(fill-p0927)/p0927`、卖 `(p0927-fill)/p0927`；原始带符号：两腿均 `(fill-p0927)/p0927`，卖腿取负后再 `/100`）、`bps_value`（封板时可空）、`conversion=bps_div_100_after_sign_transform`。
价格源与时点：`p0927/p0927_time=09:27 Asia/Shanghai/p0927_source`、`p0932/p0932_time=09:32 Asia/Shanghai/p0932_source`（审计，不替代p0927/fill）、`fill_price`（封板留空、永不写0）/`fill_source`（代理须写明proxy）/`fill_time`、`sealed_deferred`（显式0/1）、`declarer`、`declared_at`（入账前声明）。
交叉校验：声明bps须与按声明符号语义由 `p0927/fill_price` 派生的bps在容差1.0bp内一致，否则语义冲突拒绝；判定降级用未舍入值。

## 合成演练（9例，数字见output.txt；全部 booked_real=0）

| 例 | 场景 | 判定 | slippage_pct | downgrade_mark |
|---|---|---|---|---|
| A | 548买、声明完整、不利为正20bp（p0927=10.00, fill=10.02） | ACCEPT_DRILL_ONLY（仅演练可入账） | 0.2000 | 1 |
| B | 632卖、原始带符号-20bp（fill=9.98），取负后不利+20bp | ACCEPT_DRILL_ONLY | 0.2000 | 1 |
| B2 | 恰15bp边界（p0927=20.00, fill=20.03） | ACCEPT_DRILL_ONLY | 0.1500 | 0（严格>15bp才标记） |
| C | 缺 `bps_denominator`、符号=unverified、缺价格源/声明时点 | REJECT_FAIL_CLOSED | NA | 0 |
| C2 | 缺点时isST | REJECT_FAIL_CLOSED（不默认非ST） | NA | 0 |
| D | 卖腿声明不利为正却填-20bp（实为原始语义，差40.00bp>容差1.0bp） | REJECT_CONFLICT | NA | 0 |
| E | 分母声明为 `prev_close` 却要直接bps/100 | REJECT_CONFLICT（须价格重算） | NA | 0 |
| F | 封板+声明完整、fill空 | DEFERRED_SEALED_NOT_BOOKED（NA、不入账、不计腿） | NA | 0 |
| G | 封板但fill有值 | REJECT_CONFLICT | NA | 0 |

汇总：`cases=9 accept_drill_only=3 reject=5 deferred_sealed=1 booked_real=0`。548现有台账数据行0、sha256未变（`assert_548_ledger_unchanged=PASS`），632台账目录不存在（`paper632_dir_exists=0`）。

## 边界

只演练不入账：未改548台账、未建632台账、纸面548=0/30、632=0/30不变；旧bps分母/符号语义**仍未核实**（无真实首笔声明，本项只冻结声明方式与fail-closed/冲突拒绝规则）；不测收益，收益相关项全部未核实/HOLD；无新过线候选，未做五线/分半（无策略结论），`formal_pass=0`。真实首笔入账须提交完整23字段声明并通过交叉校验，否则拒绝入账、滑点不可裁决。

## 结论

一句：548/632首笔入账声明模板已冻结（23字段全必填、bps分母仅p0927可直接/100、符号语义二选一且卖腿原始义取负、价格源/时点/点时isST显式声明），合成9例3接受仅演练/5拒绝（缺声明fail-closed+语义冲突）/1封板递延全过断言，只演练未入账、纸面0/30不变，formal_pass=0。
