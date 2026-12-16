# 5678 armed 收紧补丁合入前验收：5673 收紧补丁对 5663 源的合入清单/回滚/与 5648 接线冲突核对（只验收不合入不武装不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 合入前验收项，无新样本。静态/回滚/冲突核查 checks=20/20（A 合入清单 10、B 回滚 4、C 5648 冲突 6）＋集成副本干跑 cases=9/9，合计 29/29；mock/模拟行计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 模拟当日 2026-12-17 09:32（Asia/Shanghai）；源只读：5673/5663/5648 各三文件＋5611 纸面账本 7 行、5630 滑点模板 5 行 EXAMPLE、5638 run.py，共 12 源 SHA 干跑前后全等；未真抓行情、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5648/5663/5673：主板、PIT isST、含退市；isST/amount 缺口本项未重查、状态未核实，纸面当日行仍 HOLD、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场，只验收合入：收紧后登记源路径仅字面 `armed=True` 解除安全闩，5648 打印 37 列行→dict→`append_0932(...,armed=True)` 接线与收紧兼容（D 组实测） |
| 成本 0.25%/0.5%/1% | n/a（合入前验收干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；5648 mock 行 slip 值非实测不判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（分支对照见下：原函数 5648 行 armed=1 ACCEPT vs 收紧版 REJECT，D05/D02；其余守卫两版同判） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5673 armed 收紧补丁合入前验收 29/29（核查 20/20＋集成干跑 9/9）：补丁对 5663 源锚点恰 1 处、diff 恰 1 行、签名/SOURCE_PATHS/其余 14 行 armed 文本不变、合入后 SHA 应为 `2b93824d…5c5` 与 5673 记录一致、反向 patch 精确回滚至 `63b1dc32…7b9e`、重复合入/误回滚均可由命中计数检出，与 5648 接线无冲突（目标文件 5638 vs 5663 不重叠、37 列头逐字一致、5648 无 armed/append_0932 调用、SNAP_RECORD_TYPE 与 armed 闩分离），5648 mock 行经收紧版仅字面 True 放行（5→6）、armed=1/省略/EXAMPLE 计 1/重复全 REJECT，merge_ready=True 但 arm_ready=False（正式滑点账本路径/strict/接口可达性/isST 缺口未定未核实），补丁未合入、未武装、12 源 SHA 全等，formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1217/5678_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；全部写入临时副本，真实源账本只以 armed=False/省略调用收紧版、从不传 True 或任一真值，不真抓、不下单）。

formal_pass=0（合入前验收干跑，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 合入清单（A 组 10/10，数字原样出自 output.txt CHECK 行）

补丁（仅内存/临时副本，未落源）：

```diff
-    if target.resolve() in SOURCE_PATHS and not armed:
+    if target.resolve() in SOURCE_PATHS and armed is not True:
```

1. **合入前快照**：5663 run.py SHA `63b1dc3220ab841b4323bb93f4240bef54128acb8a519a8424c19e0275937b9e`（A02）；锚点旧行恰 1 处、新行 0 处（A01），合入脚本必须断言旧行=1 否则中止。
2. **只改一行**：逐行 diff 恰 1 行、行数不变（A02）；补丁副本可编译、`append_0932` 签名（含 `armed=False` 默认）不变（A03）；其余 14 行含 armed 文本逐字不变（A04）；`SOURCE_PATHS = {PAPER_SRC.resolve(), SLIP_SRC.resolve()}` 登记不变、合入不新增登记（A05，正式滑点账本路径未登记，武装前另定）。
3. **合入后验收值**：SHA 应为 `2b93824dc70bc30364f00a14c426be377ccdddd5405c43bf32f0109f273d85c5`，与 5673 output 记录一致（A06）；落后复跑 5673 矩阵（24/24）＋本项 5678（29/29）。
4. **防重复合入**：已合入文本旧行 0/新行 1，二次替换为 no-op，合入脚本以旧行≠1 中止可检出（A07）。
5. **调用方审计**：5663 全文 `armed=` 取值仅 {True, False}，无真值非 True 调用方（A08，armed=True 仅设计注释/WIRING_DESIGN 文本）；5648 run.py/output 中 armed 与 append_0932 命中均为 0（A09）——收紧不会打断任何现有调用方，未来调用方必须显式传字面 `armed=True`，传 1/"True" 将 fail-closed REJECT，属预期行为。

## 回滚（B 组 4/4）

- 反向替换该一行即回滚：回滚后文本与原全等、SHA 回到 `63b1dc32…7b9e`（B01）；临时文件「合入→回滚」全周期 SHA 63b1…→2b93…→63b1… 精确（B03）。
- 误回滚守卫：未合入文本新行 0、反向替换 no-op，回滚脚本须断言新行=1 否则中止（B02）；回滚后旧行 1/新行 0，二次回滚可检出（B04）。
- 回滚不涉及账本数据：补丁只改安全闩判定，不改表头/行格式/守卫，已落账行无需迁移（沿 A03/A05）。

## 与 5648 接线冲突核对（C 组 6/6，无冲突）

- **目标文件不重叠**：5648 补丁落 5638 run.py（SHA `56e14a6b…cf82`，与 5648 output 记录一致），5673 补丁落 5663 run.py，两补丁可任意顺序合入、无先后依赖（A10/C04；两补丁当前均未合入源）。
- **行格式兼容**：5648 模板行 37 列头与 5630/5663 slip37 表头逐字一致（C01），行可解析为 dict、`entry_date=2026-12-17`、`EXAMPLE_NOT_MEASURED`、count=0（C02），正是 5663 设计的「5648 打印行→dict→append_0932」接线输入。
- **环境变量分离**：`SNAP_RECORD_TYPE` 只在 5648 侧（4 处），5663 收紧版 0 处（C03）；误设 EXAMPLE 只使真行计 0（fail-closed 方向），不绕 armed 闩；真抓时须未设（默认 MEASURED_0932），纪律归父级合入时核对。
- **既有汇总复核**：5648 output 7/7、5673 output 24/24＋patch_checks 4/4、5663 output 21/21 且 armed_ever=False（C04–C06），与各 report 一致、无漂移。

## 集成副本干跑（D 组 9/9，ACCEPT=3/REJECT=6）

- D01 收紧版＋5648 mock 行＋armed=True（登记源路径副本）ACCEPT 5→6、旧字节精确前缀；D06 paper9 armed=True ACCEPT 7→8。
- D02 armed=1、D03 armed 省略均 REJECT `source_write_not_armed`、副本 SHA 不变；D05 原函数同行 armed=1 ACCEPT 5→6——差值恰为收紧消除的真值放行，无其它漂移。
- D04 armed=True 但 EXAMPLE 行 count 改 1 REJECT `example_or_invalid_row_must_not_count_in_30leg`；D07 同行重复 armed=True REJECT `duplicate_leg_id_replay_forbidden`（6→6）——收紧不绕计数/重复守卫。
- D08/D09 真源（5630 模板/5611 账本）仅未武装调用收紧版，均 REJECT、源字节不变；真源从未以 True 或任一真值调用。
- **源未动**：12 源 SHA 干跑前后全等（5673/5663/5648 各三文件＋5611 账本 `119bcbc0…082e4c`＋5630 模板 `1a7b42bd…a453`＋5638 run.py `56e14a6b…cf82`），`patch_applied_to_source=False`。

## 判定与未核实边界

- **merge_ready=True**：补丁本身可合入（清单/回滚/冲突三项全过）；**arm_ready=False**：合入≠武装，`armed=True` 真写须父级另行批准，且下列 open 项未清前不得武装——正式滑点账本路径未定、`strict_one_per_date` 取值未定、SNAP_RECORD_TYPE 真抓纪律待核对、新浪单票 hq 接口可达性/字段序/09:32 耗时**未核实**（本项未真抓，沿 5638/5648/5663/5673）、isST/amount 缺口 HOLD 未重查未关闭、bid1_vol/ask1_vol/open_vol 本地不可得。
- 补丁合入时点与执行者：未定/未发生，归父级，未核实；本项只验收、不合入、不武装、不替父级定口径。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源文件、未联网抓行情、未下单。
