# 4076 回购剩余1501篇解析第三格（只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析300篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-05~2026-11-28，标准方案/报告书子集2101篇剔已解析600篇（4026+4036）后余1501篇中等距再抽300篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第三格300篇按4031主口径剔污染10篇后双字段282/290=0.9724，高于前两格合并主口径560/585=0.9573，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields3.csv 并逐篇增量落盘；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑974.2秒、581个请求、无403/429。注：首跑约10分50秒时因 runtime 重启中断且未落盘，加入增量 checkpoint 后重跑完成，解析口径未改）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇主口径276/291=0.9485，严格口径274/284=0.9648；4036：第二格300篇主口径284/294=0.9660、严格口径283/293=0.9659；4041：两格合并600篇主口径560/585=0.9573、严格口径557/577=0.9653。本项为第三格：对剩余1501篇等距再抽300篇，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026_4036=600 remaining=1501 batch3_sample=300 (evenly spaced by announce_date,code,art_code; zero overlap with parsed600; repro_4026=300/300 repro_4036=300/300)`。复建校验：本地04表逐年分片 ann_classified_20??.csv（与 parquet 同源）按4026口径（剔标题含「意见」、4022 title_kind 提议>调整价上限>注销顺序首命中）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样可精确复现4026的300篇与4036的300篇（各300/300核对）；剔除已解析600篇后余1501篇，同排序同公式等距再抽300篇，与已解析600篇零重叠（确定性抽样，非随机；样本清单内嵌 run.py）。4036 run.py 已用 PAT API 从仓库 research/helper/4036_回购第二格解析/run.py 拉取核对，与本地残留一致（diff 无差异），解析器原样复用。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 290, 'supplement': 2, 'restricted_stock': 5, 'correction': 3} pollution=10 hetero=0`。本格无异类（首次回购/替代分红/业绩补偿）标题，故主口径与严格口径相同。
- 正文源、分页与解析器原样复用4026/4036：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），300/300尝试完成，正文长度>200字 300/300。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=300 target=300 requests=581 stopped_403_429=None body_ok=300/300=1.0000 elapsed_s=974.2
COVERAGE uncleaned n=300 amt_high=289/300=0.9633 cap=284/300=0.9467 both=283/300=0.9433
COVERAGE main_clean_excl_pollution_only n=290 amt_high=287/290=0.9897 cap=283/290=0.9759 both=282/290=0.9724
COVERAGE strict_clean_excl_pollution_and_hetero n=290 amt_high=287/290=0.9897 cap=283/290=0.9759 both=282/290=0.9724
COVERAGE hetero_only_for_reference n=0
COVERAGE pollution_only_for_reference n=10 amt_high=2/10=0.2000 cap=1/10=0.1000 both=1/10=0.1000
COMPARE_PREV grid4026_uncleaned_both=276/300=0.9200 grid4026_main_both=276/291=0.9485 grid4026_strict_both=274/284=0.9648 grid4036_uncleaned_both=284/300=0.9467 grid4036_main_both=284/294=0.9660 grid4036_strict_both=283/293=0.9659 merged600_uncleaned_both=560/600=0.9333 merged600_main_both=560/585=0.9573 merged600_strict_both=557/577=0.9653
SANITY amount_high_sane=288/289 cap_sane=284/284
RULES amount={'range_budi_buchao': 262, 'only_high_capword': 15, 'range_zhi': 3, 'fixed': 1, 'only_high': 6, 'miss': 11, 'range_dash': 2} cap={'price_buchao': 274, 'miss': 16, 'any_buchao_per_share': 9, 'adj_cap': 1}
```

| 口径 | 本格（4076）both | 前两格合并600 both | 说明 |
|---|---|---|---|
| 未清洗 | 283/300=0.9433 | 560/600=0.9333 | 本格污染10篇、异类0篇 |
| 主口径：只剔污染 | 282/290=0.9724（剔10篇） | 560/585=0.9573（剔15篇） | 污染类本格 both=1/10（更正公告601686双字段可解析，为三格中首例污染类双成功；前两格污染合计0/15），标题剔除口径仍成立但非绝对 |
| 严格口径：污染+异类全剔 | 282/290=0.9724（异类0篇，与主口径同） | 557/577=0.9653 | — |
| 合理性校验 | 金额上限288/289、价上限284/284 | 4041合并600为572/572、570/570 | 1篇金额合理性不过：精达股份600577（2022-11-19）解析 amt_low_wan=10000.0、amt_high_wan=15.0（下限>上限），疑单位/版式解析问题，原因未核实；按原口径照计覆盖率分子、未事后修正，使用该篇金额字段前须人工核对原文 |

三格合并（算术合并，非 output.txt 原样）：未清洗 (560+283)/900=843/900=0.9367；主口径 (560+282)/(585+290)=842/875=0.9623；严格口径 (557+282)/(577+290)=839/867=0.9677。标准子集2101篇已解析900篇，剩余1201篇未解析。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=2 excl_hetero=0 uncleaned_both=36/38 main_both=36/36 strict_both=36/36
YEAR 2022 excl_pollution=1 excl_hetero=0 uncleaned_both=33/36 main_both=33/35 strict_both=33/35
YEAR 2023 excl_pollution=4 excl_hetero=0 uncleaned_both=38/42 main_both=38/38 strict_both=38/38
YEAR 2024 excl_pollution=2 excl_hetero=0 uncleaned_both=90/94 main_both=89/92 strict_both=89/92
YEAR 2025 excl_pollution=1 excl_hetero=0 uncleaned_both=37/39 main_both=37/38 strict_both=37/38
YEAR 2026 excl_pollution=0 excl_hetero=0 uncleaned_both=49/51 main_both=49/51 strict_both=49/51
```

## miss 构成（output.txt MISSES 清单17篇）

`MISS_COMPOSITION by_class={'supplement': 2, 'keep': 8, 'restricted_stock': 5, 'correction': 2} amt_only=1 cap_only=6 both_miss=10`

- 污染类10篇中9篇 miss（both=1/10）：限制性股票5篇全双miss；补充公告2篇 miss；更正公告3篇中2篇双miss、1篇（601686）双字段成功。主口径剔除后 miss 从17篇降至8篇。
- 真解析miss（keep类8篇）：双miss 2篇（603993发行债券融资用于回购、000912方案披露前股东持股情况，标题非标准方案但不在4031词表内）；金额单miss 1篇（601700）；价上限单miss 5篇（002555、001211、000593、600176、000426）。版式长尾原因未核实，逐篇原因未做人工核对。
- 异类0篇，无严格口径增量信息。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实（600577金额下限>上限即一例已检出的疑似解析错误）；parsed_fields3.csv 保留 art_code、标题与4031分类，可回溯原文抽查。
- 三格共900篇（占标准子集2101篇约43%），剩余1201篇未解析；全量子集覆盖率未核实，不得把0.9724当全量覆盖率引用。按本格速率（581请求/300篇、限速0.5秒/请求、实跑974.2秒）剩余约需4格同等时长，触发限流概率未核实，须继续403/429停、不绕验证。
- 关键词口径完备性沿用4031边界：标题变体未核实；keep类miss中603993（债券融资用于回购）、000912（披露前股东持股情况）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
