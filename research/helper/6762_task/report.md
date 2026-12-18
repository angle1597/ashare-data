# 6762_task 12-14~18五日赢家持续性实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 共同3189只,top30 | 2026-12-14~12-18 | 主板日线增量gap文件;isST缺失fail-closed,ST身份未核实 | 无入场离场,描述性实查 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 五日中位-1.099%,≥50%仅1只(sh600376 +56.30%名称未核实),top30在12-18中位+6.158%且11只≥9.8%;已涨后追入历史已证伪,不推荐不下单,isST缺失 |

可复跑命令: `python3 run.py`（读本地 ~/workspace/data-3y/gap_20261214~18.csv）

## 脚本输出（原样）
```
common=3189 median_5d=-1.099% ge50=1 ge30=8 le-20=21
top1 sh600376 ret5d=56.30% pct1218=6.59% close=3.720
top2 sz002467 ret5d=46.96% pct1218=3.76% close=7.730
top3 sz002045 ret5d=40.94% pct1218=9.97% close=13.460
top4 sh600877 ret5d=34.73% pct1218=3.36% close=14.160
top5 sh603400 ret5d=34.53% pct1218=6.29% close=41.730
top6 sh600719 ret5d=33.12% pct1218=10.07% close=8.200
top7 sz000586 ret5d=32.51% pct1218=10.04% close=12.390
top8 sz002364 ret5d=30.25% pct1218=1.93% close=27.990
top9 sh603307 ret5d=27.85% pct1218=10.00% close=28.830
top10 sh603119 ret5d=27.69% pct1218=-3.35% close=65.290
top11 sz001212 ret5d=27.29% pct1218=7.02% close=31.250
top12 sz000573 ret5d=25.81% pct1218=9.98% close=5.070
top13 sh601777 ret5d=24.61% pct1218=-2.95% close=7.240
top14 sh603080 ret5d=24.43% pct1218=2.14% close=30.100
top15 sz000572 ret5d=24.11% pct1218=10.06% close=3.500
top16 sz000818 ret5d=22.77% pct1218=6.03% close=12.670
top17 sz002031 ret5d=21.35% pct1218=10.08% close=5.570
top18 sh605208 ret5d=19.56% pct1218=0.08% close=13.080
top19 sh600818 ret5d=19.45% pct1218=1.11% close=8.230
top20 sz000881 ret5d=19.44% pct1218=10.08% close=6.880
top21 sh603728 ret5d=19.41% pct1218=-5.80% close=62.640
top22 sh603335 ret5d=19.21% pct1218=3.61% close=5.460
top23 sz000010 ret5d=19.00% pct1218=10.19% close=1.190
top24 sh603316 ret5d=18.60% pct1218=10.00% close=14.410
top25 sh600444 ret5d=18.20% pct1218=2.18% close=14.090
top26 sz002660 ret5d=18.11% pct1218=10.01% close=8.020
top27 sh603926 ret5d=18.10% pct1218=-4.96% close=24.730
top28 sh600903 ret5d=18.08% pct1218=5.96% close=6.400
top29 sh600889 ret5d=17.57% pct1218=4.55% close=14.250
top30 sh605011 ret5d=17.04% pct1218=7.05% close=18.680
top30_pct1218_median=6.158% top30_down1218=4 top30_ge9.8_1218=11
note names_unverified isST_missing chase_not_recommended formal_pass=0
```

## 判定
- 五日中位-1.099%,≥50%仅1只(sh600376 +56.30%名称未核实),top30在12-18中位+6.158%且11只≥9.8%;已涨后追入历史已证伪,不推荐不下单,isST缺失。
- 描述性实查,未验收益、未立过滤/信号;formal_pass=0,无过线候选,不打扰用户选股。
