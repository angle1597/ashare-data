# 2319 2314测量工具链独立性判据：测量与时钟源共用工具链处置（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 10 例） |
| 区间 | N/A |
| 宇宙/ST/退市 | N/A |
| 入场/离场 | N/A（只判据，不改代码，不下单） |
| 成本（0/0.5%/1% 三列） | N/A / N/A / N/A |
| 终值中位/p10/p90 | N/A / N/A / N/A |
| 最大回撤 | N/A |
| 两段 | N/A |
| 逐年 | N/A |
| 按周 t | N/A |
| 对照组差值 t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 测量工具链与时钟源工具链共用关键组件/版本/校准源即视为同源、维持未落地NO_GO+STOP，仅独立性核实齐备、可复算、容差事前冻结且实测≤容差才启用，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed，判定顺序不可交换：

1. 独立性已核实且证据齐备：两侧关键组件清单、版本指纹、校准源、实测值、容差均非空，容差为正；任一未核实/缺失 → `UNVERIFIED_NOT_LANDED_NO_GO_STOP`（维持未落地）；
2. 不共用关键组件：测量侧与时钟源侧关键组件集合交集为空；有交集 → `SHARED_COMPONENT_SAME_SOURCE_NO_GO_STOP`；
3. 不共用版本：两侧版本指纹不同（指纹相同即同一版本谱系的关键组件，视为同源）；相同 → `SHARED_VERSION_SAME_SOURCE_NO_GO_STOP`；
4. 不共用校准源：两侧校准源不同（同一校准源使偏差同向锚定）；相同 → `SHARED_CALIBRATION_SAME_SOURCE_NO_GO_STOP`；
5. 可复算：第三方能用独立路径重算复现；不可复算 → `NOT_REPRODUCIBLE_NO_GO_STOP`；
6. 容差事前冻结：容差在实测前冻结，事后按实测反推为循环论证；未事前冻结 → `TOLERANCE_NOT_PREFROZEN_NO_GO_STOP`；
7. 数值达标：实测 ≤ 事前冻结容差（等于容差为通过边界）；超限 → `MEASURED_EXCEEDS_TOLERANCE_NO_GO_STOP`。

逻辑自洽要点：共用检查（2–4）先于容差数值检查（7）。共用工具链时测量误差与时钟源误差同源、可能互相抵消，实测再小也只是同源自洽、不是独立证据，故共用情形下实测远小于容差仍否决（合成用例 `shared_component_small_measured` 实测 0.01、容差 1.0 仍 NO_GO+STOP）。处置：共用或未核实一律维持未落地 NO_GO+STOP，不以数值达标豁免，不改代码、只判据；待换独立工具链（组件/版本/校准源全异）并核实后按上列顺序重判。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 10 例，逐例预期与判定见 output.txt：独立全齐与实测=容差边界 2 例启用；共用组件/共用版本/共用校准源/独立性未核实/实测缺失/不可复算/容差未事前冻结/实测超容差 8 例均 NO_GO+STOP。
- 合计：`CHECKS 10/10 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1214/2319_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 10/10 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实工具链独立性证据未核实，按未落地处理。
