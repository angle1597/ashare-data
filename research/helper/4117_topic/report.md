# 4117 回购七格2101篇合并字段表与硬异常标注（只落表，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合并字段2101篇公告（4026/4036/4076/4081/4086/4111各300＋4116第七格301；无交易笔数/独立周数，N/A） | announce_date 2021-01-04~2026-11-28，标准方案/报告书子集2101篇全量已解析、余0篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径 N/A（不构造信号、不测收益） | N/A（无入场/离场） | N/A/N/A/N/A（不测收益） | N/A | N/A | N/A（不测收益；逐年覆盖率见下） | 见下（双字段覆盖率逐年，主/严格口径） | N/A | N/A | N/A | 七格2101篇合并去重2101/2101、21组两两交集全0、主口径双字段1977/2062=0.9588、严格口径1969/2047=0.9619，硬异常2篇只标注不改数，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录；输入为本地 ../4041_task/merged_fields_600.csv、../4084_task/parsed_fields3_4076.csv 与 anomalies.csv、../4081_task/parsed_fields4.csv、../4086_task/parsed_fields5.csv、../4111_task/parsed_fields6.csv、../4116_task/parsed_fields7.csv；产出 merged_fields.csv 2101行含 hard_anomaly/hard_anomaly_note 标注列；表内数字从 output.txt 原样复制）

## 口径与合并

- 七格来源：4026+4036 经4041合并表（source_grid 区分），4076 经4084审计所用 parsed_fields3_4076.csv，4081/4086/4111/4116 分别为 parsed_fields4/5/6/7.csv；统一字段 source_grid/announce_date/code/name/art_code/title/title_cat/title_group/http_status/body_chars/amt_low_wan/amt_high_wan/amt_rule/cap_yuan/cap_rule，另加 both_fields（金额上限与价上限均非空）、hard_anomaly、hard_anomaly_note。
- 标题分类沿用4031：keep 2047、pollution 39（restricted_stock 24、correction 10、supplement 5）、hetero 15（first_buyback 11、dividend_subst 3、perf_comp 1）。主口径=只剔 pollution，严格口径=只留 keep。
- 去重：art_code 唯一2101/2101、重复0、空0，21组两两交集全0，unique_code=1171；标准池2101篇已解析2101篇、余0篇。本次为逐篇重算合并，与4116算术合并主口径1977/2062=0.9588、严格口径1969/2047=0.9619、未清洗1980/2101=0.9424逐项一致。
- 硬异常扫描（4084/4087同带宽：金额下限>上限、金额上限不在100万~200亿元、价上限不在0.5~2000元）全2101篇共2篇，只标注不改数、不剔除：(1) 4076 精达股份600577（2022-11-19，AN202211181580369789）low=10000.0万 high=15.0万 cap=6.73，双字段非空照计覆盖率分子；4081格内同日修订稿（AN202211181580375850）解析 high=15000.0万，疑原稿单位/版式解析问题，原因未核实。(2) 4086 中化装备600579（2023-04-29，AN202304281586092680）high=0.0009570000000000001万、cap 为空、both=0，疑单位换算/版式解析问题，原因未核实。后续用金额字段须人工核对该2篇或事前写死剔除规则。
- 4084 anomalies.csv 共21条标记（极端值/口径复核），其中硬异常同为600577一篇；其余20条不进 hard_anomaly 列，明细见4084。
- miss：both_missing=121（keep 78、pollution 36、hetero 7；逐格4026:24、4036:16、4076:17、4081:17、4086:16、4111:17、4116:14）。

## 覆盖率总账（output.txt 原样）

```
ROWS total=2101 by_grid={'4026': 300, '4036': 300, '4076': 300, '4081': 300, '4086': 300, '4111': 300, '4116': 301}
CLASS by_cat={'correction': 10, 'dividend_subst': 3, 'first_buyback': 11, 'keep': 2047, 'perf_comp': 1, 'restricted_stock': 24, 'supplement': 5} by_group={'hetero': 15, 'keep': 2047, 'pollution': 39}
DATE min=2021-01-04 max=2026-11-28
DUP art_code unique=2101/2101 dup_rows=0 empty_art=0 unique_code=1171
DUP intersections 4026&4036=0 4026&4076=0 4026&4081=0 4026&4086=0 4026&4111=0 4026&4116=0 4036&4076=0 4036&4081=0 4036&4086=0 4036&4111=0 4036&4116=0 4076&4081=0 4076&4086=0 4076&4111=0 4076&4116=0 4081&4086=0 4081&4111=0 4081&4116=0 4086&4111=0 4086&4116=0 4111&4116=0
COVERAGE all2101_uncleaned n=2101 amt_high=2017/2101=0.9600 cap=2010/2101=0.9567 both=1980/2101=0.9424
COVERAGE all2101_main_excl_pollution n=2062 amt_high=2011/2062=0.9753 cap=2007/2062=0.9733 both=1977/2062=0.9588
COVERAGE all2101_strict_keep_only n=2047 amt_high=2000/2047=0.9770 cap=1995/2047=0.9746 both=1969/2047=0.9619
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
COVERAGE grid4086_uncleaned n=300 amt_high=289/300=0.9633 cap=288/300=0.9600 both=284/300=0.9467
COVERAGE grid4086_main n=296 amt_high=289/296=0.9764 cap=288/296=0.9730 both=284/296=0.9595
COVERAGE grid4086_strict n=294 amt_high=287/294=0.9762 cap=287/294=0.9762 both=283/294=0.9626
COVERAGE grid4111_uncleaned n=300 amt_high=290/300=0.9667 cap=286/300=0.9533 both=283/300=0.9433
COVERAGE grid4111_main n=298 amt_high=290/298=0.9732 cap=286/298=0.9597 both=283/298=0.9497
COVERAGE grid4111_strict n=295 amt_high=287/295=0.9729 cap=283/295=0.9593 both=280/295=0.9492
COVERAGE grid4116_uncleaned n=301 amt_high=290/301=0.9635 cap=293/301=0.9734 both=287/301=0.9535
COVERAGE grid4116_main n=298 amt_high=289/298=0.9698 cap=292/298=0.9799 both=286/298=0.9597
COVERAGE grid4116_strict n=297 amt_high=289/297=0.9731 cap=291/297=0.9798 both=286/297=0.9630
COVERAGE year2021_uncleaned n=264 amt_high=250/264=0.9470 cap=248/264=0.9394 both=241/264=0.9129
COVERAGE year2021_main n=257 amt_high=248/257=0.9650 cap=247/257=0.9611 both=240/257=0.9339
COVERAGE year2021_strict n=254 amt_high=247/254=0.9724 cap=245/254=0.9646 both=240/254=0.9449
COVERAGE year2022_uncleaned n=254 amt_high=242/254=0.9528 cap=241/254=0.9488 both=237/254=0.9331
COVERAGE year2022_main n=247 amt_high=240/247=0.9717 cap=240/247=0.9717 both=236/247=0.9555
COVERAGE year2022_strict n=246 amt_high=240/246=0.9756 cap=239/246=0.9715 both=236/246=0.9593
COVERAGE year2023_uncleaned n=295 amt_high=282/295=0.9559 cap=285/295=0.9661 both=280/295=0.9492
COVERAGE year2023_main n=287 amt_high=282/287=0.9826 cap=285/287=0.9930 both=280/287=0.9756
COVERAGE year2023_strict n=283 amt_high=279/283=0.9859 cap=282/283=0.9965 both=278/283=0.9823
COVERAGE year2024_uncleaned n=656 amt_high=635/656=0.9680 cap=629/656=0.9588 both=625/656=0.9527
COVERAGE year2024_main n=647 amt_high=633/647=0.9784 cap=628/647=0.9706 both=624/647=0.9645
COVERAGE year2024_strict n=642 amt_high=628/642=0.9782 cap=624/642=0.9720 both=620/642=0.9657
COVERAGE year2025_uncleaned n=272 amt_high=259/272=0.9522 cap=258/272=0.9485 both=253/272=0.9301
COVERAGE year2025_main n=266 amt_high=259/266=0.9737 cap=258/266=0.9699 both=253/266=0.9511
COVERAGE year2025_strict n=265 amt_high=258/265=0.9736 cap=257/265=0.9698 both=252/265=0.9509
COVERAGE year2026_uncleaned n=360 amt_high=349/360=0.9694 cap=349/360=0.9694 both=344/360=0.9556
COVERAGE year2026_main n=358 amt_high=349/358=0.9749 cap=349/358=0.9749 both=344/358=0.9609
COVERAGE year2026_strict n=357 amt_high=348/357=0.9748 cap=348/357=0.9748 both=343/357=0.9608
HARD_ANOMALY count=2 (annotate only, numbers unchanged, still counted in coverage numerator if both_fields=1)
HARD_ANOMALY 2022-11-19 600577 精达股份 grid=4076 low=10000.0 high=15.0 cap=6.73 both=1 art=AN202211181580369789 note=amt_low_gt_high low_wan=10000.0 high_wan=15.0; amt_high_outside_100wan_200yi high_wan=15.0; annotate_only_numbers_unchanged
HARD_ANOMALY 2023-04-29 600579 中化装备 grid=4086 low= high=0.0009570000000000001 cap= both=0 art=AN202304281586092680 note=amt_high_outside_100wan_200yi high_wan=0.0009570000000000001; annotate_only_numbers_unchanged
ANOMALIES4084 rows=21 checks={'amt_high_ge50yi_wan500000': 2, 'amt_high_outside_100wan_200yi': 1, 'amt_low_eq_high': 2, 'amt_low_gt_high': 1, 'amt_range_narrow_ratio_lt1.1': 3, 'amt_rule_nonmiss_but_high_missing': 2, 'body_chars_le200': 1, 'cap_gt200': 3, 'cap_lt2': 6}
MISS both_missing=121 by_group={'hetero': 7, 'keep': 78, 'pollution': 36} by_grid={'4026': 24, '4036': 16, '4076': 17, '4081': 17, '4086': 16, '4111': 17, '4116': 14}
REMAINING standard_pool=2101 parsed=2101 remaining=0
formal_pass=0
```

## 结论

七格合并覆盖率主口径0.9588、严格口径0.9619，逐年主口径最低2021年0.9339、最高2023年0.9756；硬异常2篇只标注不改数；只落字段表与标注，不测收益、不构成信号，formal_pass=0。
