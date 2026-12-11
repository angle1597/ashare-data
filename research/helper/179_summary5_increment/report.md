# 179 SUMMARY_5增量预览：175预备稿补171–175打勾结论增量，不覆盖原稿，差异标出。

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（非回测） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | SUMMARY_5增量预览已备，171–175打勾5/5、1–175打勾163/未打勾12，原稿未覆盖，正式过线无 |

可复跑命令：`python3 research/helper/179_summary5_increment/check.py research/HELPER_TODO.md research/helper/SUMMARY_5.md`（输出存同目录 output.txt；本轮快照为TODO续写至180、171–175已打勾、176–180未打勾）

## 方法
用 PAT helper `get-file angle1597 ashare-data research/HELPER_TODO.md` 与 `get-file angle1597 ashare-data research/helper/SUMMARY_5.md` 拉取原文，只核计数/打勾结论/原稿差异，不跑回测、不改 HELPER_TODO.md 与 SUMMARY_5.md 原稿，缺失标未核实。增量稿为同目录 `SUMMARY_5_increment.md`，差异以【增量】【差异】【无差异】标出。

## 结果（源于 output.txt）
```
range_166_170_total=5 checked=5 unchecked=0 unchecked_ids=[]
range_171_175_total=5 checked=5 unchecked=0 unchecked_ids=[]
range_166_175_total=10 checked=10 unchecked=0 unchecked_ids=[]
range_1_170_total=170 checked=158 unchecked=12 unchecked_ids=[3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]
range_1_175_total=175 checked=163 unchecked=12 unchecked_ids=[3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]
summary5_title_166_170=yes
summary5_claim_1_170=yes
summary5_missing_171_175=[171, 172, 173, 174, 175]
increment_lines=5
item_171_checked=yes
item_172_checked=yes
item_173_checked=yes
item_174_checked=yes
item_175_checked=yes
formal_passing=none backtest_run=no
```

## 差异
- 覆盖区间：原稿166–170 → 增量预览166–175【增量+171–175五条打勾结论原文】。
- 全局计数：1–170 checked=158 unchecked=12 → 1–175 checked=163 unchecked=12【差异：total+5、checked+5、unchecked不变】。
- 未打勾12项清单、正式过线无、下一步：与原稿一致【无差异】。
- 原稿 `research/helper/SUMMARY_5.md` 未覆盖、未修改；本项只新增 `research/helper/179_summary5_increment/`。

## 结论
SUMMARY_5增量预览已备，171–175打勾5/5、1–175打勾163/未打勾12，原稿未覆盖，正式过线无。
