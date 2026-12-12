# 920 数据落地复查五十九

| 样本数 | 区间 | 宇宙ST/退市 | 入场离场 | 成本0.25%/0.5%/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（落地复查+锚点抽查，trials=0） | 面板2020-09-28..2026-12-08（T=1500）；3y文件至2026-12-11 | 主板3446 v2，点时isST（12-09~11 isST空白）；含退市 | 不适用（未真复跑） | 不适用/不适用/不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 12-10/11完整日线仍未落地（本地3y文件存在但Dec9-11为Sina填充、amount/isST/turnover全空白，非仓库完整日线），不真复跑，911-915锚点抽查全过，无过线候选 |

命令：`python research/helper/920_item/run.py`（本地交付路径 `~/workspace/goals/goal-4/hidden_files/helper-1907/920/run.py`，输出 `output.txt`；未推送仓库、未改 HELPER_TODO）

## 落地核查（数字复制 output.txt，判据照915）

- 面板：`cache_full5_v2.npz` 与 `bs_aligned_v2.npz` 均 T=1500，2020-09-28..2026-12-08，尾日 2026-12-02/03/04/07/08——面板止于 12-08，无 12-10/11。
- 本地 3y 文件 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 存在：87988796 字节，sha256=a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69，manifest/summary 均 match=True，总行数 2313238；但字段不全，不等于仓库完整日线落地。
- 逐日：2026-12-07 n=3193、12-08 n=3192（local_v2_cache，amount/isST/turnover 基本齐）；12-09 n=3192、12-10 n=3192、12-11 n=3191（sina_kline，close/volume/prev_close 齐，amount_nonempty=0、isST_nonempty=0、turnover_nonempty=0）。
- 判据：12-10/11 amount/isST/turnover 非空>0 才算完整落地 → complete_12-10/11=False，panel_last=2026-12-08。Sina 填充不算完整落地，不真复跑、不重复空跑。

## 911-915 前提锚点抽查（output/report 锚点数字存在性，脚本内 assert）

- 911：JOINT_HIGH75 all71 months=5/71、signals=58、2026 signals=85（entry_days=218）PASS。
- 912：LOW1 15周段 conv=0.0253、LOW2 12周段 conv=0.0255 PASS。
- 913：TOTAL913 analysis_days=1430、gate_open=817、pool_pos=738 narrow_days=302 PASS。
- 914：2026-02 signal_days=14 flip_days=7 cand=109 removed_share=0.8991 PASS。
- 915：LANDED915 complete_12-10/11=False、906 pearson=0.0139、910 conclusion_recheck landed=False、报告「906-910锚点抽查全过」PASS；本轮同判据复核 landed=False 与 915 一致。
- trials=0，无参数搜索、无规则变更；锚点抽查只核前提数字存在，不构成新策略证据。

## 局限 / 下一步

- 局限：12-09~11 仅 OHLCV+prev_close（prev_close 为上一交易日 close，非官方 preclose，除权日差异未核实）；amount/isST/turnover 缺失使点时 ST 过滤与成交额口径无法延伸到 12-10/11；滑点未核实。
- 下一步：等含 amount/isST/turnover 的完整日线落地（或面板更新过 12-11）后，再真复跑并标注新增完整天数；此前继续按本判据复查，不空跑。
- 纸面 only，不动真钱、不下单；无过线候选，不打扰用户。
