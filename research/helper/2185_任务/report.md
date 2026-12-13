# 2185 filled_verified 首日可记前置清单干跑

| 项 | 值 |
|---|---|
| 样本 | 构造干跑：三前置 8 组合 × 4 类 filled 行集 = 32 例，另加对账不等式击穿 3 例、伪明示 4 例；无真实行情样本 |
| 区间 | 不适用（逻辑干跑，无时间区间） |
| 宇宙/ST | 不适用（无股票宇宙；ST 处理未核实、不涉及） |
| 入场/离场 | 不适用（不下单、无入场离场） |
| 成本三列（0.5%/0.7%/1%） | 不适用（无交易、无成本） |
| 终值中位/p10/p90 | 不适用（无回测终值） |
| 回撤 | 不适用 |
| 两段（2021–23 / 2024–26） | 不适用 |
| 逐年 | 不适用 |
| 周 t | 不适用 |
| 对照 t | 不适用 |
| 滚动 OOS | 不适用 |
| 结论一句 | 三前置齐备才可记 filled_verified（含明示 0），缺任一恒 None 不填 0、落点唯一 NO_GO_REFUSE_DENOM，干跑 13/13 checks PASS，正式过线 0。 |

可复跑命令：

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0337/2185 && python3 run.py
```

（`output.txt` 为该命令真实输出，exit 0。）

## 背景（2179 裁定）

A 源版 `filled_verified=None` 不可记（非 0 非 2）。首日可记须三前置齐备：

- **P1 逐行分类**：每条 filled 行终类明示 `filled_verified` / `filled_downgraded`，且分类完整性明示在场。
- **P2 main_counted 明示**：verified 行 `main_counted` 明示布尔，`denom = count(filled_verified 且 main_counted=True)`，且明示完整性在场。
- **P3 对账**：对账 PASS 且 `issued >= attempts >= denom >= 0`。

明示 0（全降级 / verified 全非 main / 空集）可记；缺任一前置 = `None`，落 `NO_GO_REFUSE_DENOM`，不填 0。

关键区分：空集/全降级时 P1、P2 是真空真，但「明示完整性在场」本身是前置的一部分——缺明示的空集不是明示 0，仍为 None。干跑按此建模（`classification_explicit` / `main_counted_explicit` / `reconciliation_pass` 三个明示位 + 数据一致性复核）。

## 干跑构造

4 类 filled 行集（齐备时期望 denom）：

| 场景 | 行集 | issued/attempts | 期望 denom |
|---|---|---|---|
| mixed | 2 verified-main + 1 verified-非main + 1 downgraded | 5/4 | 2 |
| all_downgraded | 2 downgraded | 3/2 | 0（明示 0） |
| verified_none_main | 1 verified-非main | 2/1 | 0（明示 0） |
| empty | 空集 | 0/0 | 0（明示 0） |

8 组合 = (P1,P2,P3) ∈ {0,1}³；缺失时对应字段置 `None` 模拟未明示（P3 缺失置对账非 PASS），判定逻辑只看数据与明示位、不看组合标签。

## 结果（output.txt 实测）

- **齐备（111）× 4 场景**：全部可记，值依次 2 / 0 / 0 / 0，均为 `int`，落点 `RECORDABLE`，missing=[]。
- **缺任一（其余 7 组合）× 4 场景 = 28 例**：全部 `filled_verified=None`（`is None` 且 `!= 0`，未填 0），落点恒 `NO_GO_REFUSE_DENOM`，missing pinpoint 与实际缺失集精确相等（如 000 → `[P1_classification, P2_main_counted, P3_reconciliation]`，101 → `[P2_main_counted]`），无多报、无漏报——落点唯一、缺失落点可定位。
- **明示 0 vs 缺失 None**：全降级 / verified 全非 main / 空集在齐备时记 `int 0`；同一行集缺任一前置即 `None`，两者不混。
- **对账不等式单独击穿**（PASS 明示在场）：`issued<attempts`、`attempts<denom(2)`、`attempts<0` 三例均 None + NO_GO，missing 精确 `[P3_reconciliation]`——PASS 标签不能覆盖不等式破裂。
- **伪明示**（明示位在场但数据不一致）：一行终类缺失、终类非法值 → P1 落点；verified 行 main_counted 缺失、main_counted 非布尔（整数 1，`type is bool` 精确判，防 bool/int 混淆）→ P2 落点；均 None + NO_GO。

checks：**13/13 PASS**（cases_32、recordable_only_all_present 4/32、missing_any_always_none 28/32、all_combo_expectations、explicit_zero_recordable、不等式击穿 3、伪明示 4、landing_unique_no_go）。

## 首日可记前置清单（验收口径）

首日记录 filled_verified 前逐项核，任一不过即记 None 并落 NO_GO_REFUSE_DENOM，不填 0、不以 0 代缺失：

1. ☐ P1：分类完整性明示在场，且每条 filled 行终类 ∈ {filled_verified, filled_downgraded}（逐行查，非法/缺失即不过）。
2. ☐ P2：main_counted 明示完整性在场，且每条 verified 行 main_counted 为布尔；denom 按 count(verified 且 main_counted) 计算。
3. ☐ P3：对账 PASS 明示在场，且 issued >= attempts >= denom >= 0 三段不等式逐段成立（PASS 标签与不等式须同时成立）。
4. 三项全过 → 记 denom（可为明示 0）；任一不过 → None + NO_GO_REFUSE_DENOM，并记录 missing pinpoint 供补数定位。

## 边界与未核实

- 本干跑只验判定逻辑与构造验收，未核实真实首日数据源是否能提供三前置明示位、issued/attempts 口径与真实 filled 行集——未核实，不编。
- 无行情、无回测、不下单、不动真钱；不推仓、不改 TODO（本地交付）。
- 正式过线 0；本项不涉及策略过线候选，无五线/分半判定。
