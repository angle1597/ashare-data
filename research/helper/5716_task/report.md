# 5716 632修复模板采纳前验收实证：5711修复副本对5701原模板差异/回滚/采纳条件机检17/17，只验收不dispatch不回填

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 验收项，不新增回测样本。差异12项（F01–F12：add_row1/add_field6/modify5）；机检17/17、负对照12/12单项回退（output.txt）；纸面0/30，独立周n/a |
| 区间 | 沿5701/5711：回填窗2026-12-01~07，线上基准16,389行口径（5671时点值），核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；PIT isST/amount缺口未解，fail-closed |
| 入场与离场时点 | n/a（只验收，未dispatch、未回填） |
| 成本 0.25%/0.5%/1% | n/a（验收项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面HOLD 0/30不变 |
| 结论一句 | 差异12项逐项可核、应用后达5711期望态（P01–P12/trace13/覆盖54全evidence/子字段59/缺口0）、逆序回滚副本与原模板hash全等且往返可逆；但5711三文件本地不存在（仅报告级核对、字节级未核实）且未核实项未清零，采纳替换=NO-GO、空白全pending下dispatch=NO-GO，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5716_task && python3 run.py > output.txt`（exit=0，不联网）。

## 来源（实读）
- `5711_report.md`（同目录，F01–F12逐条处置/覆盖54/子字段59/trace13）；`~/workspace/5701_task/report.md`（P01–P11、trace7字段、16/16）。`~/workspace/5711_task/`本地不存在（ls确认），修复副本字节级内容未核实——本验收为报告级差异核对+抽象状态机副本验证，不冒充字节级验收。

## 差异清单（output.txt DIFF行逐项打印）
- F01 add_row P06/P12：孤儿E03/E12→P06改引E03+E04、新增P12承接E12。F02 add_field P03/P11：孤儿行保留+source_ref。F03 add_field P01：补逐日/双源/schema10列/三类hash。F04 modify P01/P09/P11：ann_202611核查、删「RB恢复11月」。F05 modify P06/P07：阈值内嵌（12-06/12-07、双源差<2%）。F06 modify P09：空=0限定notice_date列。F07 add_field trace 7→13（approver/approval_ref/reverify四字段）。F08 add_field P02：北京19:00窗分钟数。F09 modify P08：键[art_code,code]+总行数判定。F10 modify P05：P01重算基准优先于字面16389。F11 add_field P09：严于E07明示+strictness_ack。F12 add_field 全行：actual_subfields共59个。

## 回滚可逆性（副本验证）
- 正向：原模板抽象态逐项应用12差异==5711期望态（C07）。逆序回滚全部12项→与原模板canonical JSON sha256全等（C08，3102a8aa…）、缺口F01–F12全恢复（C09，非假回滚）；回滚后再应用==修复态hash全等（C10，往返可逆）。
- 负对照12/12：单项回退任一差异，对应缺口单独检出且dispatch仍NO-GO（C14）；retry_allowed=True被拒（C15）、伪造verdict=pass不改变采纳闸（C16）、16643残留注入可检出（C17）。

## 采纳条件 go/no-go（output.txt ADOPT_COND）
- GO：A1差异12/12可核、A2回滚可逆、A3空白副本全pending、A4 retry=False且无16643残留。
- NO-GO：A5 5711三文件本地落地可字节复跑（5711_task不存在）、A6未核实清零（5691原文/12-06「0~数行」上限/19:00窗长/线上当前行数，沿5711明示未核实）。
- 判定：**采纳替换5701模板=NO-GO（条件GO路径：5711三文件落地后以字节级差异重跑本验收+A6逐项清零或显式接受）**；**dispatch=NO-GO**（修复副本全pending，采纳模板≠dispatch，C12/C13）。

## 未核实与边界
- **未核实**：5711修复副本字节级内容（本地无5711_task，以5711报告为准）；5691原文、12-06上限、19:00窗长、线上当前行数/逐日表（未联网）。
- 只写5716_task三文件；只验收，未dispatch、未回填、未推仓库、未改HELPER_TODO/DAILY、未动真钱/未下单。

formal_pass=0（验收项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30）。
