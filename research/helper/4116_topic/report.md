# 4116 回购剩余301篇解析第七格（收尾，只落字段与覆盖率，不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 批量解析301篇公告正文（无交易笔数/独立周数，本项只落字段） | announce_date 2021-01-06~2026-11-27，标准方案/报告书子集2101篇剔已解析1800篇（4026+4036+4076+4081+4086+4111）后余301篇全量解析（非抽样） | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；逐年覆盖率见下） | 见下表（双字段覆盖率逐年） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 第七格收尾301篇按4031主口径剔污染3篇后双字段286/298=0.9597，标准子集2101篇全覆盖合并主口径1977/2062=0.9588，formal_pass=0。 |

可复跑命令：`python3 -u run.py > output.txt`（同目录，样本清单内嵌于 run.py，解析结果另落 parsed_fields7.csv 并逐篇增量落盘；直连东方财富公告正文接口、限速0.5秒/请求、403/429立刻停；表内数字从 output.txt 复制；实跑1140.0秒、583个请求、无403/429）

## 背景与口径

- 4026：标准子集2101篇等距抽300篇双字段276/300=0.9200；4031：标题层剔污染9篇主口径276/291=0.9485，严格口径274/284=0.9648；4036：第二格300篇主口径284/294=0.9660、严格口径283/293=0.9659；4076：第三格300篇主口径282/290=0.9724、严格口径同（异类0篇）；4081：第四格300篇主口径282/295=0.9559、严格口径281/294=0.9558；4086：第五格300篇主口径284/296=0.9595、严格口径283/294=0.9626；4111：第六格300篇主口径283/298=0.9497、严格口径280/295=0.9492；六格合并1800篇主口径1691/1764=0.9586、严格口径1683/1750=0.9617。本项为第七格收尾：对剩余301篇全量解析，先按4031标题口径标污染/异类再解析，只落字段与覆盖率、不测收益；至此标准子集2101篇全部解析完毕。
- 漏斗复建（output.txt 原样）：`FUNNEL plan_rows=2646 excluded_yijian_titles=113 pool=2533 excluded_tiyi=346 excluded_zhuxiao=71 excluded_tiaozheng_cap=15 standard_plan_report=2101 already_parsed_4026_4036_4076_4081_4086_4111=1800 remaining=301 batch7_all=301 (all remaining, sorted by announce_date,code,art_code; zero overlap with parsed1800; repro_4026=300/300 repro_4036=300/300 repro_4081=300/300 repro_4086=300/300 repro_4111=300/300; 4076 local run.py absent, validated indirectly via 4081 repro)`。复建校验：本地04表逐年分片 ann_classified_20??.csv 按4026口径（剔标题含「意见」、4022 title_kind 提议>调整价上限>注销顺序首命中）得2101篇且 art_code 无重复；按 (announce_date,code,art_code) 排序、round(i*(n-1)/299) 等距抽样逐格迭代剔除已抽，可精确复现4026、4036、4081、4086、4111的300篇（各300/300核对；4076本地 run.py 缺失，其迭代链由4081复现300/300间接验证）；剔除已解析1800篇后余301篇全量纳入，与已解析1800篇零重叠（样本清单内嵌 run.py）。
- 标题分类（4031 RULES 顺序首命中，output.txt 原样）：`CLASS4031 {'keep': 297, 'correction': 2, 'dividend_subst': 1, 'restricted_stock': 1} pollution=3 hetero=1`。本格无补充公告/首次回购/业绩补偿标题。
- 正文源、分页与解析器原样复用前六格：东方财富公告正文接口按 page_size 抓全分页；限速0.5秒/请求（首请求外每请求前 sleep）；全程无403/429（stopped_403_429=None），301/301尝试完成，正文长度>200字 299/301（2篇 http=200 但正文为空 chars=0：600023、002067，双miss照计分母）。

## 覆盖率（output.txt 原样）

```
SUMMARY attempted=301 target=301 requests=583 stopped_403_429=None body_ok=299/301=0.9934 elapsed_s=1140.0
COVERAGE uncleaned n=301 amt_high=290/301=0.9635 cap=293/301=0.9734 both=287/301=0.9535
COVERAGE main_clean_excl_pollution_only n=298 amt_high=289/298=0.9698 cap=292/298=0.9799 both=286/298=0.9597
COVERAGE strict_clean_excl_pollution_and_hetero n=297 amt_high=289/297=0.9731 cap=291/297=0.9798 both=286/297=0.9630
COVERAGE hetero_only_for_reference n=1 amt_high=0/1=0.0000 cap=1/1=1.0000 both=0/1=0.0000
COVERAGE pollution_only_for_reference n=3 amt_high=1/3=0.3333 cap=1/3=0.3333 both=1/3=0.3333
FULL2101_ARITHMETIC_MERGE uncleaned_both=1980/2101=0.9424 main_both=1977/2062=0.9588 strict_both=1969/2047=0.9619 (prev merged1800 counts hardcoded from 4111 report; valid only if attempted=301 and stopped_403_429=None)
SANITY amount_high_sane=290/290 cap_sane=293/293
RULES amount={'range_budi_buchao': 252, 'only_high_capword': 23, 'miss': 10, 'range_zhi': 10, 'only_high': 4, 'fixed': 1, 'only_low': 1} cap={'price_buchao': 277, 'miss': 8, 'any_buchao_per_share': 11, 'cap_is': 5}
```

| 口径 | 本格（4116）both | 前六格合并1800 both | 标准子集2101全量 both（算术合并） | 说明 |
|---|---|---|---|---|
| 未清洗 | 287/301=0.9535 | 1693/1800=0.9406 | 1980/2101=0.9424 | 本格污染3篇、异类1篇 |
| 主口径：只剔污染 | 286/298=0.9597（剔3篇） | 1691/1764=0.9586（剔36篇） | 1977/2062=0.9588（剔39篇） | 污染类本格 both=1/3（更正公告002721正文含完整方案双字段可解析，603477更正公告与002215限制性股票双miss），标题剔除口径总体继续成立 |
| 严格口径：污染+异类全剔 | 286/297=0.9630（剔4篇） | 1683/1750=0.9617 | 1969/2047=0.9619（剔54篇） | 本格异类1篇（替代分红600579）金额miss、价上限可解析 |
| 合理性校验 | 金额上限290/290、价上限293/293 | 4111为290/290、286/286 | 未核实（前六格逐格校验，非全量重算） | 金额上限在100万~200亿元内且下限≤上限；价上限在0.5~2000元内 |

七格收尾：标准子集2101篇已全部解析（1800+301），无剩余未解析篇；全量覆盖率即上表算术合并值（前六格合并计数取自4111 report 硬编码，本格 attempted=301 且 stopped_403_429=None，合并成立）。

逐年（output.txt 原样）：

```
YEAR 2021 excl_pollution=1 excl_hetero=0 uncleaned_both=36/37 main_both=35/36 strict_both=35/36
YEAR 2022 excl_pollution=0 excl_hetero=1 uncleaned_both=35/37 main_both=35/37 strict_both=35/36
YEAR 2023 excl_pollution=0 excl_hetero=0 uncleaned_both=42/43 main_both=42/43 strict_both=42/43
YEAR 2024 excl_pollution=1 excl_hetero=0 uncleaned_both=89/93 main_both=89/92 strict_both=89/92
YEAR 2025 excl_pollution=1 excl_hetero=0 uncleaned_both=38/40 main_both=38/39 strict_both=38/39
YEAR 2026 excl_pollution=0 excl_hetero=0 uncleaned_both=47/51 main_both=47/51 strict_both=47/51
```

## miss 构成（output.txt MISSES 清单14篇）

`MISS_COMPOSITION by_class={'keep': 11, 'dividend_subst': 1, 'correction': 1, 'restricted_stock': 1} amt_only=6 cap_only=3 both_miss=5`

- 污染/异类 miss 3篇：替代分红600579金额单miss、更正公告603477双miss、限制性股票002215双miss；污染类另1篇更正公告002721双字段可解析（both=1/3）。主口径剔除后 miss 从14篇降至12篇。
- 真解析miss（keep类11篇）：金额单miss 5篇（603729、603518、002517两篇、002119金额仅下限）；价上限单miss 3篇（002555、600252、600337，均为调整方案/报告书版式）；双miss keep类3篇（600023与002067正文为空 chars=0、003021 H股回购方案自愿性公告）。版式长尾原因未核实，逐篇原因未做人工核对。

## 未核实与边界

- 只验可解析率与合理性区间，未做逐篇人工核对准确率：解析值与公告原文逐字一致性未核实；parsed_fields7.csv 保留 art_code、标题与4031分类，可追溯原文抽查。
- 标准子集2101篇已全覆盖，全量主口径覆盖率1977/2062=0.9588、严格口径1969/2047=0.9619（算术合并，前六格计数取自4111 report，未逐篇重算核对，未核实部分如实标注）；2篇正文为空（600023、002067）原因未核实，照计分母、未重试绕取。
- 关键词口径完备性沿用4031边界：标题变体未核实；keep类miss中003021（H股回购方案）标题非标准方案但不在4031词表内，本项事前口径不剔、照计分母，是否扩词须事前写死、不得看解析结果增删。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段批量解析，无策略过线候选，不触发分半验证门槛）。
