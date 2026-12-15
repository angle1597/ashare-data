# HELPER_TODO 4845：4840声明模板与62台账字段对齐核对（续4840/4825，只核对不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 字段核对：声明23对62十字段，真实腿0 | 无真实区间（字段对齐核对） | 未核实/HOLD（不测收益；关键缺口：62十字段无点时isST位） | 无真实入场/离场，未入账 | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 完全对应7、语义近似复合1（声明侧4字段）、声明独有12、62独有2，纸面0/30，formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py`，`ALL_ASSERTIONS=PASS`）；脚本实际解析两边源文件计数、不手抄：声明侧解析4840 `declaration_template.csv`（`decl_fields=23 decl_required=23`，sha256见output），62侧解析4825 `output.txt` 的 `fields=` 行（`ledger62_fields=10`，sha256见output）；逐项映射见 `mapping.csv`（33行=23+10），脚本断言每字段恰分类一次、完全对应须双向同名、近似字段须指向62侧近似字段。统一标准（主板/含退市/点时isST fail-closed/T+1/涨跌停/成本/按周t/两段/对照组）本项只作字段口径核对、不测收益，收益相关项全部未核实/HOLD；无策略结论，未做五线/代码末位奇偶分半，`formal_pass=0`。

## 映射结果（计数取output.txt）

- 完全对应7对：`date, code, direction, p0927, p0932, fill_price, sealed_deferred`。同名同义，但声明侧格式更严（`date`=YYYY-MM-DD、`code`=6位主板；4825演练曾用 `SYNTHETIC/SYN001` 合成值，真实入账不得沿用）；封板表示不同但等义：声明 `fill_price` 留空、62为 `None`，均非0且 `slippage_pct=NA`、不入账不计腿。
- 语义近似需声明1项（62侧）/4字段（声明侧）：62的 `slippage_pct` 在声明模板中**无同名字段**，由 `bps_denominator+bps_sign_semantics+bps_value+conversion` 复合派生。覆盖率：声明侧已映射 `11/23=0.4783`（7完全+4近似），62侧已映射 `8/10=0.8000`（7完全+1近似）。
- 声明独有12：`declaration_version, ledger_header_version, candidate, point_in_time_isST, p0927_time, p0927_source, p0932_time, p0932_source, fill_source, fill_time, declarer, declared_at`。
- 62独有2：`signal_price, downgrade_mark`。

## 缺口清单

62十字段侧缺（声明有、62无处落）：

1. **点时isST（关键）**：`point_in_time_isST` 无字段位，真实ST剔除/缺失fail-closed无法在十字段内留痕，入账前须扩字段或附声明，否则宇宙口径不可核。
2. **时点/来源/代理性质**：`p0927_time/p0927_source/p0932_time/p0932_source/fill_time/fill_source` 全缺；4825以p0932代理 `fill_price`，代理性质在十字段内丢失，事后无法区分真实成交与代理。
3. **bps声明4字段**：分母/符号/值/换算无位，外部bps导入62台账时语义无处声明（见未核实项）。
4. **治理字段**：版本/声明人/声明时点无位。
5. **冲突（不只是缺）**：脚本解析得 `candidate_allowed=548|632 excludes_62=1`——4840模板枚举不含62，62首笔套用会被拒，须扩枚举或升版后重新声明，未核实前不得默认放行；`ledger_header_version=4836-28col` 与62十字段表头不一致，同样须新版本声明，不得静默套用。

声明模板侧缺（62有、声明无）：

1. `signal_price`：仅审计留痕、明确非滑点分母；若62入账需审计链，声明侧为缺口，补字段时不得改作分母。
2. `downgrade_mark`：派生量而非声明量，须由未舍入 `slippage_pct` 严格 `>0.15` 计算，不得由声明人自填。
3. `slippage_pct` 本身：派生输出，入账时须由bps四字段（或p0927/fill价格）重算落账，不得直接声明一个pct值绕过分母/符号声明。

## bps/pct与符号语义（未核实处明说）

- 单位：`slippage_pct` 为**百分点**（0.10 表示0.10%，非小数0.0010）；`bps_value` 为bp。仅当 `bps_denominator=p0927` 且符号变换后，`adverse_bps/100=slippage_pct`；三者混用有100倍误差风险。
- 符号：4825的 `slippage_pct` 定义已冻结为不利为正（买 `(fill-p0927)/p0927`、卖 `(p0927-fill)/p0927`）；但**旧/外部bps的分母与符号语义仍未核实**（`legacy_bps_denominator=unverified legacy_bps_sign=unverified`），无真实首笔声明前不得把任何外部bps直接 `/100` 入62台账，`raw_signed_return` 卖腿须先取负。
- 本项只核对字段对齐，未收到、未验证任何真实声明，上述未核实状态不变。

## 边界

只核对不入账：未改4840模板、未改4825/62台账、未建新台账，`paper_62=0/30 booked=0 check_only=1`；不推仓库、不改HELPER_TODO（由父任务处理）。交付 `research/helper/4845_item/`（report.md含P2固定表+run.py+output.txt+mapping.csv）。

## 结论

一句：4840声明23字段对62十字段完全对应7、语义近似复合1（声明侧bps四字段派生slippage_pct）、声明独有12、62独有2（signal_price/downgrade_mark），覆盖率声明侧11/23、62侧8/10，关键缺口为62无点时isST/时点来源/fill代理声明位且candidate枚举548|632不含62须升版，bps分母与符号旧义未核实，只核对未入账、纸面0/30、formal_pass=0。
