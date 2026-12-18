# 6535_task aucseries代理口径96项首算

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 末快照3179只/1日（开盘快照132363行） | 2026-12-17（资产仅此1日） | aucseries_202612全3190只，覆盖3179只缺11只；无isST字段，ST/退市口径未核实 | 末快照≤09:25:00（众数09:24:57） | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 96项积累1/20差19日，填充代理首算只报分布不改成本假设 |

可复跑命令: `python research/helper/6535_task/run.py`（需 pandas+pyarrow；同目录无 parquet 时自动从 Release tag `auction` 下载 aucseries_202612.parquet；本次本地副本1,190,430B与Release资产大小一致、资产更新2026-12-17T15:24:11Z，2026-12-18实查）

## 判定：积累1/20，距满20差19日

机制：09:25竞价填充与滑点决定W4/冷门成本假设；96项须12-14起真实快照满20个交易日才一次性判。按6530预注册口径首算：

- 积累天数：Release资产 `aucseries_202612.parquet` 仅含2026-12-17一个交易日（222,333行、3190只），即已积累1/20、差19日。12-14/15/16快照不在本资产内、是否另存未核实，不计入、不冒用15:36快照（6501）。资产若逐日覆盖只留最新日，积累将永远停在1日——此为采集链路风险，须后续核实资产是追加还是覆盖，未核实前96项判定不可排期。
- 漏斗：总222,333行 → 截断time>09:25:00的89,970行（收盘竞价）→ 开盘快照132,363行 → 末快照3179只（覆盖3179/3190，缺11只记缺失不填0）。
- 填充代理分布（末快照，原始值不修正）：matched_vol中位253手（p25=79.5，p75=875，=0占0.47%）；unmatched_vol中位59手（p25=14，p75=226.5，=0占3.46%）；绝对失衡 unmatched/(matched+unmatched) 中位0.1920（p75=0.4286，p90=0.6980）；unmatched/matched中位0.2376；matched金额（price×vol×100）中位215,340元。matched为正式量下界（6525中位89.3%）、unmatched为快照值非最终值，分布只作代理基线。
- unmatched_dir原始符号-1占44.26%/+1占55.74%，符号语义未核实，不命名买卖方向。
- 只报计数与分布，不改成本假设、不跑收益；formal_pass=0。

## output.txt

```
local=aucseries_202612.parquet bytes=1190430
rows=222333 cols=date,code,time,price,matched_vol,unmatched_vol,unmatched_dir
dates=2026-12-17 n_days=1
accumulated_days=1/20 short_of_20=19
note_96=12-14起真实快照满20日才判; 本资产仅含上述日期, 此前交易日快照是否另存未核实, 不计入
funnel_total=222333 dropped_time_gt_092500=89970 kept_open=132363
last_snapshot_pairs=3179 codes=3179
coverage codes_total=3190 codes_with_open_snapshot=3179 missing=11 (missing=missing_not_zero)
last_time_mode=09:24:57 last_time_max=09:25:00
matched_vol_lots p10=26.0000 p25=79.5000 p50=253.0000 p75=875.0000 p90=3147.0000 p99=33743.7600 eq0_share=0.0047
unmatched_vol_lots p10=3.0000 p25=14.0000 p50=59.0000 p75=226.5000 p90=830.4000 p99=20259.8400 eq0_share=0.0346
abs_imbalance_unmatched_over_matched_plus_unmatched n=3164 p10=0.0150 p25=0.0554 p50=0.1920 p75=0.4286 p90=0.6980 p99=0.9485
unmatched_over_matched n=3164 p10=0.0152 p25=0.0586 p50=0.2376 p75=0.7500 p90=2.3116 p99=18.4094
matched_amount_yuan p10=25036.0000 p25=69465.5000 p50=215340.0000 p75=889479.0000 p90=3704195.2000 p99=34241346.8400
unmatched_dir_raw=-1 n=1407 share=0.4426 (sign semantics UNVERIFIED)
unmatched_dir_raw=1 n=1772 share=0.5574 (sign semantics UNVERIFIED)
proxy=matched_raw_lower_bound_no_correction; unmatched_snapshot_value_not_final; cost_assumption_unchanged; returns_not_run
formal_pass=0
```
