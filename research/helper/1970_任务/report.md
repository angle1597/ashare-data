# 1970 1965补拉ROW验收的失败模式设计（只设计，单位未核实）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25% | 成本 0.5% | 成本 1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 设计对象为1965验收基线：负披露47次、负5值、11段、10字段；合成演练16项（非观测） | 沿上游2021-01-04~2026-11-30 | 主板3446、逐日真实isST、退市覆盖未核实 | 不适用（设计类） | 不适用 | 不适用 | 不适用 | 不适用（无策略终值） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用（无对照收益） | 不适用；真OOS未核实 | 补拉验收任一不符按L0冻结→L1对照→L2架构/重复→L3计数47→L4的5值逐字→L5 STATMONTH→L6溯源的上游优先顺序定位、最早失败为唯一主定位（5门31种失败子集全覆盖），诚实差异只限5类非语义表示差异、10类语义差异永不算诚实，有据重述也只是「已解释的失败」须重建基线，单位未核实、只设计不报过线（正式过线0）。 |

可复跑命令：`python research/helper/1970_任务/run.py`（自包含转录1965基线数字，checks 16/16，output.txt为脚本输出原样）

方法：只设计、不实施补拉。冻结基线（1965）：neg_count=47，neg5=[591930.21, 3112176.27, 3192674.3, 5370407.51, 6021310.78]，segments=11，fields=10；statmonth_neg_counts={'03': 8, '06': 12, '09': 17, '12': 10} sum=47，statmonth_min_log10={'03': 6.0887, '06': 6.8622, '09': 5.7723, '12': 6.4571}。下述16项为合成演练、不是补拉观测结果。

## 定位顺序（上游优先，唯一主定位）

- L0 冻结：快照/参数/代码版本先冻结并记录每一次尝试，禁「拉到过为止」、禁挑快照；未冻结的差异不进入定位。
- L1 对照门：ROW1940 never_loss4不变。已知良好对照先行，区分管线漂移与源头变化；对照一动，reest11的任何差异在L1解决前不可解释。
- L2 架构/名册/重复门：10字段齐全非空、11段名册、source_row_hash与自然键(code,pubDate,statDate,seq)无重复。重复导致的48次先归L2，不归计数。
- L3 计数门：负披露=47，并按段、按stat月（8/12/17/10）分解定位缺/多发生在哪一格。计数先于数值：计数不符时下游5值/STATMONTH差异只是症状，不是独立证据、不重复计数为多个故障。
- L4 数值门：离零最近5个|负值|逐字（到分）多重集相等。与基线的比值只作诊断（如疑似量级缩放），单位未核实——禁止缩放凑齐、禁止近邻行替代。
- L5 STATMONTH门（派生门）：月计数与4位log10最小值由行重算。仅当L3、L4都过时其失败才有独立定位意义（指向statDate解析/月份分桶/聚合子集）；L3或L4已失败时L5不单独定位任何东西。
- L6 溯源：对存活差异查源头修订证据，决定是未解释失败还是已解释失败（见下）。

覆盖性：5门失败子集共31种（2^5-1），每种恰解析到一个主定位步，主定位计数L1:L2:L3:L4:L5=16:8:4:2:1。

## 诚实差异边界

处置分五档：PASS（全门逐字过）／HONEST_PASS（仅非语义表示差异）／CONDITIONAL（有条件）／EXPLAINED_FAIL_REBASELINE（已解释的失败）／STOP_NO_ATTRIBUTION（停、不做归属）。

- HONEST_PASS仅5类，且等价性须能由交付行本身证明：row_order、whitespace、trailing_zero_format、iso_date_format、log_min_within_half_ulp_0.00005（原始值逐字过时，4位log最小值半ULP内舍入差）。
- CONDITIONAL 1类：仅source_row_hash不同、其余9个语义字段全同且哈希算法/版本变更有据——内容算过、溯源同一性不算过，归属可继续但必须记录此保留，不得静默。
- 永不诚实10类（无事后容差）：count_ne_47、value_off_ge_0.01、near_neighbour_substitute、scale_ratio_rescale、month_count_transfer、log_min_beyond_rounding、control_changed、missing_or_null_field、duplicate_hash_or_key、drop_or_add_rows_to_force_47。任一出现即STOP_NO_ATTRIBUTION。
- 已解释≠通过：有据的源头重述（如47次不变但一值被修订）是EXPLAINED_FAIL_REBASELINE，仍不通过冻结基线；唯一补救是重建基线并重算上游1940/1955/1960/1965数字，禁止新旧行混用（旧5值配新行）。

## 合成演练（16项，分类器验证）

TALLY1970 drills=16 CONDITIONAL=1 EXPLAINED_FAIL_REBASELINE=1 HONEST_PASS=3 PASS=1 STOP_NO_ATTRIBUTION=10。代表项：count46/count48_no_dup（连带L5失败）主定位均归L3_count47而非L5；duplicate_hash_count48归L2_schema_roster_dup；value_off_0.01与value_scale_x10000均STOP归L4_values5_exact；month_transfer_47_5ok与log_min_beyond_rounding在L3/L4过时归L5_statmonth；control_changed_reest_ok即使reest11全对也STOP归L1_control_never_loss4；everything_fails归L1。16/16演练处置与主定位均与设计预期一致。

新参数0、不扫阈值、不换分半方式；netProfit单位与累计/单季口径未核实。

## 结论一句

1965补拉验收失败时按L0冻结→L1对照→L2架构/重复→L3计数47→L4的5值逐字→L5 STATMONTH（派生门）→L6溯源定位、31种失败子集各有唯一主定位，诚实差异只限5类非语义表示差异、10类语义差异永不诚实且有据重述也须重建基线，单位未核实、只设计不报过线（正式过线0）。
