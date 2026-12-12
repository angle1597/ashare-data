# 915 数据落地复查五十八

| 样本数 | 区间 | 宇宙ST/退市 | 入场离场 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（落地复查+锚点抽查，trials=0） | 面板2020-09-28..2026-12-08（T=1500）；3y文件至2026-12-11 | 主板3446 v2，点时isST（12-09~11 isST空白）；含退市 | 不适用（未真复跑） | 不适用/不适用/不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 12-10/11完整日线未落地（Sina填充amount/isST/turnover全空白），不真复跑，906-910锚点抽查全过，无过线候选 |

命令：`python research/helper/915_item/run.py`（本地交付路径 `~/workspace/goals/goal-4/hidden_files/helper-1857/915/run.py`，输出 `output.txt`；未推送仓库、未改 HELPER_TODO）

## 落地核查（数字复制 output.txt）

- 面板：`cache_full5_v2.npz` 与 `bs_aligned_v2.npz`（位于 `~/workspace/18w-work/`，非 data/ 子目录）均 T=1500，2020-09-28..2026-12-08，尾日 2026-12-02/03/04/07/08——面板止于 12-08，无 12-10/11。
- 3y 文件：87988796 字节，sha256=a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69，manifest/summary 均 match=True，总行数 2313238。
- 逐日：2026-12-07 n=3193、12-08 n=3192（local_v2_cache，amount/isST/turnover 基本齐）；12-09 n=3192、12-10 n=3192、12-11 n=3191（sina_kline，close/volume/prev_close 齐，amount_nonempty=0、isST_nonempty=0、turnover_nonempty=0）。
- 判据：12-10/11 amount/isST/turnover 非空>0 才算完整落地 → complete_12-10/11=False。Sina 填充不算完整落地，不真复跑、不重复空跑。

## 906-910 前提锚点抽查（prev/906-909.py 重跑，脚本内 assert）

- 906：71 月 Pearson=0.0139 PASS（CORR monthly_2021-01..2026-11 n=71 pearson=0.0139）。
- 907：53 段中位 0.1786、最低 0.0253 PASS（DIST conv_all_cash_segs n=53 median=0.1786 min=0.0253）。
- 908：pool≤4 为 302/738 PASS（pool_pos_days=738，narrow_days=302；gate_open_days=817）。
- 909：k≥4 翻转 8 日 49 候选 PASS（kge4_flip_days=8，SUM909 days=8 total_candidates=49）。
- 910 结论本身：同判据本轮复核 landed=False，与 910「未落地不复跑」一致 PASS（未重跑 910 的 901-905 抽查）。
- 四脚本 exit 均 0；trials=0，无参数搜索、无规则变更。

## 局限 / 下一步

- 局限：12-09~11 仅 OHLCV+prev_close（prev_close 为上一交易日 close，非官方 preclose，除权日差异未核实）；amount/isST/turnover 缺失使点时 ST 过滤与成交额口径无法延伸到 12-10/11；锚点抽查只核前提数字复现，不构成新策略证据；滑点未核实。
- 下一步：等含 amount/isST/turnover 的完整日线落地（或面板更新过 12-11）后，再真复跑并标注新增完整天数；此前继续按本判据复查，不空跑。
- 纸面 only，不动真钱、不下单；无过线候选，不打扰用户。
