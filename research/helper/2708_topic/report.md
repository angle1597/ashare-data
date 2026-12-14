# 2708 快照观察层字段试接：2703两字段接观察名单判定本地副本，12-14观察名单漏斗占位4→4、沿用1→1全保留（仅观察层），不出正式信号、正式过线0

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 快照5222行→主板3193→活跃3191；观察名单占位版4只、沿用版1只（2700承2682的2026-12-14行）；面板turnover基线3193只（2026-12-01~12-08共6日中位隐含流通股本）；试验数=1个试接配置，回测0、参数0 |
| 区间 | 快照2026-12-14单日（2697落盘，本地`~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz`，不推仓）；面板amount/turnover已知段止2026-12-08（本地data-3y面板），两源无同日重叠 |
| 宇宙与 ST/退市口径 | 主板前缀600/601/603/605/000/001/002/003共3193只；本项只接amount/turnover两字段判定，**不做ST判定**——占位版4只中3只快照名称带ST（sh603378 *ST亚士、sz002743 ST富煌、sz002816 *ST和科，承2700「漏检3只」），字段判定保留≠名单合格，名称ST语义等价isST未核实 |
| 入场与离场时点 | 不适用（观察层试接，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；分段对照：全主板活跃3191只amount严格界外5、0.1%容差界外0（界外率0.000%≤0.5%当日可用）、turnover隐含股本比0.1%内3153/3191（98.81%）、>1%离群标旗16只、中位比1.000000，与2703四数逐一复现 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；漏斗对照：占位版 watchlist=4→in_snapshot=4→active=4→amount_tol_ok=4→turnover_flagged_gt1pct=0→retained_observation_only=4；沿用版 1→1→1→1→标旗0→保留1 |
| 滚动样本外 | 未核实（单日快照，本项未做多日滚动） |
| 结论一句 | 2703两字段已接进观察名单判定本地副本（amount逐只界校验0.1%容差+当日界外率门、turnover对面板6日中位隐含股本absdev>1%标旗剔除、无基线亦标旗不静默使用），全主板四数与2703逐一复现（严格界外5/容差界外0/0.1%内98.81%/>1%标旗16）证明接线口径一致，12-14观察名单占位4只与沿用1只字段判定全保留（amount严格界内4/4、turnover absdev≤0.0008%），但保留仅指两字段无异常、名单本身含3只ST漏检且正式名单=[]、isST覆盖0%未解，统一标OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL，不出正式信号、不解锁fail-closed、与baostock同日等价性未核实，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py`（同目录；只读本地2697快照与data-3y面板，不联网、不改面板、不改正式管线）

## 接线方式（本地副本，run.py）

- `judge(symbol)` 本地副本判定：不在快照→DROP_NOT_IN_SNAPSHOT；volume/amount/trade任一≤0→DROP_ZERO_OR_MISSING；amount界校验 low×volume×(1-0.1%)≤amount≤high×volume×(1+0.1%) 不过→DROP_AMOUNT_BOUND_VIOL；turnover隐含流通股本=volume/(turnoverratio/100) 对面板2026-12-01~12-08共6日中位隐含股本 absdev>1%→FLAGGED_TURNOVER_OUTLIER_EXCLUDED_FROM_OBSERVATION（无面板基线或turnover为0同样标旗，不静默使用）；其余→RETAINED_OBSERVATION_ONLY。
- 当日门（承2703观察层使用条件）：全主板活跃集amount容差界外率>0.5%则当日amount标不可用；本日0.000%，amount_day_usable=True。
- 名单定义来源写死于run.py并注明出处：2700_topic报告（承2682）2026-12-14行，占位版=[sh603378,sz001234,sz002743,sz002816]、沿用版=[sz001234]、正式=[]；快照与面板均为本地文件、来源路径写明于run.py docstring，未编名单、未取仓库外数据。
- 只接本地副本：不改正式管线、不接cron、不回填面板；正式管线移植状态未核实（承2700 C5）。

## 漏斗（output.txt原样）

- 全主板：snapshot_rows=5222 mainboard_rows=3193 snapshot_dates=['2026-12-14']，活跃3191；amount strict_viol=5 tol0.1pct_viol=0 tol_viol_rate_pct=0.000 amount_day_usable=True；turnover ratio_n=3191 within0.1pct=3153（98.81%）flag_gt1pct=16 median_ratio=1.000000——与2703四数逐一相同，接线未改口径。
- 占位版：watchlist=4 → in_snapshot=4 → active=4 → amount_tol_ok=4 → turnover_flagged_gt1pct=0 → retained_observation_only=4。
  - sh603378 *ST亚士 trade=3.340 vwap=3.394644 vwap/trade=1.016360 amount严格界内、turnoverratio=1.23001、股本比1.000008（absdev 0.0008%）→RETAINED_OBSERVATION_ONLY
  - sz001234 泰慕士 trade=20.500 vwap=20.530592 vwap/trade=1.001492 amount严格界内、turnoverratio=2.09034、股本比1.000001（0.0001%）→RETAINED_OBSERVATION_ONLY
  - sz002743 ST富煌 trade=3.890 vwap=3.809755 vwap/trade=0.979371 amount严格界内、turnoverratio=3.16845、股本比1.000007（0.0007%）→RETAINED_OBSERVATION_ONLY
  - sz002816 *ST和科 trade=15.260 vwap=15.144366 vwap/trade=0.992422 amount严格界内、turnoverratio=1.47840、股本比1.000000（0.0000%）→RETAINED_OBSERVATION_ONLY
- 沿用版：watchlist=1 → in_snapshot=1 → active=1 → amount_tol_ok=1 → turnover_flagged_gt1pct=0 → retained_observation_only=1（sz001234，同上）。

## 保留≠合格（明示）

- 两字段判定只回答「amount/turnover数值有无异常」，不回答名单资格：占位版3只ST漏检（承2700）字段全保留恰说明amount/turnover接线**不能替代isST覆盖门**，mask日isST覆盖0/3191、正式名单=[]、fail-closed HALT状态不变（承2700）。
- 保留名单统一标OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL，只作对账，不得升级为信号、不得据此下单/记纸面收益。

## 未核实（明示）

- 与baostock amount/turn同日逐值等价性未核实（面板止2026-12-08、快照2026-12-14无重叠日，承2703）。
- 单日快照：多日连续下界外率/离群率稳定性、标旗16只成因未核实。
- 正式管线整日门+本判定移植状态未核实；本项仅本地副本试接。
- 名称ST与isST等价性未核实（观察层）。

## 边界

- 只做2703两字段接观察名单判定本地副本+12-14名单漏斗；只新增research/helper/2708_topic/（report.md+run.py+output.txt），不改HELPER_TODO.md与已有文件，快照/面板大文件只本地不推仓。
- 只读本地文件，不联网、无403/429问题；不出正式信号（formal_signal_issued=0）。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
