# 4147 竞价快照成本实测续：9:25快照填充率与滑点分布

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实9:25行数0／候选文件4 | 本地既有文件（2021-01-04至2026-12-14） | 主板参照3191行（15:36快照rows_main_board）；ST/退市口径未核实 | 9:25集合竞价（无真实快照） | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | 本地无真实9:25主板快照，填充率0.0000，滑点分布未核实，formal_pass=0 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4147_topic/run.py`（只读本地文件、不联网；数字见同目录 output.txt）

- 漏斗（output.txt）：candidates=4，real_0925_files=0，real_0925_rows=0，universe_ref_rows_main_board=3191，fill_rate=0.0000。
- 2026-12-14 快照 snapshot_time=15:36:00、rows_main_board=3191、rows_before_filter=3193，是15:36快照不是9:25竞价量，不得冒用；unverified=['auction_unmatched_volume', 'turnover_at_0930']。
- 2026-12-11 快照 snapshot_time=13:29:15、test_mode=True、rows_main_board=3191，同样非9:25。
- cold_auction_2026-12-09：n_rows=2、n_real_0925=0、n_proxy_gap=2，开盘价代理不是9:25竞价。
- sample_hf_auction_600519.csv：rows=30、codes=['600519']、2021-01-04至2021-02-19，单股历史样本、无 snapshot_time，不计入主板9:25快照填充。
- 滑点：slippage_n=0，median/p10/p90 均未核实；无真实9:25成交/未匹配量前不估成本、不下单。
- 下一步：等真实09:25（或09:30前）主板快照落盘后再测填充率与滑点；此前 W4 类竞价信号继续纸面/观察。

formal_pass=0
