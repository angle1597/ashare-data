# 2861 单位守卫联调草案：2857 并入 2856 移植版验收门

## 结论一句

**联调成立但不替换正式版：2857 的 `turnover_unit` 声明作 provenance 第七键挂 ITEM6、批次中位 sanity+fraction 闸后 ×100 转换+占比层+广度挂 ITEM2 后，合成对照 6/6、诚实 fraction 转换后 6/6、负例 7/7 全拦截（单位缺失/变体拼写/小数误填/声明不符/混合 30%/超尺度/窄批次）；其中小数误填在 2856 旧门下 6/6 静默放行、合并门 5/6 拦截，2851 静默风险在门内闭合；六项数值未改，formal_pass=0。**

合成夹具 SYNTHETIC 非真实补数（600 股×4 延段日=2400 行，临时目录落盘回读测后删，交付目录无夹具文件）；阈值引 2857（面板中位 M=1.6773，lo=0.16773、hi=16.773、frac_lo=0.0016773、广度≥500、占比层≤10%），本项未复核面板全量。

## 合并挂载（与 2857 方案表一致）

| 层 | 挂载 | 规则 |
|---|---|---|
| 声明 | ITEM6 第七键 `turnover_unit ∈ {percent, fraction}` | 缺失/空/`"pct"` 变体 → ITEM6 FAIL，且 ITEM2 量级层同步不放行（双挂 fail-closed，不猜单位） |
| 量级 sanity | ITEM2（与 2856 turnover≤100 上限同项） | percent 中位须 ∈[0.16773, 16.773]；fraction 中位须 ∈[0.0016773, 0.16773) 才允许 ×100 转换，转换记日志 `turnover_transform=fraction_x100`+转换前后中位/最大值，转换后过上限与占比层复检，原始文件不回写 |
| 占比层 | ITEM2 | percent/转换后 turnover<0.16773 行占比 >10% → FAIL 混合单位 |
| 广度 | ITEM2 | distinct symbols <500 → FAIL 判不定 |

六项数值不改：|R|>0.25、锚点 |r−1|<0.001 占比=1.0、合格宇宙≥30/日、turnover≤100。本项 run.py 为联调复刻骨架（ITEM5 未复刻 liqa PIT 细节，2856 原版有），定版须以 2856 原码为底打补丁而非以本复刻替换，未核实。

## 联调摩擦点（实测暴露）

**2856 夹具 40 股与 2857 广度≥500 直接冲突**：原尺度批次在合并门下 ITEM2 判 `INDETERMINATE_SMALL_OR_NARROW_BATCH`（例 8，5/6）。处置是把夹具放大到 600 股满足广度、不降阈值；但这意味着定版后 2856 的 40 股负例全集（12 例）须同步放大夹具重跑，否则对照本身过不了 ITEM2——定版清单须加此项，本项未重跑 2856 全集（未核实放大后 12/12 是否仍全拦截）。

## 合成矩阵（run.py 实测，exit=0，9/9 与预期一致）

| 例 | 篡改 | 合并门 | FAIL 项 | unit_guard | 2856 旧门 |
|---|---|---|---|---|---|
| 0 对照 | percent 声明，中位 1.35 | 6/6 | — | OK_PERCENT_NO_TRANSFORM | 6/6 |
| 1 单位缺失 | 删第七键（中位正常） | 4/6 | 2,6 | MISSING_OR_INVALID_DECLARATION | 6/6 漏 |
| 2 变体拼写 | `"pct"` | 4/6 | 2,6 | MISSING_OR_INVALID_DECLARATION | 6/6 漏 |
| 3 **小数误填** | 值÷100 声明 percent，中位 0.0135 | 5/6 | 2 | SUSPECT_FRACTION_MISFILL | **6/6 静默放行** |
| 4 声明不符 | 百分数值声明 fraction，中位 1.35 | 5/6 | 2 | DECLARATION_MISMATCH_NO_CONVERSION | 6/6 漏 |
| 5 诚实 fraction | 值÷100 声明 fraction | 6/6 | — | OK_FRACTION_CONVERTED_X100（中位 0.0135→1.35，max 3） | 6/6 |
| 6 混合单位 | 30% 行小数，中位 1.175 | 5/6 | 2 | SUSPECT_MIXED_UNIT_ROWS | 6/6 漏 |
| 7 超尺度 | 值×100 声明 percent，中位 135 | 5/6 | 2 | SUSPECT_X100_OVERSCALE（over_cap=1440） | 5/6（上限已拦） |
| 8 窄批次 | 40 股（2856 原尺度） | 5/6 | 2 | INDETERMINATE_SMALL_OR_NARROW_BATCH | 6/6 |

negative_intercepted=7/7，temp_dirs_deleted=1，no_fixture_in_delivery_dir=1。

## 未核实

- 真实补数 turnover 单位/分布/批次构成（无真实补数）；广度 500、占比 10% 仍为 2857 草案参数。
- 2856 负例全集放大到 ≥500 股后是否仍 12/12 拦截，未重跑。
- 2827 规范加第七键的版本同步、定版 exit 语义改回（2856 遗留）均未做；本草案不替换正式版、不解除 BLOCKED。
- 2857 已明示的漏报边界（≤约 6% 混合行、低换手窄批次误报、空带中位放行）合并门继承，未新增实测。

trials=0_new，paper-only，不联网，只写本地未推仓库、未改正式文件。

## 复跑命令

```bash
python3 ~/workspace/goals/goal-4/hidden_files/helper-2257-1214/2861_单位守卫联调/run.py; echo exit=$?
# 预期: control=6/6, negative_intercepted=7/7, matched=9/9, formal_pass=0, exit=0; output.txt 同步生成
```
