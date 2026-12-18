# 6530_task aucseries unmatched_vol 单位与代理口径预注册

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3328笔/5周（开盘快照160586行） | 2026-11-02..2026-11-30（21个交易日） | Release auction 分片bf_s0的159只主板股；两文件均无isST字段，ST/退市口径未核实 | 末快照≤09:25:00（众数09:24:57）对09:25正式撮合 | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | unmatched_vol单位=手，96项代理口径已预注册（matched不做统一修正） |

可复跑命令: `python research/helper/6530_task/run.py`（需 pandas+pyarrow；同目录无 parquet 时自动从 Release tag `auction` 下载 bf_s0_auc_202611.parquet 50,247B 与 bf_s0_aucseries_202611.parquet 1,388,682B，均远小于50MB；本次本地运行用同文件本地副本）

## 判定：unmatched_vol 单位=手（销账）

机制：竞价未匹配量决定填充难度与滑点，量纲错100倍则代理全错。6525 已证 matched_vol=手（3328对比值中位0.893、恒≤1），unmatched_vol 无正式撮合对照量，本项三路核定：

- 同源字段：PAT 实读 `crawl/auction.py`（2026-12-18，status=200），第37–38行同一 eltdx 点对象 `p.matched_volume` 与 `p.unmatched_volume` 并列原样落盘、两者均无换算。matched 已证为手，unmatched 为同对象同协议的配对量字段。
- 粒度（开盘快照≤09:25，unmatched>0 共157,513行）：100整数倍占比仅0.65%，落在1–99占比46.84%，中位116。若单位为股，买单最小100股、仅卖出零股可致<100，不可能近半数<100且两方向一致（dir=-1：mod100=0.69%、1–99占45.12%；dir=1：0.61%、48.38%）。步长同理：非零步154,976个，|步|=1占10.05%、|步|<100占80.59%、步为100整数倍仅1.70%，与 matched_vol 步长分布几乎重合（11.32%/80.58%/1.39%）。
- 量级（末快照3328对）：unmatched/matched 中位0.1848（p25=0.0518，p75=0.5994），unmatched/auc_vol_lots 中位0.1555，均为 O(1)；若 unmatched 为股、matched 为手，两比值应≈100量级。末快照 unmatched=0 占比2.37%。

三路一致，unmatched_vol 单位=手，与 matched_vol、auc_vol_lots 同量纲。`unmatched_dir` 符号语义（±1 哪边为买）源码为 `unmatched_direction_raw` 原样落盘、无注释，本项未核实，使用时只作原始符号、不得命名买卖方向。

## 96项代理口径预注册（冻结，后续不得事后改）

- 快照选取：每 (date,code) 取 time≤09:25:00 的末快照；time>09:25 行（本次丢弃98,964行，均为14:57–15:00收盘竞价）一律截断并打印丢弃数；缺快照=缺失、不得填0、不得跨日填充，须报覆盖率（6520：序列异常被吞，缺票与真无快照不可区分）。
- 量纲：matched_vol、unmatched_vol 均按手计；金额=price×vol×100（price 为3位小数原样值）。
- matched 下偏不做统一修正（主口径）：末快照 matched 为正式量下界（6525 比值恒≤1、中位0.893、量加权0.8539），主代理用原始值并标注下偏。理由：统一除以0.893 反而更差——落在正式量±10%内的占比由原始48.59%降至44.29%（16.11%本已恰=正式量，修正后系统性高估）；且下偏随时点陡变（末快照09:24:57中位0.8498、09:24:58为0.9099、09:24:59为0.9837）、随正式量四分位亦变（0.9412/0.8882/0.8703/0.8920），中位口径与量加权口径修正因子亦不同（0.893 vs 0.854），无单一可辩护因子。敏感性分析可报区间 [原始值, 原始值/0.893]，不得只报修正后单点。
- unmatched 为快照时刻值、非09:25最终未匹配量：末快照后至撮合的新单可使其双向变动，无正式对照量可校准，不做修正、标注时点（众数09:24:57）。
- 失衡类代理（如 unmatched/(matched+unmatched)）量纲自动消去，但分子分母同为快照值；方向符号语义未核实前只报绝对失衡、符号原样保留。
- formal_pass=0（单位销账+口径预注册项，无策略结论）。

## output.txt

```
local=bf_s0_auc_202611.parquet bytes=50247
local=bf_s0_aucseries_202611.parquet bytes=1388682
auc_rows=3329 series_rows=259550 dates=2026-11-02..2026-11-30 n_days=21 n_codes=159
funnel_series_total=259550 dropped_time_gt_092500=98964 kept_open=160586
matched_vol_pos_n=160365 mod100_eq0_share=0.0119 share_1_99=0.1845 median=488
unmatched_vol_pos_n=157513 mod100_eq0_share=0.0065 share_1_99=0.4684 median=116
unmatched_dir=-1 n=74152 mod100_eq0_share=0.0069 share_1_99=0.4512 median=128
unmatched_dir=1 n=83361 mod100_eq0_share=0.0061 share_1_99=0.4838 median=108
matched_vol_steps_nz=96969 abs_eq_1_share=0.1132 abs_lt_100_share=0.8058 mod100_eq0_share=0.0139
unmatched_vol_steps_nz=154976 abs_eq_1_share=0.1005 abs_lt_100_share=0.8059 mod100_eq0_share=0.0170
funnel_last_snapshot_pairs=3337 merged=3328 independent_iso_weeks=5 last_time_mode=09:24:57
last_unmatched_over_auc_lots p10=0.0116 p25=0.0426 p50=0.1555 p75=0.4832 p90=1.3352 p99=12.9443
last_unmatched_over_matched p10=0.0140 p25=0.0518 p50=0.1848 p75=0.5994 p90=1.7043 p99=14.4429
last_unmatched_eq0_share=0.0237
matched_ratio_median=0.8930 vol_weighted=0.8539 share_eq_1=0.1611
raw_within_0.9_1.1_share=0.4859 uniform_corrected_div_median_within_0.9_1.1_share=0.4429
matched_ratio_by_last_time 09:24:57 n=2058 median=0.8498
matched_ratio_by_last_time 09:24:58 n=560 median=0.9099
matched_ratio_by_last_time 09:24:59 n=557 median=0.9837
matched_ratio_by_auc_vol_quartile (0.999, 191.0] n=835 median=0.9412
matched_ratio_by_auc_vol_quartile (191.0, 583.0] n=831 median=0.8882
matched_ratio_by_auc_vol_quartile (583.0, 1804.25] n=830 median=0.8703
matched_ratio_by_auc_vol_quartile (1804.25, 404913.0] n=832 median=0.8920
unmatched_vol_unit=lots (same eltdx point object as matched_vol=lots per 6525; mod100~0.7% and 1-99 share~47% rule out shares; last-snapshot unmatched/matched median~0.18 is O(1), not ~100)
proxy_prereg=last_snapshot_time_le_092500; matched_vol_raw_lots_no_uniform_correction(lower bound, median 89.3% of formal); unmatched_vol_raw_lots_snapshot_value_not_final;amount=price*vol_lots*100; missing_snapshot=missing_not_zero; unmatched_dir_sign_semantics=UNVERIFIED
formal_pass=0
```
