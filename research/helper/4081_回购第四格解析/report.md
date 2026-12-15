# 4081 回购剩余1201篇解析第四格（只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析300篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-06~2026-11-28，标准方案/报告书子集2101篇剔已解析900篇（4026+4036+4076）后余1201篇中等距再抽300篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第四格300篇按4031主口径剔污染5篇后双字段282/295=0.9559，低于前三格合并主口径842/875=0.9623，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields4.csv 并逐篇增量落盘；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑964.9秒、583个请求、无403/429）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇主口径276/291=0.9485，严格口径274/284=0.9648；4036：第二格300篇主口径284/294=0.9660、严格口径283/293=0.9659；4041：两格合并600篇主口径560/585=0.9573、严格口径557/577=0.9653；4076：第三格300篇主口径282/290=0.9724、严格口径同（异类0篇），三格合并900篇主口径842/875=0.9623、严格口径839/867=0.9677。本项为第四格：对剩余1201篇等距再抽300篇，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026_4036_4076=900 remaining=1201 batch4_sample=300 (evenly spaced by announce_date,code,art_code; zero overlap with parsed900; repro_4026=300/300 repro_4036=300/300 repro_4076=300/300)`。复建校验：本地04表逐年分片 ann_classified_20??.csv 按4026口径（剔标题含「意见」、4022 title_kind 提议>调整价上限>注销顺序首命中）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样可精确复现4026、4036、4076的300篇（各300/300核对，4076样本经 PAT API 从仓库 research/helper/4076_回购第三格解析/run.py 拉取）；剔除已解析900篇后余1201篇，同排序同公式等距再抽300篇，与已解析900篇零重叠（确定性抽样，非随机；样本清单内嵌 run.py）。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 294, 'supplement': 1, 'restricted_stock': 3, 'first_buyback': 1, 'correction': 1} pollution=5 hetero=1`。本格无替代分红/业绩补偿标题。
- 正文源、分页与解析器原样复用4026/4036/4076：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），300/300尝试完成，正文长度>200字 299/300（嘉麟杰002486正文返回0字、http=200，计双miss，原因未核实）。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=300 target=300 requests=583 stopped_403_429=None body_ok=299/300=0.9967 elapsed_s=964.9
COVERAGE uncleaned n=300 amt_high=287/300=0.9567 cap=289/300=0.9633 both=283/300=0.9433
COVERAGE main_clean_excl_pollution_only n=295 amt_high=285/295=0.9661 cap=288/295=0.9763 both=282/295=0.9559
COVERAGE strict_clean_excl_pollution_and_hetero n=294 amt_high=284/294=0.9660 cap=287/294=0.9762 both=281/294=0.9558
COVERAGE hetero_only_for_reference n=1 amt_high=1/1=1.0000 cap=1/1=1.0000 both=1/1=1.0000
COVERAGE pollution_only_for_reference n=5 amt_high=2/5=0.4000 cap=1/5=0.2000 both=1/5=0.2000
COMPARE_PREV grid4026_uncleaned_both=276/300=0.9200 grid4026_main_both=276/291=0.9485 grid4026_strict_both=274/284=0.9648 grid4036_uncleaned_both=284/300=0.9467 grid4036_main_both=284/294=0.9660 grid4036_strict_both=283/293=0.9659 grid4076_uncleaned_both=283/300=0.9433 grid4076_main_both=282/290=0.9724 grid4076_strict_both=282/290=0.9724 merged900_uncleaned_both=843/900=0.9367 merged900_main_both=842/875=0.9623 merged900_strict_both=839/867=0.9677
SANITY amount_high_sane=287/287 cap_sane=289/289
RULES amount={'range_budi_buchao': 251, 'only_high_capword': 22, 'only_high': 3, 'miss': 13, 'fixed': 2, 'range_zhi': 9} cap={'price_buchao': 267, 'miss': 11, 'any_buchao_per_share': 19, 'cap_is': 3}
```

| 口径 | 本格（4081）both | 前三格合并900 both | 说明 |
|---|---|---|---|
| 未清洗 | 283/300=0.9433 | 843/900=0.9367 | 本格污染5篇、异类1篇，为四格中最少 |
| 主口径：只剔污染 | 282/295=0.9559（剔5篇） | 842/875=0.9623（剔25篇） | 污染类本格 both=1/5（补充公告600446双字段可解析；前三格污染合计1/25），标题剔除口径仍成立但非绝对；本格主口径为四格最低，keep类真解析miss偏多（见下） |
| 严格口径：污染+异类全剔 | 281/294=0.9558（剔6篇） | 839/867=0.9677 | 本格异类仅1篇且双字段成功，严格口径不升反微降 |
| 合理性校验 | 金额上限287/287、价上限289/289 | 4076为288/289、284/284 | 金额上限在100万~200亿元内且下限≤上限；价上限在0.5~2000元内 |

四格合并（算术合并，非 output.txt 原样）：未清洗 (843+283)/1200=1126/1200=0.9383；主口径 (842+282)/(875+295)=1124/1170=0.9607；严格口径 (839+281)/(867+294)=1120/1161=0.9647。标准子集2101篇已解析1200篇，剩余901篇未解析。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=0 excl_hetero=0 uncleaned_both=35/38 main_both=35/38 strict_both=35/38
YEAR 2022 excl_pollution=2 excl_hetero=0 uncleaned_both=33/36 main_both=32/34 strict_both=32/34
YEAR 2023 excl_pollution=0 excl_hetero=0 uncleaned_both=41/42 main_both=41/42 strict_both=41/42
YEAR 2024 excl_pollution=3 excl_hetero=1 uncleaned_both=87/93 main_both=87/90 strict_both=86/89
YEAR 2025 excl_pollution=0 excl_hetero=0 uncleaned_both=38/40 main_both=38/40 strict_both=38/40
YEAR 2026 excl_pollution=0 excl_hetero=0 uncleaned_both=49/51 main_both=49/51 strict_both=49/51
```

## miss 构成（output.txt MISSES 清单17篇）

`MISS_COMPOSITION by_class={'keep': 13, 'restricted_stock': 3, 'correction': 1} amt_only=6 cap_only=4 both_miss=7`

- 污染类5篇中4篇 miss（both=1/5）：限制性股票3篇全双miss；更正公告1篇价上限miss；补充公告1篇（600446）双字段成功。主口径剔除后 miss 从17篇降至13篇。
- 真解析miss（keep类13篇）：金额单miss 6篇（002582、603289、000631、002517两次、601700）；价上限单miss keep类3篇（002555、002250、002188，另1篇cap单miss为污染类更正公告000593）；双miss keep类4篇（603608、002486正文0字、600871股东持股情况、002352 H股回购自愿性公告，标题非标准方案但不在4031词表内）。版式长尾原因未核实，逐篇原因未做人工核对。
- 异类1篇（首次回购603225）双字段成功，严格口径剔除时移走1篇成功样本，非只剔 miss。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实；parsed_fields4.csv 保留 art_code、标题与4031分类，可回溯原文抽查。
- 四格共1200篇（占标准子集2101篇约57%），剩余901篇未解析；全量子集覆盖率未核实，不得把0.9559当全量覆盖率引用。按本格速率（583请求/300篇、限速0.5秒/请求、实跑964.9秒）剩余约需3格同等时长，触发限流概率未核实，须继续403/429停、不绕验证。
- 关键词口径完备性沿用4031边界：标题变体未核实；keep类miss中600871（股东持股情况）、002352（H股回购自愿性公告）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
