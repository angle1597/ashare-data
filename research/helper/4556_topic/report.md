# 4556 价格区间分档（3-5、5-10、10-20元）收益对照（≥20元档一并报作对照完整性）

机制一句：事前写死按入场日收盘价分档[3,5)/[5,10)/[10,20)/[20,∞)（≥20为完整性对照、非原题三档），对象为62冻结规则候选与入槽腿（30种子合并已平仓腿+去重敏感性），其余全冻结（主板/含面板内退市/点时isST<0.5/价≥3/nhist≥120/bad60=0/r20分位>0.6、amt20分位≤0.2、off60分位≤0.2/爆发日候选>20弃权/8槽/t-1信号→t收盘入场→t+10收盘离场、封涨停不入、跌停顺延，同4541引擎）；只归因不改冻结、不加价格过滤、不扫阈值，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258（1182日，前瞻可算6255）；入槽腿合并27342已平仓（90期末未平）、去重3123；分档腿n=4028/9224/10338/3752（3-5/5-10/10-20/≥20），入场周137/216/231/136周 | 2021-01-04~2026-11-30（1431日，npz 2020-09-28~2026-12-08） | 主板3446只含面板内退市，点时isST<0.5剔真实ST，价≥3（入场价min3.04、中位10.33、max78.63，<3为0） | 62信号t-1收盘、t收盘入场（分档价=入场收盘）→t+10收盘（跌停顺延、封涨停不入：候选层排除124/6382、实际入场封板0/27432），持有均值10.013日 | 腿净均值三档见分档表；全腿+1.32%/+1.07%/+0.57%，胜率0.5227/0.5087/0.4702；终值中位3.5975/2.7307/1.5725 | 0.5%档2.7307，p10 2.1614，p90 3.7849（种子终值分位，与4541锚点一致） | 中位曲线回撤-0.2418/-0.2610/-0.3381（三成本档） | 终值段（分界2023-12-29）0.5%档1.5217/1.7945；腿净均值0.5%分档段1/段2：3-5 +1.07%/+1.39%、5-10 +0.78%/+1.25%、10-20 +0.85%/+1.13%、≥20 +1.30%/+1.28%（四档两段皆正） | 腿净均值0.5%逐年见下表：2026四档皆负（-0.57%/-1.41%/-0.18%/-0.58%），≥20波动最大（2022 +4.15%、2023 -1.52%） | 终值中位曲线周t 2.327/1.819/0.818（302周）；分档腿入场周均log净(0.5%)t：3-5 0.994、5-10 0.917、10-20 1.350、≥20 0.949（合并腿跨种子重复，描述性） | PIT主板等权毛终值1.3380（段1.2009/1.1141）；同持有窗对照均值分档+1.14%/+0.48%/+0.39%/+0.60%，超额(0.5%)+0.11%/+0.50%/+0.60%/+0.69%，周超额t -0.801/-0.313/0.828/0.187（对照毛收益未扣换手，超额偏乐观） | 未核实（in-sample归因，无真样本外，paper-only 0/30） | 价格分档无单调收益梯度：入槽腿0.5%净均值3-5 +1.25%、5-10 +0.98%、10-20 +1.00%、≥20 +1.29%基本持平，3-5档扣同窗等权对照后超额仅+0.11%（周t -0.801）且去重后净均值降至+0.85%/超额-0.03%，低价不构成可采纳优势、冻结62不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2137/4556_topic && python3 run.py > output.txt`（已实跑 exit=0；只读本地18w-work cache_full5_v2/bs_aligned_v2 npz，4541口径经PAT拉取research/helper/4541_topic/report.md核对，锚点终值/回撤/周t与4541一致）

## 分档结果（output.txt原样要点，腿=30种子合并已平仓27342）

| 档（入场价） | n/占比 | 价中位 | 净均值0.25/0.5/1% | 净中位0.5% | 胜率0.5% | 毛p10/p90 | 段1/段2净均值0.5% | 同窗对照均值 | 超额0.5% | 周t净/超额(0.5%) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3-5元 | 4028/0.1473 | 4.00 | +1.50%/+1.25%/+0.75% | +0.10% | 0.5092 | -6.78%/+12.73% | +1.07%(n1756)/+1.39%(n2272) | +1.14% | +0.11% | 0.994/-0.801（137周） |
| 5-10元 | 9224/0.3374 | 7.19 | +1.23%/+0.98%/+0.48% | +0.19% | 0.5089 | -6.99%/+10.20% | +0.78%(n5437)/+1.25%(n3787) | +0.48% | +0.50% | 0.917/-0.313（216周） |
| 10-20元 | 10338/0.3781 | 13.39 | +1.25%/+1.00%/+0.50% | +0.09% | 0.5055 | -7.76%/+10.50% | +0.85%(n4839)/+1.13%(n5499) | +0.39% | +0.60% | 1.350/0.828（231周） |
| ≥20元（完整性对照） | 3752/0.1372 | 26.06 | +1.54%/+1.29%/+0.79% | +0.21% | 0.5163 | -7.72%/+10.78% | +1.30%(n1594)/+1.28%(n2158) | +0.60% | +0.69% | 0.949/0.187（136周） |
| 全腿 | 27342/1.0000 | 10.33 | +1.32%/+1.07%/+0.57% | +0.11% | 0.5087 | -7.43%/+10.84% | +0.90%(n13626)/+1.23%(n13716) | +0.56% | +0.51% | 0.821/-0.107（265周） |

候选层（6255，前瞻同离场规则）：占比0.1493/0.3389/0.3890/0.1228与入槽腿接近（随机入槽未明显扭曲价格构成）；净均值0.5%为3-5 +1.57%（n934）、5-10 +1.23%（n2120）、10-20 +1.01%（n2433）、≥20 +1.41%（n768），超额+0.37%/+0.56%/+0.48%/+0.59%——候选层3-5档表面最高，但入槽合并腿已收窄、去重腿（3123）3-5档净均值+0.85%（n458，段1 +1.46%/段2 +0.41%）为四档最低、超额-0.03%，去重后四档+0.85%/+1.30%/+1.24%/+1.28%，排序不稳，不支持低价过滤。

逐年腿净均值0.5%（入场年）：3-5档2021 +1.59%/2022 +0.77%/2023 +0.70%/2024 +1.14%/2025 +2.47%/2026 -0.57%；5-10档+2.05%/+0.56%/-0.27%/+1.89%/+2.41%/-1.41%；10-20档+0.13%/+0.16%/+1.88%/+0.11%/+2.82%/-0.18%；≥20档+3.03%/+4.15%/-1.52%/+0.75%/+3.12%/-0.58%。无一档逐年恒优，2026四档同负与62整体衰减一致。

## 判定与局限

1. 只归因：四档净均值差≤0.31个百分点（0.98%~1.29%），无价格梯度；3-5档原始均值偏高主要伴随同窗对照也高（+1.14%），超额近零。任何按价格加过滤/倾斜都是新试验，须另走五线+代码末位奇偶分半门槛，本项不采纳、冻结62不变、纸面0/30。
2. 合并腿跨30种子重复（去重因子8.76），分档周t为描述性、非独立样本显著性；对照为PIT主板等权毛收益（未扣对照换手成本），超额方向偏乐观、幅度未核实。
3. in-sample、滑点未核实、无真OOS；成本为每腿往返固定扣减。试验计数：归因分档为事前给定口径，新策略试验0。

## 全结果（output.txt原样）

```
ITEM 4556 topic=price_bucket_3-5_5-10_10-20_ge20 date=2026-12-15 trials_new=0_attribution formal_pass=0
PREREGISTERED buckets=[3,5),[5,10),[10,20),[20,inf) by entry_close; objects=candidates+entered_legs(30seed_pooled_closed); costs=0.25/0.5/1% weekly_t(entry-week mean log net) two_segments bench=PIT_mainboard_EW_same_window; attribution only, no adoption, no threshold scan
FUNNEL npz T=1500 N=3446 2020-09-28..2026-12-08 isST_true_last=140
FUNNEL mainboard_syms=3446 nonmain_syms=0 (panel incl delisted, PIT isST)
WINDOW hist 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 seg1=entry<=2023-12-29 seg2=entry>2023-12-29
FUNNEL bench_elig_per_day_mean=2860.7 bench_gross_term=1.3380 seg1=1.2009 seg2=1.1141
FUNNEL elig_stockdays_hist=3903491 burst_skip_days=42 cand_days=1182 cand_total=6258 cand_pre_seal=6382 sealed_lu_excluded=124
ANCHOR cost=0.0025 term_med=3.5975 term_p10=2.8639 term_p90=5.0041 dd_medcurve=-0.2418 seg1=1.7476 seg2=2.0585 week_t=2.327 excess_week_t_vs_bench_gross=2.183 weeks=302
ANCHOR cost=0.0050 term_med=2.7307 term_p10=2.1614 term_p90=3.7849 dd_medcurve=-0.2610 seg1=1.5217 seg2=1.7945 week_t=1.819 excess_week_t_vs_bench_gross=1.553 weeks=302
ANCHOR cost=0.0100 term_med=1.5725 term_p10=1.2294 term_p90=2.1569 dd_medcurve=-0.3381 seg1=1.1533 seg2=1.3635 week_t=0.818 excess_week_t_vs_bench_gross=0.319 weeks=302
FUNNEL legs_pooled=27432 closed=27342 open_at_end=90 entry_sealed=0
ENTRY_PRICE n=27342 min=3.04 p10=4.31 med=10.33 p90=22.50 max=78.63 lt3=0
FUNNEL cand_forward_rows=6255 (cand_total minus exit beyond window)
LEG bucket=3-5 n=4028 share=0.1473 price_med=4.00 c0.25%_mean=+0.0150_med=+0.0035_win=0.5268 c0.5%_mean=+0.0125_med=+0.0010_win=0.5092 c1%_mean=+0.0075_med=-0.0040_win=0.4767 gross_p10=-0.0678 gross_p90=+0.1273 seg1_n=1756 seg1_net05_mean=+0.0107 seg1_win=0.5330 seg2_n=2272 seg2_net05_mean=+0.0139 seg2_win=0.4908 bench_mean=+0.0114 excess05_mean=+0.0011 weeks=137 week_t_net05=0.994 week_t_excess05=-0.801 hold_mean=10.024
LEG bucket=5-10 n=9224 share=0.3374 price_med=7.19 c0.25%_mean=+0.0123_med=+0.0044_win=0.5221 c0.5%_mean=+0.0098_med=+0.0019_win=0.5089 c1%_mean=+0.0048_med=-0.0031_win=0.4761 gross_p10=-0.0699 gross_p90=+0.1020 seg1_n=5437 seg1_net05_mean=+0.0078 seg1_win=0.4881 seg2_n=3787 seg2_net05_mean=+0.0125 seg2_win=0.5387 bench_mean=+0.0048 excess05_mean=+0.0050 weeks=216 week_t_net05=0.917 week_t_excess05=-0.313 hold_mean=10.023
LEG bucket=10-20 n=10338 share=0.3781 price_med=13.39 c0.25%_mean=+0.0125_med=+0.0034_win=0.5201 c0.5%_mean=+0.0100_med=+0.0009_win=0.5055 c1%_mean=+0.0050_med=-0.0041_win=0.4614 gross_p10=-0.0776 gross_p90=+0.1050 seg1_n=4839 seg1_net05_mean=+0.0085 seg1_win=0.5071 seg2_n=5499 seg2_net05_mean=+0.0113 seg2_win=0.5041 bench_mean=+0.0039 excess05_mean=+0.0060 weeks=231 week_t_net05=1.350 week_t_excess05=0.828 hold_mean=10.004
LEG bucket=ge20 n=3752 share=0.1372 price_med=26.06 c0.25%_mean=+0.0154_med=+0.0046_win=0.5267 c0.5%_mean=+0.0129_med=+0.0021_win=0.5163 c1%_mean=+0.0079_med=-0.0029_win=0.4725 gross_p10=-0.0772 gross_p90=+0.1078 seg1_n=1594 seg1_net05_mean=+0.0130 seg1_win=0.5483 seg2_n=2158 seg2_net05_mean=+0.0128 seg2_win=0.4926 bench_mean=+0.0060 excess05_mean=+0.0069 weeks=136 week_t_net05=0.949 week_t_excess05=0.187 hold_mean=10.000
LEG bucket=ALL n=27342 share=1.0000 price_med=10.33 c0.25%_mean=+0.0132_med=+0.0036_win=0.5227 c0.5%_mean=+0.0107_med=+0.0011_win=0.5087 c1%_mean=+0.0057_med=-0.0039_win=0.4702 gross_p10=-0.0743 gross_p90=+0.1084 seg1_n=13626 seg1_net05_mean=+0.0090 seg1_win=0.5077 seg2_n=13716 seg2_net05_mean=+0.0123 seg2_win=0.5096 bench_mean=+0.0056 excess05_mean=+0.0051 weeks=265 week_t_net05=0.821 week_t_excess05=-0.107 hold_mean=10.013
LEG_YEAR bucket=3-5 net05_mean_by_entry_year 2021:n686,+0.0159 2022:n611,+0.0077 2023:n459,+0.0070 2024:n1179,+0.0114 2025:n801,+0.0247 2026:n292,-0.0057
LEG_YEAR bucket=5-10 net05_mean_by_entry_year 2021:n1742,+0.0205 2022:n2042,+0.0056 2023:n1653,-0.0027 2024:n1339,+0.0189 2025:n1482,+0.0241 2026:n966,-0.0141
LEG_YEAR bucket=10-20 net05_mean_by_entry_year 2021:n1030,+0.0013 2022:n1860,+0.0016 2023:n1949,+0.0188 2024:n1548,+0.0011 2025:n2249,+0.0282 2026:n1702,-0.0018
LEG_YEAR bucket=ge20 net05_mean_by_entry_year 2021:n322,+0.0303 2022:n534,+0.0415 2023:n738,-0.0152 2024:n314,+0.0075 2025:n971,+0.0312 2026:n873,-0.0058
CAND bucket=3-5 n=934 share=0.1493 price_med=4.01 c0.25%_mean=+0.0182_med=+0.0099_win=0.5482 c0.5%_mean=+0.0157_med=+0.0074_win=0.5332 c1%_mean=+0.0107_med=+0.0024_win=0.5096 gross_p10=-0.0690 gross_p90=+0.1184 seg1_n=363 seg1_net05_mean=+0.0119 seg1_win=0.5868 seg2_n=571 seg2_net05_mean=+0.0181 seg2_win=0.4991 bench_mean=+0.0120 excess05_mean=+0.0037 weeks=165 week_t_net05=1.597 week_t_excess05=0.552 hold_mean=10.015
CAND bucket=5-10 n=2120 share=0.3389 price_med=7.16 c0.25%_mean=+0.0148_med=+0.0040_win=0.5344 c0.5%_mean=+0.0123_med=+0.0015_win=0.5118 c1%_mean=+0.0073_med=-0.0035_win=0.4755 gross_p10=-0.0626 gross_p90=+0.1020 seg1_n=1307 seg1_net05_mean=+0.0116 seg1_win=0.5065 seg2_n=813 seg2_net05_mean=+0.0132 seg2_win=0.5203 bench_mean=+0.0066 excess05_mean=+0.0056 weeks=239 week_t_net05=0.999 week_t_excess05=-0.316 hold_mean=10.014
CAND bucket=10-20 n=2433 share=0.3890 price_med=13.42 c0.25%_mean=+0.0126_med=+0.0043_win=0.5310 c0.5%_mean=+0.0101_med=+0.0018_win=0.5162 c1%_mean=+0.0051_med=-0.0032_win=0.4747 gross_p10=-0.0666 gross_p90=+0.0993 seg1_n=1238 seg1_net05_mean=+0.0132 seg1_win=0.5186 seg2_n=1195 seg2_net05_mean=+0.0068 seg2_win=0.5138 bench_mean=+0.0053 excess05_mean=+0.0048 weeks=257 week_t_net05=0.553 week_t_excess05=0.268 hold_mean=10.007
CAND bucket=ge20 n=768 share=0.1228 price_med=24.68 c0.25%_mean=+0.0166_med=+0.0039_win=0.5234 c0.5%_mean=+0.0141_med=+0.0014_win=0.5078 c1%_mean=+0.0091_med=-0.0036_win=0.4661 gross_p10=-0.0743 gross_p90=+0.1175 seg1_n=363 seg1_net05_mean=+0.0124 seg1_win=0.5069 seg2_n=405 seg2_net05_mean=+0.0157 seg2_win=0.5086 bench_mean=+0.0082 excess05_mean=+0.0059 weeks=163 week_t_net05=1.539 week_t_excess05=0.673 hold_mean=10.000
CAND bucket=ALL n=6255 share=1.0000 price_med=10.24 c0.25%_mean=+0.0146_med=+0.0046_win=0.5338 c0.5%_mean=+0.0121_med=+0.0021_win=0.5162 c1%_mean=+0.0071_med=-0.0029_win=0.4791 gross_p10=-0.0669 gross_p90=+0.1049 seg1_n=3271 seg1_net05_mean=+0.0123 seg1_win=0.5200 seg2_n=2984 seg2_net05_mean=+0.0119 seg2_win=0.5121 bench_mean=+0.0071 excess05_mean=+0.0050 weeks=277 week_t_net05=0.432 week_t_excess05=-0.438 hold_mean=10.009
CAND_YEAR bucket=3-5 net05_mean_by_entry_year 2021:n102,+0.0089 2022:n157,+0.0110 2023:n104,+0.0163 2024:n303,+0.0303 2025:n194,+0.0099 2026:n74,-0.0102
CAND_YEAR bucket=5-10 net05_mean_by_entry_year 2021:n337,+0.0118 2022:n560,+0.0164 2023:n410,+0.0050 2024:n265,+0.0135 2025:n353,+0.0240 2026:n195,-0.0065
CAND_YEAR bucket=10-20 net05_mean_by_entry_year 2021:n218,+0.0190 2022:n525,+0.0137 2023:n495,+0.0100 2024:n272,-0.0051 2025:n541,+0.0196 2026:n382,-0.0027
CAND_YEAR bucket=ge20 net05_mean_by_entry_year 2021:n55,+0.0171 2022:n151,+0.0374 2023:n157,-0.0133 2024:n30,-0.0061 2025:n187,+0.0220 2026:n188,+0.0130
FUNNEL legs_unique_entry_stock=3123 pooled=27342 dup_factor=8.76
LEGUNIQ bucket=3-5 n=458 share=0.1467 price_med=4.03 c0.25%_mean=+0.0110_med=+0.0066_win=0.5306 c0.5%_mean=+0.0085_med=+0.0041_win=0.5131 c1%_mean=+0.0035_med=-0.0009_win=0.4934 gross_p10=-0.0677 gross_p90=+0.1123 seg1_n=191 seg1_net05_mean=+0.0146 seg1_win=0.6073 seg2_n=267 seg2_net05_mean=+0.0041 seg2_win=0.4457 bench_mean=+0.0087 excess05_mean=-0.0003 weeks=137 week_t_net05=1.089 week_t_excess05=-0.619 hold_mean=10.015
LEGUNIQ bucket=5-10 n=1028 share=0.3292 price_med=7.05 c0.25%_mean=+0.0155_med=+0.0055_win=0.5389 c0.5%_mean=+0.0130_med=+0.0030_win=0.5185 c1%_mean=+0.0080_med=-0.0020_win=0.4825 gross_p10=-0.0639 gross_p90=+0.1038 seg1_n=622 seg1_net05_mean=+0.0138 seg1_win=0.5145 seg2_n=406 seg2_net05_mean=+0.0117 seg2_win=0.5246 bench_mean=+0.0048 excess05_mean=+0.0081 weeks=216 week_t_net05=1.477 week_t_excess05=0.330 hold_mean=10.016
LEGUNIQ bucket=10-20 n=1227 share=0.3929 price_med=13.47 c0.25%_mean=+0.0149_med=+0.0052_win=0.5460 c0.5%_mean=+0.0124_med=+0.0027_win=0.5281 c1%_mean=+0.0074_med=-0.0023_win=0.4825 gross_p10=-0.0668 gross_p90=+0.0992 seg1_n=633 seg1_net05_mean=+0.0116 seg1_win=0.5229 seg2_n=594 seg2_net05_mean=+0.0132 seg2_win=0.5337 bench_mean=+0.0067 excess05_mean=+0.0057 weeks=231 week_t_net05=1.290 week_t_excess05=0.742 hold_mean=10.004
LEGUNIQ bucket=ge20 n=410 share=0.1313 price_med=24.58 c0.25%_mean=+0.0153_med=+0.0046_win=0.5341 c0.5%_mean=+0.0128_med=+0.0021_win=0.5171 c1%_mean=+0.0078_med=-0.0029_win=0.4683 gross_p10=-0.0712 gross_p90=+0.1068 seg1_n=194 seg1_net05_mean=+0.0073 seg1_win=0.5103 seg2_n=216 seg2_net05_mean=+0.0178 seg2_win=0.5231 bench_mean=+0.0084 excess05_mean=+0.0044 weeks=136 week_t_net05=0.927 week_t_excess05=0.184 hold_mean=10.000
LEGUNIQ bucket=ALL n=3123 share=1.0000 price_med=10.54 c0.25%_mean=+0.0146_med=+0.0052_win=0.5399 c0.5%_mean=+0.0121_med=+0.0027_win=0.5213 c1%_mean=+0.0071_med=-0.0023_win=0.4822 gross_p10=-0.0670 gross_p90=+0.1045 seg1_n=1640 seg1_net05_mean=+0.0123 seg1_win=0.5280 seg2_n=1483 seg2_net05_mean=+0.0118 seg2_win=0.5138 bench_mean=+0.0066 excess05_mean=+0.0055 weeks=265 week_t_net05=1.175 week_t_excess05=0.282 hold_mean=10.009
LEGUNIQ_YEAR bucket=3-5 net05_mean_by_entry_year 2021:n46,+0.0136 2022:n75,+0.0100 2023:n70,+0.0202 2024:n116,+0.0049 2025:n106,+0.0084 2026:n45,-0.0084
LEGUNIQ_YEAR bucket=5-10 net05_mean_by_entry_year 2021:n117,+0.0204 2022:n259,+0.0179 2023:n246,+0.0063 2024:n97,+0.0062 2025:n206,+0.0233 2026:n103,-0.0063
LEGUNIQ_YEAR bucket=10-20 net05_mean_by_entry_year 2021:n84,-0.0007 2022:n267,+0.0125 2023:n282,+0.0145 2024:n89,-0.0053 2025:n314,+0.0252 2026:n191,+0.0022
LEGUNIQ_YEAR bucket=ge20 net05_mean_by_entry_year 2021:n21,-0.0022 2022:n81,+0.0337 2023:n92,-0.0139 2024:n14,-0.0007 2025:n109,+0.0249 2026:n93,+0.0121
NOTE attribution only: bucket gaps do not change frozen 62 (no price filter added); any adoption would be a new trial needing five-line + odd/even split-half gate; pooled-leg weekly t descriptive (cross-seed duplicates), LEGUNIQ is dedup sensitivity; bench gross (no bench turnover cost) so excess optimistic; in-sample, no true OOS, paper 0/30, slippage unverified
formal_pass=0
```
