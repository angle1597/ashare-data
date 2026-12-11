# 171 00_index增量核查七：166–170目录存在性与索引过期量核对，缺失标未核实不猜。

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 166–170五目录report全存在5/5，00_index覆盖0/5与其设计一致，总数行131仍过期、确切总量未核实，无过线候选 |

可复跑命令：`python3 research/helper/171_index_increment7/run.py research/HELPER_TODO.md`（输出存同目录 output.txt；本轮快照为续写171–175前TODO，1–170）

## 方法
用 PAT helper `get-file angle1597 ashare-data <path>` 拉取最新 HELPER_TODO.md 及相关文件，只核存在性/计数/原文一致性，不跑新回测、不跑新参数挖掘、不重试数据卡点，缺失标未核实。

## 结果（源于 output.txt）
```
research/helper/166_index_increment6/report.md status=200 chars=1723 sha12=e1eef8a98c4a
research/helper/167_summary4_final/report.md status=200 chars=8946 sha12=981f49dc513f
research/helper/168_daily_20261212_update/report.md status=200 chars=1476 sha12=6d67f6da568e
research/helper/169_trigger_calendar3/report.md status=200 chars=4118 sha12=18c775843a4c
research/helper/170_dryrun_eve_check/report.md status=200 chars=3585 sha12=b8dce58bc768
00_index chars=2188 mentions_166_170=1 total_line_131=True
formal_passing=none backtest_run=no
```

## 结论
166–170五目录report全存在5/5，00_index覆盖0/5与其设计一致，总数行131仍过期、确切总量未核实，无过线候选。
