# 4041 回购已解析600篇合并字段表（4026+4036两格合并去重校验与覆盖率总账，只落表不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 已解析600篇公告合并（4026格300＋4036格300；无交易笔数/独立周数，本项只合并落表） | announce_date 2021-01-04~2026-11-28，标准方案/报告书子集2101篇中已解析600篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（三口径双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 两格合并600篇 art_code 零重复、两格交集0，主口径双字段560/585=0.9573、严格口径557/577=0.9653，与4026/4031/4036报告算术合并一致，formal_pass=0。 |

可复跑命令：`python3 run.py > output.txt`（在 4041_task 目录内；只读依赖 `../4026_task/parsed_fields.csv`、`../4031_task/cleaned_fields.csv`、`../4036_task/parsed_fields2.csv`，路径在 run.py 中写明；副产物 merged_fields_600.csv 为600行合并字段表；表内数字从 output.txt 复制；已实跑且复跑输出一致）

## 合并口径

- 第一格：字段取4026 `parsed_fields.csv`（含 amt_low_wan），4031分类取4031 `cleaned_fields.csv` 的 title_cat/title_group，按 art_code 对齐；第二格：字段与分类均取4036 `parsed_fields2.csv`（自带 class4031/group4031 列，无需按标题重分类落表）。
- 对齐校验（output.txt 原样）：4031与4026 art_code 集合相等且同序，announce_date/code/name/title/amt_high_wan/cap_yuan/amt_rule/cap_rule 八列逐篇不一致数均为0。
- 分类口径复核：按4031 RULES（限制性股票/补充公告/更正公告=污染类；首次回购·首次实施回购/替代分红/业绩补偿=异类；顺序首命中）对600篇标题重分类，与两格存储分类逐篇比对，不一致0/600。
- 合并表 merged_fields_600.csv 共600行16列：source_grid（4026/4036）、announce_date、code、name、art_code、title、title_cat、title_group、http_status、body_chars、amt_low_wan、amt_high_wan、amt_rule、cap_yuan、cap_rule、both_fields（金额上限与价上限皆非空=1）；按 (announce_date, code, art_code) 排序。
- 分类构成（output.txt 原样）：`CLASS merged600 by_cat={'correction': 3, 'dividend_subst': 1, 'first_buyback': 6, 'keep': 577, 'perf_comp': 1, 'restricted_stock': 10, 'supplement': 2} by_group={'hetero': 8, 'keep': 577, 'pollution': 15}`（4026格污染9/异类7/keep284；4036格污染6/异类1/keep293）。

## 去重校验（output.txt 原样）

```
DEDUP 4026 rows=300 unique_art_code=300 duplicate_art_code=0 dup_list=[]
DEDUP 4036 rows=300 unique_art_code=300 duplicate_art_code=0 dup_list=[]
DEDUP merged600 rows=600 unique_art_code=600 duplicate_art_code=0 dup_list=[]
DEDUP intersection_4026_4036=0 list=[]
DEDUP empty_art_code=0 unique_stock_code=476
```

两格交集为0、合并600篇 art_code 全唯一，与4036「剔4026已解析300篇后等距再抽、零重叠」的抽样声明一致。600篇涉及476个股票代码（同一公司多篇公告正常保留，未按 code 去重）。注：miss 清单中有同日同公司、art_code 仅尾号不同的近重复篇（新奥股份600803于2025-08-28两篇分属两格、诺普信002215于2026-05-30两篇分属两格），art_code 不同故按两篇计，是否为同内容重复公告未核实。

## 字段完整性（output.txt 原样）

```
COMPLETENESS 4026 amt_low_wan=263/300=0.8767 amt_high_wan=284/300=0.9467 cap_yuan=282/300=0.9400 amt_any=285/300=0.9500 amt_low_and_high=262/300=0.8733 both_fields=276/300=0.9200
COMPLETENESS 4036 amt_low_wan=261/300=0.8700 amt_high_wan=288/300=0.9600 cap_yuan=288/300=0.9600 amt_any=289/300=0.9633 amt_low_and_high=260/300=0.8667 both_fields=284/300=0.9467
COMPLETENESS merged600 amt_low_wan=524/600=0.8733 amt_high_wan=572/600=0.9533 cap_yuan=570/600=0.9500 amt_any=574/600=0.9567 amt_low_and_high=522/600=0.8700 both_fields=560/600=0.9333
SANITY merged600 amount_high_sane=572/572 cap_sane=570/570
BODY merged600 body_chars_gt200=599/600=0.9983 http_status={'200': 600}
```

金额下限非空率524/600=0.8733低于金额上限572/600=0.9533：约八成篇只披露上限或下限未抓到（amt_rule 中 only_high_capword 41篇、only_high 9篇），分档若需金额区间宽度须注意下限缺失。合理性区间沿用4026/4036口径（金额上限100万~200亿元且下限≤上限、价上限0.5~2000元）600篇全过。正文>200字599/600，唯一例外为4036已披露的国电电力600795正文0字。

## 三口径覆盖率总账（output.txt 原样）

```
COVERAGE merged600 uncleaned n=600 amt_high=572/600=0.9533 cap=570/600=0.9500 both=560/600=0.9333
COVERAGE merged600 main_excl_pollution n=585 amt_high=571/585=0.9761 cap=570/585=0.9744 both=560/585=0.9573
COVERAGE merged600 strict_keep_only n=577 amt_high=566/577=0.9809 cap=564/577=0.9775 both=557/577=0.9653
COVERAGE grid4026 uncleaned n=300 amt_high=284/300=0.9467 cap=282/300=0.9400 both=276/300=0.9200
COVERAGE grid4026 main_excl_pollution n=291 amt_high=284/291=0.9759 cap=282/291=0.9691 both=276/291=0.9485
COVERAGE grid4026 strict_keep_only n=284 amt_high=280/284=0.9859 cap=277/284=0.9754 both=274/284=0.9648
COVERAGE grid4036 uncleaned n=300 amt_high=288/300=0.9600 cap=288/300=0.9600 both=284/300=0.9467
COVERAGE grid4036 main_excl_pollution n=294 amt_high=287/294=0.9762 cap=288/294=0.9796 both=284/294=0.9660
COVERAGE grid4036 strict_keep_only n=293 amt_high=286/293=0.9761 cap=287/293=0.9795 both=283/293=0.9659
COVERAGE merged600 pollution_only_for_reference n=15 amt_high=1/15=0.0667 cap=0/15=0.0000 both=0/15=0.0000
COVERAGE merged600 hetero_only_for_reference n=8 amt_high=5/8=0.6250 cap=6/8=0.7500 both=3/8=0.3750
```

| 口径 | 合并600 both | 4026格 both | 4036格 both |
|---|---|---|---|
| 未清洗 | 560/600=0.9333 | 276/300=0.9200 | 284/300=0.9467 |
| 主口径：只剔污染（合并剔15篇） | 560/585=0.9573 | 276/291=0.9485 | 284/294=0.9660 |
| 严格口径：污染+异类全剔（合并剔23篇） | 557/577=0.9653 | 274/284=0.9648 | 283/293=0.9659 |

与4026/4031/4036报告数字逐项对平（output.txt `RECONCILE` 行），无算术出入。污染类15篇 both=0/15（仅1篇金额上限可解析、价上限0/15），标题层剔除口径在600篇上继续成立；异类8篇 both=3/8=0.3750，严格口径剔除时移走3篇双字段成功样本，非只剔 miss。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=2 excl_hetero=3 | uncleaned n=76 both=65/76=0.8553 | main_excl_pollution n=74 both=65/74=0.8784 | strict_keep_only n=71 both=65/71=0.9155 | main amt_high=69/74=0.9324 cap=69/74=0.9324
YEAR 2022 excl_pollution=3 excl_hetero=0 | uncleaned n=72 both=66/72=0.9167 | main_excl_pollution n=69 both=66/69=0.9565 | strict_keep_only n=69 both=66/69=0.9565 | main amt_high=67/69=0.9710 cap=67/69=0.9710
YEAR 2023 excl_pollution=4 excl_hetero=1 | uncleaned n=84 both=77/84=0.9167 | main_excl_pollution n=80 both=77/80=0.9625 | strict_keep_only n=79 both=77/79=0.9747 | main amt_high=77/80=0.9625 cap=80/80=1.0000
YEAR 2024 excl_pollution=2 excl_hetero=2 | uncleaned n=188 both=180/188=0.9574 | main_excl_pollution n=186 both=180/186=0.9677 | strict_keep_only n=184 both=179/184=0.9728 | main amt_high=184/186=0.9892 cap=181/186=0.9731
YEAR 2025 excl_pollution=2 excl_hetero=1 | uncleaned n=76 both=71/76=0.9342 | main_excl_pollution n=74 both=71/74=0.9595 | strict_keep_only n=73 both=70/73=0.9589 | main amt_high=73/74=0.9865 cap=71/74=0.9595
YEAR 2026 excl_pollution=2 excl_hetero=1 | uncleaned n=104 both=101/104=0.9712 | main_excl_pollution n=102 both=101/102=0.9902 | strict_keep_only n=101 both=100/101=0.9901 | main amt_high=101/102=0.9902 cap=102/102=1.0000
```

逐年主口径 both 从2021年65/74=0.8784升至2026年101/102=0.9902，早期年份覆盖率偏低（2021年真解析 miss 集中，见下）；2024年样本量188篇占600篇近三分之一（等距抽样下子集本身2024年公告密集），逐年率不可直接当年度全量覆盖率引用（未核实）。

## miss 构成（output.txt 原样）

```
MISS merged600 total=40/600 amt_only_miss=10 cap_only_miss=12 both_miss=18
MISS by_grid={'4026': 24, '4036': 16} by_group={'hetero': 5, 'keep': 20, 'pollution': 15} by_cat={'correction': 3, 'dividend_subst': 1, 'first_buyback': 3, 'keep': 20, 'perf_comp': 1, 'restricted_stock': 10, 'supplement': 2}
MISS uncleaned miss=40/600 amt_only=10 cap_only=12 both_miss=18
MISS main_excl_pollution miss=25/585 amt_only=10 cap_only=11 both_miss=4
MISS strict_keep_only miss=20/577 amt_only=7 cap_only=9 both_miss=4
```

账目闭合：未清洗 miss 40篇 = 污染类15 ＋ 主口径 miss 25；主口径 miss 25 = 异类 miss 5 ＋ 严格口径真解析 miss 20。严格口径20篇真解析 miss（keep类）中金额单miss 7、价上限单miss 9、双miss 4，逐篇清单见 output.txt `MISS_LIST`（40篇全列，含 art_code 可回溯原文）。版式长尾原因（表格/公式价/特殊表述）未核实，逐篇原因未做人工核对。

## 未核实与边界

- 只合并已解析两格并校验去重/覆盖率，未重新抓正文、未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实（沿用4026/4036边界）。
- 标准子集2101篇已解析600篇（约29%），剩余1501篇未解析；全量子集覆盖率未核实，不得把主口径0.9573/严格口径0.9653当全量覆盖率引用。污染类占比15/600、异类8/600亦为两格样本占比，全量占比未核实。
- 关键词口径完备性沿用4031边界：标题变体（如股票期权类激励回购价格调整）未核实；keep类 miss 中含期限届满终止、债券融资用于回购等非标准标题（4036已披露），本项不扩词、照计分母。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内；本表可作为后续分档的字段底表（both_fields=1 且 title_group=keep 的557篇为严格口径可用集）。
- formal_pass=0（字段合并落表，无策略过线候选，不触发分半验证门槛）。
