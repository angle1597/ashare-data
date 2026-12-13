# 2321 2316旧版本引用判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 8 例） |
| 区间 | N/A |
| 宇宙/ST/退市 | N/A |
| 入场/离场 | N/A（只判据，不下单） |
| 成本（0/0.5%/1% 三列） | N/A / N/A / N/A |
| 终值中位/p10/p90 | N/A / N/A / N/A |
| 最大回撤 | N/A |
| 两段 | N/A |
| 逐年 | N/A |
| 按周 t | N/A |
| 对照组差值 t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 重冻结后启用须全部引用为新版本且版本递增、旧版作废留痕、覆盖重跑完整，任一引用旧版或版本未核实维持 fail-closed，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 全部引用均为重冻结后的新版本（任一引用旧版/非新版即 `OLD_VERSION_REF_FAIL_CLOSED`，不按多数/比例放行）；
2. 新版本严格递增于旧版本（`new_ver > old_ver`，否则 `VERSION_NOT_INCREASED_FAIL_CLOSED`）；
3. 旧版作废留痕（作废记录可查，否则 `OLD_VOID_TRACE_MISSING_FAIL_CLOSED`）；
4. 覆盖重跑完整（旧版结果全部被新版重跑覆盖，否则 `RERUN_INCOMPLETE_FAIL_CLOSED`）；
5. 版本已核实且引用清单非空（未核实/空清单/含未知版本一律 `VERSION_UNVERIFIED_FAIL_CLOSED`，不推定为新版）。

重冻结后仍引用旧版本的清单整体不采信，须逐项换引新版并重跑覆盖后重新判定，不做局部豁免。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 8 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 8/8 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1214/2321_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 8/8 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
