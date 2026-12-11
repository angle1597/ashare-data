# 第311项：62最差10周逐笔复盘——买了什么、为何亏、能否规则提前排除

## P2 固定表（数字从 output.txt 原样复制）

| 项目 | 内容 |
|---|---|
| 样本数 | 30 种子选种子中位路径：seed=23（0.5% 终值 2.534，30 种子中位 2.535）；该路径 673 笔、303 周；最差 10 周涉及去重持仓 95 笔，其中净亏 55 笔 |
| 区间 | 2021-01-04～2026-11-30（1431 交易日）；数据 2020-09-28～2026-12-08，T=1500，N=3446 |
| 宇宙与 ST/退市口径 | 沪深主板（600/601/603/605/000/001/002/003）含退市；point-in-time isST 逐日剔除（bs_aligned_v2）；上市≥120日、价≥3元、近60日无 \|R\|>25% |
| 入场离场 | T 收盘信号、T+1 收盘买（入场日 eligible/有成交/非涨停封板）、持 10 交易日收盘卖（跌停封板/停牌顺延）、8 槽等权；冷门 r20 分位>0.6 ∩ amt20 分位≤0.2 ∩ off60 分位≤0.2；门=主板等权水平在 20 日均线上方，门关不新开仓 |
| 成本 0.25% 终值中位 (p10, p90) | 3.119 (2.680, 3.620)；种子中位路径 3.116 |
| 成本 0.5% 终值中位 (p10, p90) | 2.535 (2.185, 2.947)；种子中位路径 2.534，最大回撤 -0.205，平均占用 4.71 槽 |
| 成本 1% 终值中位 (p10, p90) | 1.676 (1.453, 1.960)；种子中位路径 1.676 |
| 最差10周（0.5%，ISO周） | -0.0871, -0.0682, -0.0681, -0.0638, -0.0526, -0.0508, -0.0470, -0.0432, -0.0418, -0.0403 |
| 可排除判定（固定清单，见下） | 95 笔去重持仓：0旗 57、1旗 30、≥2旗 8；55 笔净亏中 0旗 38、1旗 15、≥2旗仅 2 |
| 全样本基率（同路径 673 笔，0.5% 净） | 0旗 n=414 均值 0.0110 胜率 0.498；1旗 n=218 均值 0.0162 胜率 0.569；≥2旗 n=41 均值 0.0319 胜率 0.610；全体均值 0.0140 胜率 0.527 |
| 对照 | 每周主板等权 benchEQW 见下表；最差周 bench 同步为负者 10/10（-0.0041～-0.0590） |
| 结论一句 | 最差10周主要是系统性下跌周里冷门仓的集中回撤（门关后存量仓仍持有到期、无法躲），入场前可见特征几乎排除不了：55 笔净亏仅 2 笔达 ≥2旗，且全样本 ≥2旗反而是均值最高的一组（0.0319）——按这张清单排除会先杀掉赢家，不事后调参则无可排除规则。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-311 && python3 run.py > output.txt`（约 10 秒；数据 `~/workspace/18w-work/data/cache_full5_v2.npz`＋`~/workspace/18w-work/bs_aligned_v2.npz`，引擎与 helper-292 的 A 臂一致，30 种子中位 2.535 复现）。

## 方法（防事后调参）

- 路径在看周之前定死：30 种子中 0.5% 终值最接近中位者（seed=23），不是挑最差的种子。
- 「可排除」清单 8 面旗，阈值是通用纪律值、未按这 10 周调过，只用入场收盘前可见信息（分位/特征取信号日=入场前一日，入场日价格与当日涨跌在收盘买入时可见）：低价<5元；极冷 amt20 分位≤0.05；深回撤 off60≤-0.40；追高 r20>0.15；信号日放量>2.5倍20日均量；近5日封跌停≥1；近60日有 ST 日；入场日跌≤-5%。≥2旗判「可排除」，1旗「弱信号」，0旗「不可排除」。
- 换手无股本数据，用 amt20（20日均成交额，万元）及分位代流动性；财报不在引擎缓存、`fin_bs.parquet` 沙箱无 pyarrow 读不了，逐笔标「未核实」，不编。股票名为 meta.csv 现名，入场时名称可能不同（如现名带 ST 者入场日 ST_ent=False，以 point-in-time isST 为准）。
- week_seg = 持仓与该周重叠段的价格涨跌（近似贡献，不含槽位权重与成本时点）；trade_net 为整笔 0.5% 净收益。

## 最差10周总览

| # | 周 | 日期 | 周收益 | benchEQW | 门开天数 | 均占用 | 持仓/新入场 |
|---|---|---|---|---|---|---|---|
| 1 | 2024-W16 | 2024-04-15..2024-04-19 | -0.0871 | -0.0438 | 0/5 | 3.8 | 5/0 |
| 2 | 2022-W28 | 2022-07-11..2022-07-15 | -0.0682 | -0.0248 | 3/5 | 7.2 | 15/7 |
| 3 | 2022-W51 | 2022-12-19..2022-12-23 | -0.0681 | -0.0477 | 0/5 | 8.0 | 8/0 |
| 4 | 2024-W34 | 2024-08-19..2024-08-23 | -0.0638 | -0.0365 | 0/5 | 8.0 | 8/0 |
| 5 | 2024-W15 | 2024-04-08..2024-04-12 | -0.0526 | -0.0280 | 1/5 | 6.6 | 10/2 |
| 6 | 2024-W41 | 2024-10-08..2024-10-11 | -0.0508 | -0.0590 | 4/4 | 8.0 | 14/6 |
| 7 | 2025-W13 | 2025-03-24..2025-03-28 | -0.0470 | -0.0240 | 1/5 | 6.8 | 11/3 |
| 8 | 2023-W49 | 2023-12-04..2023-12-08 | -0.0432 | -0.0233 | 1/5 | 6.4 | 8/0 |
| 9 | 2026-W17 | 2026-04-20..2026-04-24 | -0.0418 | -0.0041 | 5/5 | 8.0 | 16/8 |
| 10 | 2021-W30 | 2021-07-26..2021-07-30 | -0.0403 | -0.0331 | 0/5 | 2.4 | 5/0 |

## 逐笔明细（output.txt 原样，含代码/入场日/收益/特征/旗/判定）

```text
WORST#1 2024-W16 2024-04-15..2024-04-19 week_ret0.5%=-0.0871 benchEQW=-0.0438 gate_open_days=0/5 occ_mean=3.8 held=5 entered=0
  sz002743 ST富煌 ent=2024-04-01 ex=2024-04-17 trade_net0.5%=-0.1022 week_seg=-0.0833 price_ent=4.63 amt20=4090万 amt_pct=0.190 r20=0.075 off60=-0.253 ST_ent=False ST60=0 财报=未核实 flags=['低价4.63<5'] verdict=弱信号(1旗)
  sz001331 胜通能源 ent=2024-04-02 ex=2024-04-18 trade_net0.5%=-0.1992 week_seg=-0.2017 price_ent=6.03 amt20=1225万 amt_pct=0.004 r20=0.083 off60=-0.282 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.004<=0.05'] verdict=弱信号(1旗)
  sz002909 集泰股份 ent=2024-04-03 ex=2024-04-19 trade_net0.5%=-0.1766 week_seg=-0.1304 price_ent=6.12 amt20=3644万 amt_pct=0.148 r20=0.141 off60=-0.255 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600539 狮头股份 ent=2024-04-09 ex=2024-04-23 trade_net0.5%=-0.1926 week_seg=-0.1728 price_ent=5.17 amt20=2559万 amt_pct=0.062 r20=0.106 off60=-0.319 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603980 吉华集团 ent=2024-04-09 ex=2024-04-23 trade_net0.5%=-0.1158 week_seg=-0.0753 price_ent=3.88 amt20=2958万 amt_pct=0.082 r20=0.094 off60=-0.285 ST_ent=False ST60=0 财报=未核实 flags=['低价3.88<5'] verdict=弱信号(1旗)

WORST#2 2022-W28 2022-07-11..2022-07-15 week_ret0.5%=-0.0682 benchEQW=-0.0248 gate_open_days=3/5 occ_mean=7.2 held=15 entered=7
  sh605289 罗曼股份 ent=2022-06-27 ex=2022-07-11 trade_net0.5%=-0.0665 week_seg=-0.0231 price_ent=14.05 amt20=2885万 amt_pct=0.133 r20=0.094 off60=-0.292 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600829 人民同泰 ent=2022-06-28 ex=2022-07-12 trade_net0.5%=-0.0297 week_seg=0.0048 price_ent=6.48 amt20=3548万 amt_pct=0.171 r20=0.136 off60=-0.214 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002835 同为股份 ent=2022-06-28 ex=2022-07-12 trade_net0.5%=-0.0826 week_seg=-0.0822 price_ent=10.05 amt20=2047万 amt_pct=0.076 r20=0.099 off60=-0.244 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002877 智能自控 ent=2022-06-28 ex=2022-07-12 trade_net0.5%=-0.0624 week_seg=-0.0361 price_ent=6.79 amt20=2982万 amt_pct=0.137 r20=0.099 off60=-0.227 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002306 ST云网 ent=2022-06-28 ex=2022-07-12 trade_net0.5%=-0.0595 week_seg=-0.0127 price_ent=3.30 amt20=3432万 amt_pct=0.162 r20=0.094 off60=-0.250 ST_ent=False ST60=0 财报=未核实 flags=['低价3.30<5'] verdict=弱信号(1旗)
  sz002173 创新医疗 ent=2022-06-30 ex=2022-07-14 trade_net0.5%=-0.0034 week_seg=0.0099 price_ent=6.13 amt20=4083万 amt_pct=0.191 r20=0.122 off60=-0.382 ST_ent=False ST60=0 财报=未核实 flags=['放量3.3x>2.5'] verdict=弱信号(1旗)
  sz002811 郑中设计 ent=2022-06-30 ex=2022-07-14 trade_net0.5%=-0.1000 week_seg=0.0085 price_ent=9.16 amt20=3421万 amt_pct=0.154 r20=0.064 off60=-0.284 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600605 汇通能源 ent=2022-07-04 ex=2022-07-18 trade_net0.5%=-0.0196 week_seg=-0.0544 price_ent=8.24 amt20=1434万 amt_pct=0.028 r20=0.063 off60=-0.258 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.028<=0.05'] verdict=弱信号(1旗)
  sz002846 英联股份 ent=2022-07-11 ex=2022-07-25 trade_net0.5%=0.0216 week_seg=-0.0345 price_ent=6.38 amt20=4155万 amt_pct=0.190 r20=0.063 off60=-0.271 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002688 金河生物 ent=2022-07-13 ex=2022-07-27 trade_net0.5%=0.0013 week_seg=-0.0335 price_ent=4.78 amt20=3596万 amt_pct=0.159 r20=0.023 off60=-0.212 ST_ent=False ST60=0 财报=未核实 flags=['低价4.78<5'] verdict=弱信号(1旗)
  sh603106 恒银科技 ent=2022-07-13 ex=2022-07-27 trade_net0.5%=0.0048 week_seg=-0.1016 price_ent=5.12 amt20=3225万 amt_pct=0.136 r20=0.020 off60=-0.219 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600593 大连圣亚 ent=2022-07-13 ex=2022-07-27 trade_net0.5%=0.1169 week_seg=-0.0430 price_ent=13.95 amt20=4259万 amt_pct=0.197 r20=0.056 off60=-0.257 ST_ent=False ST60=23 财报=未核实 flags=['近60日ST23日'] verdict=弱信号(1旗)
  sh605188 国光连锁 ent=2022-07-13 ex=2022-07-27 trade_net0.5%=0.0466 week_seg=-0.0122 price_ent=7.37 amt20=1449万 amt_pct=0.031 r20=0.030 off60=-0.213 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.031<=0.05'] verdict=弱信号(1旗)
  sz002713 东易日盛 ent=2022-07-14 ex=2022-07-28 trade_net0.5%=-0.0142 week_seg=-0.0998 price_ent=5.06 amt20=3855万 amt_pct=0.177 r20=0.051 off60=-0.338 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz000679 大连友谊 ent=2022-07-14 ex=2022-07-28 trade_net0.5%=0.0492 week_seg=-0.0354 price_ent=4.24 amt20=4174万 amt_pct=0.196 r20=0.108 off60=-0.331 ST_ent=False ST60=0 财报=未核实 flags=['低价4.24<5'] verdict=弱信号(1旗)

WORST#3 2022-W51 2022-12-19..2022-12-23 week_ret0.5%=-0.0681 benchEQW=-0.0477 gate_open_days=0/5 occ_mean=8.0 held=8 entered=0
  sh603836 海程邦达 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=-0.0410 week_seg=-0.0695 price_ent=11.84 amt20=2241万 amt_pct=0.077 r20=0.045 off60=-0.226 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh605555 德昌股份 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=-0.0745 week_seg=-0.0602 price_ent=11.84 amt20=2055万 amt_pct=0.065 r20=0.031 off60=-0.193 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002319 乐通股份 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=0.0043 week_seg=-0.1433 price_ent=12.90 amt20=2745万 amt_pct=0.113 r20=0.075 off60=-0.241 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002394 联发股份 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=0.0080 week_seg=-0.0517 price_ent=7.71 amt20=2736万 amt_pct=0.112 r20=0.052 off60=-0.200 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002774 快意电梯 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=-0.0776 week_seg=-0.0515 price_ent=7.02 amt20=1812万 amt_pct=0.047 r20=0.039 off60=-0.188 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.047<=0.05'] verdict=弱信号(1旗)
  sz003041 真爱美家 ent=2022-12-13 ex=2022-12-27 trade_net0.5%=-0.0173 week_seg=-0.0084 price_ent=14.60 amt20=2750万 amt_pct=0.114 r20=0.055 off60=-0.182 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002884 凌霄泵业 ent=2022-12-14 ex=2022-12-28 trade_net0.5%=-0.0243 week_seg=-0.0682 price_ent=16.62 amt20=2149万 amt_pct=0.071 r20=0.025 off60=-0.182 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600180 *ST瑞茂 ent=2022-12-14 ex=2022-12-28 trade_net0.5%=-0.0704 week_seg=-0.0895 price_ent=6.12 amt20=4074万 amt_pct=0.199 r20=0.037 off60=-0.218 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

WORST#4 2024-W34 2024-08-19..2024-08-23 week_ret0.5%=-0.0638 benchEQW=-0.0365 gate_open_days=0/5 occ_mean=8.0 held=8 entered=0
  sz002802 洪汇新材 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=0.0235 week_seg=-0.0448 price_ent=8.06 amt20=1300万 amt_pct=0.067 r20=0.024 off60=-0.327 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002900 哈三联 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0483 week_seg=-0.0836 price_ent=8.78 amt20=2234万 amt_pct=0.197 r20=0.037 off60=-0.306 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603208 江山欧派 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0667 week_seg=-0.0474 price_ent=17.67 amt20=1707万 amt_pct=0.122 r20=0.035 off60=-0.389 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002631 德尔未来 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=0.0479 week_seg=-0.0722 price_ent=3.78 amt20=1620万 amt_pct=0.108 r20=0.093 off60=-0.277 ST_ent=False ST60=0 财报=未核实 flags=['低价3.78<5'] verdict=弱信号(1旗)
  sz002868 绿康生化 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0678 week_seg=-0.0791 price_ent=12.90 amt20=2151万 amt_pct=0.187 r20=0.036 off60=-0.294 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz000929 兰州黄河 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0383 week_seg=-0.0730 price_ent=6.01 amt20=2161万 amt_pct=0.187 r20=0.057 off60=-0.291 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh605366 宏柏新材 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0295 week_seg=-0.0526 price_ent=5.30 amt20=1496万 amt_pct=0.091 r20=0.015 off60=-0.280 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600714 金瑞矿业 ent=2024-08-15 ex=2024-08-29 trade_net0.5%=-0.0381 week_seg=-0.0532 price_ent=7.24 amt20=1749万 amt_pct=0.129 r20=0.014 off60=-0.396 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

WORST#5 2024-W15 2024-04-08..2024-04-12 week_ret0.5%=-0.0526 benchEQW=-0.0280 gate_open_days=1/5 occ_mean=6.6 held=10 entered=2
  sh603192 汇得科技 ent=2024-03-22 ex=2024-04-09 trade_net0.5%=0.0531 week_seg=-0.0243 price_ent=15.15 amt20=2516万 amt_pct=0.052 r20=0.163 off60=-0.339 ST_ent=False ST60=0 财报=未核实 flags=['追高r20=0.16>0.15'] verdict=弱信号(1旗)
  sz000626 远大控股 ent=2024-03-22 ex=2024-04-09 trade_net0.5%=0.0446 week_seg=-0.0150 price_ent=5.64 amt20=3201万 amt_pct=0.100 r20=0.150 off60=-0.236 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh605055 迎丰股份 ent=2024-03-25 ex=2024-04-10 trade_net0.5%=-0.0012 week_seg=-0.0772 price_ent=5.24 amt20=2509万 amt_pct=0.052 r20=0.105 off60=-0.284 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002633 申科股份 ent=2024-03-26 ex=2024-04-11 trade_net0.5%=-0.0408 week_seg=-0.0691 price_ent=8.10 amt20=2820万 amt_pct=0.077 r20=0.048 off60=-0.334 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600421 退市华嵘 ent=2024-03-26 ex=2024-04-11 trade_net0.5%=-0.0795 week_seg=-0.0399 price_ent=4.16 amt20=2348万 amt_pct=0.045 r20=0.268 off60=-0.294 ST_ent=False ST60=0 财报=未核实 flags=['低价4.16<5', '极冷amt分位0.045<=0.05', '追高r20=0.27>0.15', '放量3.6x>2.5', '入场日跌-7.56%<=-5%'] verdict=可排除(>=2旗)
  sz002743 ST富煌 ent=2024-04-01 ex=2024-04-17 trade_net0.5%=-0.1022 week_seg=-0.0277 price_ent=4.63 amt20=4090万 amt_pct=0.190 r20=0.075 off60=-0.253 ST_ent=False ST60=0 财报=未核实 flags=['低价4.63<5'] verdict=弱信号(1旗)
  sz001331 胜通能源 ent=2024-04-02 ex=2024-04-18 trade_net0.5%=-0.1992 week_seg=-0.0622 price_ent=6.03 amt20=1225万 amt_pct=0.004 r20=0.083 off60=-0.282 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.004<=0.05'] verdict=弱信号(1旗)
  sz002909 集泰股份 ent=2024-04-03 ex=2024-04-19 trade_net0.5%=-0.1766 week_seg=-0.0474 price_ent=6.12 amt20=3644万 amt_pct=0.148 r20=0.141 off60=-0.255 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600539 狮头股份 ent=2024-04-09 ex=2024-04-23 trade_net0.5%=-0.1926 week_seg=-0.0484 price_ent=5.17 amt20=2559万 amt_pct=0.062 r20=0.106 off60=-0.319 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603980 吉华集团 ent=2024-04-09 ex=2024-04-23 trade_net0.5%=-0.1158 week_seg=-0.0077 price_ent=3.88 amt20=2958万 amt_pct=0.082 r20=0.094 off60=-0.285 ST_ent=False ST60=0 财报=未核实 flags=['低价3.88<5'] verdict=弱信号(1旗)

WORST#6 2024-W41 2024-10-08..2024-10-11 week_ret0.5%=-0.0508 benchEQW=-0.0590 gate_open_days=4/4 occ_mean=8.0 held=14 entered=6
  sh600538 国发股份 ent=2024-09-19 ex=2024-10-10 trade_net0.5%=0.1374 week_seg=-0.0450 price_ent=3.16 amt20=1571万 amt_pct=0.118 r20=-0.006 off60=-0.274 ST_ent=False ST60=0 财报=未核实 flags=['低价3.16<5'] verdict=弱信号(1旗)
  sz002350 北京科锐 ent=2024-09-19 ex=2024-10-10 trade_net0.5%=0.1373 week_seg=-0.0212 price_ent=4.85 amt20=1940万 amt_pct=0.175 r20=-0.012 off60=-0.266 ST_ent=False ST60=0 财报=未核实 flags=['低价4.85<5'] verdict=弱信号(1旗)
  sz002890 弘宇股份 ent=2024-09-19 ex=2024-10-10 trade_net0.5%=0.1458 week_seg=-0.0165 price_ent=8.29 amt20=968万 amt_pct=0.029 r20=-0.025 off60=-0.246 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.029<=0.05'] verdict=弱信号(1旗)
  sh603277 银都股份 ent=2024-09-20 ex=2024-10-11 trade_net0.5%=0.0169 week_seg=-0.0924 price_ent=16.62 amt20=1730万 amt_pct=0.135 r20=0.012 off60=-0.220 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603519 立霸股份 ent=2024-09-20 ex=2024-10-11 trade_net0.5%=0.2052 week_seg=-0.0198 price_ent=9.42 amt20=979万 amt_pct=0.030 r20=0.007 off60=-0.317 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.030<=0.05'] verdict=弱信号(1旗)
  sh603898 好莱客 ent=2024-09-20 ex=2024-10-11 trade_net0.5%=0.1028 week_seg=-0.0602 price_ent=7.33 amt20=1200万 amt_pct=0.058 r20=0.010 off60=-0.243 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600644 乐山电力 ent=2024-09-23 ex=2024-10-14 trade_net0.5%=0.1281 week_seg=-0.0556 price_ent=5.41 amt20=1985万 amt_pct=0.176 r20=0.006 off60=-0.238 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz001258 立新能源 ent=2024-09-23 ex=2024-10-14 trade_net0.5%=0.1135 week_seg=-0.0668 price_ent=5.74 amt20=1754万 amt_pct=0.137 r20=0.009 off60=-0.233 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603838 四通股份 ent=2024-10-10 ex=2024-10-24 trade_net0.5%=0.2065 week_seg=-0.0185 price_ent=4.87 amt20=2990万 amt_pct=0.102 r20=0.218 off60=-0.202 ST_ent=False ST60=0 财报=未核实 flags=['低价4.87<5', '追高r20=0.22>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)
  sz001322 箭牌家居 ent=2024-10-10 ex=2024-10-24 trade_net0.5%=0.0295 week_seg=-0.0369 price_ent=8.40 amt20=3595万 amt_pct=0.150 r20=0.185 off60=-0.158 ST_ent=False ST60=0 财报=未核实 flags=['追高r20=0.18>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)
  sz002575 群兴玩具 ent=2024-10-10 ex=2024-10-24 trade_net0.5%=0.2694 week_seg=0.0998 price_ent=4.81 amt20=3413万 amt_pct=0.139 r20=0.202 off60=-0.155 ST_ent=False ST60=0 财报=未核实 flags=['低价4.81<5', '追高r20=0.20>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)
  sh603839 安正时尚 ent=2024-10-11 ex=2024-10-25 trade_net0.5%=0.0807 week_seg=0.0000 price_ent=4.90 amt20=2451万 amt_pct=0.054 r20=0.184 off60=-0.171 ST_ent=False ST60=0 财报=未核实 flags=['低价4.90<5', '追高r20=0.18>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)
  sz000789 万年青 ent=2024-10-11 ex=2024-10-25 trade_net0.5%=0.0644 week_seg=0.0000 price_ent=5.04 amt20=4247万 amt_pct=0.182 r20=0.191 off60=-0.159 ST_ent=False ST60=0 财报=未核实 flags=['追高r20=0.19>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)
  sh603021 *ST华鹏 ent=2024-10-11 ex=2024-10-25 trade_net0.5%=0.7988 week_seg=0.0000 price_ent=3.16 amt20=3295万 amt_pct=0.116 r20=0.188 off60=-0.161 ST_ent=False ST60=0 财报=未核实 flags=['低价3.16<5', '追高r20=0.19>0.15', '近5日封跌停1次'] verdict=可排除(>=2旗)

WORST#7 2025-W13 2025-03-24..2025-03-28 week_ret0.5%=-0.0470 benchEQW=-0.0240 gate_open_days=1/5 occ_mean=6.8 held=11 entered=3
  sh603177 德创环保 ent=2025-03-11 ex=2025-03-25 trade_net0.5%=-0.0374 week_seg=-0.0539 price_ent=8.34 amt20=4586万 amt_pct=0.155 r20=0.051 off60=-0.235 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603057 紫燕食品 ent=2025-03-11 ex=2025-03-25 trade_net0.5%=0.0417 week_seg=0.0005 price_ent=19.06 amt20=4327万 amt_pct=0.137 r20=0.040 off60=-0.203 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600421 退市华嵘 ent=2025-03-11 ex=2025-03-25 trade_net0.5%=0.0712 week_seg=0.1669 price_ent=3.41 amt20=5125万 amt_pct=0.182 r20=0.053 off60=-0.314 ST_ent=False ST60=0 财报=未核实 flags=['低价3.41<5'] verdict=弱信号(1旗)
  sz002633 申科股份 ent=2025-03-11 ex=2025-03-26 trade_net0.5%=0.0725 week_seg=-0.2025 price_ent=11.62 amt20=4358万 amt_pct=0.141 r20=0.035 off60=-0.232 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz000929 兰州黄河 ent=2025-03-17 ex=2025-03-31 trade_net0.5%=-0.0794 week_seg=-0.0542 price_ent=7.26 amt20=5418万 amt_pct=0.183 r20=0.167 off60=-0.256 ST_ent=False ST60=0 财报=未核实 flags=['追高r20=0.17>0.15'] verdict=弱信号(1旗)
  sz003030 祖名股份 ent=2025-03-17 ex=2025-03-31 trade_net0.5%=-0.0627 week_seg=0.0049 price_ent=16.99 amt20=5532万 amt_pct=0.189 r20=0.078 off60=-0.291 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002887 绿茵生态 ent=2025-03-17 ex=2025-03-31 trade_net0.5%=-0.0376 week_seg=-0.0394 price_ent=7.66 amt20=4388万 amt_pct=0.127 r20=0.068 off60=-0.207 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002963 豪尔赛 ent=2025-03-17 ex=2025-03-31 trade_net0.5%=-0.1038 week_seg=-0.0678 price_ent=12.15 amt20=3992万 amt_pct=0.102 r20=0.061 off60=-0.203 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600421 退市华嵘 ent=2025-03-26 ex=2025-04-10 trade_net0.5%=-0.2275 week_seg=0.0479 price_ent=3.55 amt20=3047万 amt_pct=0.041 r20=0.037 off60=-0.200 ST_ent=False ST60=0 财报=未核实 flags=['低价3.55<5', '极冷amt分位0.041<=0.05', '放量3.5x>2.5'] verdict=可排除(>=2旗)
  sh603001 奥康国际 ent=2025-03-26 ex=2025-04-10 trade_net0.5%=-0.1045 week_seg=-0.0271 price_ent=5.53 amt20=4907万 amt_pct=0.133 r20=0.083 off60=-0.273 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002082 ST万邦 ent=2025-03-26 ex=2025-04-10 trade_net0.5%=-0.0973 week_seg=0.0016 price_ent=6.07 amt20=5473万 amt_pct=0.161 r20=0.050 off60=-0.214 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

WORST#8 2023-W49 2023-12-04..2023-12-08 week_ret0.5%=-0.0432 benchEQW=-0.0233 gate_open_days=1/5 occ_mean=6.4 held=8 entered=0
  sh603226 菲林格尔 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=0.0356 week_seg=0.0016 price_ent=6.16 amt20=1970万 amt_pct=0.050 r20=0.119 off60=-0.183 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.050<=0.05'] verdict=弱信号(1旗)
  sz002696 百洋股份 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=0.0102 week_seg=-0.0305 price_ent=6.57 amt20=3044万 amt_pct=0.151 r20=0.078 off60=-0.237 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603216 梦天家居 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.0667 week_seg=-0.0554 price_ent=13.45 amt20=1595万 amt_pct=0.022 r20=0.095 off60=-0.169 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.022<=0.05'] verdict=弱信号(1旗)
  sz001223 欧克科技 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.1138 week_seg=-0.0609 price_ent=35.40 amt20=2067万 amt_pct=0.059 r20=0.093 off60=-0.277 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603180 金牌家居 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.0418 week_seg=-0.0295 price_ent=26.63 amt20=3113万 amt_pct=0.157 r20=0.080 off60=-0.165 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002798 帝欧水华 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.0602 week_seg=-0.0313 price_ent=6.88 amt20=2404万 amt_pct=0.092 r20=0.112 off60=-0.153 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002980 华盛昌 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.0576 week_seg=-0.0466 price_ent=20.33 amt20=1761万 amt_pct=0.034 r20=0.081 off60=-0.286 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.034<=0.05'] verdict=弱信号(1旗)
  sh603377 ST东时 ent=2023-11-24 ex=2023-12-08 trade_net0.5%=-0.0288 week_seg=-0.0464 price_ent=5.47 amt20=3429万 amt_pct=0.187 r20=0.074 off60=-0.252 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

WORST#9 2026-W17 2026-04-20..2026-04-24 week_ret0.5%=-0.0418 benchEQW=-0.0041 gate_open_days=5/5 occ_mean=8.0 held=16 entered=8
  sh605188 国光连锁 ent=2026-04-08 ex=2026-04-22 trade_net0.5%=-0.0184 week_seg=-0.0309 price_ent=17.17 amt20=5855万 amt_pct=0.163 r20=-0.031 off60=-0.292 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002774 快意电梯 ent=2026-04-08 ex=2026-04-22 trade_net0.5%=0.0826 week_seg=0.0856 price_ent=10.85 amt20=5676万 amt_pct=0.152 r20=-0.047 off60=-0.359 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh600119 *ST长投 ent=2026-04-08 ex=2026-04-22 trade_net0.5%=0.0017 week_seg=0.0134 price_ent=6.00 amt20=3234万 amt_pct=0.030 r20=-0.059 off60=-0.327 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.030<=0.05'] verdict=弱信号(1旗)
  sh603718 *ST海利 ent=2026-04-08 ex=2026-04-22 trade_net0.5%=-0.1528 week_seg=-0.0766 price_ent=4.67 amt20=5571万 amt_pct=0.147 r20=-0.054 off60=-0.363 ST_ent=False ST60=0 财报=未核实 flags=['低价4.67<5'] verdict=弱信号(1旗)
  sz000607 华媒控股 ent=2026-04-10 ex=2026-04-24 trade_net0.5%=-0.0322 week_seg=-0.0248 price_ent=4.04 amt20=5952万 amt_pct=0.169 r20=-0.059 off60=-0.291 ST_ent=False ST60=0 财报=未核实 flags=['低价4.04<5'] verdict=弱信号(1旗)
  sh600088 中视传媒 ent=2026-04-10 ex=2026-04-24 trade_net0.5%=-0.0425 week_seg=-0.0382 price_ent=14.65 amt20=4709万 amt_pct=0.098 r20=-0.047 off60=-0.271 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh605337 李子园 ent=2026-04-10 ex=2026-04-24 trade_net0.5%=0.0014 week_seg=-0.0000 price_ent=10.94 amt20=3662万 amt_pct=0.046 r20=-0.057 off60=-0.274 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.046<=0.05'] verdict=弱信号(1旗)
  sh600327 大东方 ent=2026-04-10 ex=2026-04-24 trade_net0.5%=-0.0632 week_seg=-0.0462 price_ent=3.95 amt20=5054万 amt_pct=0.118 r20=-0.056 off60=-0.277 ST_ent=False ST60=0 财报=未核实 flags=['低价3.95<5'] verdict=弱信号(1旗)
  sz002830 名雕股份 ent=2026-04-22 ex=2026-05-11 trade_net0.5%=0.0671 week_seg=-0.0677 price_ent=15.96 amt20=2998万 amt_pct=0.031 r20=0.098 off60=-0.384 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.031<=0.05'] verdict=弱信号(1旗)
  sh600119 *ST长投 ent=2026-04-22 ex=2026-05-11 trade_net0.5%=0.0645 week_seg=0.0066 price_ent=6.04 amt20=3521万 amt_pct=0.055 r20=0.125 off60=-0.294 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz001360 南矿集团 ent=2026-04-22 ex=2026-05-11 trade_net0.5%=0.0298 week_seg=-0.0668 price_ent=21.55 amt20=5058万 amt_pct=0.139 r20=0.110 off60=-0.295 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603155 新亚强 ent=2026-04-22 ex=2026-05-11 trade_net0.5%=0.1080 week_seg=-0.0126 price_ent=10.97 amt20=3703万 amt_pct=0.060 r20=0.117 off60=-0.253 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603630 拉芳家化 ent=2026-04-24 ex=2026-05-13 trade_net0.5%=-0.0438 week_seg=0.0000 price_ent=16.50 amt20=4383万 amt_pct=0.104 r20=0.041 off60=-0.334 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh605151 西上海 ent=2026-04-24 ex=2026-05-13 trade_net0.5%=0.1342 week_seg=0.0000 price_ent=19.83 amt20=3615万 amt_pct=0.060 r20=0.073 off60=-0.264 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002088 鲁阳节能 ent=2026-04-24 ex=2026-05-13 trade_net0.5%=-0.0492 week_seg=0.0000 price_ent=10.19 amt20=3373万 amt_pct=0.049 r20=0.027 off60=-0.261 ST_ent=False ST60=0 财报=未核实 flags=['极冷amt分位0.049<=0.05'] verdict=弱信号(1旗)
  sz002856 *ST美芝 ent=2026-04-24 ex=2026-05-13 trade_net0.5%=0.3011 week_seg=0.0000 price_ent=12.48 amt20=6102万 amt_pct=0.198 r20=0.030 off60=-0.284 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

WORST#10 2021-W30 2021-07-26..2021-07-30 week_ret0.5%=-0.0403 benchEQW=-0.0331 gate_open_days=0/5 occ_mean=2.4 held=5 entered=0
  sz003011 海象新材 ent=2021-07-12 ex=2021-07-26 trade_net0.5%=-0.1055 week_seg=-0.0401 price_ent=32.44 amt20=2089万 amt_pct=0.187 r20=0.012 off60=-0.250 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz000430 张家界 ent=2021-07-13 ex=2021-07-27 trade_net0.5%=-0.0473 week_seg=-0.1124 price_ent=5.44 amt20=1727万 amt_pct=0.148 r20=0.017 off60=-0.206 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sz002165 红宝丽 ent=2021-07-13 ex=2021-07-27 trade_net0.5%=-0.0320 week_seg=-0.0389 price_ent=4.82 amt20=2156万 amt_pct=0.195 r20=0.019 off60=-0.198 ST_ent=False ST60=0 财报=未核实 flags=['低价4.82<5'] verdict=弱信号(1旗)
  sh603089 正裕工业 ent=2021-07-19 ex=2021-08-02 trade_net0.5%=-0.0316 week_seg=-0.0708 price_ent=9.02 amt20=2119万 amt_pct=0.191 r20=0.050 off60=-0.210 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)
  sh603758 秦安股份 ent=2021-07-21 ex=2021-08-04 trade_net0.5%=-0.0183 week_seg=-0.0522 price_ent=7.24 amt20=1617万 amt_pct=0.133 r20=0.032 off60=-0.208 ST_ent=False ST60=0 财报=未核实 flags=[] verdict=不可排除(0旗)

```

## 解读与限制


- **为何亏**：10 周 benchEQW 全为负，组合周收益约为 bench 的 1.5～2 倍（冷门小票 beta＋8 槽集中）；最差周 2024-W16（-0.0871）门全周关、新入场 0，亏的是门关前已买的 5 只存量仓（整笔净 -0.1022～-0.1992），门只能挡新仓、挡不住存量。2024-W41（-0.0508）相反：9·24 行情后追高入场（r20 0.18～0.22、近5日封跌停）整笔反而全赚，亏在周内回吐——周收益差≠整笔亏。
- **能否提前排除**：不能（按固定清单）。净亏 55 笔中 38 笔 0旗、15 笔 1旗、仅 2 笔 ≥2旗（2024-03-26 退市华嵘 5旗净 -0.0795、2025-03-26 退市华嵘 3旗净 -0.2275，同一只低价极冷放量票两次入选是唯一重复面孔）；且全样本 ≥2旗组均值 0.0319、胜率 0.610 为三组最高，排除它先伤收益。单旗里低价/极冷在最差周出现多，但基率上 1旗组均值（0.0162）也高于 0旗组（0.0110），同样不可用作排除规则。
- 真正的结构性问题不是选股特征，而是**存量仓在门关周的暴露**与 8 槽集中；要改只能改离场/仓位规则（如门关减仓），那是新假设、须单独回测计数试验，本项不事后加规则。
- 限制：单一种子中位路径（换种子最差周集合会变）；财报未核实，财报雷（如业绩预告）不在判定内；收盘价成交滑点未核实；week_seg 为近似贡献。纸面研究，不动真钱、不下单。
