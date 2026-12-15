# 4087 回购四格1200篇合并字段表与硬异常标注（只落表，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合并字段1200篇公告（4026/4036/4076/4081四格各300；无交易笔数/独立周数，N/A） | announce_date 2021-01-04~2026-11-28，标准方案/报告书子集2101篇中已解析1200篇，余901篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径 N/A（不构造信号、不测收益） | N/A（无入场/离场） | N/A/N/A/N/A（不测收益） | N/A | N/A | N/A（不测收益；逐年覆盖率见下） | 见下（双字段覆盖率逐年，主/严格口径） | N/A | N/A | N/A | 四格1200篇合并去重1200/1200交集全0、主口径双字段1124/1170=0.9607、严格口径1120/1161=0.9647，硬异常仅600577一篇只标注不改数，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录；输入为本地 ../4041_task/merged_fields_600.csv、../4084_task/parsed_fields3_4076.csv 与 anomalies.csv、../4081_task/parsed_fields4.csv；产出 merged_fields.csv 1200行含 hard_anomaly/hard_anomaly_note 标注列；表内数字从 output.txt 原样复制）

## 口径与合并

- 四格来源：4026+4036 经4041合并表（source_grid 区分），4076 经4084审计所用 parsed_fields3_4076.csv，4081 为 parsed_fields4.csv；统一字段 source_grid/announce_date/code/name/art_code/title/title_cat/title_group/http_status/body_chars/amt_low_wan/amt_high_wan/amt_rule/cap_yuan/cap_rule，另加 both_fields（金额上限与价上限均非空）、hard_anomaly、hard_anomaly_note。
- 标题分类沿用4031：keep 1161、pollution 30（restricted_stock 18、correction 7、supplement 5）、hetero 9（first_buyback 7、dividend_subst 1、perf_comp 1）。主口径=只剔 pollution，严格口径=只留 keep。
- 去重：art_code 唯一1200/1200、重复0、空0，六组两两交集全0，unique_code=828；标准池2101篇已解析1200篇、余901篇未解析。
- 硬异常扫描（4084同带宽：金额下限>上限、金额上限不在100万~200亿元、价上限不在0.5~2000元）全1200篇仅1篇：4076 精达股份600577（2022-11-19，AN202211181580369789）low=10000.0万 high=15.0万 cap=6.73，双字段非空照计覆盖率分子，只在 merged_fields.csv 标 hard_anomaly=1 及原因，不改数、不剔除。旁证：4081格内同日修订稿（AN202211181580375850）解析 high=15000.0万，疑原稿单位/版式解析问题，原因未核实；后续用金额字段须人工核对该篇或事前写死剔除规则。
- 4084 anomalies.csv 共21条标记（极端值/口径复核），其中硬异常同为600577一篇（双标记）；其余20条不进 hard_anomaly 列，明细见4084。
- miss：both_missing=74（keep 41、pollution 28、hetero 5；逐格4026:24、4036:16、4076:17、4081:17）。

## 覆盖率总账（output.txt 原样）

```
ROWS total=1200 by_grid={'4026': 300, '4036': 300, '4076': 300, '4081': 300}
CLASS by_cat={'correction': 7, 'dividend_subst': 1, 'first_buyback': 7, 'keep': 1161, 'perf_comp': 1, 'restricted_stock': 18, 'supplement': 5} by_group={'hetero': 9, 'keep': 1161, 'pollution': 30}
DATE min=2021-01-04 max=2026-11-28
DUP art_code unique=1200/1200 dup_rows=0 empty_art=0 unique_code=828
DUP intersections 4026&4036=0 4026&4076=0 4026&4081=0 4036&4076=0 4036&4081=0 4076&4081=0
COVERAGE all1200_uncleaned n=1200 amt_high=1148/1200=0.9567 cap=1143/1200=0.9525 both=1126/1200=0.9383
COVERAGE all1200_main_excl_pollution n=1170 amt_high=1143/1170=0.9769 cap=1141/1170=0.9752 both=1124/1170=0.9607
COVERAGE all1200_strict_keep_only n=1161 amt_high=1137/1161=0.9793 cap=1134/1161=0.9767 both=1120/1161=0.9647
COVERAGE grid4026_uncleaned n=300 amt_high=284/300=0.9467 cap=282/300=0.9400 both=276/300=0.9200
COVERAGE grid4026_main n=291 amt_high=284/291=0.9759 cap=282/291=0.9691 both=276/291=0.9485
COVERAGE grid4026_strict n=284 amt_high=280/284=0.9859 cap=277/284=0.9754 both=274/284=0.9648
COVERAGE grid4036_uncleaned n=300 amt_high=288/300=0.9600 cap=288/300=0.9600 both=284/300=0.9467
COVERAGE grid4036_main n=294 amt_high=287/294=0.9762 cap=288/294=0.9796 both=284/294=0.9660
COVERAGE grid4036_strict n=293 amt_high=286/293=0.9761 cap=287/293=0.9795 both=283/293=0.9659
COVERAGE grid4076_uncleaned n=300 amt_high=289/300=0.9633 cap=284/300=0.9467 both=283/300=0.9433
COVERAGE grid4076_main n=290 amt_high=287/290=0.9897 cap=283/290=0.9759 both=282/290=0.9724
COVERAGE grid4076_strict n=290 amt_high=287/290=0.9897 cap=283/290=0.9759 both=282/290=0.9724
COVERAGE grid4081_uncleaned n=300 amt_high=287/300=0.9567 cap=289/300=0.9633 both=283/300=0.9433
COVERAGE grid4081_main n=295 amt_high=285/295=0.9661 cap=288/295=0.9763 both=282/295=0.9559
COVERAGE grid4081_strict n=294 amt_high=284/294=0.9660 cap=287/294=0.9762 both=281/294=0.9558
COVERAGE year2021_uncleaned n=152 amt_high=142/152=0.9342 cap=142/152=0.9342 both=136/152=0.8947
COVERAGE year2021_main n=148 amt_high=141/148=0.9527 cap=142/148=0.9595 both=136/148=0.9189
COVERAGE year2021_strict n=145 amt_high=140/145=0.9655 cap=140/145=0.9655 both=136/145=0.9379
COVERAGE year2022_uncleaned n=144 amt_high=135/144=0.9375 cap=135/144=0.9375 both=132/144=0.9167
COVERAGE year2022_main n=138 amt_high=133/138=0.9638 cap=134/138=0.9710 both=131/138=0.9493
COVERAGE year2022_strict n=138 amt_high=133/138=0.9638 cap=134/138=0.9710 both=131/138=0.9493
COVERAGE year2023_uncleaned n=168 amt_high=156/168=0.9286 cap=160/168=0.9524 both=156/168=0.9286
COVERAGE year2023_main n=160 amt_high=156/160=0.9750 cap=160/160=1.0000 both=156/160=0.9750
COVERAGE year2023_strict n=159 amt_high=156/159=0.9811 cap=159/159=1.0000 both=156/159=0.9811
COVERAGE year2024_uncleaned n=375 amt_high=364/375=0.9707 cap=358/375=0.9547 both=357/375=0.9520
COVERAGE year2024_main n=368 amt_high=362/368=0.9837 cap=357/368=0.9701 both=356/368=0.9674
COVERAGE year2024_strict n=365 amt_high=359/365=0.9836 cap=355/365=0.9726 both=354/365=0.9699
COVERAGE year2025_uncleaned n=155 amt_high=149/155=0.9613 cap=148/155=0.9548 both=146/155=0.9419
COVERAGE year2025_main n=152 amt_high=149/152=0.9803 cap=148/152=0.9737 both=146/152=0.9605
COVERAGE year2025_strict n=151 amt_high=148/151=0.9801 cap=147/151=0.9735 both=145/151=0.9603
COVERAGE year2026_uncleaned n=206 amt_high=202/206=0.9806 cap=200/206=0.9709 both=199/206=0.9660
COVERAGE year2026_main n=204 amt_high=202/204=0.9902 cap=200/204=0.9804 both=199/204=0.9755
COVERAGE year2026_strict n=203 amt_high=201/203=0.9901 cap=199/203=0.9803 both=198/203=0.9754
HARD_ANOMALY count=1 (annotate only, numbers unchanged, still counted in coverage numerator if both_fields=1)
HARD_ANOMALY 2022-11-19 600577 精达股份 grid=4076 low=10000.0 high=15.0 cap=6.73 both=1 art=AN202211181580369789 note=amt_low_gt_high low_wan=10000.0 high_wan=15.0; amt_high_outside_100wan_200yi high_wan=15.0; annotate_only_numbers_unchanged_4084
ANOMALIES4084 rows=21 checks={'amt_high_ge50yi_wan500000': 2, 'amt_high_outside_100wan_200yi': 1, 'amt_low_eq_high': 2, 'amt_low_gt_high': 1, 'amt_range_narrow_ratio_lt1.1': 3, 'amt_rule_nonmiss_but_high_missing': 2, 'body_chars_le200': 1, 'cap_gt200': 3, 'cap_lt2': 6}
MISS both_missing=74 by_group={'hetero': 5, 'keep': 41, 'pollution': 28} by_grid={'4026': 24, '4036': 16, '4076': 17, '4081': 17}
REMAINING standard_pool=2101 parsed=1200 remaining=901
formal_pass=0
```

## 结论

四格合并覆盖率主口径0.9607、严格口径0.9647，逐年主口径最低2021年0.9189、最高2026年0.9755；只落字段表与标注，不测收益、不构成信号，formal_pass=0。
