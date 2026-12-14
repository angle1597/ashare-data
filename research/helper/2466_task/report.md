# 2466 合并候选前向纸面预注册表（冻结清单）

结论：只称合并候选，正式过线 0，不升级、不动真钱、纸面 only。本项只冻结前向纸面规则与试填，不重跑回测、不扫阈值；`param_search=0 threshold_scan=0 split_change=0 weight_search=0`（output.txt 原样）。2462 原判词：「确定性冷门袖合并两半都过=只称合并候选(日再平衡成本未核实)不作过线宣称」。

## 冻结规则（一页清单）

| 项 | 冻结口径 |
|---|---|
| 合并结构 | 确定性冷门袖 + W4 袖，50/50（2462 口径）；冷门袖格式/资金/判停沿 2409 冻结 |
| 资金档 | 总 100000；冷门子账户 50000（8 槽 × 6250，hold10d）；W4 子账户 50000（单票 = 袖内全部现金） |
| 冷门选票（确定性） | 主板、非 ST（point-in-time isST）、原始价 ≥3、历史 ≥120 交易日等 elig 条件（见 run.py）；r20 百分位 >0.6、amt_raw 百分位 ≤0.2、off60 百分位 ≤0.2；候选按 amt_raw 升序（并列按 syms）取票；市场 gate=等权水平 >20 日均线（试填日 gate_above=1；gate 关闭日是否禁开新仓本文件未声明=未核实） |
| W4 选票（确定性，前向新规则） | 当日涨停（R≥0.095）、前一日无涨停（run.py 只查 s−1）、rp60≤0.5、主板非 ST、价 ≥3；带前候选按 syms 字符串升序取票（实测 sh… 先于 sz…，非 6 位代码纯升序，见缺口）；次日开盘落入 [0.96,0.97] 带内才入场 |
| 再平衡口径 | 主 NAV = 日 0.5/0.5 收益记账（2462）；物理 NAV = 50000+50000 两子账户不调拨；两口径并报，差异不掩盖；再平衡成本 = 未核实 |
| 判停规则 | 首次判定 = 满 12 个月且冷门已平仓 ≥80 且 W4 已平仓 ≥20；任一 NAV 最大回撤触 −0.30 停；单袖滑点中位数 >0.15% 停（该袖 ≥30 条腿且买卖各 ≥10）；数据缺口达 5 个信号日暂停 |
| 纸面起始日 | 未核实（本表为预注册+试填，未声明正式起算日） |

output.txt 冻结行原样：

```
FREEZE total=100000 cold_sub=50000(8x6250,hold10d,amt_raw_asc) w4_sub=50000(single_ticket=all_sleeve_cash,code_asc_NEW_unverified) primary_nav=daily_0.5/0.5_return_accounting(2462) physical_nav=50000+50000_no_transfer rebal_cost=未核实 param_search=0 paper_only=1
STOP first_judge=12mo+cold_closed>=80+w4_closed>=20 mdd_stop=-0.30(either_nav) slippage_median_stop=0.15%(per_sleeve,>=30legs,buy/sell>=10) data_gap_pause=5_signal_days
```

## 历史锚（2462，原样摘自 output.txt，不重跑）

```
HIST2462 MERGED_DET50 daily_rebal cost=0.005 odd med=2.1381 p10=1.9627 p90=2.3154 mdd_med=-0.1464 mdd_worst=-0.1719 seg21-23=1.5536 seg24-26=1.3604
HIST2462 MERGED_DET50 daily_rebal cost=0.005 even med=2.0583 p10=1.9256 p90=2.1725 mdd_med=-0.1987 mdd_worst=-0.2196 seg21-23=1.5509 seg24-26=1.3292
HIST2462 BOOT_DET odd median_seed_pair=12 median_seed_terminal=2.1470 nweeks=303 boot_p10=1.3180 boot_med=2.0715 boot_p90=3.3897
HIST2462 BOOT_DET even median_seed_pair=4 median_seed_terminal=2.0689 nweeks=303 boot_p10=1.3376 boot_med=2.0264 boot_p90=3.1252
HIST2462 FIVE MERGED_DET50 odd med=2.1381>1.44:True seg=1.5536/1.3604>1:True p10=1.9627>1:True rand_inc=+1.3729>0.2:True boot_p10=1.3180>1:True pass=5/5
HIST2462 FIVE MERGED_DET50 even med=2.0583>1.44:True seg=1.5509/1.3292>1:True p10=1.9256>1:True rand_inc=+1.1787>0.2:True boot_p10=1.3376>1:True pass=5/5
HIST2462 FUNNEL COLD full univ_main=3446 signal_days=1430 elig_stockdays=3913351 cand_stockdays=8289 gate_open_days=817/1430 tradable_stockdays=5744 rand_tradable_stockdays=2234460
HIST2462 FUNNEL W4 full univ_main=3446 signals=247 signal_entry_days=186 band=[0.96,0.97] rp60<=0.5 rand_pool_med=2867
HIST2462 SELECTED full cold_det_trades=622 cold_randpick_trades_med=623 cold_randctrl_trades_med=720 w4_trades_med=150 w4_rand_trades_med=151
ASSERT anchors_2462_ok=1 (odd2.1381/even2.0583@0.5% boot_p10 1.3180/1.3376 five 5/5+5/5)
```

注：奇偶五线 5/5+5/5 只支持「合并候选」称呼；日再平衡成本未核实，正式过线仍为 0。

## 试填（冻结面板末日，非正式纸面成交）

```
PANEL T=1500 N=3446 2020-09-28..2026-12-08 main=3446
TRIAL signal_day=2026-12-08 gate_above=1 elig=2822 cold_cand=3 cold_codes_amt_asc=002999,603900,001234
TRIAL_W4_PREBAND t=2026-12-08 cand=55 codes_code_asc=600162,600173,600343,600360,600391,600418,600460,600592,600664,600712,600838,600879,600990,603001,603011,603068,603098,603178,603316,603360,603396,603663,603803,603897,603978,603990,605179,605388,000017,000506,000547,000668,000889,001223,001280,001282,001337,002045,002149,002208,002297,002456,002531,002692,002696,002735,002786,002811,002819,002848,002849,002897,002899,002955,002997 entry_band_next_open_[0.96,0.97]=未核实(no_next_open_in_panel)
CSV3Y max_date=2026-12-11 has_2026-12-14=False
```

冷门试填 3 只（2409 原样）：002999 entry_open=5.2300 shares=1100 util=0.9205；603900 entry_open=5.0100 shares=1200 util=0.9619；001234 entry_open=20.0000 shares=300 util=0.9600。W4 带前 55 只逐只 rp60/收盘见 output.txt 的 TRIAL_W4 行；次日开盘是否落带未核实，不记成交。

数据现状（output.txt 原样）：2026-12-09/10/11 三日 amount 与 isST 全缺（3192/3192/3191 行，source=sina_kline），前向信号日若用该源，elig 口径未核实。

## 输入与复现

```
INPUT /home/hatch/workspace/18w-work/data/cache_full5_v2.npz sha256=d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605 bytes=83061558
INPUT /home/hatch/workspace/18w-work/bs_aligned_v2.npz sha256=9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf bytes=28960007
```

2026-12-14 复跑 run.py exit=0，output.txt sha256=b2de1ef4b212a7b239020016674bd8cd271f2254e492da7311dc26b6d71ff177、results.json sha256=18222cd57f8140d8cd92c930127e74f44964084cb3774b5c67139ef60a0a3ffd，与复跑前逐字节一致。

## 缺口（全部未核实，不编）

```
GAPS amount/isST_daily=未核实 official_preclose=未核实 auction_snapshot=未核实 fee_table=未核实 adj_factor=未核实 w4_code_asc_effect=未核实 rebal_cost=未核实 merged_lot_version=未核实 rolling_oos=未核实
```

另：W4 前向排序实为 syms 字符串升序（sh…<sz…），与「代码升序」字面口径不一致，改纯 6 位代码升序属新规则、效果未核实，本表按 run.py 实现冻结不悄悄改；冷门/W4 入场与退出时点的逐日计数细节、整手取整的合并版、纸面正式起算日，本文件未声明 = 未核实，起算前须另行冻结，不得事后补记。
