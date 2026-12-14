# 2872 provenance 双新键版本核：第七键候选撞车 → v2 八键草案（只草案不改判据）

## 结论一句

**`turnover_unit`（2857/2861）与 `sort_declaration`（2869）同为第七键候选，草案裁决为不设七键正式版、两键合并直达 v2 八键：合成判读矩阵 24/24 与草案期望一致（PASS=2 仅八键齐全合法、BLOCKED=6 含旧六键兼容与两种七键半成品、FAIL=16），与 2856 现行「至少六键、多余键忽略」读法有 15 例判读差——即现行读法下新键写错、写漏、拼错全被静默忽略；本项只草案，未改判据、未替换正式版，formal_pass=0。**

背景本地核：2856 移植版 `run.py` ITEM6 代码实读为至少六键（`p.get(...)` 逐项查、多余键不查），这回答了 2869 对 2856 草案的未核实项（精确匹配与否）；2824 正式版代码不在本地，其键集校验方式仍未核实。2861 报告不在本地，`turnover_unit` 口径引 2857 报告与 2867 清单转述。

## 版本草案表

| 版本 | 键集 | 判读（草案语义） |
|---|---|---|
| v1（现行） | 六键：`funnel`（非空 dict）、`sources`、`fetched_at`、`http_403_429_record`（三者真值）、`no_new_data_no_commit is True`、`blocked_rows_not_formal is True`（与 2856 checks 同口径，不收紧不放宽） | 兼容读：**BLOCKED** `compat_v1`——可读、非数据违规，但单位与排序未声明，不可按 v2 放行（2857 不猜单位、2869 无声明不归因违规，同向） |
| 七键 | 六键 + `turnover_unit`，或六键 + `sort_declaration` | **无此版本**，一律 **BLOCKED** `partial_v2`：两个「第七键」若各自定版，七键文件无法自证是哪一版；半成品不猜缺的那键 |
| v2（草案） | v1 六键 + `turnover_unit ∈ {percent, fraction}`（大小写敏感、无别名无默认，2857 口径）+ `sort_declaration` 对象（2869 七子键：`ext_fields_order=date_major`、`ext_fields_keys=["date","symbol"]`、两布尔标志为 True、`merged_csv_order=per_symbol_non_decreasing`、`declared_by` 非空、`declaration_version=1`） | 八键齐全且值合法 → **PASS（仅声明层）**；turnover 量级 sanity（2857 挂 ITEM2）与 ext_fields 全局单调实判（2856 G3）不在本核，声明 PASS ≠ 数据 PASS |

版本识别靠键集推断（provenance 无 `schema_version` 键）；草案不新增第九键，代价是七键歧义只能 BLOCKED、未来 v3 须另议显式版本键——待定版确认，未核实。

## 兼容与 fail-closed 规则（草案，矩阵实测）

| 情形 | 草案判读 | 2856 现行读法 | 例 |
|---|---|---|---|
| 旧六键合法 | BLOCKED 兼容 | PASS | 01 |
| 七键（任一新键、值合法） | BLOCKED 半成品 | PASS（新键被忽略） | 02/03/04 |
| 八键合法（percent / fraction） | PASS | PASS | 05/06 |
| 缺 v1 键 / v1 值非法（含 `"true"` 字符串、空 funnel） | FAIL | FAIL | 07–11/24 |
| 未知多余键（含拼错 `turnover_units`） | FAIL | **PASS（静默忽略）** | 12/13 |
| `turnover_unit` 非法（`pct`/`Percent`/`None`） | FAIL，不降级回 v1 兼容 | **PASS（被忽略）** | 14/15/16 |
| `sort_declaration` 结构非法（非 dict/缺子键/keys 逆序/date_major 与标志自相矛盾） | FAIL | **PASS（被忽略）** | 17/18/19/22 |
| sort 声明版本不支持（=2）/ 诚实声明 `symbol_major` | BLOCKED（读不懂/口径未定，不放行、不判数据违规，2869 归因分离） | PASS（被忽略） | 20/21 |
| provenance 非 dict | FAIL | FAIL | 23 |

要点：新键「出现即须合法」——写了非法值比没写更差（FAIL 而非 BLOCKED），防「写个错的蒙混兼容读」；未知键 FAIL 是草案新增严格性（现行忽略），防拼错键名静默失效，代价是生产方加无害键也会被拦，定版须认领此取舍。

## 迁移顺序（草案，未实施）

1. **冻结**：不再单独推进任一「第七键」定版，两候选合并为 v2 八键一并走 2867 确认清单（其 BLOCKED 项如 2827 规范同步、模板/交付约定、2856 原码打补丁、exit 语义改回均未清，本草案不解除）。
2. **规范先行**：2827 同步八键 + provenance 模板更新，补数方约定一次到位，避免两轮改模板。
3. **验收器打补丁**（以 2856 原码为底，2867 C08）：ITEM6 键集改草案判读（未知键 FAIL、七键/六键 BLOCKED、新键值校验），turnover 量级层与排序全局判按 2857/2869 挂载；负例全集 + 本矩阵 24 例一并复跑。
4. **兼容窗口**：窗口内旧六键 BLOCKED 兼容读（可审计、不可放行）、生产方只产八键；窗口结束条件（首批真实八键补数通过后旧六键转 FAIL 与否、何时）未定，未核实，须定版决策留痕，不预设日期。
5. **回滚**：若 v2 启用后误拦，退回至少六键读法即回到「新键被忽略」状态，声明数据本身不回写、不丢失，可再启用。

## 未核实

- 2824 正式版 provenance 键集校验（至少/恰好）未核实，本核只实读 2856 草案代码；2861 报告、2827 模板本体不在本地，未核实。
- `sort_declaration` 子键「恰七键」精确匹配为本草案选择（2869 未规定子键多余如何判）；`declared_by` 标识体系未核实（占位）。
- v1 三键真值口径宽松（如 `sources` 为字符串亦过）系继承 2856、草案未收紧，是否收紧待定版。
- 真实补数不存在，八键声明与真实 turnover 单位/真实行序的一致性、兼容窗口长度与结束条件均未核实；PASS 仅声明层，量级与行序实判未在本核测。
- 未知键 FAIL 与生产方加键习惯是否冲突，未核实。

trials=0_new，paper-only，只草案不改判据、不替换正式版，不联网、未推仓库、未改 TODO。

## 复跑命令

```bash
python3 ~/workspace/helper2871_2875/2872_provenance双键/run.py; echo exit=$?
# 预期: MATRIX total=24 match=24/24 PASS=2 BLOCKED=6 FAIL=16 delta=15, formal_pass=0, exit=0; output.txt 同步生成
```
