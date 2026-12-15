# 4111 回购剩余601篇解析第六格（只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析300篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-06~2026-11-28，标准方案/报告书子集2101篇剔已解析1500篇（4026+4036+4076+4081+4086）后余601篇中等距再抽300篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第六格300篇按4031主口径剔污染2篇后双字段283/298=0.9497，低于前五格合并主口径1408/1466=0.9604，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields6.csv 并逐篇增量落盘；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑1105.8秒、580个请求、无403/429）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇主口径276/291=0.9485，严格口径274/284=0.9648；4036：第二格300篇主口径284/294=0.9660、严格口径283/293=0.9659；4076：第三格300篇主口径282/290=0.9724、严格口径同（异类0篇）；4081：第四格300篇主口径282/295=0.9559、严格口径281/294=0.9558；4086：第五格300篇主口径284/296=0.9595、严格口径283/294=0.9626；五格合并1500篇主口径1408/1466=0.9604、严格口径1403/1455=0.9643。本项为第六格：对剩余601篇等距再抽300篇，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026_4036_4076_4081_4086=1500 remaining=601 batch6_sample=300 (evenly spaced by announce_date,code,art_code; zero overlap with parsed1500; repro_4026=300/300 repro_4036=300/300 repro_4076=300/300 repro_4081=300/300 repro_4086=300/300)`。复建校验：本地04表逐年分片 ann_classified_20??.csv 按4026口径（剔标题含「意见」、4022 title_kind 提议>调整价上限>注销顺序首命中）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样逐格迭代剔除已抽，可精确复现4026、4036、4076、4081、4086的300篇（各300/300核对）；剔除已解析1500篇后余601篇，同排序同公式等距再抽300篇，与已解析1500篇零重叠（确定性抽样，非随机；样本清单内嵌 run.py）。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 295, 'restricted_stock': 2, 'first_buyback': 3} pollution=2 hetero=3`。本格无补充公告/更正公告/替代分红/业绩补偿标题。
- 正文源、分页与解析器原样复用前五格：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），300/300尝试完成，正文长度>200字 300/300。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=300 target=300 requests=580 stopped_403_429=None body_ok=300/300=1.0000 elapsed_s=1105.8
COVERAGE uncleaned n=300 amt_high=290/300=0.9667 cap=286/300=0.9533 both=283/300=0.9433
COVERAGE main_clean_excl_pollution_only n=298 amt_high=290/298=0.9732 cap=286/298=0.9597 both=283/298=0.9497
COVERAGE strict_clean_excl_pollution_and_hetero n=295 amt_high=287/295=0.9729 cap=283/295=0.9593 both=280/295=0.9492
COVERAGE hetero_only_for_reference n=3 amt_high=3/3=1.0000 cap=3/3=1.0000 both=3/3=1.0000
COVERAGE pollution_only_for_reference n=2 amt_high=0/2=0.0000 cap=0/2=0.0000 both=0/2=0.0000
COMPARE_PREV grid4026_uncleaned_both=276/300=0.9200 grid4026_main_both=276/291=0.9485 grid4026_strict_both=274/284=0.9648 grid4036_uncleaned_both=284/300=0.9467 grid4036_main_both=284/294=0.9660 grid4036_strict_both=283/293=0.9659 grid4076_uncleaned_both=283/300=0.9433 grid4076_main_both=282/290=0.9724 grid4076_strict_both=282/290=0.9724 grid4081_uncleaned_both=283/300=0.9433 grid4081_main_both=282/295=0.9559 grid4081_strict_both=281/294=0.9558 grid4086_uncleaned_both=284/300=0.9467 grid4086_main_both=284/296=0.9595 grid4086_strict_both=283/294=0.9626 merged1500_uncleaned_both=1410/1500=0.9400 merged1500_main_both=1408/1466=0.9604 merged1500_strict_both=1403/1455=0.9643
SANITY amount_high_sane=290/290 cap_sane=286/286
RULES amount={'range_budi_buchao': 260, 'miss': 9, 'only_high': 8, 'only_high_capword': 13, 'range_zhi': 7, 'fixed': 2, 'only_low': 1} cap={'price_buchao': 268, 'miss': 14, 'adj_cap': 2, 'any_buchao_per_share': 13, 'cap_is': 3}
```

| 口径 | 本格（4111）both | 前五格合并1500 both | 说明 |
|---|---|---|---|
| 未清洗 | 283/300=0.9433 | 1410/1500=0.9400 | 本格污染2篇、异类3篇 |
| 主口径：只剔污染 | 283/298=0.9497（剔2篇） | 1408/1466=0.9604（剔34篇） | 污染类本格 both=0/2（限制性股票2篇全双miss），标题剔除口径继续成立；本格主口径为六格最低（低于4081的0.9559） |
| 严格口径：污染+异类全剔 | 280/295=0.9492（剔5篇） | 1403/1455=0.9643 | 本格异类3篇（首次回购）both=3/3，严格口径略低于主口径 |
| 合理性校验 | 金额上限290/290、价上限286/286 | 4086为288/289、288/288 | 金额上限在100万~200亿元内且下限≤上限；价上限在0.5~2000元内 |

六格合并（算术合并，非 output.txt 原样）：未清洗 (1410+283)/1800=1693/1800=0.9406；主口径 (1408+283)/(1466+298)=1691/1764=0.9586；严格口径 (1403+280)/(1455+295)=1683/1750=0.9617。标准子集2101篇已解析1800篇，剩余301篇未解析。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=0 excl_hetero=0 uncleaned_both=34/37 main_both=34/37 strict_both=34/37
YEAR 2022 excl_pollution=1 excl_hetero=0 uncleaned_both=35/37 main_both=35/36 strict_both=35/36
YEAR 2023 excl_pollution=0 excl_hetero=2 uncleaned_both=41/42 main_both=41/42 strict_both=39/40
YEAR 2024 excl_pollution=1 excl_hetero=1 uncleaned_both=89/94 main_both=89/93 strict_both=88/92
YEAR 2025 excl_pollution=0 excl_hetero=0 uncleaned_both=36/38 main_both=36/38 strict_both=36/38
YEAR 2026 excl_pollution=0 excl_hetero=0 uncleaned_both=48/52 main_both=48/52 strict_both=48/52
```

## miss 构成（output.txt MISSES 清单17篇）

`MISS_COMPOSITION by_class={'keep': 15, 'restricted_stock': 2} amt_only=3 cap_only=7 both_miss=7`

- 污染类2篇全双miss（both=0/2）：限制性股票2篇（002215 两篇）。主口径剔除后 miss 从17篇降至15篇。
- 真解析miss（keep类15篇）：金额单miss 3篇（002374、002119金额仅下限、002960）；价上限单miss 7篇（002311终止回购方案、003017、600256、603191、002198、600337、002192）；双miss keep类5篇（001218稳定股价前十大股东、601872、000997、000554股东会股权登记日前十大股东、002714 H股回购方案，标题非标准方案但不在4031词表内）。版式长尾原因未核实，逐篇原因未做人工核对。
- 异类3篇（首次回购）双字段全部成功（both=3/3）。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实；parsed_fields6.csv 保留 art_code、标题与4031分类，可回溯原文抽查。
- 六格共1800篇（占标准子集2101篇约86%），剩余301篇未解析；全量子集覆盖率未核实，不得把0.9497当全量覆盖率引用。按本格速率（580请求/300篇、限速0.5秒/请求、实跑1105.8秒）剩余约需1格同等时长，触发限流概率未核实，须继续403/429停、不绕验证。
- 关键词口径完备性沿用4031边界：标题变体未核实；keep类miss中001218/000554（前十大股东持股情况）、002714（H股回购方案）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
