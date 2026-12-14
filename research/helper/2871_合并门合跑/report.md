# 2871 合并门合跑：2866 放大 600 股夹具 + 2861 单位守卫同跑负例全集

## 结论一句

**两门叠加无互扰、草案不替换正式版：2866 的 600 股夹具（distinct=600≥广度 500）并入重建的 2861 单位守卫后，对照 2/2 PASS（percent 对照 + fraction 转换对照均 6/6）、负例 19/19 全拦截（2856 十二例 + 2861 七例）、21 例逐例合并门 FAIL 项集 = 2866 单门 FAIL 项集 ∪ 单位守卫 FAIL 项集（interference=[]、leaks=[]、control_kills=[]），当前真实数据合并门自检仍 0/6，BLOCKED 维持，formal_pass=0。**

2866 遗留未核实项「合并门下 600 股负例全集（12+7 例）合跑未做」本项已合跑。合成夹具为 SYNTHETIC 非真实补数（600 股×4 延段日=2400 行，合并载入行 3000，临时目录落盘回读测后删，交付目录无夹具文件）；真实自检只读本地数据。底座为 2866 run.py 副本打补丁：六项判据数值（|R|>0.25、锚点 |r−1|<0.001 占比=1.0、合格宇宙≥30/日、turnover≤100、provenance 原六键）与三守卫未动，新增面仅单位守卫层 + 对照 provenance 第七键 `turnover_unit='percent'` + 逐例单门对比。

## 重建口径（2861 本地目录不存在，基于 2857+2867 重建）

- 第七键 `turnover_unit ∈ {percent, fraction}` 大小写敏感、无别名无默认，双挂 ITEM6 声明检查 + ITEM2 量级层 fail-closed（2867 C01/C02；2861 例1 缺失/例2 `"pct"` 均 4/6、FAIL 项=2,6，本项实测复现）。
- 阈值引 2857 面板中位 M=1.6773 推导，本项未重算面板分布：lo=M/10=0.16773、hi=M×10=16.773、frac_lo=M/1000=0.0016773；占比层 turnover<lo 行占比≤10%（草案参数，2867 C09 的 10%/5% 二选一仍未决）；广度 distinct symbols≥500（草案参数，2867 C10 未确认）。
- 分支顺序与 2857 `guard()` 一致：声明 → 空/负 → 广度 → 中位量级 → 占比；声明 fraction 且中位 ∈[frac_lo, lo) 才 ×100 转换，留痕 `turnover_transform=fraction_x100` + 转换前后中位/最大值，转换后复检中位带内/最大值≤100/占比，原始落盘不回写（只改内存副本供 ITEM2 复检）；声明不符拒转、超尺度、过低、混合行均 FAIL 挂 ITEM2。
- 守卫取值面 = 补数 ext_fields 去重后 turnover 值（合并 csv/面板回退值不入批次中位）；补数 turnover 全空（如 P4c）判 `EMPTY_OR_NONFINITE_OR_NEGATIVE` 挂 ITEM2，与原门同项。此取值面为重建选择，2861 原口径未核实。
- 2861 七例负例映射据 2867 引用重建：例1 单位缺失、例2 `"pct"`、例3 小数误填声明 percent、例4 声明不符 fraction 拒转、例6 混合 30% 小数行、例7 超尺度 ×100、例8 广度不足（本项以 400 股子集构造，ext+merged 同缩至 1600 行）；例5 fraction 诚实声明转换 6/6 作对照 0b。2861 原例号/原构造细节未核实。

## 合并门矩阵（run.py 实测，exit=0；单门列 = 同例 unit_guard=False 的 2866 单门实测）

| 例 | 组 | 合并门 | 合并 FAIL | 2866 单门 | 单门 FAIL | 单位守卫 | 守卫 FAIL | union 一致 |
|---|---|---|---|---|---|---|---|---|
| 0_control_percent 对照 | control | 6/6 | — | 6/6 | — | PASS NO_CONVERSION（中位 1.35） | — | ✓ |
| 0b_control_fraction_convert 对照 | control | 6/6 | — | 6/6 | — | PASS CONVERT_FRACTION_X100_LOGGED（中位 0.0135→转换） | — | ✓ |
| 2836a 源空 | 2856 | 2/6 | 1,2,3,5 | 2/6 | 1,2,3,5 | PASS | — | ✓ |
| 2836b isST=2 | 2856 | 4/6 | 1,5 | 4/6 | 1,5 | PASS | — | ✓ |
| 2836c provenance 承诺 false | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| 2836d 覆盖缺日 | 2856 | 1/6 | 1,2,3,4,5 | 1/6 | 1,2,3,4,5 | PASS（n_values=1800，distinct=600） | — | ✓ |
| 2843a 重复精确 | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| 2843b 重复冲突 | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| 2843c 日期乱序 | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| 2843d amount 负 | 2856 | 5/6 | 2 | 5/6 | 2 | PASS | — | ✓ |
| 2843e turnover=10000 | 2856 | 5/6 | 2 | 5/6 | 2 | PASS（中位 1.35，单行越界归原门上限） | — | ✓ |
| P4a 重复合并 csv | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| P4b 日期乱序合并 csv | 2856 | 5/6 | 6 | 5/6 | 6 | PASS | — | ✓ |
| P4c turnover 面板回退越界 | 2856 | 5/6 | 2 | 5/6 | 2 | FAIL EMPTY_OR_NONFINITE_OR_NEGATIVE（n_values=0） | 2 | ✓ 同项不扩围 |
| 2861_1 单位缺失 | 2861 | 4/6 | 2,6 | 6/6 | — | FAIL MISSING_OR_INVALID_DECLARATION | 2,6 | ✓ |
| 2861_2 `"pct"` | 2861 | 4/6 | 2,6 | 6/6 | — | FAIL MISSING_OR_INVALID_DECLARATION | 2,6 | ✓ |
| 2861_3 小数误填声明 percent | 2861 | 5/6 | 2 | 6/6 | — | FAIL SUSPECT_FRACTION_MISFILL（中位 0.0135<lo） | 2 | ✓ 旧门静默被补拦 |
| 2861_4 声明不符 fraction 拒转 | 2861 | 5/6 | 2 | 6/6 | — | FAIL DECLARATION_MISMATCH_NO_CONVERSION（中位 1.35≥lo） | 2 | ✓ |
| 2861_6 混合 30% 小数行 | 2861 | 5/6 | 2 | 6/6 | — | FAIL SUSPECT_MIXED_UNIT_ROWS（中位 1.35 带内，占比 0.3>0.1） | 2 | ✓ 占比层补拦 |
| 2861_7 ×100 超尺度 | 2861 | 5/6 | 2 | 5/6 | 2 | FAIL SUSPECT_X100_OVERSCALE（中位 135.0>hi） | 2 | ✓ 同项（原门上限亦拦） |
| 2861_8 广度 400<500 | 2861 | 5/6 | 2 | 6/6 | — | FAIL INDETERMINATE_SMALL_OR_NARROW_BATCH（distinct=400） | 2 | ✓ |

判读：controls_pass=2/2，intercepted=19/19，leaks=[]，control_kills=[]，interference=[]，temp_dirs_deleted=1，no_fixture_in_delivery_dir=1。2856 十二例合并门 FAIL 项与 2866 单门逐例相同（单位守卫 11 例 PASS、P4c 1 例 FAIL 但同挂 ITEM2 不扩围）；2861 七例中 6 例在 2866 单门下 6/6 静默放行、合并门全拦截，超尺度例两门同挂 ITEM2；对照无一被守卫误杀（fraction 转换对照经 ×100+复检 6/6）。无漏拦、无对照误杀、无 union 外新增 FAIL、无单门 FAIL 被合并门吞掉——两门叠加无互扰（限本夹具与重建口径）。

## 真实数据自检（当前，未合成，合并门同跑）

merged/panel/bs/turn 均 OK，supplement/ext_fields.csv 与 provenance.json 均 MISSING；面板/bs/turn 末日均为锚点 2026-12-08；合并 csv 载入（≥锚点）15958 行，延段期望 12766 行（2026-12-09/10/11/14），dup_merged=0、viol_merged_per_symbol=0（全局回退诊断值 3191，不判 FAIL）；单位守卫 declared=None 判 MISSING_OR_INVALID_DECLARATION（ITEM2/6 本已 FAIL，不新增项）。**REAL_OVERALL 0/6 FAIL**，与 2856/2866 真实 0/6 一致，BLOCKED 不解除。

## 未核实

- 2861 原报告/原码本地不存在：七例原构造、例号映射、守卫取值面（去重 ext 值 vs 原始行 vs 有效值）、广度例与超尺度例的原参数均按 2857+2867 重建，未与 2861 原文核对；若原口径不同（如取值面含面板回退值），P4c 等例的守卫动作可能不同，须以仓库 2861 原文复核。
- 阈值 lo/hi/frac_lo 引 2857 的 M=1.6773，本项未重算面板分布；占比上限 10% 与广度 500 仍为草案参数（2867 C09/C10 BLOCKED），真实补数单位/分布/批次广度未核实（无真实补数）。
- 2867 启用前 BLOCKED 项本项未清：2827 规范第七键同步、模板/补数约定、2856 原码打补丁（本项为 2866 副本补丁、非正式版补丁）、窄批次救济、边界接受、exit 语义改回、真实补数验证、启用决策；合并门合跑只清 2866 遗留的合跑未核实项，不构成启用条件满足。
- 夹具为同质合成（全股 turnover=1.35 常量），只验两门叠加的项级互扰，不验真实分布异质性下的误报/漏报；2856/2866 既有未核实项继承（turnover 历史最大值引 2851/2852 的 91.6783 未复核、ext_fields 全局单调与真实补数排序约定对齐未核实、分母外额外键值不校验、真实补数误报率、草案 exit 语义定版须改回）。

trials=0_new，paper-only，不联网，只写本地未推仓库、未改 TODO，formal_pass=0。

## 复跑命令

```bash
python3 ~/workspace/helper2871_2875/2871_合并门合跑/run.py; echo exit=$?
# 预期: controls_pass=2/2, intercepted=19/19, leaks=[], control_kills=[], interference=[], distinct_symbols=600, breadth_ok=1, real_items_pass=0/6, formal_pass=0, exit=0; output.txt 同步生成
```
