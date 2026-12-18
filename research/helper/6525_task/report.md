# 6525_task aucseries matched_vol 单位对照销账

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3328笔/5周 | 2026-11-02..2026-11-30（21个交易日） | Release auction 分片bf_s0的159只主板股；两文件均无isST字段，ST/退市口径未核实 | 末快照≤09:25:00（众数09:24:57）对09:25正式撮合 | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | matched_vol单位=手，与auc_vol_lots同量纲，销账 |

可复跑命令: `python research/helper/6525_task/run.py`（需 pandas+pyarrow；同目录无 parquet 时自动从 Release tag `auction` 下载 bf_s0_auc_202611.parquet 50,247B 与 bf_s0_aucseries_202611.parquet 1,388,682B，均远小于50MB）

## 判定

- 机制：竞价填充代理的量纲决定滑点/金额估算，错100倍则全错。6520 已确认正式撮合 `auc_vol_lots` 单位=手，`matched_vol` 为 eltdx 原样落盘、单位未核实，本项同日同票对照销账。
- 取数：PAT `get-release angle1597 ashare-data auction` status=200。资产为分片 `bf_s*_auc_YYYYMM` / `bf_s*_aucseries_YYYYMM`；非分片仅 `aucseries_202612.parquet`（更新至2026-12-17），同月 auc 分片只更新到2026-12-10、为半月，故取完整月202611的 s0 分片对（同月同分片，159只×21日）。
- 漏斗：series 259,550行 → 截断 time≤09:25:00 丢弃98,964行（均为14:57–15:00收盘竞价快照，09:25后至09:30无行；不截断会把收盘竞价混入开盘代理）→ 末快照3,337对 → 与 auc 同日同票合并3,328对（auc 3,329行，1行无对应末快照）。
- 比值 matched_vol/auc_vol_lots：中位0.8930，p25=0.7588，p75=0.9798，p90=p95=p99=max=1.0000，>1占比0，落在[90,110]占比0，恰=1占比16.11%。若单位为股，比值应≈100量级；实际恒≤1且贴近1，判定 matched_vol 单位=手。
- 比值系统性<1 是时点差不是量纲差：末快照众数09:24:57，早于09:25正式撮合，最后数秒新增匹配量只进正式量；末快照价与 auc_price 中位差0.01元亦证末快照非最终撮合。故用末快照 matched_vol 做填充代理时是正式量的下偏估计（中位约89%），滑点估算须计此下偏，不能当等值。
- 旁证：matched_vol 为100整数倍的占比仅1.24%，与「股」单位下应近100%矛盾，与「手」一致。
- `unmatched_vol` 无正式撮合对照量，本项未直接核实；其100整数倍占比2.09%，与手一致但不作销账依据，使用时仍标未核实。
- formal_pass=0（单位销账项，无策略结论）。

## output.txt

```
local=bf_s0_auc_202611.parquet bytes=50247
local=bf_s0_aucseries_202611.parquet bytes=1388682
auc_rows=3329 auc_dates=2026-11-02..2026-11-30 n_days=21 n_codes=159
series_rows=259550 series_dates=2026-11-02..2026-11-30 n_days=21 n_codes=159
funnel_series_total=259550 dropped_time_gt_092500=98964 kept=160586
dropped_time_hhmm_top=14:59:33768,14:57:33018,14:58:32173,15:00:5
funnel_last_snapshot_pairs=3337 last_time_mode=09:24:57 last_time_max=09:25:00
funnel_merged_same_day_code=3328 auc_unmatched=1
sample_pairs=3328 independent_iso_weeks=5
ratio_quantiles=p1=0.2712 p5=0.5406 p10=0.6173 p25=0.7588 p50=0.8930 p75=0.9798 p90=1.0000 p95=1.0000 p99=1.0000
ratio_min=0.0000 ratio_max=1.0000 ratio_mean=0.8455
share_ratio_eq_1=0.1611 share_ratio_in_0.9_1.1=0.4859 share_ratio_in_90_110=0.0000 share_ratio_gt_1=0.0000
matched_vol_mod100_eq0_share=0.0124 unmatched_vol_mod100_eq0_share=0.0209
last_snap_price_vs_auc_price_absdiff_median=0.0100 share_within_0.005=0.4606
matched_vol_unit=lots (ratio<=1, median~0.89: last snapshot ~09:24:57 precedes final 09:25 match, so matched_vol<=auc_vol_lots in same unit)
formal_pass=0
```
