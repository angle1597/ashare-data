# 172 SUMMARY_4与DAILY_20261212计数一致性核对：两稿计数与当前TODO复算对账，差异标出不改原稿。

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | SUMMARY_4与DAILY_20261212同为1–165打勾153/未打勾12彼此一致，现均落后于TODO 1–170打勾158/未打勾12，正式过线无 |

可复跑命令：`python3 research/helper/172_summary_daily_check/run.py research/HELPER_TODO.md`（输出存同目录 output.txt；本轮快照为续写171–175前TODO，1–170）

## 方法
用 PAT helper `get-file angle1597 ashare-data <path>` 拉取最新 HELPER_TODO.md 及相关文件，只核存在性/计数/原文一致性，不跑新回测、不跑新参数挖掘、不重试数据卡点，缺失标未核实。

## 结果（源于 output.txt）
```
todo total=170 checked=158 unchecked=12 unchecked_ids=[3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]
summary4_mentions_165_153_12=True
daily_mentions_165_153_12=True
both_at_1_165=True lag_vs_todo=5_items
formal_passing=none backtest_run=no
```

## 结论
SUMMARY_4与DAILY_20261212同为1–165打勾153/未打勾12彼此一致，现均落后于TODO 1–170打勾158/未打勾12，正式过线无。
