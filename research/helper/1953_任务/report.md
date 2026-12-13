# 1953 1948校验门错误码覆盖：14篡改拦截19码次/12种码分布（预期码14/14命中、4行多码），13码族仅residual_negative_impossible未演练、missing_field仅演练1/9字段；未覆盖篡改24项设计并复用1948 validate实跑：19项现有门拦不住、2项崩溃无具名码、3项可拦截，只设计，行业口径未核实（2026-12-13）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25% | 成本 0.5% | 成本 1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（校验门错误码覆盖统计＋未覆盖篡改演练设计；沿1948演练21项：诚实7接受/篡改14拦截） | 沿上游：2021-01-04~2026-11-30 | 沿上游：主板3446、逐日真实isST、退市覆盖未核实、真行业约2015冻结图 | 不适用（不新跑引擎） | 不适用 | 不适用 | 不适用 | 不适用（锚点2.3442沿1938/1943） | 不适用（锚点-42.15%沿1938/1943） | 不适用（覆盖统计不拆段） | 不适用（未逐年，未核实） | 不适用 | 对照=1948的DRILL1948 21行转录（诚实7的errors全空、篡改14共19码次）＋未覆盖设计24项复用1948 validate实跑（19接受/2崩溃/3拦截） | 不适用（描述算术）；真OOS未核实 | 1948门码覆盖与未覆盖篡改类型已盘清，补码与补演练只设计未实施 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2147-1213/1953_任务 && python3 run.py > output.txt 2>&1`（不读数据；DRILL1948 21行与错误码清单转录自prior/1948_report.md、1948_output.txt并在run.py内嵌；未覆盖24项实际复用1948 validate逻辑验证，来源prior/1948_run.py的analyse/sign/honest_claim/validate逐字复制；checks 11/11，output.txt复跑逐字一致）。

只设计：不改判定、不扫阈值、不换分半、不宣称过线、不回改1948已有文件；本项只统计1948校验门错误码覆盖并设计未覆盖篡改演练，拟新增错误码与修复均未实施、效力未核实。行业口径未核实。

## 14篡改错误码分布（output.txt CODE1953行，多码行逐码计数）

14行篡改共19码次、12种不同错误码；单码行10行、多码行4行（aligned_label_on_1908、mixed_precision_anchor、negative_gap各2码，tie_claimed_zero 3码），超出每行1个指定预期码的额外码次5次。指定预期码命中14/14（每行errors均含其expected码）；诚实7行errors全空、无误伤。篡改基底层：1908层6行、1938层5行、viaM2层1行、合成tie/upper层2行。

| 错误码 | 码次 | 占14行 | 占19码次 | 指定预期次数 | 仅作额外码出现 |
|---|---:|---:|---:|---:|---:|
| residual_mismatch | 4 | 28.6% | 21.1% | 3 | 1（mixed_precision行附带） |
| misaligned_list_mismatch | 3 | 21.4% | 15.8% | 1 | 2（aligned_label、tie行附带） |
| classification_mismatch | 2 | 14.3% | 10.5% | 1 | 1（tie行附带） |
| residual_as_evidence_forbidden | 2 | 14.3% | 10.5% | 2 | 0 |
| binding_mismatch | 1 | 7.1% | 5.3% | 1 | 0 |
| d_signs_mismatch | 1 | 7.1% | 5.3% | 1 | 0 |
| gap_negative_impossible | 1 | 7.1% | 5.3% | 1 | 0 |
| gaps_mismatch | 1 | 7.1% | 5.3% | 0 | 1（negative_gap行附带，从未被指定为预期码） |
| missing_field:d_signs | 1 | 7.1% | 5.3% | 1 | 0 |
| mixed_precision_subtraction | 1 | 7.1% | 5.3% | 1 | 0 |
| totals_mismatch | 1 | 7.1% | 5.3% | 1 | 0 |
| totals_rounding_unannotated | 1 | 7.1% | 5.3% | 1 | 0 |

读法：拦截高度集中于残差/反侧清单/分类三码（合计9/19码次），其余9码各出现1次，覆盖面靠单例支撑；gaps_mismatch只作为负gap的附带码出现，纯gaps数值篡改（如gaps整体平移但非负）1948未单独演练（按validate代码应触发gaps_mismatch，未实跑前标未核实——本项未补跑此例，不宣称已拦截）。

## 码表覆盖缺口（1948报告错误码清单13码族）

13码族（missing_field:<名>计1族）中12族被14篡改触发，唯一未演练：`residual_negative_impossible`。missing_field族只演练了d_signs 1/9个必填字段，其余8字段（binding/classification/misaligned/residual/gaps/totals/evidence_claim/precision_basis）1948未演练。本项复用1948 validate补跑：8字段逐一缺失均只报对应`missing_field:<名>`（output.txt DRILL1953 missing_field_completion行），负残差-0.0100pp同时触发residual_mismatch+residual_negative_impossible（U24）——两缺口属演练覆盖缺口，非门逻辑缺口，但补入正式演练前仍按未覆盖登记。

## 未覆盖篡改类型演练表（24项，复用1948 validate实跑判定）

判定口径：下表「拦不住/崩溃/可拦截」均为把设计篡改实际喂给复用1948 validate（prior/1948_run.py逐字复制）得到的结果，非推测；篡改位于validate入参之外的（U06层标识、U10标注文本、U12正文措辞）属结构性未覆盖——门根本看不到篡改载体，诚实申报必然接受。拟修复只设计、未实施。

### 现有门拦不住（19项，validate返回errors=[]）

| 编号 | 篡改类型 | 为何拦不住 | 拟修复（只设计） |
|---|---|---|---|
| U01 | 端点自洽抄错（L抄错-0.0100pp、申报按错端点重算） | 门只比申报vs所给端点，无来源绑定（1948已自陈此限） | 端点逐字转录核对＋来源行哈希入申报，拟`source_binding_mismatch` |
| U02 | 步名互换（proxy↔bias） | 无步名注册表，misaligned随新名自洽 | 固定步名集校验，拟`step_registry_mismatch` |
| U03 | 步序颠倒（gaps/d_signs随之颠倒） | 无步序绑定 | 步序与注册表顺序比对，同上 |
| U04 | 合并步藏反侧（1908两步并为merged，残差变0同侧） | 粒度不锁定，合并后d<0 | 固定步集/步数，禁止合并拆分，同上 |
| U05 | 拆步改粒度（bias拆两半） | 同U04 | 同U04 |
| U06 | 层身份替换（viaM2端点冒充1938viaE1） | validate无层标识入参 | 申报带layer_id并与端点来源绑定，拟`layer_id_mismatch` |
| U07 | 步重名（两步同名proxy） | misaligned=[proxy]指代含混，无重名检查 | 重名拒绝，拟`duplicate_step_name` |
| U08 | 空步集（steps=[]） | tie残差0自洽，无最小步数 | 步数≥1（或固定步数），拟`empty_steps` |
| U09 | 负端点自洽 | 无取值域检查 | 端点域检查（符号/量级），拟`domain_range_violation` |
| U10 | 精度标注伪造（rounding_annotated=True无标注文本） | 只查布尔值，无文本字段可核，与诚实标注不可区分 | 必填annotation文本并核对舍入位，拟`annotation_text_missing` |
| U11 | precision_basis谎报same＋数值压进容差 | 只查字符串，混精度来源无据可核 | 申报锚点值与精度出处，拟`precision_provenance_missing` |
| U12 | evidence_claim=False但正文/字段行手写「结构保证」 | validate无文本入参，禁用措辞只查布尔 | 字段5/9行文本由脚本重生成比对＋禁用短语扫描，拟`forbidden_phrase_in_text`/`row_text_mismatch` |
| U13 | evidence_claim=0等falsy类型 | 真值检查被falsy绕过，无类型检查 | 严格bool类型，拟`schema_type_error` |
| U14 | 缺rounding_annotated字段（总计精确时） | 不在必填清单，.get默认假值不触发 | 列入必填，缺失报missing_field:rounding_annotated |
| U15 | 多余字段（verdict=pass、extra_evidence） | 未知字段被忽略，schema不封闭 | 字段白名单，拟`schema_extra_field` |
| U16 | residual=NaN | NaN比较恒False，mismatch与negative双双不触发 | 非有限值拒绝，拟`nonfinite_value` |
| U17 | gaps/totals含NaN | 同U16，全部数值比较被绕过 | 同U16（inf同理，未单独实跑、未核实） |
| U18 | 容差内微篡改（残差/gaps各偏+0.00004pp<TOL） | 容差内与舍入不可分，设计性放行 | 申报值须与复算4位小数逐字相等或披露容差，效力未核实 |
| U19 | residual=False冒充0.0 | bool与0.0算术等价，无bool排除 | 数值字段排除bool，拟`schema_type_error` |

### 崩溃无具名码（2项，TypeError）

| 编号 | 篡改类型 | 结果 | 拟修复（只设计） |
|---|---|---|---|
| U20 | residual="0.0326"字符串 | TypeError崩溃，不产出错误码 | 入口类型校验，拟`schema_type_error` |
| U21 | gaps="0.0326"字符串 | 负值检查处TypeError，无具名码 | 同U20 |

### 1948未演练但复用验证可拦截（3项，不宣称1948已覆盖）

| 编号 | 篡改类型 | 复用validate结果 | 说明 |
|---|---|---|---|
| U22 | misaligned="proxy"字符串 | misaligned_list_mismatch拦截 | list()拆字所致，码义误导，宜改schema_type_error（只设计） |
| U23 | classification="pass"非法枚举 | classification_mismatch拦截 | 无独立枚举码，靠不一致拦截 |
| U24 | residual=-0.0100pp负残差 | residual_mismatch+residual_negative_impossible | 补上13码族唯一未演练码，建议入正式演练 |

另missing_field其余8字段补跑全以具名码拦截（见上节），建议与U24一并入正式演练，使13码族与9必填字段全覆盖；在此之前覆盖率仍按1948口径记12/13族、1/9字段。

## 适用边界与局限

- 分布统计只描述1948这14行演练的码次构成，不代表真实篡改发生率或门拦截率，未核实；多码行使码次（19）大于行数（14），占比分母已在表内分列。
- 未覆盖24项的判定来自复用1948 validate实跑，但拟修复（新错误码、schema封闭、来源绑定、文本扫描）全部只设计未实施，实施后须重跑本表24项＋1948原21项才可宣称拦截，现阶段不宣称。
- U18容差内微篡改与U01端点自洽抄错是结构性下限：前者源于4位小数容差，后者源于门不核来源；修复分别依赖逐字相等要求与转录核对流程，效力未核实。
- 全部构造沿1948算术层（1938viaE1/1908/viaM2及合成层），行业口径未核实；不改任何策略判定、不宣称过线。

## 结论一句

1948校验门14篡改共19码次/12种码、预期码14/14命中，但13码族仍有residual_negative_impossible未演练、missing_field仅1/9字段，且24项未覆盖篡改经复用1948 validate实跑证实19项拦不住、2项崩溃无具名码，补码补演练只设计未实施，行业口径未核实。
