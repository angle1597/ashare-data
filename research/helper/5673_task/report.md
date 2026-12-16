# 5673 09:32 写入口 armed 真值收紧实证：5668 风险项 C08（armed=1 亦放行）的收紧补丁副本干跑与回滚（仅 True 放行，只干跑不武装不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | armed 收紧实证项，无新样本。副本干跑 cases=24，passed=24/24（ACCEPT=8、REJECT=16；收紧版矩阵 M 组 11、原函数对照 O 组 5、True 不绕守卫 G 组 6、真源未武装 R 组 2）；补丁/回滚核查 patch_checks=4/4；mock/模拟行计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 模拟当日 2026-12-17 09:31–09:32（Asia/Shanghai）；源账本只读：5611 纸面账本 7 行、5630 滑点模板 5 行 EXAMPLE；未真抓行情、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5663/5668：主板、PIT isST、含退市；isST/amount 缺口本项未重查、状态未核实，纸面当日行仍 HOLD、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场，只验 armed 收紧：登记源路径仅字面 `armed=True` 解除安全闩，当日且 ≥09:32 等全部守卫仍生效（G 组实测） |
| 成本 0.25%/0.5%/1% | n/a（armed 收紧干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；副本 mock 值非实测不判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（分支对照见下：原函数 armed=1/1.0/"True"/[1] 全 ACCEPT vs 收紧版全 REJECT；收紧版仅字面 True ACCEPT） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5668 风险项 C08 收紧补丁副本干跑 24/24＋补丁回滚核查 4/4：将 5663 `append_0932()` 安全闩由 `not armed` 收紧为 `armed is not True` 后，登记源路径副本上仅字面 True 放行（paper 7→8、slip 5→6），1/1.0/"True"/[1]/False/0/None/省略共 8 值一律 REJECT `source_write_not_armed` 且字节不变，原函数对照同 4 个真值全 ACCEPT 复现风险，True 仍不绕过重复/回填/09:32 前/计数/表头守卫，文本 patch 恰改 1 行、反向 patch 后抽取段与 5663 全文 SHA 均与原全等可精确回滚，真源仅未武装调用、三源 SHA 干跑前后全等、补丁未落源，formal_pass=0 |

可复跑命令：`cd ~/workspace/5673_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；全部写入临时副本，真实源账本只以 armed=False/省略调用收紧版、从不传 True 或任一真值，不真抓、不下单）。

formal_pass=0（armed 收紧干跑，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 方法（测的是 5663 原函数＋一行收紧补丁副本，不是重写）

- 取源：PAT helper 拉 `research/helper/5668_task/` 与 `research/helper/5663_task/` 的 report.md/run.py/output.txt（均 status=200）；5663 run.py 本地与仓库版逐字一致（sha256 `63b1dc32…7b9e`）。
- run.py 用 AST 从 5663 run.py 原样抽取 `append_0932()` 与 `rows_of()` 源码 exec（抽取段 sha256：append_0932 `26f491f5…8b401`、rows_of `29356192…4ff1c`，output.txt EXTRACT 行，与 5668 记录一致）；仅把临时目录副本登记进 `SOURCE_PATHS` 模拟源账本路径。
- 收紧补丁（仅副本，不改任何源文件）：

```diff
-    if target.resolve() in SOURCE_PATHS and not armed:
+    if target.resolve() in SOURCE_PATHS and armed is not True:
```

## 补丁与回滚（数字原样出自 output.txt PATCH 行）

- 抽取段：旧行命中恰 1、新行命中 0；sha_before `26f491f5…8b401` → sha_patched `7ff7cf78…614d2` → 反向 patch 后 sha_after_reverse `26f491f5…8b401`，与原全等、`reverse_equals_original=True`。
- 5663 全文：旧行命中恰 1、新行命中 0；sha_before `63b1dc32…7b9e` → sha_patched `2b93824d…5c5` → 反向后 `63b1dc32…7b9e` 与原全等；逐行 diff 恰 1 行、行数不变。
- AST 核查：补丁段中 `armed is not True` 比较恰 1 处（IsNot + 常量 True），`ast_ok=True`；patch_checks=4/4。

## 干跑明细（数字原样出自 output.txt）

- **M 收紧版矩阵（11 例，ACCEPT=2/REJECT=9）**：paper9 登记源路径副本上 armed=True ACCEPT（7→8、旧字节精确前缀）；armed=1/1.0/"True"/[1]/False/0/None/省略共 8 值全部 REJECT `source_write_not_armed`、appended=0、副本 SHA 不变。slip37 抽查同口径：armed=1 REJECT（5→5 不变）、armed=True ACCEPT（5→6）。
- **O 原函数对照（5 例，全 ACCEPT）**：未打补丁的 5663 原函数在同类副本上 armed=True/1/1.0/"True"/[1] 全部 ACCEPT（均 7→8）——复现 5668 A16/C08「真值非 True 亦解除安全闩」风险，证明收紧补丁恰消除该 4 个真值放行、无其它行为漂移（True 两版同 ACCEPT，False/0/None/省略两版同 REJECT，沿 M 组与 5668 A01–A04）。
- **G True 不绕守卫（6 例，ACCEPT=1/REJECT=5）**：收紧版 armed=True 首写 ACCEPT 后，同日重复 REJECT `date_already_in_ledger_no_backfill_no_rewrite`（8→8）；回填 2026-12-07 REJECT `past_date_backfill_forbidden`；当日 09:31 REJECT `today_before_0932_not_due`；slip EXAMPLE 计 1 REJECT `example_or_invalid_row_must_not_count_in_30leg`；表头不符 REJECT `header_mismatch_fail_closed`——全部字节零改动，**收紧只改安全闩判定，不绕过任一守卫**。
- **R 真源未武装（2 例，全 REJECT）**：收紧版直指 5611 源账本 armed=False、5630 源模板 armed 省略，均 REJECT `source_write_not_armed`、源字节不变；真源从未以 True 或任一真值调用。
- **汇总**：`FUNNEL cases=24 passed=24/24 patched_matrix_cases=11 original_baseline_cases=5 true_guard_cases=6 real_source_cases=2 patch_checks=4 patch_checks_passed=4`；ACCEPT=8、REJECT=16，全部 REJECT 副本 SHA 不变、全部 ACCEPT 旧字节精确前缀且行数恰+1。
- **源未动**：三源 SHA 干跑前后全等——5611 账本 `119bcbc0…082e4c`（1201B、7 行）、5630 模板 `1a7b42bd…a453`（2624B、5 行 EXAMPLE）、5663 run.py `63b1dc32…7b9e`（补丁未落源，`patch_applied_to_source=False`）。

## 落地建议（归父级，本项未执行）

- 父级若采纳收紧：将上 diff 一行落入正式写入口源码（5663 run.py 或其正式接线版），落前快照 SHA、落后以本 run.py 矩阵复跑验收；回滚即反向替换该一行，SHA 应回到 `63b1dc32…7b9e`（5663 全文口径）。
- 收紧后调用方必须显式传字面 `armed=True`；传 1/"True" 等将 fail-closed REJECT，属预期行为，调用方不得以改传真值绕过。
- 5668 清单其余 open 项（正式滑点账本路径、strict 取值、5648 接线与接口可达性、isST 缺口）本项未触、状态未核实，仍归父级。

## 未核实与边界

- 补丁是否落正式源码、落入时点与执行者：未定/未发生，归父级，未核实；本项只干跑副本、不武装、不替父级定口径。
- 新浪单票 hq 接口可达性、响应字段序、09:32 耗时：**未核实**（本项未真抓，沿 5638/5648/5658/5663/5668）；干跑通过只证明 armed 判定与守卫力学，不证明真抓行能产生。
- isST/amount 缺口 HOLD、bid1_vol/ask1_vol/open_vol 本地不可得：沿既有记录，本项未重查、未关闭。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源文件、未联网抓行情、未下单。
