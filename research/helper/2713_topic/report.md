# 2713 观察名单ST名称过滤试接：占位版4→1（3只ST漏检全剔）、沿用版1→1，名称集140与公告重构集141差集仅缺席sz002717、未解释0/0，不出正式信号、正式过线0

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 快照5222行→主板3193；观察名单占位版4只、沿用版1只（承2708）；union_syms_1207_1214=3193、baseline_ST_le20261208=140；试验数=1个试接配置，回测0、参数0 |
| 区间 | 快照2026-12-14单日（2697落盘本地副本）；面板基线≤2026-12-08最后已知isST，公告事件sh603778自2026-12-09入集（承2696） |
| 宇宙与 ST/退市口径 | 主板前缀600/601/603/605/000/001/002/003共3193只；名称ST判定=简称含「ST」（含*ST）；公告重构集=基线140+sh603778=141；未按当前名称删史，名称集只作观察层过滤与对账锚，名称ST语义等价isST全史未核实 |
| 入场与离场时点 | N/A（观察层试接，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | N/A（非回测） |
| 终值中位 p10 p90 | N/A（非回测） |
| 最大回撤 | N/A（非回测） |
| 两段（2021–23／2024–26） | N/A；分段对照：全主板 rows=3193 → name_ST_filtered_out=140 → retained_after_name_ST=3053 → active_retained=3052（active_total=3191） |
| 逐年 | N/A（非回测） |
| 按周等权 t 值 | N/A（非回测） |
| 对照组及差值 t 值 | N/A；漏斗对照：占位版 watchlist=4 → in_snapshot=4 → after_name_ST_filter=1 → active=1 → retained_observation_only=1，name_ST_dropped=['sh603378','sz002743','sz002816']；沿用版 1→1→1→1→1，dropped=[]；对账 name_ST=140、recon_ST=141、intersection=140、name_only=[]、recon_only=['sz002717']、unexplained_diff_after_absent=0/0 |
| 滚动样本外 | 未核实（单日快照，未做多日滚动） |
| 结论一句 | 名称集ST过滤已接进观察名单判定本地副本（名称含ST先于amount/turnover判定剔除），占位版4→1恰剔除2708所记3只ST漏检（sh603378 *ST亚士、sz002743 ST富煌、sz002816 *ST和科，三只均in_recon_ST=True）、沿用版1→1保留sz001234，且快照名称ST集140与2696公告重构集141交集140、差集仅缺席停牌sz002717（不在快照）、未解释差集0/0，但名称↔isST等价性仅本窗验证、历史逐日名称集不可得、fail-closed不解除，统一标OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL，不出正式信号，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py`（同目录；只读本地2697快照与data-3y面板，不联网、不改面板、不改正式管线，输出存output.txt）

## 接线方式（本地副本，run.py）

- `judge(symbol)` 顺序：不在快照→DROP_NOT_IN_SNAPSHOT；**名称含ST→DROP_NAME_ST（本项新增，先于字段判定）**；volume/amount/trade任一≤0→DROP_ZERO_OR_MISSING；amount界校验（0.1%容差，承2708）不过→DROP_AMOUNT_BOUND_VIOL；turnover隐含股本对面板6日中位absdev>1%或无基线→FLAGGED；其余→RETAINED_OBSERVATION_ONLY。
- 公告重构集在本地复算：面板union（2026-12-07..14有行，3193只）内≤2026-12-08最后已知isST=1共140只，加2696唯一成员变更sh603778（2026-12-09实施其他风险警示）=141，与2696逐日重构数141一致；未限制union时基线含已退市旧股162只，属口径错误已在代码中以union限定并打印union计数。
- 名单来源写死于run.py并注明出处：2708占位版=[sh603378,sz001234,sz002743,sz002816]、沿用版=[sz001234]、正式=[]。

## 漏斗与对账（output.txt原样）

- 全主板：rows=3193 → name_ST_filtered_out=140 → retained_after_name_ST=3053 → active_retained=3052（active_total=3191；非ST中1只零量缺席活跃集）。
- 占位版：watchlist=4 → in_snapshot=4 → after_name_ST_filter=1 → active=1 → retained_observation_only=1；剔除sh603378 *ST亚士、sz002743 ST富煌、sz002816 *ST和科（均in_recon_ST=True），保留sz001234 泰慕士。
- 沿用版：1→1→1→1→1，保留sz001234。
- 对账：name_ST_in_snapshot_mainboard=140、recon_ST_20261214=141、intersection=140、name_only=[]、recon_only=['sz002717']（in_snapshot=False，承2696为12-14无面板行/停牌缺席）、unexplained_diff_after_absent=0/0。注：sz002305 *ST南置在快照内但零量（停牌），名称过滤可剔、活跃判定亦剔，双重覆盖。

## 未核实（明示）

- 名称ST↔isST语义等价性仅2026-12-14本窗对账成立；退市整理期「退市XX」简称不含ST、其isST取值未核实（承2696第3项），名称过滤对该类可能漏检。
- 历史逐日名称集不可得（承2696第2项）：本过滤只能用于当前日观察名单，不能回填历史isST、不能用于历史回测宇宙过滤（幸存者偏差）。
- 公告枚举覆盖完整性、baostock恢复后交叉核对未做（承2696第7项）；fail-closed不解除、正式名单仍=[]。
- 单日快照：多日名称集稳定性、简称变更生效日与快照名称更新时滞未核实。

## 边界

- 只新增research/helper/2713_topic/（report.md+run.py+output.txt），不改HELPER_TODO.md与已有文件，快照/面板大文件只本地不推仓。
- 只读本地文件，不联网、无403/429问题；不出正式信号（formal_signal_issued=0）。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
