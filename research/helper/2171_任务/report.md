# 2171 判停分母单计审计：2166主判6/3与2167降级0两账分母逐行溯源＋×4污染负测试

| P2固定表 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 真实纸面样本0；2166/2167各8构造事件逐行溯源、checks 10。trials=0（不扫阈值、不换分半、不改判别线） |
| 区间 | 构造2026-12-14单日两账；真实落点未核实，只审计不真抓取不下单 |
| 宇宙与ST/退市口径 | 不适用+原因：不选股不回测 |
| 入场与离场时点 | 不适用+原因：不改任何腿规则 |
| 成本0.25%/0.5%/1%三列 | 不适用/不适用/不适用+原因：不算收益 |
| 终值中位p10p90 | 不适用+原因：无收益样本 |
| 最大回撤 | 不适用+原因：同上 |
| 两段2021-23/2024-26 | 不适用+原因：无新回测；292分半门槛不变 |
| 逐年 | 不适用+原因：同上 |
| 按周等权t | 不适用+原因：不判收益显著性 |
| 对照组及差值t | 不适用+原因：对照为2166/2167原账计数复现，非收益对照 |
| 滚动样本外 | 不适用+原因：构造审计非样本外；真OOS未核实 |
| 结论一句 | 分母口径不唯一：2166的6/3是issued/attempts单计、2167的0是filled_verified主判计数，裸称「判停/主判分母」同名三物，须限定名分开报；×4污染2166可捕获、2167因0×4=0被掩盖只靠行数/R2兜底，checks 10/10，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2171 && python3 run.py > output.txt 2>&1`（纯本地，不联网；`SUMMARY checks=10 pass=10 fail=0`）

## 溯源（PAT 2026-12-14 status200）
- 2166 report sha1a2c063/output 7be84b0/run 08659e0；2167 report a31c132/output e815b81/run 7feb0a3。
- 2166逐行（output.txt TRACE2166）：issued计precheck_fail3（62-F2、FORMAL-F2/F6）+attempts3（62-F3c、W4-F3a filled、W4-F5 unfilled）=6，attempts=3；62-G0 not_issued、PANIC-F0a zero_day两行+0。逐账小计(2,1)/(2,2)/(2,0)/(0,0)，每signal只在其主判账计一次，×4错值24/12。逐腿cum issued[2,2,2,0]是里程碑层级，与总分母6不同层，混报即错。
- 2167逐行（TRACE2167）：main_denom只计filled_verified且main_counted，8行全+0（filled_downgraded2排除、main_counted全False、record_only8）=0。同批8行按2166式issued/attempts口径恰为6/3——同分区、异分母，证明两账「分母」非同一量。2166行按2167式filled计数为2（verified未单列，未核实），亦≠6/3。

## ×4污染负测试（5场景全捕获）
- 2166上报×4值24/12→R4拒；2166每行复制四账→分母污染成24/12，R2重复+R4行数32≠8+分母三重捕获。
- 2167每行复制四账→main_denom仍0（0×4=0掩盖污染），分母检查本身失明，仅R2/R4行数捕获——降级零分母期不得只看分母值验收。
- 把issued×4=24报作main_denom→拒；降级filled标main_counted→D2点名两行捕获。

## 裁定与局限
- 口径不唯一，今后分开报限定名：`denom_issued`/`denom_attempts`（2166式）与`denom_main_filled_verified`（2167式），裸称判停/主判分母禁用；逐腿cum与总分母分层报。
- 只审计构造演练账：真实信号、primary_ledger配置、2166 filled的verified单列、2167逐腿真实分配均未核实。正式过线0，292分半门槛不变，不报过线候选。
