# 4036 回购标准子集第二格批量解析（只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析300篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-04~2026-11-28，标准方案/报告书子集2101篇剔4026已解析300篇后余1801篇中等距再抽300篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第二格300篇按4031主口径剔污染6篇后双字段284/294=0.9660，高于4026+4031主口径276/291=0.9485，formal_pass=0。 |

可复跑命令：`python3 run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields2.csv；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑841.8秒、575个请求、无403/429）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇（限制性股票/补充公告/更正公告）主口径276/291=0.9485，再剔异类7篇（首次回购/替代分红/业绩补偿）严格口径274/284=0.9648。本项为第二格：对未解析部分等距再抽300篇，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026=300 remaining=1801 batch2_sample=300 (evenly spaced by announce_date,code,art_code; zero overlap with 4026)`。复建校验：本地04表逐年分片 ann_classified_20??.parquet 按4026口径（剔标题含「意见」、4022 title_kind 同序剔提议/注销/调整价上限）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样可精确复现4026的300篇（300/300核对）；剔除该300篇后余1801篇，同排序同公式等距再抽300篇，与4026零重叠（确定性抽样，非随机；样本清单内嵌 run.py）。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 293, 'restricted_stock': 4, 'correction': 2, 'first_buyback': 1} pollution=6 hetero=1`。本格无补充公告/替代分红/业绩补偿标题。
- 正文源、分页与解析器原样复用4026：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），300/300尝试完成，正文长度>200字 299/300（国电电力600795正文返回0字、http=200，计双miss，原因未核实）。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=300 target=300 requests=575 stopped_403_429=None body_ok=299/300=0.9967 elapsed_s=841.8
COVERAGE uncleaned n=300 amt_high=288/300=0.9600 cap=288/300=0.9600 both=284/300=0.9467
COVERAGE main_clean_excl_pollution_only n=294 amt_high=287/294=0.9762 cap=288/294=0.9796 both=284/294=0.9660
COVERAGE strict_clean_excl_pollution_and_hetero n=293 amt_high=286/293=0.9761 cap=287/293=0.9795 both=283/293=0.9659
COVERAGE hetero_only_for_reference n=1 amt_high=1/1=1.0000 cap=1/1=1.0000 both=1/1=1.0000
COVERAGE pollution_only_for_reference n=6 amt_high=1/6=0.1667 cap=0/6=0.0000 both=0/6=0.0000
COMPARE_4026_4031 uncleaned_both=276/300=0.9200 main_both=276/291=0.9485 strict_both=274/284=0.9648 pollution=9 hetero=7
SANITY amount_high_sane=288/288 cap_sane=288/288
RULES amount={'range_budi_buchao': 252, 'only_high_capword': 22, 'range_zhi': 8, 'miss': 11, 'only_high': 6, 'only_low': 1} cap={'price_buchao': 271, 'miss': 12, 'cap_is': 3, 'any_buchao_per_share': 12, 'adj_cap': 2}
```

| 口径 | 本格（4036）both | 4026+4031 对照 both | 说明 |
|---|---|---|---|
| 未清洗 | 284/300=0.9467 | 276/300=0.9200 | 本格污染+异类仅7篇（4026格16篇），未清洗覆盖率天然更高 |
| 主口径：只剔污染 | 284/294=0.9660（剔6篇） | 276/291=0.9485（剔9篇） | 污染类本格 both=0/6，与4031污染0/9一致，标题剔除口径成立 |
| 严格口径：污染+异类全剔 | 283/293=0.9659（剔7篇） | 274/284=0.9648（剔16篇） | 本格异类仅1篇且双字段成功，严格口径不升反微降；两格严格口径基本一致（约0.965） |
| 合理性校验 | 金额上限288/288、价上限288/288 | 4026为284/284、282/282 | 金额上限在100万~200亿元内且下限≤上限；价上限在0.5~2000元内 |

两格合并（算术合并，非 output.txt 原样）：未清洗 (276+284)/600=560/600=0.9333；主口径 (276+284)/(291+294)=560/585=0.9573；严格口径 (274+283)/(284+293)=557/577=0.9653。标准子集2101篇已解析600篇，剩余1501篇未解析。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=1 excl_hetero=0 uncleaned_both=33/38 main_both=33/37 strict_both=33/37
YEAR 2022 excl_pollution=1 excl_hetero=0 uncleaned_both=32/36 main_both=32/35 strict_both=32/35
YEAR 2023 excl_pollution=1 excl_hetero=0 uncleaned_both=40/42 main_both=40/41 strict_both=40/41
YEAR 2024 excl_pollution=1 excl_hetero=1 uncleaned_both=92/94 main_both=92/93 strict_both=91/92
YEAR 2025 excl_pollution=1 excl_hetero=0 uncleaned_both=37/38 main_both=37/37 strict_both=37/37
YEAR 2026 excl_pollution=1 excl_hetero=0 uncleaned_both=50/52 main_both=50/51 strict_both=50/51
```

## miss 构成（output.txt MISSES 清单16篇）

`MISS_COMPOSITION by_class={'keep': 10, 'restricted_stock': 4, 'correction': 2} amt_only=4 cap_only=4 both_miss=8`

- 污染类6篇全miss（both=0/6）：限制性股票4篇（603041、600803两次、002215）双miss；更正公告2篇（603666金额可解析但价上限miss、600568双miss）。与4031「污染类本无双字段披露」判断一致，主口径剔除后 miss 从16篇降至10篇。
- 真解析miss（keep类10篇）：双miss 3篇（600795正文0字、000785期限届满终止暨股份变动、603306）；金额单miss 4篇（603896调整方案、003016、002074只有下限 only_low、002960）；价上限单miss 3篇（002937、600988、600155发行债券融资用于回购计划）。版式长尾原因未核实，逐篇原因未做人工核对。
- 异类1篇（首次回购，2024年）双字段成功，严格口径剔除它使覆盖率微降——与4031异类 both=2/7 不同，本格异类样本太小，不单独下结论。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实；parsed_fields2.csv 保留 art_code、标题与4031分类，可回溯原文抽查。
- 两格共600篇（占标准子集2101篇约29%），剩余1501篇未解析；全量子集覆盖率未核实，不得把0.9660当全量覆盖率引用。按本格速率（575请求/300篇、限速0.5秒/请求、实跑841.8秒）剩余约需5格同等时长，触发限流概率未核实，须继续403/429停、不绕验证。
- 关键词口径完备性沿用4031边界：标题变体（如股票期权类）未核实；keep类miss中000785（期限届满终止）、600155（债券融资用于回购）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
