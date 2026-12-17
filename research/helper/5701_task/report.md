# 5701 632 pending执行时核对表模板实证：P01–P11逐项核对表＋回滚留痕模板副本干跑16/16，只模板不dispatch

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 模板干跑项，不新增回测样本。核对表11行（P01–P11）、模板校验16项全过（output.txt）；纸面0/30，独立周n/a |
| 区间 | 沿5696顺序：回填窗2026-12-01~07，线上基准16,389行口径，核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；PIT isST/amount缺口未解，fail-closed |
| 入场与离场时点 | n/a（只模板，未dispatch、未回填） |
| 成本 0.25%/0.5%/1% | n/a（模板项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面HOLD 0/30不变 |
| 结论一句 | 5696顺序下P01–P11执行时逐项核对表（每行证据要求/过线判据/回滚触发＋verdict/actual/evidence_ref/checked_at/checker五执行字段）与回滚留痕模板（7字段、retry_allowed=False）副本干跑16/16：空白模板全pending⇒dispatch NO-GO，合成填充仅在模拟内开闸，乱序pass/无证据pass/fail无留痕/retry=True四类非法副本全被拒；只模板，未dispatch未回填，formal_pass=0 |

可复跑：`cd ~/workspace/5701_task && python3 run.py > output.txt`（exit=0）。

## 模板结构（output.txt 尾部逐行打印）
- 逐项核对表11行：顺序/依赖/触发逐字沿5696 P01–P11（pre P01–P03、post P04–P10、rollback P11 deps=P05+P08+P10）；每行新增`evidence_required`（执行时须留的证据）与`pass_criterion`（判过标准），执行字段`verdict/actual_value/evidence_ref/checked_at/checker`空白待填，verdict枚举pending/pass/fail/blocked。
- 回滚触发留痕模板7字段：`triggered_by/triggered_at/trigger_reason/action_taken/snapshot_ref/reverify_result/retry_allowed`，retry_allowed默认False（5666 RB原因未明禁重试）。
- 基准口径：P01/P08条目与P05判据均用线上16,389，无旧16,643判据残留；E10行数闸P05先于P06–P10全部验收。

## 副本干跑结果（C01–C16，16/16）
- 空白模板：11/11 pending、执行字段全空、结构校验零错误；派生闸dispatch=False/acceptance=False/rollback=False（pending>0⇒NO-GO，沿5696）。
- 合成副本（SYNTHETIC标记，非执行证据）：P01–P03填pass⇒仅模拟内dispatch闸开、验收仍NO；P05填fail＋P06–P10 blocked＋留痕填满⇒rollback_needed=True、验收NO、校验通过。
- 非法副本全拒：P06越过P05乱序pass、无actual/evidence/时间/核查人pass、fail但留痕6字段空、retry_allowed=True——四类均被校验器报error，模板不会把缺证据/乱序/无留痕误记为过。
- 模板不解除632 HOLD（E12 raw验收不解除HOLD，纸面0/30不变）。

## 未核实与边界
- **未核实**：P01–P11逐字表述继承5696重构（5691原子项原文未核实，5696已明说）；若原表有出入，须以原表重跑本模板校验。evidence_required/pass_criterion系本项按E01–E12结论拟的模板字段，未经执行时实证。
- 合成干跑填充不是执行证据；线上资产当前状态、执行窗并发、回填实际产出：未核实（本项不联网）。
- 只写5701_task；只模板，未dispatch、未回填、未推仓库、未改HELPER_TODO/DAILY、未动真钱/未下单。

formal_pass=0（模板项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30）。
