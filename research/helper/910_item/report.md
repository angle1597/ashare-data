# 910 数据落地复查五十七

| 项 | 值 |
|---|---|
| 样本数 | 复查项:本地data-3y文件逐日行数12-10 n=3192、12-11 n=3191;抽查锚点见下 |
| 区间 | 落地复查2026-12-07..2026-12-11;面板2020-09-28..2026-12-08(T=1500) |
| 宇宙ST/退市 | 主板3446 v2(含退市,点时isST);12-09~11 isST非空=0,无法按点时ST筛新日 |
| 入场离场 | 不适用(未落地不真复跑,无新入场/离场) |
| 成本三列 | 不适用(本项无收益模拟;902锚点含0.250%/0.500%/1.000%三列终值,见下) |
| 终值中位p10p90 | 不适用(本项未跑;902复核锚点term_c0.500%=2.5349 p10=2.1854 p90=2.9467) |
| 回撤 | 不适用(本项未跑,不编造) |
| 两段 | 不适用(本项未跑) |
| 逐年 | 901信号逐年[27, 64, 12, 33, 26, 85](2021-2026,2026不完整)已复核 |
| 周t | 不适用(本项未跑) |
| 对照组差值t | 不适用(本项未跑) |
| 滚动OOS | 不适用(无新数据,未跑) |
| 结论一句 | 12-10/11完整日线仍未落地(amount/isST/turnover非空全0),不真复跑、不空跑;901-905锚点重跑全对,前提无矛盾;无过线候选。 |

trials=0。纸面 only,不下单。数字原样复制自 output.txt。无过线候选。

## 落地复查(本地 data-3y)

文件 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`,bytes= 87988796,sha256= a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69,与 manifest_sha256 / summary_sha256 均 match= True(total_rows= 2313238),文件未变。

```
2026-12-07 n=3193 amount_nonempty=3192 isST_nonempty=3193 turnover_nonempty=3192 close_nonempty=3193 volume_nonempty=3192
2026-12-08 n=3192 amount_nonempty=3191 isST_nonempty=3192 turnover_nonempty=3191 close_nonempty=3192 volume_nonempty=3191
2026-12-09 n=3192 amount_nonempty=0 isST_nonempty=0 turnover_nonempty=0 close_nonempty=3192 volume_nonempty=3192
2026-12-10 n=3192 amount_nonempty=0 isST_nonempty=0 turnover_nonempty=0 close_nonempty=3192 volume_nonempty=3192
2026-12-11 n=3191 amount_nonempty=0 isST_nonempty=0 turnover_nonempty=0 close_nonempty=3191 volume_nonempty=3191
12-10/11 complete landed: False
PANEL T=1500 2020-09-28..2026-12-08
```

即 OHLCV 已有,但 amount/isST/turnover 三字段 12-09~11 全空,不满足完整落地判据(照905:需三字段非空>0);面板仍止2026-12-08。本项未查仓库新数据文件(标未核实),未爬其他repo。未落地故不真复跑、不空跑新回测;真复跑条件=三字段落地后以扩展面板重跑901-905对应引擎并标注新增天数。

## 901-905 前提抽查(重跑 ~/workspace/helper901..905/run.py,exit均为0,锚点行与各原output.txt比对 match_orig=True)

- 901:`FUNNEL lu_prev=80600 no_lu_prev2=61470 main_valid_nonST_price3=58272 rp60_le05=13001 open_band_9697=247`;`ANCHOR A95 signals=247 days=186 orig=247/186 match=True`;`ANCHOR yearly signals=[27, 64, 12, 33, 26, 85] orig=[27,64,12,33,26,85] match=True`。
- 902:`ANCHOR902 term_c0.250%=3.1188 term_c0.500%=2.5349 term_c1.000%=1.6756 p10=2.1854 p90=2.9467 ntr_med=675`;`GATE902 analysis_days=1430 open=817 closed=613`;`ANCHOR9_902 n_extreme=9 n_zero=5 n_carry=4 ... match897=PASS`。
- 903:`SHA GATE PASSED`;`SIGNAL ANCHOR PASSED 247/186`;`ANCHOR898 cash=189/309 trade=120`;`898 ANCHORS ALL PASSED (189/309, yearly 33/28/41/33/38/16, EW +2.0525/-0.5535, longest21, 2nd=2024-09-16..2024-12-23 len15)`;seg15漏斗`lu_prev=7346 ... rp60_le05=116 open_band_9697=0`。
- 904:`ANCHOR mask_cells_total=8425 by_year=728/1445/1200/2783/1360/909`;`ANCHOR gate_open_clean_candidates=5760 orig526=5760 eps_kept=3574 orig526=3574`;`ANCHOR904 flip_days=91 signal_days=1430 flip_freq=0.0636`;`GATE ALL days=1430 flip=91 ... flip_gate_open=48 flip_gate_closed=43`。
- 905:重跑得12-10/11 amount/isST/turnover非空全0,`12-10/11 complete landed: False`,与905未落地结论一致;`DONE905`。

未核实:仓库端是否有12-10/11新数据文件(本项未查);901-905各报告的非锚点细节未逐项复核;滑点/官方preclose未核实(沿manifest)。

## 复跑命令

```
python3 ~/workspace/helper910/run.py
```
(需本地 data-3y 文件、18w-work 面板及 ~/workspace/helper901..905/run.py;905另需 /tmp/run896.py..run900.py;缺失时对应项标 unverified。)
