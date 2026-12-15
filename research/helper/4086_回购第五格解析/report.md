# 4086 回购剩余901篇解析第五格（只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析300篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-06~2026-11-28，标准方案/报告书子集2101篇剔已解析1200篇（4026+4036+4076+4081）后余901篇中等距再抽300篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第五格300篇按4031主口径剔污染4篇后双字段284/296=0.9595，略低于前四格合并主口径1124/1170=0.9607，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields5.csv 并逐篇增量落盘；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑977.6秒、584个请求、无403/429）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇主口径276/291=0.9485，严格口径274/284=0.9648；4036：第二格300篇主口径284/294=0.9660、严格口径283/293=0.9659；4076：第三格300篇主口径282/290=0.9724、严格口径同（异类0篇）；4081：第四格300篇主口径282/295=0.9559、严格口径281/294=0.9558；四格合并1200篇主口径1124/1170=0.9607、严格口径1120/1161=0.9647。本项为第五格：对剩余901篇等距再抽300篇，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026_4036_4076_4081=1200 remaining=901 batch5_sample=300 (evenly spaced by announce_date,code,art_code; zero overlap with parsed1200; repro_4026=300/300 repro_4036=300/300 repro_4081=300/300)`。复建校验：本地04表逐年分片 ann_classified_20??.csv 按4026口径（剔标题含「意见」、4022 title_kind 提议>调整价上限>注销顺序首命中）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样逐格迭代剔除已抽，可精确复现4026、4036、4081的300篇（各300/300核对，4081复现同时验证4076一格的迭代链）；剔除已解析1200篇后余901篇，同排序同公式等距再抽300篇，与已解析1200篇零重叠（确定性抽样，非随机；样本清单内嵌 run.py）。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 294, 'restricted_stock': 3, 'dividend_subst': 1, 'first_buyback': 1, 'correction': 1} pollution=4 hetero=2`。本格无补充公告/业绩补偿标题。
- 正文源、分页与解析器原样复用前四格：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），300/300尝试完成，正文长度>200字 299/300（景兴纸业002067正文返回0字、http=200，计双miss，原因未核实）。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=300 target=300 requests=584 stopped_403_429=None body_ok=299/300=0.9967 elapsed_s=977.6
COVERAGE uncleaned n=300 amt_high=289/300=0.9633 cap=288/300=0.9600 both=284/300=0.9467
COVERAGE main_clean_excl_pollution_only n=296 amt_high=289/296=0.9764 cap=288/296=0.9730 both=284/296=0.9595
COVERAGE strict_clean_excl_pollution_and_hetero n=294 amt_high=287/294=0.9762 cap=287/294=0.9762 both=283/294=0.9626
COVERAGE hetero_only_for_reference n=2 amt_high=2/2=1.0000 cap=1/2=0.5000 both=1/2=0.5000
COVERAGE pollution_only_for_reference n=4 amt_high=0/4=0.0000 cap=0/4=0.0000 both=0/4=0.0000
COMPARE_PREV grid4026_uncleaned_both=276/300=0.9200 grid4026_main_both=276/291=0.9485 grid4026_strict_both=274/284=0.9648 grid4036_uncleaned_both=284/300=0.9467 grid4036_main_both=284/294=0.9660 grid4036_strict_both=283/293=0.9659 grid4076_uncleaned_both=283/300=0.9433 grid4076_main_both=282/290=0.9724 grid4076_strict_both=282/290=0.9724 grid4081_uncleaned_both=283/300=0.9433 grid4081_main_both=282/295=0.9559 grid4081_strict_both=281/294=0.9558 merged1200_uncleaned_both=1126/1200=0.9383 merged1200_main_both=1124/1170=0.9607 merged1200_strict_both=1120/1161=0.9647
SANITY amount_high_sane=288/289 cap_sane=288/288
RULES amount={'range_budi_buchao': 261, 'only_high_capword': 13, 'range_zhi': 7, 'only_high': 6, 'miss': 10, 'fixed': 2, 'only_low': 1} cap={'price_buchao': 273, 'miss': 12, 'cap_is': 2, 'any_buchao_per_share': 12, 'adj_cap': 1}
```

| 口径 | 本格（4086）both | 前四格合并1200 both | 说明 |
|---|---|---|---|
| 未清洗 | 284/300=0.9467 | 1126/1200=0.9383 | 本格污染4篇、异类2篇 |
| 主口径：只剔污染 | 284/296=0.9595（剔4篇） | 1124/1170=0.9607（剔30篇） | 污染类本格 both=0/4（限制性股票3篇+更正公告1篇全双miss），标题剔除口径继续成立；本格主口径居五格中游（高于4081的0.9559，低于4076的0.9724） |
| 严格口径：污染+异类全剔 | 283/294=0.9626（剔6篇） | 1120/1161=0.9647 | 本格异类2篇 both=1/2（首次回购双字段成功；替代分红600579价上限miss且金额上限解析值0.000957万元不合理，见下），严格口径高于主口径 |
| 合理性校验 | 金额上限288/289、价上限288/288 | 4081为287/287、289/289 | 金额上限在100万~200亿元内且下限≤上限；唯一不合理为异类替代分红600579的 amt_high_wan=0.000957（only_high 规则误抓，原文未核对），严格口径已剔除；价上限在0.5~2000元内 |

五格合并（算术合并，非 output.txt 原样）：未清洗 (1126+284)/1500=1410/1500=0.9400；主口径 (1124+284)/(1170+296)=1408/1466=0.9604；严格口径 (1120+283)/(1161+294)=1403/1455=0.9643。标准子集2101篇已解析1500篇，剩余601篇未解析。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=2 excl_hetero=0 uncleaned_both=35/38 main_both=35/36 strict_both=35/36
YEAR 2022 excl_pollution=0 excl_hetero=0 uncleaned_both=35/36 main_both=35/36 strict_both=35/36
YEAR 2023 excl_pollution=0 excl_hetero=1 uncleaned_both=41/42 main_both=41/42 strict_both=41/41
YEAR 2024 excl_pollution=0 excl_hetero=1 uncleaned_both=90/94 main_both=90/94 strict_both=89/93
YEAR 2025 excl_pollution=2 excl_hetero=0 uncleaned_both=33/39 main_both=33/37 strict_both=33/37
YEAR 2026 excl_pollution=0 excl_hetero=0 uncleaned_both=50/51 main_both=50/51 strict_both=50/51
```

## miss 构成（output.txt MISSES 清单16篇）

`MISS_COMPOSITION by_class={'keep': 11, 'restricted_stock': 3, 'dividend_subst': 1, 'correction': 1} amt_only=4 cap_only=5 both_miss=7`

- 污染类4篇全双miss（both=0/4）：限制性股票3篇、更正公告1篇（601956）。主口径剔除后 miss 从16篇降至12篇。
- 真解析miss（keep类11篇）：金额单miss 4篇（603281、600120、600057、002517）；价上限单miss keep类5篇（002444、603987金额仅下限、002753、002983、000652，另1篇cap单miss为异类替代分红600579）；双miss keep类2篇（002067正文0字、002130 H股回购自愿性公告，标题非标准方案但不在4031词表内）。版式长尾原因未核实，逐篇原因未做人工核对。
- 异类2篇：首次回购1篇双字段成功；替代分红600579价上限miss、金额上限误抓0.000957万元（不合理值，严格口径剔除；主口径计入 amt_high 分子但 both 仍为miss，不抬高主口径 both）。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实；parsed_fields5.csv 保留 art_code、标题与4031分类，可回溯原文抽查。
- 五格共1500篇（占标准子集2101篇约71%），剩余601篇未解析；全量子集覆盖率未核实，不得把0.9595当全量覆盖率引用。按本格速率（584请求/300篇、限速0.5秒/请求、实跑977.6秒）剩余约需2格同等时长，触发限流概率未核实，须继续403/429停、不绕验证。
- 关键词口径完备性沿用4031边界：标题变体未核实；keep类miss中002130（H股回购自愿性公告）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
