# 4491 候选入场日涨跌幅与追高程度审计（62爆发日变体＋548季报epsTTM负转正×低位冷票）

机制一句：若候选在入场前已大涨、且入场前涨幅最高五分位后续腿收益明显更差，则规则在追高；若入场前涨幅相对合格池温和、尾部不厚、最高五分位后续不塌，则不是追高。本项只判定、不扫阈值改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、基线腿中位911/种子、30种子合并实际腿27342（跨种子重复，唯一候选为主报）；548事件153（69日）、基线腿中位29/种子、合并实际腿870；新试0格（2候选×入场前1/5/20日×预定五分位，不扫阈值） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0 | 62信号u=t-1收盘已知，t收盘入场→(t+10)收盘（跌停封死顺延），入场前涨幅截止u收盘，t日涨幅单列标注非u信号；548 pubDate后首交易日t开盘入场→(t+4)收盘，入场前涨幅截止t-1收盘，t日涨幅与持有期重叠单列 | 基线62 0.25%/0.5%/1%=3.5975/2.7307/1.5725，548=2.0577/1.9259/1.6865；分档腿收益扣0.5%，扣0.25%/1%时各档均值精确平移+0.25pp/-0.50pp（加性成本） | 62扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现）；548 1.9259 p10 1.7610 p90 2.4331（assert复现） | 62 -0.2797；548 -0.0914（基线中位） | 基线62 2021-23 1.5217/2024-26 1.7811，548 1.3065/1.4433；分档两段见下（62入场前5日Q5两段均值0.0031/0.0055均低于Q1的0.0305/0.0114） | 62 y2021~2026=1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；548=1.1823/1.0574/1.0107/1.1193/1.1096/1.1661（2026为至11-30，年因子中位） | 基线62 1.819、548 2.217（302周，中位净值曲线含空仓周） | 对照=同日合格池分布＋档内Q5-Q1周配对t：62入场前1/5/20日Q5-Q1周t=-0.673/-2.745/+1.067（配对周215/154/11，20日配对周过少不可靠）；548 Q5-Q1周t=+1.074/+1.104/+0.801（配对周仅6/7/7，不可靠），Spearman=-0.031/-0.058/+0.003 | 不适用（同一样本入场特征审计，无真样本外，滚动样本外未核实） | 62不是极端尾部追高（入场前涨幅中位高于合格池但>10%/20%尾部更薄、入场日涨幅中位0），但候选内入场前5日涨幅最高五分位后续腿明显更差，存在温和的短期追高成本；548入场前1/5/20日中位均为负、20日≤0由低位过滤构造、入场跳空近0，明确不追高；formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1957-1215/4491_topic && python3 run.py > output.txt`（已实跑exit=0，约8秒；只读本地18w-work面板+fin_bs） |

## 口径与时点（防前视）

- **62**：信号日u=t-1，mask[u]要求r20[u]分位>0.6、amt20分位≤0.2、off60分位≤0.2，入场前20日涨幅即该r20（相对动量由构造）；入场前1/5/20日涨幅一律截止u收盘（Cf[u]/Cf[u-k]-1）。候选池另经elig[t]与~luS[t]过滤（t收盘信息，基线原口径）。入场日t涨幅R[t]在u时点不可知、冻结规则不用，单列标注。唯一候选腿=t收盘→(t+10)收盘、跌停封死顺延同模拟、窗口末截断，扣0.5%；30种子实际腿按同一五分位边分档作对照（跨种子重复，不作独立样本）。
- **548**：t=pubDate后首交易日、t开盘入场，入场前涨幅截止t-1收盘；低位过滤要求pos60[t-1]≤0.40且Cf[t-1]/Cf[t-21]-1≤0，故入场前20日涨幅≤0由构造（脚本max校验=0.0000）。入场跳空O[t]/Cf[t-1]-1为入场时点已知量；t日涨幅R[t]与持有期重叠、非入场前信号，单列。事件腿=离场收盘/入场开盘-1-0.5%（整手利用率f不作用于腿收益）；对照池为事件日宽合格池（主板/点时非ST/价≥3）与低位冷池两档。
- **分档**：五分位边取自候选/事件自身入场前涨幅分布，预先定死，不扫阈值、不挑档改规则；后续收益为实际腿收益扣0.5%的档均值/中位/胜率，附两段（2021-23/2024-26）均值与Q5-Q1周配对t。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (audit: 2 candidates x 3 prespecified horizons x quintiles, no threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29
BASE62 term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REPLICA_OK 62 baseline=2.7307 takenlegs30_pooled=27342
NOTE62 mask[u] requires r20[u] pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; pre20 ending u is that r20 (relative-momentum by construction); cand pool also filtered elig[t]&~luS[t]
DIST62 pre1d n=6258 mean=0.0045 p10=-0.0211 p25=-0.0086 med=0.0030 p75=0.0156 p90=0.0304 gt0pct=0.562 gt5pct=0.036 gt9.5pct=0.016 spearman_pre_vs_leg=-0.050 | pool_elig_u n=3361172 mean=0.0009 med=0.0000 p90=0.0296 gt0pct=0.481 gt5pct=0.044 gt9.5pct=0.018
BIN62 pre1d Q1 edge_lo=-0.1008 edge_hi=-0.0117 n=1252 pre_med=-0.0211 leg_mean_c05=0.0165 leg_med=0.0079 hit_gt0=0.550 seg1_n=615 seg1_mean=0.0189 seg2_n=637 seg2_mean=0.0142 takenlegs30_n=6202 takenlegs_mean=0.0226 takenlegs_med=0.0099
BIN62 pre1d Q2 edge_lo=-0.0117 edge_hi=-0.0009 n=1251 pre_med=-0.0059 leg_mean_c05=0.0158 leg_med=0.0049 hit_gt0=0.528 seg1_n=699 seg1_mean=0.0160 seg2_n=552 seg2_mean=0.0155 takenlegs30_n=4866 takenlegs_mean=0.0124 takenlegs_med=0.0000
BIN62 pre1d Q3 edge_lo=-0.0009 edge_hi=0.0076 n=1252 pre_med=0.0030 leg_mean_c05=0.0069 leg_med=-0.0005 hit_gt0=0.494 seg1_n=710 seg1_mean=0.0070 seg2_n=542 seg2_mean=0.0067 takenlegs30_n=4297 takenlegs_mean=0.0031 takenlegs_med=-0.0004
BIN62 pre1d Q4 edge_lo=0.0076 edge_hi=0.0191 n=1251 pre_med=0.0126 leg_mean_c05=0.0110 leg_med=0.0014 hit_gt0=0.509 seg1_n=638 seg1_mean=0.0103 seg2_n=613 seg2_mean=0.0117 takenlegs30_n=5274 takenlegs_mean=0.0141 takenlegs_med=0.0033
BIN62 pre1d Q5 edge_lo=0.0191 edge_hi=0.1017 n=1252 pre_med=0.0304 leg_mean_c05=0.0107 leg_med=0.0002 hit_gt0=0.502 seg1_n=609 seg1_mean=0.0099 seg2_n=643 seg2_mean=0.0115 takenlegs30_n=6703 takenlegs_mean=0.0005 takenlegs_med=-0.0060
Q5Q162 pre1d mean_diff=-0.0058 med_diff=-0.0078 weekly_paired_weeks=215 weekly_diff_t=-0.673 weekly_diff_mean=-0.0032
DIST62 pre5d n=6258 mean=0.0157 p10=-0.0334 p25=-0.0111 med=0.0127 p75=0.0391 p90=0.0687 gt0pct=0.641 gt10pct=0.037 gt20pct=0.004 spearman_pre_vs_leg=-0.098 | pool_elig_u n=3361172 mean=0.0038 med=-0.0010 p90=0.0706 gt0pct=0.485 gt10pct=0.057 gt20pct=0.013
BIN62 pre5d Q1 edge_lo=-0.2595 edge_hi=-0.0169 n=1251 pre_med=-0.0334 leg_mean_c05=0.0209 leg_med=0.0126 hit_gt0=0.580 seg1_n=622 seg1_mean=0.0305 seg2_n=629 seg2_mean=0.0114 takenlegs30_n=6299 takenlegs_mean=0.0191 takenlegs_med=0.0134
BIN62 pre5d Q2 edge_lo=-0.0169 edge_hi=0.0041 n=1252 pre_med=-0.0056 leg_mean_c05=0.0180 leg_med=0.0078 hit_gt0=0.558 seg1_n=687 seg1_mean=0.0138 seg2_n=565 seg2_mean=0.0232 takenlegs30_n=5199 takenlegs_mean=0.0099 takenlegs_med=0.0023
BIN62 pre5d Q3 edge_lo=0.0041 edge_hi=0.0221 n=1252 pre_med=0.0127 leg_mean_c05=0.0127 leg_med=0.0013 hit_gt0=0.509 seg1_n=704 seg1_mean=0.0094 seg2_n=548 seg2_mean=0.0170 takenlegs30_n=5021 takenlegs_mean=0.0176 takenlegs_med=0.0026
BIN62 pre5d Q4 edge_lo=0.0221 edge_hi=0.0466 n=1251 pre_med=0.0330 leg_mean_c05=0.0049 leg_med=-0.0023 hit_gt0=0.478 seg1_n=649 seg1_mean=0.0053 seg2_n=602 seg2_mean=0.0045 takenlegs30_n=5059 takenlegs_mean=0.0057 takenlegs_med=-0.0022
BIN62 pre5d Q5 edge_lo=0.0466 edge_hi=0.3401 n=1252 pre_med=0.0687 leg_mean_c05=0.0043 leg_med=-0.0059 hit_gt0=0.458 seg1_n=609 seg1_mean=0.0031 seg2_n=643 seg2_mean=0.0055 takenlegs30_n=5764 takenlegs_mean=0.0004 takenlegs_med=-0.0050
Q5Q162 pre5d mean_diff=-0.0166 med_diff=-0.0185 weekly_paired_weeks=154 weekly_diff_t=-2.745 weekly_diff_mean=-0.0208
DIST62 pre20d n=6258 mean=0.0521 p10=-0.0258 p25=0.0109 med=0.0498 p75=0.0865 p90=0.1249 gt0pct=0.798 gt10pct=0.177 gt20pct=0.022 gt30pct=0.005 spearman_pre_vs_leg=-0.011 | pool_elig_u n=3361172 mean=0.0126 med=-0.0014 p90=0.1495 gt0pct=0.491 gt10pct=0.168 gt20pct=0.062 gt30pct=0.027
BIN62 pre20d Q1 edge_lo=-0.1444 edge_hi=0.0000 n=1228 pre_med=-0.0264 leg_mean_c05=0.0165 leg_med=0.0095 hit_gt0=0.559 seg1_n=606 seg1_mean=0.0236 seg2_n=622 seg2_mean=0.0095 takenlegs30_n=7288 takenlegs_mean=0.0119 takenlegs_med=0.0040
BIN62 pre20d Q2 edge_lo=0.0000 edge_hi=0.0358 n=1275 pre_med=0.0198 leg_mean_c05=0.0099 leg_med=0.0025 hit_gt0=0.520 seg1_n=786 seg1_mean=0.0050 seg2_n=489 seg2_mean=0.0178 takenlegs30_n=6552 takenlegs_mean=0.0124 takenlegs_med=-0.0015
BIN62 pre20d Q3 edge_lo=0.0358 edge_hi=0.0634 n=1252 pre_med=0.0498 leg_mean_c05=0.0032 leg_med=-0.0047 hit_gt0=0.470 seg1_n=686 seg1_mean=0.0049 seg2_n=566 seg2_mean=0.0012 takenlegs30_n=5537 takenlegs_mean=0.0011 takenlegs_med=-0.0030
BIN62 pre20d Q4 edge_lo=0.0634 edge_hi=0.0954 n=1250 pre_med=0.0782 leg_mean_c05=0.0128 leg_med=0.0005 hit_gt0=0.502 seg1_n=630 seg1_mean=0.0112 seg2_n=620 seg2_mean=0.0144 takenlegs30_n=4231 takenlegs_mean=0.0106 takenlegs_med=-0.0016
BIN62 pre20d Q5 edge_lo=0.0954 edge_hi=0.6219 n=1253 pre_med=0.1249 leg_mean_c05=0.0185 leg_med=0.0037 hit_gt0=0.532 seg1_n=563 seg1_mean=0.0207 seg2_n=690 seg2_mean=0.0167 takenlegs30_n=3734 takenlegs_mean=0.0197 takenlegs_med=0.0094
Q5Q162 pre20d mean_diff=0.0020 med_diff=-0.0058 weekly_paired_weeks=11 weekly_diff_t=1.067 weekly_diff_mean=0.0224
ENTRYDAY62 R_t_NOT_u_signal n=6258 mean=0.0002 med=0.0000 p10=-0.0239 p90=0.0252 gt0=0.488 gt5pct=0.021 ge9.5pct=0.000 spearman_entryday_vs_leg=-0.037
EVENTS548 total=153 days=69 events_per_day_max=13
BASE548 term_c025=2.0577 term_c05=1.9259 term_c10=1.6865 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1_2021_23=1.3065 seg2_2024_26=1.4433 week_t=2.217 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline=1.9259 takenlegs30_pooled=870
NOTE548 low filter requires pos60[t-1]<=0.40 & Cf[t-1]/Cf[t-21]-1<=0, so pre20 ending t-1 <=0 by construction (max check=0.0000)
DIST548 pre1d n=153 mean=-0.0046 p10=-0.0431 p25=-0.0270 med=-0.0026 p75=0.0143 p90=0.0346 gt0pct=0.464 gt5pct=0.046 gt9.5pct=0.020 spearman_pre_vs_leg=-0.031 | pool_broad n=197020 mean=0.0007 med=0.0000 p90=0.0323 gt0pct=0.485 gt5pct=0.047 gt9.5pct=0.017 | pool_lowcold n=98932 mean=-0.0030 med=-0.0022 p90=0.0254 gt0pct=0.445 gt5pct=0.022 gt9.5pct=0.004
BIN548 pre1d Q1 edge_lo=-0.1002 edge_hi=-0.0322 n=31 pre_med=-0.0433 leg_mean_c05=0.0469 leg_med=0.0512 hit_gt0=0.710 seg1_n=19 seg1_mean=0.0553 seg2_n=12 seg2_mean=0.0335 takenlegs30_n=129 takenlegs_mean=0.0277 takenlegs_med=-0.0022
BIN548 pre1d Q2 edge_lo=-0.0322 edge_hi=-0.0101 n=30 pre_med=-0.0211 leg_mean_c05=0.0249 leg_med=0.0086 hit_gt0=0.567 seg1_n=20 seg1_mean=0.0298 seg2_n=10 seg2_mean=0.0152 takenlegs30_n=191 takenlegs_mean=0.0241 takenlegs_med=0.0088
BIN548 pre1d Q3 edge_lo=-0.0101 edge_hi=0.0049 n=31 pre_med=-0.0026 leg_mean_c05=0.0060 leg_med=0.0034 hit_gt0=0.548 seg1_n=12 seg1_mean=0.0222 seg2_n=19 seg2_mean=-0.0042 takenlegs30_n=165 takenlegs_mean=-0.0034 takenlegs_med=0.0102
BIN548 pre1d Q4 edge_lo=0.0049 edge_hi=0.0178 n=30 pre_med=0.0106 leg_mean_c05=0.0142 leg_med=0.0063 hit_gt0=0.633 seg1_n=14 seg1_mean=0.0216 seg2_n=16 seg2_mean=0.0077 takenlegs30_n=143 takenlegs_mean=-0.0026 takenlegs_med=-0.0031
BIN548 pre1d Q5 edge_lo=0.0178 edge_hi=0.1002 n=31 pre_med=0.0352 leg_mean_c05=0.0556 leg_med=0.0288 hit_gt0=0.710 seg1_n=21 seg1_mean=0.0650 seg2_n=10 seg2_mean=0.0360 takenlegs30_n=242 takenlegs_mean=0.0753 takenlegs_med=0.0485
Q5Q1548 pre1d mean_diff=0.0088 med_diff=-0.0224 weekly_paired_weeks=6 weekly_diff_t=1.074 weekly_diff_mean=0.0267
DIST548 pre5d n=153 mean=-0.0277 p10=-0.0865 p25=-0.0527 med=-0.0280 p75=0.0079 p90=0.0334 gt0pct=0.294 gt10pct=0.007 gt20pct=0.007 spearman_pre_vs_leg=-0.058 | pool_broad n=196964 mean=-0.0041 med=-0.0077 p90=0.0655 gt0pct=0.429 gt10pct=0.049 gt20pct=0.010 | pool_lowcold n=98932 mean=-0.0261 med=-0.0234 p90=0.0307 gt0pct=0.274 gt10pct=0.007 gt20pct=0.001
BIN548 pre5d Q1 edge_lo=-0.2203 edge_hi=-0.0648 n=31 pre_med=-0.0870 leg_mean_c05=0.0352 leg_med=0.0176 hit_gt0=0.645 seg1_n=13 seg1_mean=0.0346 seg2_n=18 seg2_mean=0.0356 takenlegs30_n=220 takenlegs_mean=0.0480 takenlegs_med=0.0102
BIN548 pre5d Q2 edge_lo=-0.0648 edge_hi=-0.0394 n=30 pre_med=-0.0507 leg_mean_c05=0.0377 leg_med=0.0356 hit_gt0=0.633 seg1_n=19 seg1_mean=0.0616 seg2_n=11 seg2_mean=-0.0036 takenlegs30_n=130 takenlegs_mean=-0.0052 takenlegs_med=-0.0050
BIN548 pre5d Q3 edge_lo=-0.0394 edge_hi=-0.0166 n=31 pre_med=-0.0280 leg_mean_c05=0.0150 leg_med=0.0027 hit_gt0=0.548 seg1_n=16 seg1_mean=0.0152 seg2_n=15 seg2_mean=0.0147 takenlegs30_n=98 takenlegs_mean=-0.0104 takenlegs_med=-0.0171
BIN548 pre5d Q4 edge_lo=-0.0166 edge_hi=0.0139 n=30 pre_med=0.0000 leg_mean_c05=0.0260 leg_med=0.0210 hit_gt0=0.733 seg1_n=19 seg1_mean=0.0409 seg2_n=11 seg2_mean=0.0003 takenlegs30_n=182 takenlegs_mean=0.0304 takenlegs_med=0.0250
BIN548 pre5d Q5 edge_lo=0.0139 edge_hi=0.2097 n=31 pre_med=0.0334 leg_mean_c05=0.0346 leg_med=0.0068 hit_gt0=0.613 seg1_n=19 seg1_mean=0.0494 seg2_n=12 seg2_mean=0.0110 takenlegs30_n=240 takenlegs_mean=0.0462 takenlegs_med=0.0104
Q5Q1548 pre5d mean_diff=-0.0006 med_diff=-0.0108 weekly_paired_weeks=7 weekly_diff_t=1.104 weekly_diff_mean=0.0662
DIST548 pre20d n=153 mean=-0.0958 p10=-0.1921 p25=-0.1350 med=-0.0788 p75=-0.0390 p90=-0.0203 gt0pct=0.000 gt10pct=0.000 gt20pct=0.000 gt30pct=0.000 spearman_pre_vs_leg=0.003 | pool_broad n=196728 mean=-0.0149 med=-0.0258 p90=0.1142 gt0pct=0.380 gt10pct=0.117 gt20pct=0.042 gt30pct=0.019 | pool_lowcold n=98932 mean=-0.0896 med=-0.0744 p90=-0.0180 gt0pct=0.000 gt10pct=0.000 gt20pct=0.000 gt30pct=0.000
BIN548 pre20d Q1 edge_lo=-0.4525 edge_hi=-0.1499 n=31 pre_med=-0.1921 leg_mean_c05=0.0572 leg_med=0.0200 hit_gt0=0.710 seg1_n=17 seg1_mean=0.0754 seg2_n=14 seg2_mean=0.0351 takenlegs30_n=259 takenlegs_mean=0.0614 takenlegs_med=0.0125
BIN548 pre20d Q2 edge_lo=-0.1499 edge_hi=-0.1057 n=30 pre_med=-0.1244 leg_mean_c05=0.0197 leg_med=-0.0103 hit_gt0=0.400 seg1_n=18 seg1_mean=0.0184 seg2_n=12 seg2_mean=0.0217 takenlegs30_n=135 takenlegs_mean=0.0024 takenlegs_med=-0.0265
BIN548 pre20d Q3 edge_lo=-0.1057 edge_hi=-0.0628 n=31 pre_med=-0.0788 leg_mean_c05=0.0140 leg_med=0.0125 hit_gt0=0.677 seg1_n=19 seg1_mean=0.0190 seg2_n=12 seg2_mean=0.0059 takenlegs30_n=206 takenlegs_mean=0.0041 takenlegs_med=0.0125
BIN548 pre20d Q4 edge_lo=-0.0628 edge_hi=-0.0313 n=30 pre_med=-0.0446 leg_mean_c05=0.0264 leg_med=0.0187 hit_gt0=0.667 seg1_n=16 seg1_mean=0.0425 seg2_n=14 seg2_mean=0.0080 takenlegs30_n=59 takenlegs_mean=0.0556 takenlegs_med=0.1379
BIN548 pre20d Q5 edge_lo=-0.0313 edge_hi=0.0000 n=31 pre_med=-0.0200 leg_mean_c05=0.0306 leg_med=0.0184 hit_gt0=0.710 seg1_n=16 seg1_mean=0.0579 seg2_n=15 seg2_mean=0.0015 takenlegs30_n=211 takenlegs_mean=0.0243 takenlegs_med=0.0102
Q5Q1548 pre20d mean_diff=-0.0266 med_diff=-0.0017 weekly_paired_weeks=7 weekly_diff_t=0.801 weekly_diff_mean=0.0205
ENTRYDAY548 gap_O_vs_prevC n=153 mean=0.0026 med=0.0000 p10=-0.0122 p90=0.0202 gt0=0.444 gt5pct=0.013 spearman_gap_vs_leg=0.012
ENTRYDAY548 R_t_NOT_pre_signal_overlaps_holding mean=0.0094 med=0.0084 p90=0.0515 gt0=0.641 spearman_Rt_vs_leg=0.361
NOTE leg ret = price ratio-1-0.005 (62 P-chain close/close, 548 close/open); 548 whole-lot f not applied to leg ret; pooled taken legs duplicate across 30 seeds, unique candidate/event level is primary
NOTE quintile edges from candidate/event pre-gain distribution, prespecified; no threshold scan, no rule change adopted
formal_pass=0 (entry chasing audit only; frozen paper-only candidates unchanged)
```

## 读法

1. **62：中位偏动量、尾部不追高，但短期涨幅档内有追高成本。** 入场前1/5/20日涨幅中位0.0030/0.0127/0.0498，高于同日合格池elig[u]的0.0000/-0.0010/-0.0014（mask要求20日分位>0.6的必然结果）；但极端尾部更薄：入场前5日>10%占0.037（池0.057）、20日>20%占0.022（池0.062）、>30%占0.005（池0.027），入场日t涨幅中位0.0000、>5%占0.021、≥9.5%占0.000（封板已剔）——不是买在暴涨/封板后。档内看，入场前5日单调恶化：Q1（中位-0.0334）腿均值0.0209/中位0.0126/胜率0.580，Q5（中位0.0687）腿均值0.0043/中位-0.0059/胜率0.458，Q5-Q1均值差-0.0166、周配对t=-2.745（154周），两段Q5均低于Q1（0.0031/0.0055 vs 0.0305/0.0114），30种子实际腿同向（Q1均值0.0191 vs Q5 0.0004），Spearman=-0.098。入场前1日同向较弱（Q5-Q1=-0.0058、周t=-0.673、Spearman=-0.050）；入场前20日呈U形，Q5腿均值0.0185最高但中位0.0037低于Q1的0.0095、Spearman=-0.011，周配对仅11周不可靠。即追高成本集中在「最近5日已涨」而非20日相对动量本身；据此加过滤属新试、须另行五线+分半，本项不采纳。
2. **548：明确不追高。** 入场前1/5/20日中位-0.0026/-0.0280/-0.0788，20日>0占比0.000（构造），5日>10%占0.007（宽池0.049、低位冷池0.007），与低位冷池分布接近（中位-0.0022/-0.0234/-0.0744），eps转正触发未把入场点推到已涨位置；仅入场前1日>5%占0.046高于低位冷池0.022。入场跳空均值0.0026/中位0.0000/p90 0.0202、>5%占0.013，不是高开追入；t日涨幅中位0.0084与腿收益Spearman=0.361是持有期重叠的机械相关，非信号。档内无单调恶化：入场前5日Q5腿均值0.0346≈Q1的0.0352（中位0.0068<0.0176），20日Q1最深跌档腿均值0.0572最高、Q5为0.0306，1日Q5反而最高0.0556；Spearman均近0（-0.031/-0.058/+0.003），但事件仅153个、周配对6~7周，档间差异不可靠，只支持「无追高证据」不支持反向选档。
3. **判定**：62为温和相对动量入场、非极端追高，唯一确凿的追高成本是入场前5日涨幅最高五分位后续腿近零（扣0.5%均值0.0043、中位为负）；548为低位负涨幅入场、无追高。两候选冻结规则不变。

## 未核实与边界

- 62候选池含elig[t]/~luS[t]的t收盘过滤（基线原口径），入场前涨幅截止u无前视，但候选集合本身用了t信息；548 pubDate盘中披露时刻未核实，入场前涨幅截止t-1与披露时点无关、跳空为t开盘已知量。
- 唯一候选腿与30种子实际腿口径不同（前者每候选一腿、后者槽位竞争后实际成交且跨种子重复），档结论以唯一候选/事件为主、实际腿为同向对照；62窗口末候选腿在2026-11-30截断。
- 五分位为样本内分布边，档间差异（尤其548 n=153、62入场前20日周配对11周）不作显著性外推；封涨/跌停为日线近似，真封单/排队与真实滑点未核实，成本三档为假设值（分档均值随成本加性平移）。
- 面板日收益连乘（|日收益|>25%置0）、精确复权/分红未核实；财报当前快照重述回写泄露未核实（沿用既有边界）。滚动样本外未核实。
- 本项为审计、无新策略格；任何据此改规则（如剔入场前5日Q5）须另计试验并过五线+代码末位奇偶分半后才可报候选。正式主线仍0，两候选paper-only冻结规则不变。

formal_pass=0
